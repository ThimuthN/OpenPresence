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
