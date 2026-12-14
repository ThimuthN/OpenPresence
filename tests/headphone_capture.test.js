import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {pcmWave,PauseTranscript} from '../web/voice-turn.js';

test('600 ms of local history, ordered wraparound, live chunks and disposal',async()=>{
  const output=[];
  class Processor { port={postMessage:data=>output.push(data)}; }
  let capture;
  runInNewContext(readFileSync(new URL('../web/headphone-capture.js',import.meta.url),'utf8'),{
    AudioWorkletProcessor:Processor,sampleRate:1000,
    registerProcessor:(_,Ctor)=>{capture=new Ctor();}
  });
  const feed=(n,v)=>capture.process([[new Float32Array(n).fill(v)]]);
  feed(500,.25);feed(300,-.5);
  assert.equal(output.length,0);
  capture.port.onmessage({data:'start'});
  assert.equal(output[0].length,600);
  assert.ok(output[0].slice(0,300).every(x=>x===8192));
  assert.ok(output[0].slice(300).every(x=>x===-16384));
  feed(40,1);
  assert.equal(output[1][0],32767);
  const wav=pcmWave(output,1280,1000);
  const header=new DataView(await wav.arrayBuffer());
  assert.equal(header.byteLength,1324);
  assert.equal(header.getUint32(24,true),1000);
  assert.equal(header.getUint32(40,true),1280);
  assert.equal(header.getInt16(44,true),8192);
  capture.port.onmessage({data:'discard'});
  assert.equal(feed(200,.2),false);
  assert.ok(capture.ring.every(x=>x===0));
  assert.equal(output.length,2);
});

test('delayed capture never uses a stale live preview after speech resumes',async()=>{
  const calls=[];
  const job=new PauseTranscript(async clip=>{calls.push(clip.type);return clip.type});
  const turn={detected:true,lastSpeech:100,silence:750,start:0};
  const observe=(now,get)=>job.observe(turn,now,[],'audio/webm',get);
  observe(425,()=>null);
  assert.equal(calls.length,0);
  observe(460,()=>pcmWave([new Int16Array(512)],1024,48000));
  await job.pending;
  turn.lastSpeech=580;
  observe(580,()=>null);
  assert.equal(await job.finish(new Blob(['fallback'],{type:'audio/webm'}),true),'audio/webm');
  assert.deepEqual(calls,['audio/wav','audio/webm']);
});
