import test from 'node:test';
import assert from 'node:assert/strict';
import {recentContext} from '../web/conversation-context.js';
const pair=(size=100)=>[{role:'user',content:'x'.repeat(size)},{role:'assistant',content:'y'.repeat(size)}];
test('retains complete recent turns inside save budget',()=>{
 const source=[...pair(8000),...pair(8000),...pair(4000)];
 const result=recentContext(source);
 assert.deepEqual(result.messages,source.slice(2));assert.equal(result.omitted,1);assert.equal(source.length,6);
});
test('preserves newest user turn and request budget',()=>{
 const source=[...pair(12000),...pair(3000),{role:'user',content:'z'.repeat(12000)}];
 const result=recentContext(source,true);assert.deepEqual(result.messages,source.slice(2));assert.equal(result.omitted,1);
});
test('keeps at most eleven complete turns and does not split Unicode',()=>{
 const source=Array.from({length:15},()=>pair()).flat();assert.equal(recentContext(source).messages.length,22);
 const emoji='🙂'.repeat(12000);const user={role:'user',content:emoji};
 assert.equal(recentContext([user],true).messages[0].content,emoji);
});
test('rejects malformed or oversized newest messages',()=>{
 assert.throws(()=>recentContext([{role:'assistant',content:'x'}],true));
 assert.throws(()=>recentContext([{role:'user',content:'x'.repeat(12001)}],true));
 assert.throws(()=>recentContext([{role:'user',content:'x'}]));
});
