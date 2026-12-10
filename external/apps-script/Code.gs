/* External clock and independent data monitor. Secrets belong only in Script Properties. */
var REPO = 'resina95-dev/nowon03-collector';
var API = 'https://api.github.com/repos/' + REPO;
var TZ = 'Asia/Seoul';
var WINDOWS = {
  morning: {first: 520, retry: 550, end: 720, check: 750},
  evening: {first: 1000, retry: 1030, end: 1260, check: 1290}
};

function kst(now) { return Utilities.formatDate(now, TZ, "yyyy-MM-dd'T'HH:mm:ssXXX"); }
function parts(now) {
  var s = kst(now);
  return {date: s.slice(0, 10), minute: Number(s.slice(11, 13)) * 60 + Number(s.slice(14, 16)), stamp: s};
}
function properties() { return PropertiesService.getScriptProperties(); }
function required(name) {
  var value = properties().getProperty(name);
  if (!value) throw new Error('Missing setting: ' + name);
  return value;
}
function request(path, method, payload) {
  // Never log token, request headers, HTTP response bodies, or exception text.
  var result;
  try {
    result = UrlFetchApp.fetch(API + path, {method: method || 'get',
      headers: {Authorization: 'Bearer ' + required('GITHUB_TOKEN'),
        Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2026-03-10'},
      contentType: 'application/json', payload: payload ? JSON.stringify(payload) : undefined,
      muteHttpExceptions: true, followRedirects: false});
  } catch (_) { throw new Error('github_transport_failure'); }
  var code = result.getResponseCode();
  if (code < 200 || code >= 300) throw new Error('github_http_' + code);
  return code === 204 ? {} : JSON.parse(result.getContentText());
}
function publicFile(path, ref) {
  var result;
  try {
    result = UrlFetchApp.fetch('https://raw.githubusercontent.com/' + REPO + '/' + ref + '/' + path,
      {muteHttpExceptions: true, followRedirects: false});
  } catch (_) { throw new Error('public_file_transport_failure'); }
  if (result.getResponseCode() === 404) return null;
  if (result.getResponseCode() !== 200) throw new Error('public_file_http_' + result.getResponseCode());
  return result;
}
function rowsFromGzip(input) {
  // Decode members independently. Pako 2.1.0's automatic reset fails on some
  // concatenated members larger than its history window (real smoke regression).
  var bytes = new Uint8Array(input.map(function(b) { return b & 255; }));
  var offset = 0, texts = [];
  while (offset < bytes.length) {
    var start = offset;
    if (start + 18 > bytes.length || bytes[start] !== 31 || bytes[start + 1] !== 139 || bytes[start + 2] !== 8)
      throw new Error('invalid_gzip_header');
    var flags = bytes[start + 3];
    if (flags & 224) throw new Error('invalid_gzip_flags');
    offset = start + 10;
    if (flags & 4) {
      if (offset + 2 > bytes.length) throw new Error('truncated_gzip_extra');
      var extra = bytes[offset] + 256 * bytes[offset + 1];
      offset += 2 + extra;
    }
    [8, 16].forEach(function(flag) {
      if (flags & flag) {
        while (offset < bytes.length && bytes[offset] !== 0) offset++;
        offset++;
      }
    });
    if (flags & 2) offset += 2;
    if (offset >= bytes.length - 8) throw new Error('truncated_gzip_header');
    // Raw inflate stops at the first deflate end, exposing its exact consumed size.
    var raw = new pako.Inflate({raw: true});
    raw.onData = function() {}; // Boundary scan only; do not retain a second body copy.
    raw.push(bytes.subarray(offset), true);
    if (raw.err || !raw.ended || raw.strm.next_in <= 0) throw new Error('invalid_deflate');
    var end = offset + raw.strm.next_in + 8;
    if (end > bytes.length) throw new Error('truncated_gzip_trailer');
    // Fresh inflater verifies header, CRC32 and ISIZE for this complete member.
    var text = pako.ungzip(bytes.subarray(start, end), {to: 'string'});
    if (typeof text !== 'string') throw new Error('invalid_gzip');
    texts.push(text);
    offset = end;
  }
  return texts.join('').split('\n').filter(function(line) { return line.trim(); }).map(function(line) { return JSON.parse(line); });
}
function expectedByApi(config, windowId) {
  var w = config.windows[windowId];
  function minute(s) { var a = s.split(':').map(Number); return a[0] * 60 + a[1]; }
  var seconds = (minute(w.end_kst) - minute(w.start_kst)) * 60;
  var names = {bus_arrival: 'nowon03_arrival', bus_position: 'nowon03_position'};
  var expected = {};
  config.enabled_services.forEach(function(service) {
    if (!names[service]) throw new Error('unsupported_monitor_service');
    var interval = w.intervals_seconds[service];
    if (!(interval > 0) || seconds <= 0) throw new Error('invalid_monitor_config');
    expected[names[service]] = Math.ceil(seconds / interval);
  });
  return expected;
}
function health(rows, date, windowId, expected) {
  var counts = {}, ok = {}, seen = {};
  Object.keys(expected).forEach(function(api) { counts[api] = 0; ok[api] = 0; });
  rows.forEach(function(r) {
    if (r.record_type !== 'response' || r.window_id !== windowId ||
        String(r.collected_at_kst).slice(0, 10) !== date || !(r.api_kind in counts)) return;
    var key = [r.run_id, r.api_kind, r.collected_at_kst].join('|');
    if (seen[key]) return;
    seen[key] = true;
    counts[r.api_kind]++;
    var normal = false;
    if (!r.error && r.http_status === 200 && typeof r.body === 'string') {
      try {
        if (r.body.trim().charAt(0) === '{') normal = String(JSON.parse(r.body).msgHeader.headerCd) === '0';
        else normal = /<headerCd>\s*0\s*<\/headerCd>/.test(r.body) && !/<!DOCTYPE|<!ENTITY/i.test(r.body);
      } catch (_) { normal = false; }
    }
    if (normal) ok[r.api_kind]++;
  });
  var problems = Object.keys(expected).filter(function(api) {
    return counts[api] < Math.ceil(expected[api] / 2) || ok[api] < Math.ceil(expected[api] / 2);
  });
  return {date: date, window_id: windowId, response_counts: counts, ok_counts: ok,
    expected: expected, failed: problems.length > 0, insufficient_apis: problems};
}
function notifyOnce(key, title, body) {
  var p = properties();
  if (p.getProperty('mail:' + key)) return;
  MailApp.sendEmail({to: required('ALERT_EMAIL'), subject: '[노원03] ' + title, body: body});
  p.setProperty('mail:' + key, kst(new Date()));
}
function activeRun() {
  // Inspect each active state, not just the latest page of historical runs.
  var states = ['in_progress', 'queued', 'waiting', 'requested', 'pending'];
  for (var i = 0; i < states.length; i++) {
    var runs = request('/actions/workflows/collect.yml/runs?per_page=1&status=' + states[i]).workflow_runs;
    if (runs.length) return runs[0];
  }
  return null;
}
function dispatchWindow(date, windowId, slot, now) {
  var active = activeRun();
  if (active) return {result: 'active_run_skipped', run_id: active.id, called_at_kst: kst(now)};
  var called = kst(now);
  var result = request('/actions/workflows/collect.yml/dispatches', 'post', {ref: 'main', inputs: {
    mode: 'collect', window_id: windowId, window_date: date,
    dispatcher_call_kst: called, scheduler_slot: slot
  }});
  return {result: 'dispatch_accepted', run_id: result.workflow_run_id || null, called_at_kst: called};
}
function inspectWindow(date, windowId) {
  // Public reads do not need the dispatch token; expiry cannot disable monitoring.
  var configFile = publicFile('config.json', 'main');
  if (!configFile) throw new Error('config_missing');
  var expected = expectedByApi(JSON.parse(configFile.getContentText()), windowId);
  var file = publicFile('data/' + date + '.jsonl.gz', 'main');
  var rows = file ? rowsFromGzip(file.getBlob().getBytes()) : [];
  var report = health(rows, date, windowId, expected);
  report.checked_at_kst = kst(new Date());
  report.file_bytes = file ? file.getBlob().getBytes().length : 0;
  if (report.failed) notifyOnce(date + ':' + windowId, date + ' ' + windowId + ' 수집 부족',
    '저장소에 반영된 파일 기준입니다. 실행 중/커밋 실패도 포함될 수 있습니다.\n' +
    JSON.stringify(report, null, 2) + '\nhttps://github.com/' + REPO + '/actions');
  console.log(JSON.stringify(report));
  return report;
}
function transitTick() { return tickAt(new Date()); }
function tickAt(now) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    var p = properties(), t = parts(now);
    if (p.getProperty('ENABLED') !== 'true') return;
    // Keep bounded state. Retain approximately 14 days of receipts; execution logs are separate.
    Object.keys(p.getProperties()).forEach(function(key) {
      var match = key.match(/^(?:slot:|check:|mail:)(\d{4}-\d{2}-\d{2})/);
      if (match && new Date(t.date).getTime() - new Date(match[1]).getTime() > 14 * 86400000) p.deleteProperty(key);
    });
    Object.keys(WINDOWS).forEach(function(id) {
      var w = WINDOWS[id];
      ['first', 'retry'].forEach(function(slot) {
        var key = 'slot:' + t.date + ':' + id + ':' + slot;
        if (t.minute < w[slot] || t.minute >= w.end || p.getProperty(key)) return;
        var first = p.getProperty('slot:' + t.date + ':' + id + ':first');
        if (slot === 'retry' && (!first || now.getTime() - new Date(JSON.parse(first).called_at_kst).getTime() < 30 * 60000)) return;
        var receipt;
        try { receipt = dispatchWindow(t.date, id, slot, now); }
        catch (_) {
          receipt = {result: 'dispatch_failed', called_at_kst: t.stamp};
          notifyOnce(t.date + ':' + id + ':' + slot + ':dispatch', '외부 호출 실패',
            t.stamp + ' ' + id + ' ' + slot + '\nGitHub 토큰 만료·권한 및 API 상태를 확인하세요.');
        }
        p.setProperty(key, JSON.stringify(receipt));
        console.log(JSON.stringify({date: t.date, window_id: id, slot: slot, receipt: receipt}));
      });
      var checkKey = 'check:' + t.date + ':' + id;
      if (t.minute >= w.check && !p.getProperty(checkKey)) {
        try { p.setProperty(checkKey, JSON.stringify(inspectWindow(t.date, id))); }
        catch (_) {
          notifyOnce(t.date + ':' + id + ':monitor', '수집 상태 확인 실패',
            t.stamp + ' ' + id + '\n파일 조회·압축 해제·메일 발송 중 문제가 발생했습니다. 상태를 정상으로 판단하지 않았습니다.');
          // Retry at the next tick; an alert is deduplicated only after send succeeds.
        }
      }
    });
    var expiry = p.getProperty('TOKEN_EXPIRES_ON');
    if (expiry && new Date(expiry).getTime() - new Date(t.date).getTime() <= 7 * 86400000) {
      notifyOnce(t.date + ':expiry', 'GitHub 토큰 만료 확인', '설정된 만료일: ' + expiry + '\n만료일은 GitHub 설정에서도 확인하세요.');
    }
  } finally { lock.releaseLock(); }
}
function testFailureEmail() {
  // Explicit one-time forced failure; never mutates real data or production check receipts.
  var report = health([], parts(new Date()).date, 'test', {nowon03_arrival: 180, nowon03_position: 180});
  notifyOnce('installation-test-v1', '[시험] 수집 실패 알림',
    '알림 경로 확인을 위해 빈 표본을 넣은 의도적인 시험입니다. 실제 수집 장애 판정이 아닙니다.\n' + JSON.stringify(report, null, 2));
}
function install() {
  required('GITHUB_TOKEN'); required('ALERT_EMAIL'); required('TOKEN_EXPIRES_ON');
  // Validate token read access without starting any collector.
  request('/actions/workflows/collect.yml');
  var existing = ScriptApp.getProjectTriggers().filter(function(t) { return t.getHandlerFunction() === 'transitTick'; });
  if (!existing.length) ScriptApp.newTrigger('transitTick').timeBased().everyMinutes(1).create();
  properties().setProperty('ENABLED', 'true');
  console.log('Installed minute trigger; first real dispatch and email delivery still require verification.');
}

// Safe operational probe: dispatch an expired window to verify the write path.
function testExpiredDispatch() {
  var prior = new Date(Date.now() - 86400000);
  var date = Utilities.formatDate(prior, TZ, "yyyy-MM-dd");
  var called = kst(new Date());
  var result = request("/actions/workflows/collect.yml/dispatches", "post", {ref: "main", inputs: {mode: "collect", window_id: "morning", window_date: date, dispatcher_call_kst: called, scheduler_slot: "test"}});
  console.log(JSON.stringify({event: "expired_dispatch_test", target_date: date, called_at_kst: called, run_id: result.workflow_run_id || null}));
}
