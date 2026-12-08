// Pure helpers; no network, no executable formulas.
export function numericCandidates(items) {
  const all = [];
  for (const item of items) {
    for (const m of item.text.matchAll(/[-+]?\d+(?:[.,'’\u00a0 ]\d+)*/gu)) {
      all.push({id:item.id, page:item.page, size:item.size, value:m[0], start:m.index, end:m.index+m[0].length});
    }
  }
  return all;
}
export function chooseMain(items) {
  const choices=numericCandidates(items);
  const sizes=[...new Set(items.filter(x=>x.text.trim()&&x.size>0).map(x=>Math.round(x.size*10)/10))].sort((a,b)=>b-a);
  const target=sizes[1];
  const exact=choices.filter(x=>Math.round(x.size*10)/10===target);
  if(exact.length) return {candidate:exact[0], choices, reason:"second-largest-font", ambiguous:exact.length>1};
  const ranked=[...choices].sort((a,b)=>b.size-a.size);
  return {candidate:ranked[0]??null, choices, reason:"fallback", ambiguous:true};
}
export function makePayload(value, pattern) {
  const n=String(value).trim(), f=String(pattern);
  if(!n || !/^[+\-\d.,'’\u00a0 ]{1,80}$/u.test(n)) throw new Error("Enter a numeric value (up to 80 characters).");
  if(!f.includes("{n}")) throw new Error("The template must contain {n}.");
  const result="DRAFT|"+f.replaceAll("{n}", n);
  if(new TextEncoder().encode(result).length>600) throw new Error("QR payload is too long (maximum 600 bytes).");
  return result;
}
export function updateSelected(items, candidate, value) {
  if(!candidate) return items;
  const item=items.find(x=>x.id===candidate.id);
  if(!item) throw new Error("Original text item is missing.");
  if(item.text.slice(candidate.start,candidate.end)!==candidate.value) throw new Error("The source text changed; select its number again.");
  return items.map(x=>x.id===item.id?{...x,text:x.text.slice(0,candidate.start)+value+x.text.slice(candidate.end)}:x);
}
export function wrapText(text, maxWidth, measure) {
  const out=[];
  for(const paragraph of String(text).split(/\r?\n/)) {
    if(!paragraph){out.push("");continue;}
    let line="";
    for(const token of paragraph.match(/\S+\s*|\s+/gu)??[]) {
      if(line && measure(line+token)>maxWidth){out.push(line.trimEnd());line="";}
      if(measure(token)>maxWidth){
        for(const c of token){
          if(line&&measure(line+c)>maxWidth){out.push(line.trimEnd());line="";}
          line+=c;
        }
      } else line+=token;
    }
    if(line)out.push(line.trimEnd());
  }
  return out;
}
