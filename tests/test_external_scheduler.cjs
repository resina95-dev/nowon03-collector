const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const zlib = require('node:zlib');
function harness() {
  const data = {ENABLED: 'true', GITHUB_TOKEN: 'test-only', ALERT_EMAIL: 'test@example.invalid', TOKEN_EXPIRES_ON: '2027-12-01'};
  const sends = [], dispatches = [];
  const props = {getProperty: k => data[k] || null, setProperty: (k,v) => data[k]=v,
    getProperties: () => ({...data}), deleteProperty: k => delete data[k]};
  const ctx = vm.createContext({console: {log() {}}, Uint8Array, Date, JSON,
    PropertiesService: {getScriptProperties: () => props},
    Utilities: {formatDate: d => new Date(d.getTime()+9*3600000).toISOString().slice(0,19)+'+09:00'},
    LockService: {getScriptLock: () => ({tryLock:()=>true, releaseLock(){}})},
    MailApp: {sendEmail: m => sends.push(m)}});
  vm.runInContext(fs.readFileSync('external/apps-script/Pako.gs','utf8'),ctx);
  vm.runInContext(fs.readFileSync('external/apps-script/Code.gs','utf8'),ctx);
  ctx.dispatchWindow = (date,id,slot,now) => {dispatches.push([date,id,slot]); return {called_at_kst: ctx.kst(now), result:'dispatch_accepted'};};
  ctx.inspectWindow = () => ({failed:false});
  return {ctx,data,sends,dispatches};
}
const at = s => new Date('2026-12-11T'+s+':00+09:00');
const expected = {nowon03_arrival:180,nowon03_position:180};
function rows(n, id='morning', api='nowon03_arrival', body='<msgHeader><headerCd>0</headerCd></msgHeader>') {
  return Array.from({length:n},(_,i)=>({record_type:'response',window_id:id,api_kind:api,run_id:'r'+i,
    collected_at_kst:'2026-12-11T09:00:00+09:00',http_status:200,body}));
}
test('KST date follows invocation, including UTC previous day',()=>{
  const {ctx,dispatches}=harness(); ctx.tickAt(at('08:39')); assert.equal(dispatches.length,0);
  ctx.tickAt(at('08:40')); assert.deepEqual(dispatches,[['2026-12-11','morning','first']]);
});
test('one retry 30 min later and no minute-by-minute duplicate',()=>{
  const {ctx,dispatches}=harness(); ['08:40','08:41','09:09','09:10','09:11'].forEach(s=>ctx.tickAt(at(s)));
  assert.equal(dispatches.length,2); assert.equal(dispatches[1][2],'retry');
});
test('late first invocation does not dispatch first and retry together',()=>{
  const {ctx,dispatches}=harness(); ['09:12','09:13','09:41'].forEach(s=>ctx.tickAt(at(s)));
  assert.equal(dispatches.length,1); ctx.tickAt(at('09:42')); assert.equal(dispatches.length,2);
});
test('end boundary never launches collector and check does not run early',()=>{
  const {ctx,dispatches}=harness(); let checks=0; ctx.inspectWindow=()=>{checks++;return {};};
  ['12:00','12:29','12:30','12:31'].forEach(s=>ctx.tickAt(at(s)));
  assert.equal(dispatches.length,0);assert.equal(checks,1);
});
test('evening timing and expired morning cannot start',()=>{
  const {ctx,dispatches}=harness(); ['16:39','16:40','17:10','21:00'].forEach(s=>ctx.tickAt(at(s)));
  assert.deepEqual(dispatches,[['2026-12-11','evening','first'],['2026-12-11','evening','retry']]);
});
test('gzip concatenated members include all records, corruption fails',()=>{
  const {ctx}=harness(); const input=rows(3);
  const bytes=Buffer.concat(input.map(r=>zlib.gzipSync(JSON.stringify(r)+'\n')));
  assert.equal(ctx.rowsFromGzip([...bytes]).length,3);
  const broken=Buffer.from(bytes); broken[broken.length-5]^=0xff;
  assert.throws(()=>ctx.rowsFromGzip([...broken]));
});
test('missing window or one missing API alerts despite other good records',()=>{
  const {ctx}=harness(); assert.equal(ctx.health(rows(240,'evening'),'2026-12-11','morning',expected).failed,true);
  assert.equal(ctx.health(rows(180),'2026-12-11','morning',expected).failed,true);
});
test('half exactly succeeds, below half fails, duplicate responses not double counted',()=>{
  const {ctx}=harness(); const input=rows(90).concat(rows(90,'morning','nowon03_position'));
  assert.equal(ctx.health(input,'2026-12-11','morning',expected).failed,false);
  input.pop();assert.equal(ctx.health(input.concat(input),'2026-12-11','morning',expected).failed,true);
});
test('HTTP 200 API failures cannot masquerade as healthy collection',()=>{
  const {ctx}=harness();const input=rows(180,'morning','nowon03_arrival','<headerCd>7</headerCd>').concat(rows(180,'morning','nowon03_position'));
  assert.equal(ctx.health(input,'2026-12-11','morning',expected).failed,true);
});
test('email failure does not mark as sent, successful send deduplicates',()=>{
  const {ctx,sends,data}=harness();const send=ctx.MailApp.sendEmail;
  ctx.MailApp.sendEmail=()=>{throw Error('mail unavailable');}; assert.throws(()=>ctx.testFailureEmail());
  assert.equal(data['mail:installation-test-v1'],undefined);
  ctx.MailApp.sendEmail=send;ctx.testFailureEmail();ctx.testFailureEmail();assert.equal(sends.length,1);
});
test('daily expected counts follow actual config, all enabled APIs',()=>{
  const {ctx}=harness(),config=JSON.parse(fs.readFileSync('config.json'));
  assert.deepEqual(JSON.parse(JSON.stringify(ctx.expectedByApi(config,'morning'))),expected);
  assert.equal(ctx.expectedByApi(config,'evening').nowon03_position,240);
});
test('production dispatch skips active run and accepts current 200 and old 204 receipt',()=>{
  const {ctx}=harness();vm.runInContext(fs.readFileSync('external/apps-script/Code.gs','utf8'),ctx);
  ctx.activeRun=()=>({id:123});ctx.request=()=>{throw Error('must not dispatch');};
  assert.equal(ctx.dispatchWindow('2026-12-11','morning','retry',at('09:10')).result,'active_run_skipped');
  ctx.activeRun=()=>null;let payload;
  ctx.request=(p,m,x)=>{payload=x;return {workflow_run_id:456};};
  assert.equal(ctx.dispatchWindow('2026-12-11','morning','first',at('08:40')).run_id,456);
  assert.equal(payload.inputs.window_date,'2026-12-11');assert.equal(payload.inputs.dispatcher_call_kst,'2026-12-11T08:40:00+09:00');
});
test('actual archived smoke file decodes all 13 records and 10 API responses',()=>{
  const {ctx}=harness();const file=fs.readFileSync('samples/2026-12-09.jsonl.gz');
  const decoded=ctx.rowsFromGzip([...file]);
  assert.equal(decoded.length,13);assert.equal(decoded.filter(r=>r.record_type==='response').length,10);
  assert.equal(JSON.stringify(decoded),JSON.stringify(zlib.gunzipSync(file).toString('utf8').trim().split('\n').map(JSON.parse)));
});
