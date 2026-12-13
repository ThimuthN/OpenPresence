import test from 'node:test';
import assert from 'node:assert/strict';
import {createMeetingMic} from '../web/meeting-mic.js';

const tick = () => new Promise(resolve => setImmediate(resolve));
function delayed() {
  let resolve;
  return {promise:new Promise(r => { resolve=r; }), resolve};
}

function setup(t, {grant, reply, available = true} = {}) {
  const button = Object.assign(new EventTarget(), {textContent:'Dictate', setAttribute() {}});
  const field = Object.assign(new EventTarget(), {value:'', maxLength:40, focus() {}});
  const status = {textContent:''};
  const track = {stopped:false, stop() { this.stopped=true; }};
  const stream = {getTracks:()=>[track], getAudioTracks:()=>[track]};
  const calls = [], results = [], requests = [], busy = [], capture = [];
  let allowed = true;
  const context = {
    resume:async()=>{}, close:async()=>{context.closed=true;},
    createAnalyser:()=>({getFloatTimeDomainData(){}}),
    createMediaStreamSource:()=>({connect(){},disconnect(){}})
  };
  class Recorder {
    start() { this.state='recording'; }
    stop() {
      this.state='inactive';
      queueMicrotask(()=>{
        this.ondataavailable?.({data:new Blob(['local clip'])});
        this.onstop?.();
      });
    }
  }
  const globals = {
    window:new EventTarget(), document:new EventTarget(),
    navigator:{mediaDevices:available && {getUserMedia(options) {
      calls.push(options);
      return grant || Promise.resolve(stream);
    }}},
    AudioContext:class { constructor(){return context;} }, MediaRecorder:Recorder,
    fetch:async (url, options)=>{
      requests.push({url,...options});
      return {ok:true,json:async()=>reply || {text:'A question?'}};
    }
  };
  const restore = [];
  for (const [name,value] of Object.entries(globals)) {
    const descriptor = Object.getOwnPropertyDescriptor(globalThis,name);
    Object.defineProperty(globalThis,name,{value,configurable:true});
    restore.push(()=>descriptor ? Object.defineProperty(globalThis,name,descriptor) : delete globalThis[name]);
  }
  const mic = createMeetingMic({button, field, status,
    allowed:()=>allowed, headers:()=>({'x-op-token':'temporary','Content-Type':'application/json'}),
    constraints:()=>({audio:{deviceId:'test'},video:true}),
    onBusy:value=>busy.push(value), onCapture:value=>capture.push(value),
    onTranscript:text=>results.push({text,busy:mic.active})});
  t.after(()=>{ mic.dispose(); restore.forEach(reset=>reset()); });
  const press = () => button.dispatchEvent(new Event('click'));
  return {mic, field, status, button, calls, track, stream, context, requests, busy, capture, results, press,
    deny() { allowed=false; mic.refresh(); }};
}

test('explicit click, audio only, manual finish, local auth and one editable result',async t=>{
  const h = setup(t);
  assert.deepEqual(h.calls,[]);
  h.field.value='Typed';
  let inputs=0;
  h.field.addEventListener('input',()=>inputs++);
  h.press();
  await tick();
  assert.equal(h.button.textContent,'Finish');
  assert.deepEqual(h.calls,[{audio:{deviceId:'test'},video:false}]);
  h.press();
  assert.ok(h.track.stopped && h.context.closed, 'mic held open during encoder flush');
  await tick();
  assert.ok(h.track.stopped && h.context.closed);
  assert.deepEqual(h.capture,[true,false]);
  assert.deepEqual(h.busy,[true,false]);
  assert.equal(h.requests.length,1);
  const request=h.requests[0];
  assert.equal(request.url,'/api/transcribe');
  assert.equal(request.redirect,'error');
  assert.deepEqual(request.headers,{'x-op-token':'temporary'});
  assert.equal(await request.body.get('audio').text(),'local clip');
  assert.equal(h.field.value,'Typed A question?');
  assert.equal(inputs,1);
  assert.deepEqual(h.results,[{text:h.field.value,busy:false}]);
});

test('missing microphone support prevents opening the mic', t=>{
  const h=setup(t,{available:false});
  assert.ok(h.button.disabled);
  h.press();
  assert.deepEqual(h.calls,[]);
});

test('permission denial restores the idle controls without sending anything',async t=>{
  const h=setup(t,{grant:Promise.reject(new Error('denied'))});
  h.press();
  await tick();
  assert.equal(h.button.textContent,'Dictate');
  assert.ok(!h.mic.active && !h.button.disabled);
  assert.match(h.status.textContent,/permissions/);
  assert.deepEqual(h.requests,[]);
});

test('failed local transcription never tries an alternate provider',async t=>{
  const reply=delayed();
  const h=setup(t,{reply:reply.promise});
  h.press();
  await tick();
  h.press();
  await tick();
  reply.resolve(Promise.reject(new Error('bad format')));
  await tick();
  assert.deepEqual(h.requests.map(r=>r.url),['/api/transcribe']);
  assert.match(h.status.textContent,/failed/);
  assert.ok(!h.mic.active && h.track.stopped);
  assert.deepEqual(h.results,[]);
});

test('late permission grant after revocation closes the stream without recording',async t=>{
  const grant=delayed();
  const h=setup(t,{grant:grant.promise});
  h.press();
  h.deny();
  grant.resolve(h.stream);
  await tick();
  assert.ok(h.track.stopped && !h.mic.active && h.button.disabled);
  assert.deepEqual(h.capture,[]);
  assert.deepEqual(h.requests,[]);
  h.press();
  assert.equal(h.calls.length,1);
});

for (const reason of ['dispose','pagehide','visibilitychange','disconnect','escape','cancel']) {
  test(reason+' discards captured audio and closes microphone resources',async t=>{
    const h=setup(t);
    h.press();
    await tick();
    if (reason==='dispose') h.mic.dispose();
    if (reason==='cancel') h.mic.cancel();
    if (reason==='pagehide') window.dispatchEvent(new Event(reason));
    if (reason==='visibilitychange') {
      document.hidden=true;
      document.dispatchEvent(new Event(reason));
    }
    if (reason==='escape') document.dispatchEvent(Object.assign(new Event('keydown'),{key:'Escape'}));
    if (reason==='disconnect') h.track.onended();
    await tick();
    assert.ok(h.track.stopped && h.context.closed && !h.mic.active);
    assert.deepEqual(h.requests,[]);
    assert.deepEqual(h.results,[]);
  });
}

for (const reason of ['revoke','edits','overflow','empty','cancel']) {
  test('transcription ignored on '+reason,async t=>{
    const reply=delayed();
    const h=setup(t,{reply:reply.promise});
    h.press();
    await tick();
    h.press();
    await tick();
    assert.ok(h.mic.active && h.track.stopped && h.context.closed);
    assert.equal(h.button.textContent,'Cancel');
    if (reason==='revoke') h.deny();
    if (reason==='cancel') h.press();
    if (reason==='edits') h.field.value='Kept';
    if (reason==='overflow') h.field.maxLength=2;
    if (['revoke','cancel'].includes(reason)) assert.ok(h.requests[0].signal.aborted);
    reply.resolve({text:reason==='empty'?'':'Late question'});
    await tick();
    assert.ok(!h.mic.active);
    assert.equal(h.field.value,reason==='edits'?'Kept':'');
    assert.deepEqual(h.results,[]);
  });
}
