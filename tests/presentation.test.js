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

test('portrait controls round trip bounded style indices, never markup',async()=>{
 const {characters}=await import('../web/characters.js');
 for(const character of ['p1-000000','p1-423311']){
   const frame=presentationFrame({character});
   assert.ok(validFrame(frame));
   assert.match(characters.resolve(frame.character),/class="portrait"/);
 }
 for(const character of ['p1-523311','p1-423312','p1-00000','p1-000000<script>', ['p1-000000']]){
   assert.equal(presentationFrame({character}).character,'nova');
   assert.equal(characters.portrait(character),'');
 }
});

test('3D styles survive presentation with bounded human-only hair controls',()=>{
 for(const character of ['f1-00000','f1-34432','f1-44432','f1-5443232']){
   assert.equal(presentationFrame({character}).character,character);
 }
 for(const character of ['f1-50000','f1-1111111','f1-5000040','f1-10003','f1-40000<script>']){
   assert.equal(presentationFrame({character}).character,'nova');
 }
});

test('outfits preserve face details, existing codes and unsupported art',async()=>{
 const {wardrobe,dressCharacter}=await import('../web/presentation-channel.js');
 for(const character of ['ink-02','f1-00110-01','f1-5201010-11','f1-5331002-22','f1-5130002-31']){
   assert.equal(presentationFrame({character}).character,character);
   assert.equal(dressCharacter(character,wardrobe(character).outfit),character);
 }
 for(const character of ['ink-21','f1-00110-12','f1-5201010-41','f1-5331002-23']){
   assert.equal(wardrobe(character),null);
   assert.equal(presentationFrame({character}).character,'nova');
 }
 assert.equal(dressCharacter('f1-5122001-11','2'),'f1-5122001-12');
 assert.equal(dressCharacter('f1-11211-02','0'),'f1-11211');
 assert.equal(dressCharacter('nova','1'),'nova');
});
