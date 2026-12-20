/* Check every published article in every locale against the pinned source index. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const manifest=JSON.parse(fs.readFileSync(process.argv[2] || ".github/releases/verti-archive-editions.json","utf8"));
const articles=JSON.parse(fs.readFileSync("content/articles.json","utf8")).articles
  .filter(a=>a.status==="published").sort((a,b)=>new Date(b.date)-new Date(a.date));
const observed=new Set(articles.map(a=>a.slug));
assert.equal(observed.size,242,"pinned published source changed");
assert.ok(Array.isArray(manifest.untranslatedSlugs));
assert.equal(articles.length-manifest.untranslatedSlugs.length, manifest.translationCounts.fr);
assert.ok(manifest.untranslatedSlugs.every(slug=>observed.has(slug)));
const escape=s=>String(s??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");
const read=p=>fs.readFileSync("dist/"+p,"utf8");
const list=p=>fs.readdirSync("dist/"+p).sort();
const sitemap=read("sitemap.xml");
const linksFor=html=>[...html.matchAll(/<article class="story-card"><a href="([^"]+)"/g)].map(m=>m[1]);
const allApart=articles.filter(a=>!manifest.untranslatedSlugs.includes(a.slug));
for(const lang of ["vi","en","fr","de","it"]){
  const path=lang==="vi"?"":lang+"/";
  const root=path+"articles/";
  const original=lang==="vi"||lang==="en";
  const expected=original ? articles : allApart;
  assert.deepEqual(list(root),expected.map(a=>a.slug).sort(),lang+" slug inventory");
  assert.deepEqual(linksFor(read(path+"archive/index.html")),expected.map(a=>"/"+root+a.slug+"/"),lang+" archive link list");
  for(const a of expected){
    const uri=root+a.slug+"/";
    const body=read(uri+"index.html");
    const localized=(kind,value)=>body.includes('<'+kind+'>'+escape(value)+'</'+kind+'>');
    assert.ok(body.includes('<html lang="'+lang+'">'),uri+" lang");
    assert.ok(body.includes('<link rel="canonical" href="https://verti.ch/'+uri+'">'),uri+" canonical");
    assert.ok(sitemap.includes("<loc>https://verti.ch/"+uri+"</loc>"),uri+" sitemap");
    const imgSrc=[...body.split('<article class="article-body">')[1].split('</article>')[0].matchAll(/<figure><img loading="lazy" src="([^"]+)"/g)].map(m=>m[1]);
    assert.deepEqual(imgSrc,(a.images||[]).map(img=>escape(img.src)),uri+" exact images");
    const links=[...body.split('<aside class="source">')[1].split('</aside>')[0].matchAll(/href="([^"]+)"/g)].map(m=>m[1]);
    assert.deepEqual(links,[a.source.url,...(a.references||[]).map(r=>escape(r.url)),...([a.facebookPost,a.facebookReel].filter(Boolean))],uri+" exact source and reference links");
    if(original){
      assert.ok(body.includes('<h1 class="page-title">'+escape(a.title[lang])+'</h1>'),uri+" original title");
      assert.ok(body.includes('<p class="page-lead">'+escape(a.summary[lang])+'</p>'),uri+" original summary");
      for(const s of a.body[lang])if(s.heading)assert.ok(localized("h2",s.heading),uri+" original heading");
      for(const s of a.body[lang])for(const p of s.paragraphs||[])assert.ok(localized("p",p),uri+" original paragraph");
    }else{
      assert.ok(!body.includes('<h1 class="page-title">'+escape(a.title.en)+'</h1>'),uri+" no English headline fallback");
      assert.ok(!body.includes('<p class="page-lead">'+escape(a.summary.en)+'</p>'),uri+" no English summary fallback");
    }
    for(const alt of ["fr","de","it"]){
      const expectedHref='rel="alternate" hreflang="'+alt+'" href="https://verti.ch/'+alt+'/articles/'+a.slug+'/"';
      assert.equal(body.includes(expectedHref),!manifest.untranslatedSlugs.includes(a.slug),uri+" actual-language alternate");
    }
  }
}
console.log("All 242 original Vietnamese and English permalinks and archives unchanged, each additional edition matches its expected checked translations; source links, figure paths, canonical and alternates verified.");
