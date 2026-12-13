import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateAvatar,MAX_AVATAR_BYTES} from '../avatar/validate.js';
const raw=readFileSync(new URL('../web/characters/aster.vrm',import.meta.url));
const aster=raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength);
function fixture(doc){const encoded=new TextEncoder().encode(JSON.stringify(doc));const len=Math.ceil(encoded.length/4)*4;const b=new ArrayBuffer(20+len);const v=new DataView(b);[0x46546c67,2,b.byteLength,len,0x4e4f534a].forEach((x,i)=>v.setUint32(i*4,x,true));const dest=new Uint8Array(b,20,len);dest.fill(32);dest.set(encoded);return b;}
test('bundled Aster passes the import boundary',()=>assert.equal(validateAvatar(aster).extensions.VRMC_vrm.meta.name,'Aster'));
test('invalid header, missing VRM, and oversized files are rejected',()=>{assert.throws(()=>validateAvatar(new ArrayBuffer(28)),/header/);assert.throws(()=>validateAvatar(fixture({extensions:{}})),/Not a VRM/);assert.throws(()=>validateAvatar(new ArrayBuffer(MAX_AVATAR_BYTES+1)),/50 MiB/);});
test('external and unsafe embedded asset URIs are rejected',()=>{for(const uri of ['https://example.org/model.png','//example.org/x','file:///secret','data:text/html;base64,YQ=='])assert.throws(()=>validateAvatar(fixture({extensions:{VRM:{}},images:[{uri}]})),/embedded binary/);});
test('geometry and object budgets reject implausibly large declared assets',()=>{assert.throws(()=>validateAvatar(fixture({extensions:{VRM:{}},nodes:Array.from({length:4097},()=>({}))})),/nodes/);assert.throws(()=>validateAvatar(fixture({extensions:{VRM:{}},accessors:[{count:5_000_000,type:'MAT4'}]})),/geometry/);});
