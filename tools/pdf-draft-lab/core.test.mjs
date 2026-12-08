import test from 'node:test';
import assert from 'node:assert/strict';
import {chooseMain,makePayload,updateSelected,wrapText} from './core.mjs';
const input=[{id:1,page:1,text:'TITLE',size:24},{id:2,page:1,text:'001234',size:18},{id:3,page:1,text:'Other 42',size:10}];
test('second distinct font size and leading zeros',()=>{const x=chooseMain(input);assert.equal(x.candidate.value,'001234');assert.equal(x.reason,'second-largest-font');});
test('fallback requires confirmation',()=>{assert.equal(chooseMain([{id:1,page:1,text:'42',size:12}]).ambiguous,true)});
test('plain templates and fixed draft prefix',()=>{assert.equal(makePayload('00123','ITEM-{n}'),'DRAFT|ITEM-00123');assert.throws(()=>makePayload('1','x'));assert.throws(()=>makePayload('a','{n}'));});
test('selected number replacement leaves source unchanged',()=>{const c=chooseMain(input).candidate;const r=updateSelected(input,c,'0099');assert.equal(r[1].text,'0099');assert.equal(input[1].text,'001234');assert.throws(()=>updateSelected(r,c,'1'));});
test('wrap splits overlong text',()=>{const lines=wrapText('123456789',4,s=>s.length);assert.deepEqual(lines,['1234','5678','9']);});
