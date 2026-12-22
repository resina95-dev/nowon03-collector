"""Small read-only feed derived from the collector's already redacted records.

The scheduled job owns nowon03-live:latest.json. No application secrets,
vehicle identifiers, coordinates or raw messages go into this feed.
"""
from datetime import datetime
import json
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

KST = ZoneInfo('Asia/Seoul')
REF = 'refs/heads/nowon03-live'


def number(value):
    return int(value) if value and value.isdecimal() and len(value) < 12 else 0


def location(rows, now, old):
    vehicles = {}
    for row in rows:
        vehicle = number(row.findtext('vehId'))
        section = number(row.findtext('sectOrd'))
        if not vehicle or not 1 <= section <= 42:
            continue
        try:
            ts = datetime.strptime(row.findtext('dataTm',''), '%Y%m%d%H%M%S').replace(tzinfo=KST)
            updated = int(ts.timestamp())
            if updated > now+30:
                updated = 0
        except ValueError:
            updated = 0
        previous = old.get(vehicle, {})
        since = previous.get('since',now) if previous.get('ord') == section else now
        # Only a visual placement hint. stopFlag does not prove boarding or dwell.
        between = section not in (1,41) and row.findtext('stopFlag') == '0'
        vehicles[vehicle] = dict(ord=section, updated=updated, since=since, between=between)
    return vehicles


def estimates(rows):
    result = []
    for row in rows:
        if row.findtext('staOrd') != '29' or row.findtext('stId') != '110900138':
            continue
        for k in ('1','2'):
            msg = row.findtext('arrmsg'+k, '')
            seconds = number(row.findtext('traTime'+k))
            vehicle = number(row.findtext('vehId'+k))
            if vehicle and 0 < seconds <= 3600 and ('곧 도착' in msg or re.search(r'\d+(분|초).*후',msg)):
                result.append((vehicle, seconds))
    return sorted(result, key=lambda pair:pair[1])


class Feed:
    def __init__(self):
        self.p_at = self.a_at = 0
        self.vehicles = {}
        self.disappeared = {}
        self.arrivals = []

    def ingest(self, record):
        if record.get('error') or record.get('http_status') != 200 or not record.get('body'):
            return
        root = ET.fromstring(record['body'])
        if root.findtext('msgHeader/headerCd') != '0':
            return
        now = int(datetime.fromisoformat(record['collected_at_kst']).timestamp())
        rows = root.findall('./msgBody/itemList')
        if record['api_kind'] == 'nowon03_position' and now > self.p_at:
            old = self.vehicles if now-self.p_at <= 90 else {}
            vehicles = location(rows, now, old)
            if not vehicles:
                return
            if not old:
                self.disappeared.clear()
            for vid, bus in old.items():
                if vid not in vehicles and bus['ord'] >= 40:
                    self.disappeared[vid] = self.p_at
            self.disappeared = {v:t for v,t in self.disappeared.items()
                                if v not in vehicles and now-t < 330}
            self.p_at, self.vehicles = now, vehicles
        elif record['api_kind'] == 'nowon03_arrival' and now > self.a_at:
            if any(row.findtext('staOrd') == '29' and row.findtext('stId') == '110900138' for row in rows):
                self.a_at, self.arrivals = now, estimates(rows)

    def snapshot(self):
        return dict(version=1, positionAt=self.p_at, arrivalAt=self.a_at,
                    buses=list(self.vehicles.values()), disappeared=sorted(self.disappeared.values()),
                    arrivals=[dict(seconds=s, atStop=self.vehicles.get(v,{}).get('ord') == 29)
                              for v,s in self.arrivals])


def git(*args, data=None, env=None, timeout=3):
    return subprocess.run(['git',*args], input=data, capture_output=True, check=True,
                          text=True, timeout=timeout, env=env).stdout.strip()


class Publisher:
    """Append only to the feed branch. Do not change main, checkout, or its index."""
    def __init__(self):
        self.feed = Feed()
        self.head = None

    def publish(self, records):
        for record in records:
            try:
                self.feed.ingest(record)
            except (ValueError, KeyError, TypeError, ET.ParseError):
                print('::warning::Skipped malformed feed input', flush=True)
        self.push(self.feed.snapshot())

    def push(self, snapshot):
        if not self.head:
            remote = git('ls-remote','origin',REF,timeout=6)
            if remote:
                git('fetch','--no-tags','--depth=1','origin',REF,timeout=12)
                self.head = git('rev-parse','FETCH_HEAD')
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ,GIT_INDEX_FILE=os.path.join(directory,'index'),
                       GIT_AUTHOR_NAME='Nowon03 feed',GIT_COMMITTER_NAME='Nowon03 feed',
                       GIT_AUTHOR_EMAIL='41898282+github-actions[bot]@users.noreply.github.com',
                       GIT_COMMITTER_EMAIL='41898282+github-actions[bot]@users.noreply.github.com')
            if self.head:
                git('read-tree',self.head,env=env)
            blob = git('hash-object','-w','--stdin',data=json.dumps(snapshot,separators=(',',':')))
            git('update-index','--add','--cacheinfo','100644',blob,'latest.json',env=env)
            tree = git('write-tree',env=env)
            parent = ['-p',self.head] if self.head else []
            commit = git('commit-tree',tree,*parent,'-m','live: latest Nowon03 [skip ci]',env=env)
            self.head = None
            git('push','origin',commit+':'+REF,timeout=10)
            self.head = commit
