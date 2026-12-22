"""Preserve response bodies; inspect only API status for run health counts."""
from __future__ import annotations

import argparse
import gzip
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, time as day_time, timedelta, timezone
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
import xml.etree.ElementTree as ET

KST = ZoneInfo("Asia/Seoul")
STOP = False


def now():
    return datetime.now(KST)


def stamp(value):
    return value.astimezone(KST).isoformat(timespec="seconds")


def bounds(value, window):
    local = value.astimezone(KST)
    return (datetime.combine(local.date(), day_time.fromisoformat(window['start_kst']), KST),
            datetime.combine(local.date(), day_time.fromisoformat(window['end_kst']), KST))


def collection_bounds(launched, window, window_date=None):
    """Use an explicit date, or the latest configured daily cron occurrence.

    GitHub supplies the cron expression, not its original scheduled date. The
    latest occurrence is a documented eligibility policy, not event provenance.
    """
    if window_date is not None:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', window_date):
            raise ValueError('window_date must be YYYY-MM-DD')
        reference = datetime.fromisoformat(window_date).replace(tzinfo=KST)
    elif window.get('schedule_utc'):
        match = re.fullmatch(r'(\d{1,2}) (\d{1,2}) \* \* \*', window['schedule_utc'])
        if not match:
            raise ValueError('Date resolution requires a single daily UTC cron')
        minute, hour = map(int, match.groups())
        utc = launched.astimezone(timezone.utc)
        reference = utc.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if reference > utc:
            reference -= timedelta(days=1)
    else:
        reference = launched  # Explicit short diagnostic windows have no cron.
    return bounds(reference, window)


def skip_reason(launched, start, end):
    if launched >= end:
        return 'started_after_window'
    if (start - launched).total_seconds() > 40 * 60:
        return 'outside_prestart_wait_limit'
    return None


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
        enabled = config.get("enabled_services", [])
        allowed = {"bus_arrival", "bus_position", "bus_station", "subway"}
        if not enabled or len(set(enabled)) != len(enabled) or set(enabled) - allowed:
            raise ValueError("Configure a nonempty, unique enabled_services list")
        if set(enabled) & {"bus_arrival", "bus_position"} and (not isinstance(route, str) or not re.fullmatch(r"\d{9}", route)):
            raise ValueError("config.json: route_id must be an officially verified 9-digit ID")
        if "bus_station" in enabled and (len(stops) != 2 or len(set(stops)) != 2 or any(not isinstance(s, str) or not re.fullmatch(r"\d{5}", s) for s in stops)):
            raise ValueError("config.json: station_ars_ids must contain two distinct 5-digit strings")
        result = [
            Target("nowon03_arrival", "bus_arrival", "arrive/getArrInfoByRouteAll", {"busRouteId": route}),
            Target("nowon03_position", "bus_position", "buspos/getBusPosByRtid", {"busRouteId": route}),
            *[Target(f"station_{s}", "bus_station", "stationinfo/getStationByUid", {"arsId": s}) for s in stops],
        ]
    result.append(Target("cheonggu_arrival", "subway", "realtimeStationArrival", {"station": "청구"}))
    return result if mode == "discover" else [t for t in result if t.service in enabled]


def daily_plan(items, config):
    """Validate every window, then reject over-budget days before any request."""
    mapping = config['service_buckets']
    buckets = {mapping[t.service]: config['quota_buckets'][mapping[t.service]] for t in items}
    counts = {name: 0 for name in buckets}
    service_counts = {t.service: 0 for t in items}
    windows = config.get('windows', {})
    if not windows:
        raise ValueError('At least one collection window is required')
    periods, per_window, spans = {}, {}, []
    for window_id, window in windows.items():
        if not re.fullmatch(r'[a-z][a-z0-9_]*', window_id):
            raise ValueError('Window IDs must be stable lowercase identifiers')
        if any(not re.fullmatch(r'\d{2}:\d{2}', window.get(k, '')) for k in ('start_kst', 'end_kst')):
            raise ValueError('Window times must use HH:MM')
        start, end = bounds(now(), window)
        if end <= start:
            raise ValueError('Windows must end after start on the same KST date')
        spans.append((start, end))
        seconds = int((end-start).total_seconds())
        periods[window_id], per_window[window_id] = {}, {}
        for target in items:
            interval = window['intervals_seconds'][target.service]
            if type(interval) is not int or interval <= 0:
                raise ValueError('Intervals must be positive integer seconds')
            calls = math.ceil(seconds / interval)
            periods[window_id][target.name] = interval
            per_window[window_id][target.name] = calls
            service_counts[target.service] += calls
            counts[mapping[target.service]] += calls
    spans.sort()
    if any(a[1] > b[0] for a,b in zip(spans, spans[1:])):
        raise ValueError('Collection windows must not overlap')
    for name, bucket in buckets.items():
        limit, reserve = bucket['daily_limit'], bucket.get('reserve', 0)
        if type(limit) is not int or limit <= 0 or type(reserve) is not int or reserve < 0:
            raise ValueError('Confirm positive daily quota and nonnegative reserve')
        if counts[name] + reserve > limit:
            raise ValueError('Daily planned calls exceed quota including reserve')
    return dict(intervals_seconds=periods, window_calls=per_window,
                bucket_calls=counts, service_calls=service_counts)


def has_window_run(directory, date, window_id):
    path = Path(directory) / (date + '.jsonl.gz')
    if not path.exists():
        return False
    with gzip.open(path, 'rt', encoding='utf-8') as source:
        for line in source:
            row = json.loads(line)
            # Waiting or zero-response runs do not consume a collection window.
            # Error/timeout request records still count: requests may use quota.
            if ((row.get('record_type') == 'response' or
                 (row.get('record_type') == 'run_end' and row.get('calls', 0) > 0))
                    and row.get('collected_at_kst', '').startswith(date)
                    and row.get('window_id', 'morning') == window_id):
                return True
    return False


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


def body_fields(raw):
    """Lossless string storage, including unexpected non-UTF-8 error bodies."""
    try:
        body, encoding = raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        body, encoding = raw.decode("latin-1"), "latin-1"
    return {"body": body, "body_encoding": encoding, "body_bytes": len(raw),
            "body_sha256": hashlib.sha256(raw).hexdigest()}


def raw_body(record):
    return record["body"].encode(record["body_encoding"])


def response_health(record):
    """Count API header results without rewriting or interpreting transit fields."""
    if record.get("error"):
        return "transport_error"
    raw = raw_body(record)
    try:
        if raw.lstrip().startswith(b"{"):
            payload = json.loads(raw)
            if record.get("service") == "subway":
                code = payload.get("errorMessage", {}).get("code")
                return "unknown" if code is None else ("ok" if code == "INFO-000" else "api_error")
            code = payload.get("msgHeader", {}).get("headerCd")
        else:
            if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
                return "unknown"
            code = ET.fromstring(raw).findtext("./msgHeader/headerCd")
        return "unknown" if code is None else ("ok" if str(code).strip() == "0" else "api_error")
    except (ET.ParseError, ValueError, AttributeError, TypeError):
        return "unknown"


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
        **body_fields(body),
    }
    return record


class Writer:
    def __init__(self, directory, run_id, window_id="probe"):
        self.directory, self.run_id = Path(directory), run_id
        self.window_id = window_id
        self.directory.mkdir(parents=True, exist_ok=True)

    def write(self, record):
        record = {"schema_version": 3, "run_id": self.run_id, **record, "window_id": self.window_id}
        path = self.directory / (record["collected_at_kst"][:10] + ".jsonl.gz")
        line = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        # Complete gzip member per record: each successful write is recoverable.
        # Standard gzip readers concatenate these into the original JSONL stream.
        with path.open("ab") as handle:
            handle.write(gzip.compress(line, compresslevel=6, mtime=0))
            handle.flush()
            os.fsync(handle.fileno())

    def event(self, kind, **fields):
        self.write({"record_type": kind, "collected_at_kst": stamp(now()), **fields})


def next_slot(anchor, current, interval):
    """Skip elapsed slots instead of making burst catch-up requests."""
    count = max(0, math.floor((current - anchor).total_seconds() / interval) + 1)
    return anchor + timedelta(seconds=count * interval)


def collect(config, mode, output, clock=now, sleeper=time.sleep, request=fetch, bus_only=False, window_id=None, window_date=None):
    global STOP
    if bus_only and mode == "collect":
        raise ValueError("Bus-only scope is for preflight tests, not scheduled collection")
    items = targets(config, mode)
    if bus_only:
        items = [target for target in items if target.service != "subway"]
    launched = clock()
    plan = daily_plan(targets(config, 'collect'), config) if mode in ('collect', 'probe') else dict(
        bucket_calls={}, service_calls={}, window_calls={})
    if mode == "collect":
        if window_id not in config['windows']:
            raise ValueError('Specify a configured window_id for collection')
        if any(t.service not in config.get('verified_services', []) for t in items):
            raise ValueError('Verify only the enabled services before collecting')
        start, end = collection_bounds(launched, config['windows'][window_id], window_date)
        reason = skip_reason(launched, start, end)
        if reason:
            print(json.dumps(dict(event='collection_skipped', reason=reason, window_id=window_id,
                                  planned_start_kst=stamp(start), planned_end_kst=stamp(end))), flush=True)
            return 0
        if has_window_run(output, start.date().isoformat(), window_id):
            print('This date and collection window already has request records; skipping duplicate.', flush=True)
            return 0
        periods = plan['intervals_seconds'][window_id]
    else:
        window_id = 'probe'
        periods = {t.name: 60 for t in items}
        start = end = launched
    keys = {t.service: key_for(t.service) for t in items}
    run_id = os.environ.get('GITHUB_RUN_ID', 'local') + '-' + str(uuid4())
    writer = Writer(output, run_id, window_id)
    writer.event('run_start', mode=mode, scope='configured', enabled_services=sorted(keys), launched_at_kst=stamp(launched),
                 planned_start_kst=stamp(start), planned_end_kst=stamp(end),
                 window_date=start.date().isoformat(),
                 intervals_seconds=periods, daily_planned_calls=plan['bucket_calls'],
                 daily_calls_by_service=plan['service_calls'], window_planned_calls=plan['window_calls'].get(window_id, {}),
                 github_run_id=os.environ.get('GITHUB_RUN_ID'), github_run_attempt=os.environ.get('GITHUB_RUN_ATTEMPT'))
    publisher = None
    if (mode == 'collect' and os.environ.get('GITHUB_ACTIONS') == 'true'
            and os.environ.get('GITHUB_WORKFLOW') == 'Transit collector'
            and os.environ.get('GITHUB_REF') == 'refs/heads/main'
            and os.environ.get('GITHUB_REPOSITORY') == 'resina95-dev/nowon03-collector'):
        try:
            from live_feed import Publisher
            publisher = Publisher()
        except Exception:
            print('::warning::Feed unavailable. Continuing raw collection.', flush=True)
    reason, failures, calls, total_errors = "completed", 0, 0, 0
    health_counts = {t.name: dict(ok=0, api_error=0, transport_error=0, unknown=0) for t in items}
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
        print(json.dumps(dict(event='collection_start', window_id=window_id, actual_start_kst=stamp(actual_start))), flush=True)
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
            saved = []
            with ThreadPoolExecutor(max_workers=len(batch)) as pool:
                futures = {pool.submit(request, t, keys[t.service], run_id, timeout): t for t in batch}
                for future in as_completed(futures):
                    target = futures[future]
                    record = future.result()
                    raw = raw_body(record)
                    if secret_in_body(raw, keys.values()):
                        record.update(body=None, body_sha256=None, error="secret_reflected_body_withheld")
                    health_counts[target.name][response_health(record)] += 1
                    writer.write(record)
                    saved.append(record)
                    calls += 1
                    total_errors += bool(record["error"])
                    failures = failures + 1 if record["error"] else 0
                    # Latch threshold; still preserve results of already in-flight calls.
                    if failures >= 10:
                        reason = "ten_consecutive_failures"
                    due[target.name] = next_slot(start, clock(), periods[target.name])
            # Only derive the view after both unmodified bodies are safely on disk.
            if publisher:
                try:
                    publisher.publish(saved)
                except Exception:
                    print('::warning::Feed update failed. Continuing raw collection.', flush=True)
            print(json.dumps(dict(event='collection_progress', window_id=window_id,
                                  collected_at_kst=stamp(clock()), calls=calls,
                                  api_response_counts=health_counts)), flush=True)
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
        writer.event("run_end", reason=reason, calls=calls, consecutive_failures=failures,
                     transport_errors=total_errors, api_response_counts=health_counts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["discover", "probe", "collect", "discover-bus", "probe-bus", "auth-bus"])
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--output")
    parser.add_argument("--window-id")
    parser.add_argument("--window-date")
    args = parser.parse_args()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: globals().__setitem__("STOP", True))
    try:
        config = json.loads(Path(args.config).read_text())
        directory = args.output or ("data" if args.mode == "collect" else "samples")
        return collect(config, args.mode.removesuffix("-bus"), directory, bus_only=args.mode.endswith("-bus"), window_id=args.window_id, window_date=args.window_date)
    except (ValueError, KeyError) as exc:
        # Only configuration errors reach this handler, never URLs or responses.
        print(f"Configuration error: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
