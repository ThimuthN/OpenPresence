import test from 'node:test';
import assert from 'node:assert/strict';
import {fetchMeetingSpeech} from '../web/meeting-speech.js';

function request(signal = new AbortController().signal) {
  return fetchMeetingSpeech({
    voice: {rate: 1}, text: 'Approved edit', headers: () => ({'x-op-token': 'test-only'}), signal
  });
}

test('a discarded preview still holding the worker does not lose the edited reply', async t => {
  const calls = [];
  t.mock.method(globalThis, 'fetch', async (path, options) => {
    assert.equal(path, '/api/speech');
    assert.equal(options.redirect, 'error');
    calls.push(JSON.parse(options.body));
    return {status: calls.length === 1 ? 409 : 200};
  });
  assert.equal((await request()).status, 200);
  assert.deepEqual(calls, Array(2).fill({rate: 1, text: 'Approved edit', timing: true}));
});

test('stop during worker contention cancels the retry', async t => {
  const controller = new AbortController();
  const fetch = t.mock.method(globalThis, 'fetch', async () => ({status: 409}));
  const pending = request(controller.signal);
  await new Promise(resolve => setImmediate(resolve));
  controller.abort();
  await assert.rejects(pending, {name: 'AbortError'});
  assert.equal(fetch.mock.callCount(), 1);
});

test('an engine failure or uncertain request is never retried', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => ({status: 503}));
  assert.equal((await request()).status, 503);
  fetch.mock.mockImplementation(() => { throw Error('connection lost'); });
  await assert.rejects(request(), /connection lost/);
  assert.equal(fetch.mock.callCount(), 2);
});

test('Studio only splits balanced replies at phrase boundaries', async () => {
  const {studioPhrases} = await import('../web/meeting-speech.js');
  const full = "We're launching again on June 18, and Priya is doing the demo.";
  assert.deepEqual(studioPhrases(full), ["We're launching again on June 18,", "and Priya is doing the demo."]);
  for (const text of [
    'Short. Reply.',
    'The coordinator for this event is Dr. Kelly from accounting.',
    'The cost is 43.50 per seat, paid directly at reception.',
    'The meeting is on Monday, but we will need to verify the time with the whole team first.'
  ]) assert.deepEqual(studioPhrases(text), [text]);
});

test('Studio can begin the review answer without waiting for two more sentences', async () => {
  const {studioPhrases} = await import('../web/meeting-speech.js');
  const lines = ['The review cannot be on Friday.', 'The next available option is Thursday at two.',
    'Priya must approve the prototype before the review.'];
  assert.deepEqual(studioPhrases(lines.join(' ')), lines);
});

test('speech buffering uses actual preparation speed and credits review time', async () => {
  const {speechLeadMs} = await import('../web/meeting-speech.js');
  const lines = ['a'.repeat(30), 'b'.repeat(45), 'c'.repeat(39)];
  assert.equal(speechLeadMs(lines, 800, 1800, 0), 0);
  assert.equal(speechLeadMs(lines, 2000, 1800, 0), 1200);
  assert.equal(speechLeadMs(lines, 2000, 1800, 900), 300);
  assert.equal(speechLeadMs(lines, 2000, 1800, 2200), 0);
  assert.equal(speechLeadMs(lines, 8000, 1800, 0), 2500);
});

test('a ready clip bypasses buffering and revocation stops a pending wait', async () => {
  const {bufferReply} = await import('../web/meeting-speech.js');
  const ctrl = new AbortController();
  const first = {phrases:['slow','voice'], readyAt:performance.now(), elapsed:5000,
    audio:{duration:1},next:Promise.resolve({})};
  await bufferReply(first,ctrl.signal);
  const pending = bufferReply({...first,next:new Promise(()=>{})},ctrl.signal);
  ctrl.abort();
  await assert.rejects(pending, {name:'AbortError'});
});

test('Kitten trims faint edge padding without clipping an interior pause', async () => {
  const {startLocalClip} = await import('../web/meeting-speech.js');
  const samples = new Float32Array(1000).fill(.001);
  const calls = [];
  const source = {buffer:{numberOfChannels:1,sampleRate:1000,duration:1,getChannelData:()=>samples},
    start:(...args)=>calls.push(args)};
  startLocalClip(source,true);
  samples[250] = samples[749] = .06;
  startLocalClip(source,false);
  startLocalClip(source,true);
  assert.deepEqual(calls,[[],[],[0,.16,.71]]);
});
