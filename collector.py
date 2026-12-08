"""Collect opaque HTTP response bodies. Never interpret transit payloads."""
from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, time as day_time, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import time
from urllib.parse import quote, urlencode, unquote
from uuid import uuid4
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")
STOP = False


def now():
    return datetime.now(KST)


def stamp(value):
    return value.astimezone(KST).isoformat(timespec="seconds")


def bounds(value):
    local = value.astimezone(KST)
    return (datetime.combine(local.date(), day_time(9), KST),
            datetime.combine(local.date(), day_time(12), KST))


@dataclass(frozen=True)
class Target:
    name: str
    service: str
    path: str
    params: dict
    interval: int = 30


def targets(config, mode):
    route = config.get("route_id")
    stops = config.get("station_ars_ids", [])
    result = []
    if mode == "auth":
        # Deliberately omit route ID: this checks the authentication response only.
        # A parameter error is not a successful Nowon 03 observation.
        return [
            Target("arrival_auth_check", "bus_arrival", "arrive/getArrInfoByRouteAll", {}),
            Target("position_auth_check", "bus_position", "buspos/getBusPosByRtid", {}),
        ]
    if mode == "discover":
        result = [
            Target("route_search", "bus_route", "busRouteInfo/getBusRouteList", {"strSrch": "노원03"}),
            Target("station_search", "bus_station", "stationinfo/getStationByName", {"stSrch": "석계역"}),
        ]
        if route:
            result.append(Target("route_stops", "bus_route", "busRouteInfo/getStaionByRoute", {"busRouteId": route}))
    else:
        if not isinstance(route, str) or not re.fullmatch(r"\d{9}", route):
            raise ValueError("config.json: route_id must be an officially verified 9-digit ID")
        if len(stops) != 2 or len(set(stops)) != 2 or any(not isinstance(s, str) or not re.fullmatch(r"\d{5}", s) for s in stops):
            raise ValueError("config.json: station_ars_ids must contain two distinct 5-digit strings")
        result = [
            Target("nowon03_arrival", "bus_arrival", "arrive/getArrInfoByRouteAll", {"busRouteId": route}),
            Target("nowon03_position", "bus_position", "buspos/getBusPosByRtid", {"busRouteId": route}),
            *[Target(f"station_{s}", "bus_station", "stationinfo/getStationByUid", {"arsId": s}) for s in stops],
        ]
    result.append(Target("cheonggu_arrival", "subway", "realtimeStationArrival", {"station": "청구역"}))
    return result


def plan_intervals(items, config):
    """Use confirmed quota buckets; only station/subway may slow to 60s."""
    buckets = config["quota_buckets"]
    mapping = config["service_buckets"]
    periods = {t.name: 30 for t in items}

    def usage():
        counts = {key: 0 for key in buckets}
        for t in items:
            counts[mapping[t.service]] += 10800 // periods[t.name]
        return counts

    for bucket in buckets.values():
        if not isinstance(bucket["daily_limit"], int) or bucket["daily_limit"] <= 0:
            raise ValueError("Confirm every quota bucket's daily_limit before scheduled collection")
        if not isinstance(bucket.get("reserve", 0), int) or bucket.get("reserve", 0) < 0:
            raise ValueError("Quota reserve must be nonnegative")
    counts = usage()
    exceeded = {key for key, count in counts.items() if count + buckets[key].get("reserve", 0) > buckets[key]["daily_limit"]}
    for t in items:
        if mapping[t.service] in exceeded and t.service in ("bus_station", "subway"):
            periods[t.name] = 60
    counts = usage()
    if any(count + buckets[key].get("reserve", 0) > buckets[key]["daily_limit"] for key, count in counts.items()):
        raise ValueError("Confirmed quota is insufficient even with station/subway at 60 seconds")
    return periods, counts


def key_for(service):
    if service == "subway":
        key = os.environ.get("SEOUL_SUBWAY_API_KEY", "").strip()
    else:
        key = os.environ.get("DATA_GO_KR_SERVICE_KEY", "").strip()
        # Accept the portal's encoded or decoded key, encode exactly once below.
        if "%" in key:
            key = unquote(key)
    if not key:
        raise ValueError("Required GitHub Secret is missing")
    return key


def build_url(target, key):
    if target.service == "subway":
        # The API expects the station name without the suffix '역'.
        return f"https://swopenapi.seoul.go.kr/api/subway/{quote(key, safe='')}/json/realtimeStationArrival/0/100/{quote('청구', safe='')}"
    # Official bus endpoint; HTTP credential transport explicitly approved by owner.
    return "http://ws.bus.go.kr/api/rest/" + target.path + "?" + urlencode({**target.params, "serviceKey": key})


def secret_in_body(body, keys):
    # A gateway can echo its requested URL. Do not publish a reflected key.
    return any(value.encode() in body for key in keys for value in (key, quote(key, safe="")) if value)


def fetch(target, key, run_id, timeout=10):
    started = now()
    tick = time.monotonic()
    status, content_type, body, error = None, None, b"", None
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "response.bin"
        url = build_url(target, key)
        # stdin keeps keys out of process arguments. Never print URL or stderr.
        curl_config = 'url = "' + url.replace('\\', '\\\\').replace('"', '\\"') + '"\n'
        try:
            result = subprocess.run(
                ["curl", "--config", "-", "--silent", "--max-time", str(timeout),
                 "--connect-timeout", str(min(5, timeout)), "--proto", "=http,https",
                 "--output", str(output), "--write-out", "%{http_code}\n%{content_type}"],
                input=curl_config, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=timeout + 1, check=False,
            )
            code, _, content_type = result.stdout.partition("\n")
            status = int(code) if code.isdigit() and code != "000" else None
            if result.returncode:
                error = f"curl_exit_{result.returncode}"
            elif status is None or not 200 <= status < 300:
                error = "http_error"
        except subprocess.TimeoutExpired:
            error = "transport_timeout"
        except OSError:
            error = "transport_unavailable"
        if output.exists():
            body = output.read_bytes()
    record = {
        "record_type": "response", "run_id": run_id,
        "collected_at_kst": stamp(started), "received_at_kst": stamp(now()),
        "api_kind": target.name, "service": target.service, "request_params": target.params,
        "http_status": status, "content_type": content_type,
        "transport_scheme": "https" if target.service == "subway" else "http",
        "elapsed_ms": round((time.monotonic() - tick) * 1000), "error": error,
        "body_encoding": "base64", "body_base64": base64.b64encode(body).decode("ascii"),
        "body_bytes": len(body), "body_sha256": hashlib.sha256(body).hexdigest(),
    }
    return record


class Writer:
    def __init__(self, directory, run_id):
        self.directory, self.run_id = Path(directory), run_id
        self.directory.mkdir(parents=True, exist_ok=True)

    def write(self, record):
        record = {"schema_version": 1, "run_id": self.run_id, **record}
        path = self.directory / (record["collected_at_kst"][:7] + ".jsonl")
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())

    def event(self, kind, **fields):
        self.write({"record_type": kind, "collected_at_kst": stamp(now()), **fields})


def next_slot(anchor, current, interval):
    """Skip elapsed slots instead of making burst catch-up requests."""
    count = max(0, math.floor((current - anchor).total_seconds() / interval) + 1)
    return anchor + timedelta(seconds=count * interval)


def collect(config, mode, output, clock=now, sleeper=time.sleep, request=fetch, bus_only=False):
    global STOP
    if bus_only and mode == "collect":
        raise ValueError("Bus-only scope is for preflight tests, not scheduled collection")
    items = targets(config, mode)
    if bus_only:
        items = [target for target in items if target.service != "subway"]
    if mode == "collect":
        if config.get("targets_verified") is not True or config.get("quotas_verified") is not True:
            raise ValueError("Verify target IDs and quota scope in config.json before collecting")
        periods, counts = plan_intervals(items, config)
    else:
        periods, counts = {t.name: 30 for t in items}, {}
    keys = {t.service: key_for(t.service) for t in items}
    run_id = os.environ.get("GITHUB_RUN_ID", "local") + "-" + str(uuid4())
    writer = Writer(output, run_id)
    launched = clock()
    start, end = bounds(launched)
    writer.event("run_start", mode=mode, scope="bus" if bus_only else "all", launched_at_kst=stamp(launched),
                 planned_start_kst=stamp(start), planned_end_kst=stamp(end),
                 intervals_seconds=periods, daily_planned_calls=counts,
                 github_run_id=os.environ.get("GITHUB_RUN_ID"),
                 github_run_attempt=os.environ.get("GITHUB_RUN_ATTEMPT"))
    reason, failures, calls, total_errors = "completed", 0, 0, 0
    try:
        if mode == "collect":
            while clock() < start and not STOP:
                sleeper(min(30, (start - clock()).total_seconds()))
            if clock() >= end:
                reason = "started_after_window"
                return 0
        if STOP:
            reason = "signal"
            return 1
        actual_start = clock()
        writer.event("collection_start", actual_start_kst=stamp(actual_start),
                     start_delay_seconds=max(0, round((actual_start - start).total_seconds())) if mode == "collect" else None)
        due = {t.name: actual_start for t in items}
        while not STOP:
            current = clock()
            if mode == "collect" and current >= end:
                break
            batch = [t for t in items if due[t.name] <= current]
            if not batch:
                sleeper(min(1, max(0, (min(due.values()) - current).total_seconds())))
                continue
            timeout = min(10, max(0.1, (end - current).total_seconds() - 1)) if mode == "collect" else 10
            with ThreadPoolExecutor(max_workers=len(batch)) as pool:
                futures = {pool.submit(request, t, keys[t.service], run_id, timeout): t for t in batch}
                for future in as_completed(futures):
                    target = futures[future]
                    record = future.result()
                    raw = base64.b64decode(record["body_base64"])
                    if secret_in_body(raw, keys.values()):
                        record.update(body_base64=None, body_sha256=None, error="secret_reflected_body_withheld")
                    writer.write(record)
                    calls += 1
                    total_errors += bool(record["error"])
                    failures = failures + 1 if record["error"] else 0
                    # Latch threshold; still preserve results of already in-flight calls.
                    if failures >= 10:
                        reason = "ten_consecutive_failures"
                    due[target.name] = next_slot(start, clock(), periods[target.name])
            if reason == "ten_consecutive_failures":
                return 1
            if mode != "collect":
                if total_errors:
                    reason = "probe_transport_errors"
                    return 1
                break
        if STOP:
            reason = "signal"
            return 1
        return 0
    except BaseException:
        reason = "unexpected_error"
        raise
    finally:
        writer.event("run_end", reason=reason, calls=calls, consecutive_failures=failures, transport_errors=total_errors)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["discover", "probe", "collect", "discover-bus", "probe-bus", "auth-bus"])
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--output")
    args = parser.parse_args()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: globals().__setitem__("STOP", True))
    try:
        config = json.loads(Path(args.config).read_text())
        directory = args.output or ("data" if args.mode == "collect" else "samples")
        return collect(config, args.mode.removesuffix("-bus"), directory, bus_only=args.mode.endswith("-bus"))
    except (ValueError, KeyError) as exc:
        # Only configuration errors reach this handler, never URLs or responses.
        print(f"Configuration error: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
