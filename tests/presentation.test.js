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
