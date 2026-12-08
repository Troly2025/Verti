import test from 'node:test';
import assert from 'node:assert/strict';
import {chooseMain,makePayload,updateSelected,wrapText,groupPdfLines,replaceMainNumber,layoutCells,exactNumberPositions,viewportBasis} from './core.mjs';
const input=[{id:1,page:1,text:'TITLE',size:24},{id:2,page:1,text:'001234',size:18},{id:3,page:1,text:'Other 42',size:10}];
test('second distinct font size and leading zeros',()=>{const x=chooseMain(input);assert.equal(x.candidate.value,'001234');assert.equal(x.reason,'second-largest-font');});
test('fallback requires confirmation',()=>{assert.equal(chooseMain([{id:1,page:1,text:'42',size:12}]).ambiguous,true)});
test('plain templates and fixed draft prefix',()=>{assert.equal(makePayload('00123','ITEM-{n}'),'DRAFT|ITEM-00123');assert.throws(()=>makePayload('1','x'));assert.throws(()=>makePayload('a','{n}'));});
test('selected number replacement leaves source unchanged',()=>{const c=chooseMain(input).candidate;const r=updateSelected(input,c,'0099');assert.equal(r[1].text,'0099');assert.equal(input[1].text,'001234');assert.throws(()=>updateSelected(r,c,'1'));});
test('wrap splits overlong text',()=>{const lines=wrapText('123456789',4,s=>s.length);assert.deepEqual(lines,['1234','5678','9']);});

test('position-based grouping joins fragmented glyphs',()=>{const raw=[{text:'H',x:10,y:20,size:10,width:7,font:'a'},{text:'i',x:17,y:20.2,size:10,width:2,font:'a'},{text:'42',x:25,y:20,size:10,width:10,font:'a'},{text:'Next line',x:10,y:36,size:10,width:42,font:'a'}];const r=groupPdfLines(raw,1);assert.equal(r.length,2);assert.equal(r[0].text,'Hi 42');assert.equal(r[1].text,'Next line');});
test('wide gaps preserve column separation',()=>{const r=groupPdfLines([{text:'A',x:5,y:10,size:10,width:6,font:'a'},{text:'B',x:100,y:10,size:10,width:6,font:'a'}],2,9);assert.equal(r[0].text,'A\tB');assert.equal(r[0].page,2);assert.equal(r[0].id,9);});

test('exact main-number propagation across pages, no partial replacements',()=>{const r=replaceMainNumber([{id:1,page:1,text:'REF 00123'},{id:2,page:2,text:'00123 / 001234 / 00123'},{id:3,page:3,text:'10.00123'}],'00123','00987');assert.equal(r.count,3);assert.equal(r.items[1].text,'00987 / 001234 / 00987');assert.equal(r.items[2].text,'10.00123');});
test('column positions survive text edits',()=>{const source=groupPdfLines([{text:'A 12',x:10,y:20,size:10,width:20,font:'a'},{text:'B',x:100,y:20,size:10,width:6,font:'a'}],1)[0];const cells=layoutCells({...source,text:'A 99\tUpdated'});assert.equal(cells[0].text,'A 99');assert.equal(cells[1].text,'Updated');assert.equal(cells[1].x,100);});

test('stable old value, repeated numbers, no partial matches',()=>{const base=[{id:1,text:'00123 00123 / 001234 / 10.00123 / -00123'}];const first=replaceMainNumber(base,'00123','00987');const second=replaceMainNumber(base,'00123','00456');assert.equal(first.items[0].text,'00987 00987 / 001234 / 10.00123 / -00123');assert.equal(second.items[0].text,'00456 00456 / 001234 / 10.00123 / -00123');assert.equal(first.count,2);assert.equal(base[0].text,'00123 00123 / 001234 / 10.00123 / -00123');});
test('normal and rotated viewport mapping',()=>{assert.deepEqual(viewportBasis([1,0,0,-1,0,842]).point(12,20),{x:12,y:822});assert.deepEqual(viewportBasis([0,1,1,0,0,0]).point(12,20),{x:20,y:12});});
