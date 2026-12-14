import test from 'node:test';
import assert from 'node:assert/strict';
import {SpeechInterrupt,VoiceTurn,isVoiceStop,PauseTranscript} from '../web/voice-turn.js';
test('short noise spike is not a turn; quiet start times out',()=>{
 const v=new VoiceTurn(0);
 assert.equal(v.observe(.08,10),'waiting');assert.equal(v.observe(.002,80),'waiting');
 assert.equal(v.observe(.002,15000),'timeout');
});
test('sustained speech, pause and resumed speech, then silence end turn',()=>{
 const v=new VoiceTurn(0);v.observe(.08,100);assert.equal(v.observe(.08,240),'speech');
 assert.equal(v.observe(.002,500),'speech');assert.equal(v.observe(.07,700),'speech');
 assert.equal(v.observe(.002,1100),'speech');assert.equal(v.observe(.002,1450),'complete');
});
test('maximum turn duration prevents unlimited recording',()=>{
 const v=new VoiceTurn(0);v.observe(.1,100);v.observe(.1,250);assert.equal(v.observe(.1,45000),'complete');
});
test('a brief interruption already passed the speech gate, with time to flush buffered audio',()=>{
 const v=new VoiceTurn(1000,{interrupted:true});
 assert.equal(v.observe(0,1001),'speech');
 assert.equal(v.observe(0,1600),'speech');
 assert.equal(v.observe(0,1750),'complete');
});
test('continued speech after interruption extends the live silence deadline',()=>{
 const v=new VoiceTurn(1000,{interrupted:true});
 assert.equal(v.observe(.08,1600),'speech');
 assert.equal(v.observe(0,1750),'speech');
 assert.equal(v.observe(0,2350),'complete');
});

test('headphone interruption requires consecutive sustained speech', async()=>{
 const {SpeechInterrupt}=await import('../web/voice-turn.js');
 const detector=new SpeechInterrupt();
 assert.equal(detector.observe(.1,0),false);
 assert.equal(detector.observe(.1,80),false);
 assert.equal(detector.observe(.002,120),false);
 for(let t=160;t<400;t+=40)assert.equal(detector.observe(.1,t),false);
 assert.equal(detector.observe(.1,400),true);
});
test('headphone interruption ignores stale sample gaps and invalid input',async()=>{
 const {SpeechInterrupt}=await import('../web/voice-turn.js');
 const detector=new SpeechInterrupt();
 detector.observe(.1,0);assert.equal(detector.observe(.1,1000),false);
 assert.equal(detector.observe(NaN,1040),false);
 assert.equal(detector.observe(.1,2000),false);
});

test('only standalone voice commands end hands-free mode',()=>{
  for(const text of ['Stop!', 'Can you pause for a moment?', 'Please, stop listening.', 'End voice mode', 'Pause.'])
    assert.ok(isVoiceStop(text),text);
  for(const text of ['Can you pause the video?', 'Never stop listening', 'How do I stop?', 'Please stop by the store.', ''])
    assert.equal(isVoiceStop(text),false,text);
});

test('pause recognition overlaps silence but resuming discards the first transcript',async()=>{
  const calls=[];
  const job=new PauseTranscript(async clip=>{ calls.push(clip.size); return String(clip.size); });
  const turn=new VoiceTurn(0);
  turn.observe(.1,50);turn.observe(.1,200);
  const update=now=>job.observe(turn,now,[new Uint8Array(now)],'audio/webm;codecs=opus');
  update(520);
  await job.pending;
  turn.observe(.1,760);
  update(760);
  assert.equal(job.candidate,null);
  update(1100);
  update(1250);
  assert.equal(await job.finish(new Blob(['complete']),true),'1100');
  assert.deepEqual(calls,[520,1100]);
});

test('manual finish, unsupported containers and decode errors use the complete recording',async()=>{
  for(const [type,automatic,fail] of [['audio/webm',false,false],['audio/mp4',true,false],['audio/webm',true,true]]){
    const job=new PauseTranscript(async clip=>{
      if(clip.size===512 && fail)throw Error('decode');
      return String(clip.size);
    });
    job.observe({detected:true,lastSpeech:120,silence:750},500,[new Uint8Array(512)],type);
    assert.equal(await job.finish(new Blob(['complete']),automatic),'8');
  }
});

test('headphone conversation tolerates a syllable gap without counting silence',()=>{
  const gate=new SpeechInterrupt({minSpeech:200,quietGap:90});
  for(const t of [0,40,80,120,160,200,240])assert.equal(gate.observe(t===120?0:.08,t),false);
  assert.equal(gate.observe(.08,280),true);
  gate.reset();
  for(let t=0;t<1000;t+=40)assert.equal(gate.observe(t%80?0:.08,t),false);
  assert.equal(gate.observe(.08,1200),false);
});

test('several short pauses leave room to recognize the last clause',async()=>{
  const calls=[];
  const job=new PauseTranscript(async clip=>{calls.push(clip.size);return String(clip.size)});
  const turn={detected:true,lastSpeech:0,silence:750,start:0};
  for(let n=1;n<=4;n++){
    turn.lastSpeech=n*1800;
    for(const delay of [320,400,480]){
      job.observe(turn,turn.lastSpeech+delay,[new Uint8Array(n*1024)],'audio/webm');
      if(job.pending)await job.pending;
      if(n<4 && delay===320)break;
    }
  }
  assert.equal(await job.finish(new Blob(['fallback']),true),'4096');
  assert.ok(calls.length<=3);
});

test('only a long question gets a fourth attempt, and a fifth clause falls back',async()=>{
  const calls=[];
  const job=new PauseTranscript(async clip=>{calls.push(clip.size);return String(clip.size)});
  const turn={detected:true,lastSpeech:0,silence:750,start:100};
  for(const t of [1000,2800,4900,6500,8200]){
    turn.lastSpeech=t;
    job.observe(turn,t+500,[new Uint8Array(t)],'audio/webm');
    await job.pending;
    if(t===6500)assert.equal(await job.candidate,'6500');
  }
  assert.deepEqual(calls,[1000,2800,4900,6500]);
  assert.equal(await job.finish(new Blob(['complete']),true),'8');
});


test('clear short interruption catches the first word and rejects spikes',()=>{
  const gate=SpeechInterrupt.headphones();
  for(let ms=0;ms<=100;ms+=20)assert.equal(gate.observe(.13,ms),false);
  assert.equal(gate.observe(.13,120),true);
  gate.reset();
  for(let ms=0;ms<420;ms+=20)assert.equal(gate.observe(ms%80===0 ? .21 : 0,ms),false);
  gate.reset();
  for(let ms=0;ms<200;ms+=20)assert.equal(gate.observe(.055,ms),false);
  assert.equal(gate.observe(.055,200),true);
  gate.reset();
  assert.equal(gate.observe(.15,0),false);
  assert.equal(gate.observe(.15,85),false);
  assert.equal(gate.observe(.15,130),false);
});
