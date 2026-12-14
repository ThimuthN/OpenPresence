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

import {SpeechQueue,streamingSpeechQueue} from '../web/speech-segments.js';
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

test('a streamed sentence frees the GPU before its last queued audio finishes',async()=>{
  const trace=[];
  let buffered,drain,prepared;
  const gate=new Promise(resolve=>drain=resolve);
  const next=new Promise(resolve=>prepared=resolve);
  const queue=streamingSpeechQueue(async text=>{
    trace.push('request '+text);
    if(text==='Two.')prepared();
    return text;
  },async (text,signal,ready)=>{
    trace.push('play '+text);
    if(text==='One.'){buffered=ready;await gate}
  },()=>true);
  queue.push('One. Two. Three. ');
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(trace,['request One.','play One.']);
  buffered();
  await next;
  assert.deepEqual(trace,['request One.','play One.','request Two.']);
  drain();
  await queue.finish();
  assert.deepEqual(trace.slice(3),['play Two.','request Three.','play Three.']);
});

test('stopping a stream cancels both playback and the prefetched response',async()=>{
  const events=[];
  let started;
  const next=new Promise(r=>started=r);
  const queue=streamingSpeechQueue(async(text,signal)=>{
    if(text==='First.')return text;
    assert.equal(text,'Second.');
    started();
    return new Promise((_,reject)=>signal.addEventListener('abort',()=>{
      events.push('fetch stopped');
      reject(Error('stopped'));
    }));
  },async(text,signal,ready)=>{
    assert.equal(text,'First.');
    ready();
    await new Promise(resolve=>signal.addEventListener('abort',()=>{
      events.push('play stopped');
      resolve();
    }));
  },()=>true);
  queue.push('First. Second. Third. ');
  await next;
  queue.cancel();
  await queue.finish();
  assert.deepEqual(events.sort(),['fetch stopped','play stopped']);
});

test('a failed stream never starts synthesis of the next sentence',async()=>{
  const started=[];
  const queue=streamingSpeechQueue(text=>started.push(text),()=>{
    throw Error('incomplete');
  },()=>true);
  queue.push('First. Second. ');
  await assert.rejects(queue.finish(),/incomplete/);
  assert.deepEqual(started,['First.']);
});

test('phrase playback starts on a streamed conjunction and preserves the rest',()=>{
  const first='Our launch is set for June 18,';
  const stream=new SpeechSegments(320,true);
  assert.deepEqual(stream.push(first+' an'),[]);
  assert.deepEqual(stream.push('d the demo'),[first]);
  assert.deepEqual(stream.finish(),['and the demo']);
  assert.deepEqual(new SpeechSegments().push(first+' and the demo'),[]);
});

test('only the opening sentence receives a primed lookahead clip', async () => {
  const played = [];
  const queue = new SpeechQueue(async (audio, next) => {
    played.push([audio, await next?.ready]);
  }, () => true, async text => text);
  queue.push('First phrase. Second phrase. Last phrase. ');
  await queue.finish();
  assert.deepEqual(played, [
    ['First phrase.', 'Second phrase.'],
    ['Second phrase.', undefined],
    ['Last phrase.', undefined],
  ]);
});
