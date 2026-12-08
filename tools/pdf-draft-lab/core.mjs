// Pure helpers; no network, no executable formulas.
export function numericCandidates(items) {
  const all = [];
  for (const item of items) {
    for (const m of item.text.matchAll(/[-+]?\d+(?:[.,'’\u00a0 ]\d+)*/gu)) {
      const end=m.index+m[0].length;
      const spans=item.originalText===item.text?(item.spans??[]):[];
      const sizes=spans.filter(s=>s.start<end&&s.end>m.index).map(s=>s.size);
      all.push({id:item.id,page:item.page,size:sizes.length?Math.max(...sizes):item.size,value:m[0],start:m.index,end});
    }
  }
  return all;
}
export function chooseMain(items) {
  const choices=numericCandidates(items);
  const sizes=[...new Set(items.filter(x=>x.text.trim()&&x.size>0).flatMap(x=>(x.fontSizes??[x.size]).map(s=>Math.round(s*10)/10)))].sort((a,b)=>b-a);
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

export function groupPdfLines(raw,page,startId=1){
 const runs=raw.filter(t=>typeof t.text==="string"&&t.text.length&&[t.x,t.y,t.size,t.width].every(Number.isFinite)&&t.size>0).sort((a,b)=>a.y-b.y||a.x-b.x);
 const rows=[];
 for(const r of runs){
   let best=null,dist=Infinity;
   for(let i=rows.length-1;i>=0;i--){
     const row=rows[i],d=Math.abs(r.y-row.y);
     if(r.y-row.y>Math.max(8,r.size,row.size))break;
     if(d<=Math.max(0.8,Math.min(r.size,row.size)*0.32)&&d<dist){best=row;dist=d;}
   }
   if(!best){best={y:r.y,size:r.size,runs:[]};rows.push(best);}
   best.runs.push(r);
 }
 const out=[];
 for(const row of rows.sort((a,b)=>a.y-b.y)){
   const rs=row.runs.sort((a,b)=>a.x-b.x);
   let text="",last=null,endX=-Infinity,cell=null;
   const spans=[],cells=[];
   for(const r of rs){
     const gap=r.x-endX,sz=last?Math.min(last.size,r.size):r.size;
     const separated=last&&gap>Math.max(6,sz*2.5);
     if(separated){
       text+="\t";cell=null;
     }else if(last&&text&&!/\s$/u.test(text)&&!/^\s/u.test(r.text)&&gap>Math.max(0.65,sz*0.22)){
       text+=" ";
     }
     const begin=text.length;text+=r.text;
     const right=r.x+Math.max(0,r.width);
     spans.push({start:begin,end:text.length,size:r.size});
     if(!cell){cell={start:begin,end:text.length,x:r.x,y:r.y,right,size:r.size,font:r.font,family:r.family??"sans-serif",fontName:r.fontName??"",runs:[]};cells.push(cell);}
     cell.end=text.length;cell.right=Math.max(cell.right,right);cell.size=Math.max(cell.size,r.size);
     cell.runs.push({...r,start:begin,end:text.length});
     endX=Math.max(endX,right);last=r;
   }
   if(!text.trim())continue;
   for(const c of cells){c.text=text.slice(c.start,c.end);c.width=Math.max(1,c.right-c.x);}
   const sizes=[...new Set(rs.filter(r=>r.text.trim()).map(r=>Math.round(r.size*10)/10))];
   const x=Math.min(...rs.map(r=>r.x)),y=Math.min(...rs.map(r=>r.y-r.size));
   const right=Math.max(...rs.map(r=>r.x+Math.max(r.width,1))),bottom=Math.max(...rs.map(r=>r.y+r.size*0.25));
   out.push({id:startId+out.length,page,line:out.length+1,text,originalText:text,size:Math.max(...sizes),font:[...new Set(rs.map(r=>r.font))].join(", "),fontSizes:sizes,spans,cells,box:{x,y,width:right-x,height:bottom-y}});
 }
 return out;
}

export function exactNumberPositions(text,value){
 const s=String(text),v=String(value).trim();
 if(!/^[+-]?\d+(?:[.,'’\u00a0 ]\d+)*$/u.test(v)||v.length>80)return [];
 const out=[];let pos=0;
 while((pos=s.indexOf(v,pos))!==-1){
   const end=pos+v.length,prev=s.slice(Math.max(0,pos-2),pos),next=s.slice(end,end+2);
   if(!/\d$/u.test(prev)&&!/\d[.,'’\u00a0]$/u.test(prev)&&!/[+-]$/u.test(prev)&&!/^\d/u.test(next)&&!/^[.,'’\u00a0]\d/u.test(next))out.push(pos);
   pos=end;
 }
 return out;
}

export function replaceMainNumber(items,oldValue,newValue){
 const a=String(oldValue).trim(),b=String(newValue).trim();
 const valid=s=>/^[+-]?\d+(?:[.,'’\u00a0 ]\d+)*$/u.test(s)&&s.length<=80;
 if(!valid(a)||!valid(b))throw Error("Số cũ và số mới phải là số hợp lệ.");
 let count=0;
 const result=items.map(item=>{
   const matches=exactNumberPositions(item.text,a);count+=matches.length;
   if(!matches.length||a===b)return {...item};
   let out="",last=0;
   for(const i of matches){out+=item.text.slice(last,i)+b;last=i+a.length}
   return {...item,text:out+item.text.slice(last)};
 });
 return {items:result,count};
}

export function viewportBasis(matrix){
 const [a,b,c,d,e,f]=matrix,det=a*d-b*c;
 if(!Number.isFinite(det)||Math.abs(det)<1e-8)throw Error("Invalid viewport");
 const scale=Math.hypot(d/det,-b/det),angle=Math.atan2(-b/det,d/det)*180/Math.PI;
 return {scale,angle,point:(x,y)=>({x:(d*(x-e)-c*(y-f))/det,y:(-b*(x-e)+a*(y-f))/det})};
}

export function layoutCells(item){
 const src=item.cells??[];
 if(!src.length)return [{text:item.text,x:item.box?.x??0,y:(item.box?.y??0)+item.size,width:item.box?.width??1,size:item.size,family:"sans-serif",fontName:""}];
 const parts=item.text.split("\t");
 if(parts.length===src.length)return src.map((c,i)=>({...c,text:parts[i],unchanged:parts[i]===c.text}));
 if(src.length===1)return [{...src[0],text:item.text,unchanged:item.text===src[0].text}];
 // Preserve the original column anchors where possible. Keep any surplus
 // edited columns in the final cell rather than silently dropping content.
 return src.map((c,i)=>({...c,text:i===src.length-1?parts.slice(i).join(" "):(parts[i]??""),unchanged:false}));
}
