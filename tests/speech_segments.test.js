import test from 'node:test';
import assert from 'node:assert/strict';
import {SpeechSegments} from '../web/speech-segments.js';

test('waits for sentence and preserves partial text',()=>{
 const s=new SpeechSegments();
 assert.deepEqual(s.push('Hello, this is'),[]);
 assert.deepEqual(s.push(' a complete sentence. Next'),['Hello, this is a complete sentence.']);
 assert.deepEqual(s.finish(),['Next']);
});
test('does not split decimal numbers or common abbreviations',()=>{
 const s=new SpeechSegments();
 assert.deepEqual(s.push('Dr. Lee recorded 3.14 units. Next'),['Dr. Lee recorded 3.14 units.']);
 assert.deepEqual(s.finish(),['Next']);
});
test('bounded chunks for long punctuation-free answers, no character loss',()=>{
 const text='word '.repeat(300)+'last'; const s=new SpeechSegments();
 const parts=[...s.push(text),...s.finish()];
 assert.ok(parts.every(p=>p.length<=320));
 assert.equal(parts.join(' '),text.trim());
});
test('does not release split abbreviation or split sentence boundary',()=>{
 const s=new SpeechSegments();
 assert.deepEqual(s.push('This is Dr.'),[]);
 assert.deepEqual(s.push(' Smith. '),['This is Dr. Smith.']);
 assert.deepEqual(s.finish(),[]);
});

import {SpeechQueue} from '../web/speech-segments.js';
test('queue speaks before model completion and preserves order',async()=>{
 let release,started;const first=new Promise(r=>started=r);const gate=new Promise(r=>release=r);const seen=[];
 const queue=new SpeechQueue(async text=>{seen.push(text);if(seen.length===1){started();await gate}},()=>true);
 queue.push('First sentence. Second');await first;
 assert.deepEqual(seen,['First sentence.']);queue.push(' sentence. Third');release();await queue.finish();
 assert.deepEqual(seen,['First sentence.','Second sentence.','Third']);
});
test('cancel skips queued speech even if playback is in progress',async()=>{
 let release,started;const first=new Promise(r=>started=r);const gate=new Promise(r=>release=r);const seen=[];
 const queue=new SpeechQueue(async text=>{seen.push(text);started();await gate},()=>true);
 queue.push('First sentence. Second sentence. ');await first;queue.cancel();release();await queue.finish();assert.deepEqual(seen,['First sentence.']);
});
test('speech failure does not start later clips and is surfaced at finish',async()=>{
 const seen=[];const queue=new SpeechQueue(async t=>{seen.push(t);throw Error('Voice unavailable')},()=>true);
 queue.push('First sentence. Second sentence. ');await assert.rejects(queue.finish(),/Voice unavailable/);assert.deepEqual(seen,['First sentence.']);
});

test('prepares only one sentence ahead and discards it on interruption',async()=>{
  const prepared=[],heard=[];
  let release, ready;
  const gate=new Promise(resolve=>{release=resolve});
  const second=new Promise(resolve=>{ready=resolve});
  const queue=new SpeechQueue(async audio=>{heard.push(audio);await gate},()=>true,async text=>{
    prepared.push(text);
    if(prepared.length===2)ready();
    return text;
  });
  queue.push('First phrase. Second phrase. Third phrase. ');
  await second;
  assert.deepEqual(prepared,['First phrase.','Second phrase.']);
  assert.deepEqual(heard,['First phrase.']);
  queue.cancel();
  release();
  await queue.finish();
  assert.deepEqual(heard,['First phrase.']);
});

test('a synthesis failure stops the queue without replaying later sentences',async()=>{
  const heard=[];
  const queue=new SpeechQueue(audio=>heard.push(audio),()=>true,async text=>{
    if(text==='Second phrase.')throw Error('Speech failed');
    return text;
  });
  queue.push('First phrase. Second phrase. Third phrase. ');
  await assert.rejects(queue.finish(),/Speech failed/);
  assert.deepEqual(heard,['First phrase.']);
});
