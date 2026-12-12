import test from 'node:test';
import assert from 'node:assert/strict';
import {VoiceTurn} from '../web/voice-turn.js';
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
