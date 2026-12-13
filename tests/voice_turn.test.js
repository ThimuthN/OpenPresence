import test from 'node:test';
import assert from 'node:assert/strict';
import {VoiceTurn,isVoiceStop} from '../web/voice-turn.js';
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
