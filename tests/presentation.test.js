import test from 'node:test';
import assert from 'node:assert/strict';
import {presentationFrame,validFrame} from '../web/presentation-channel.js';
test('presentation publishes visual metadata only and bounds untrusted state',()=>{
 const f=presentationFrame({character:'nova',name:'Nova',accent:'#aabbcc',state:'speaking',mouth:2,transcript:'private',token:'secret',reduced:false});
 assert.deepEqual(f,{character:'nova',name:'Nova',accent:'#aabbcc',state:'speaking',mouth:1,reduced:false});
 assert.ok(validFrame(f));assert.equal(validFrame({...f,mouth:3}),false);assert.equal(validFrame({...f,character:'external'}),false);
});
test('meeting speech does not fabricate audio-driven mouth shapes',()=>{
 const f=presentationFrame({character:'aster',name:'Aster',accent:'#aabbcc',state:'meeting-speaking',mouth:.8,reduced:false});
 assert.equal(f.mouth,0);assert.equal(f.state,'meeting-speaking');
});

test('timed visemes follow the audio clock and invalid timing falls back', async()=>{
 const {parseVisemes,visemeAt,mouthPath}=await import('../web/presentation-channel.js');
 const timeline=parseVisemes('[[0,"closed"],[100,"wide"],[250,"round"],[500,"closed"]]',.5);
 assert.equal(visemeAt(timeline,99),'closed');assert.equal(visemeAt(timeline,100),'wide');assert.equal(visemeAt(timeline,249),'wide');assert.equal(visemeAt(timeline,250),'round');assert.equal(visemeAt(timeline,500),'closed');
 assert.notEqual(mouthPath(.5,'wide'),mouthPath(.5,'round'));
 assert.deepEqual(parseVisemes('[[200,"round"],[100,"wide"]]',.5),[]);
 assert.deepEqual(parseVisemes('[[900,"wide"]]',.5),[]);
 assert.deepEqual(parseVisemes('[[0,"private transcript"]]',.5),[]);
 assert.equal(visemeAt([],0),null);
});

test('presentation transports only known visual mouth poses',()=>{
 const base={character:'nova',name:'Nova',accent:'#aabbcc',state:'speaking',mouth:.4,reduced:false};
 assert.equal(presentationFrame({...base,pose:'round'}).pose,'round');
 assert.equal(presentationFrame({...base,pose:'private'}).pose,undefined);
 assert.equal(presentationFrame({...base,state:'meeting-speaking',pose:'round'}).pose,undefined);
 assert.ok(validFrame(presentationFrame({...base,pose:'round'})));
 assert.equal(validFrame({...base,pose:'private'}),false);
});
