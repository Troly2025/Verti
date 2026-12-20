/* Exercise the site generator through its production entry point. */
const assert = require("node:assert/strict");
const { execFileSync, spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const fixture = fs.mkdtempSync(path.join(os.tmpdir(), "verti-build-"));
const build = path.join(root, "scripts", "build.js");
const read = relative => fs.readFileSync(path.join(fixture, relative), "utf8");
const exists = relative => fs.existsSync(path.join(fixture, relative));
try {
  fs.cpSync(path.join(root, "content"), path.join(fixture, "content"), {recursive: true});
  fs.rmSync(path.join(fixture, "content/translations"), {recursive: true, force: true});
  fs.cpSync(path.join(root, "src"), path.join(fixture, "src"), {recursive: true});
  const data = JSON.parse(read("content/articles.json"));
  const original = data.articles.find(article => article.status === "published");
  const image = {
    src: "/images/test/nested/sample.svg?v=1",
    alt: {vi: "Ảnh thử tiếng Việt", en: "English test image"},
    credit: "VERTI Test"
  };
  const bytes = '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"><circle r="1"/></svg>';
  fs.mkdirSync(path.join(fixture, "src/images/test/nested"), {recursive: true});
  fs.writeFileSync(path.join(fixture, "src/images/test/nested/sample.svg"), bytes);
  fs.writeFileSync(path.join(fixture, "src/images/draft-only.svg"), bytes);
  const story = {...original, slug: "regression-image", status: "published",
    images: [image, {...image, src: "https://example.com/allowed.jpg"}]};
  const draft = {...original, slug: "regression-private", status: "draft",
    images: [{...image, src: "/images/draft-only.svg"}]};
  const categories = JSON.parse(read("content/site.json")).categories;
  const emptyCategory = categories.find(c => c.id !== story.category);
  data.articles = data.articles.filter(a => a.category !== emptyCategory.id);
  draft.category = emptyCategory.id;
  const topicFixture = Array.from({length: 10}, (_,i) => ({
    ...original, slug: "regression-topic-"+i, status: "published",
    date: "2090-01-"+String(i+1).padStart(2,"0"), images: []
  }));
  const oldStory = {...original, slug:"regression-topic-old", status:"published", date:"2000-01-01", images:[]};
  data.articles.push(oldStory, story, draft, ...topicFixture);
  const expectedPublished = data.articles.filter(a=>a.status==="published")
    .sort((a,b)=>new Date(b.date)-new Date(a.date));
  const countLabel = (count,lang)=> lang==="vi"?count+" bài đã đăng":count+(count===1?" published story":" published stories");
  const save = () => fs.writeFileSync(path.join(fixture, "content/articles.json"), JSON.stringify(data));
  save();
  const fixtureTranslation=lang=>({title:"QA "+lang,summary:"QA introduction "+lang,
    body:story.body.en.map(section=>({heading:section.heading?"QA heading "+lang:"",
      paragraphs:section.paragraphs.map(()=> "QA paragraph "+lang)})),
    imageAlts:story.images.map(()=> "QA alternative "+lang),
    referenceLabels:(story.references||[]).map(()=> "QA ref "+lang)});
  for (const lang of ["fr","de","it"]) {
    const dir="content/translations/"+lang;
    fs.mkdirSync(path.join(fixture,dir), {recursive:true});
    fs.writeFileSync(path.join(fixture,dir,"fixture.json"), JSON.stringify({[story.slug]:fixtureTranslation(lang)}));
  }
  execFileSync(process.execPath, [build], {cwd: fixture});

  for (const [language, prefix, alt] of [
    ["vi", "", image.alt.vi], ["en", "en/", image.alt.en]
  ]) {
    const homepage = read("dist/" + prefix + "index.html");
    const article = read("dist/" + prefix + "articles/regression-image/index.html");
    const archive = read("dist/" + prefix + "archive/index.html");
    assert.ok(homepage.includes('<html lang="' + language + '">'));
    assert.ok(homepage.includes('<aside class="imoi-banner"'));
    assert.equal([...homepage.matchAll(/href="https:\/\/imoi\.ch\/" rel="sponsored"/g)].length,3);
    for (const locale of ["fr","de","en"]) assert.ok(homepage.includes('<li lang="'+locale+'">'));
    assert.ok(homepage.includes('href="/vi/" lang="vi"'));
    assert.ok(homepage.includes('href="/en/" lang="en"'));
    assert.ok(homepage.includes('rel="canonical" href="'+(language==="vi"?"https://verti.vn/":"https://verti.ch/en/")+'"'));
    assert.ok(!article.includes('imoi-banner'));
    assert.ok(article.includes('rel="canonical" href="https://verti.ch/'+prefix+'articles/regression-image/"'));
    assert.ok(archive.includes("regression-image"));
    assert.ok(!archive.includes("regression-private"));
    assert.ok(article.includes('src="' + image.src + '"'));
    assert.ok(article.includes('alt="' + alt + '"'));
    assert.ok(article.includes("https://verti.ch" + image.src));
    assert.ok(!exists("dist/" + prefix + "articles/regression-private/index.html"));
    const langPath = "/" + prefix;
    const homeTopicPaths = [...homepage.matchAll(/<a class="topic" href="([^"]+)"/g)].map(x=>x[1]);
    const knownTopicPaths = categories.map(c=>langPath+"topics/"+c.id+"/");
    assert.deepEqual(homeTopicPaths, knownTopicPaths, "homepage exposes every configured topic as a native link");
    for (const category of categories) {
      const topicPath = langPath+"topics/"+category.id+"/";
      const topic = read("dist"+topicPath+"index.html");
      const expected = expectedPublished.filter(a=>a.category===category.id);
      const links = [...topic.matchAll(/<article class="story-card"><a href="([^"]+)"/g)].map(x=>x[1]);
      const homeCard = homepage.split('<a class="topic" href="'+topicPath+'">')[1].split("</a>")[0];
      assert.ok(homeCard.includes(countLabel(expected.length,language)));
      assert.ok(topic.includes('<p class="topic-list-count">'+countLabel(expected.length,language)+'</p>'));
      assert.deepEqual(links,expected.map(a=>langPath+"articles/"+a.slug+"/"),"topic list is exact, unpaginated, and newest first");
      assert.ok(topic.includes('<html lang="'+language+'">'));
      assert.ok(topic.includes('rel="canonical" href="https://verti.ch'+topicPath+'"'));
      assert.ok(topic.includes('href="/topics/'+category.id+'/" lang="vi"'));
      assert.ok(topic.includes('href="/en/topics/'+category.id+'/" lang="en"'));
      assert.ok(topic.includes('href="'+langPath+'archive/"'));
      if (!expected.length) assert.ok(topic.includes(language==="vi"?"Chưa có bài viết":"No stories yet"));
    }
    assert.ok(read("dist/sitemap.xml").includes("<loc>https://verti.ch"+langPath+"topics/"+emptyCategory.id+"/</loc>"));
    const archiveLinks = [...archive.matchAll(/<article class="story-card"><a href="([^"]+)"/g)].map(x=>x[1]);
    assert.deepEqual(archiveLinks,expectedPublished.map(a=>langPath+"articles/"+a.slug+"/"),"general archive sees all published stories, excluding drafts");
  }

  for (const lang of ["fr","de","it"]) {
    const root = "dist/"+lang+"/";
    const homepage = read(root+"index.html");
    const article = read(root+"articles/regression-image/index.html");
    const archive = read(root+"archive/index.html");
    const topic = read(root+"topics/"+story.category+"/index.html");
    for (const page of [homepage,article,archive,topic]) {
      assert.ok(page.includes('<html lang="'+lang+'">'));
      assert.equal((page.match(/class="lang-flag"/g)||[]).length,5);
      assert.ok(!page.includes('>undefined<'));
    }
    assert.ok(homepage.includes('href="/'+lang+'/articles/regression-image/"'));
    assert.ok(archive.includes('href="/'+lang+'/articles/regression-image/"'));
    assert.ok(!archive.includes("regression-topic-old"));
    assert.ok(topic.includes('href="/'+lang+'/articles/regression-image/"'));
    assert.ok(article.includes("QA paragraph "+lang));
    assert.ok(article.includes('rel="alternate" hreflang="'+lang+'" href="https://verti.ch/'+lang+'/articles/regression-image/"'));
    assert.ok(!exists(root+"articles/regression-topic-old/index.html"));
    const stillEnglish=read("dist/en/articles/regression-topic-old/index.html");
    assert.ok(!stillEnglish.includes('hreflang="'+lang+'"'));
    assert.ok(stillEnglish.includes('lang-unavailable'));
    assert.ok(read("dist/sitemap.xml").includes("https://verti.ch/"+lang+"/articles/regression-image/"));
    assert.ok(!read("dist/sitemap.xml").includes("https://verti.ch/"+lang+"/articles/regression-topic-old/"));
  }
  const bad = fixtureTranslation("de");
  bad.body[0].paragraphs=[];
  const brokenPath=path.join(fixture,"content/translations/de/fixture.json");
  fs.writeFileSync(brokenPath,JSON.stringify({[story.slug]:bad}));
  const failedEdition = spawnSync(process.execPath, [build], {cwd: fixture, encoding: "utf8"});
  assert.notEqual(failedEdition.status,0);
  assert.match(failedEdition.stderr,/Incomplete article translation/);
  fs.writeFileSync(brokenPath,JSON.stringify({[story.slug]:fixtureTranslation("de")}));
  assert.equal(read("dist/vi/index.html"), read("dist/index.html"), "explicit Vietnamese homepage remains reachable on every domain");
  assert.equal(read("dist/images/test/nested/sample.svg"), bytes);
  assert.ok(!exists("dist/images/draft-only.svg"));
  assert.ok(!read("dist/sitemap.xml").includes("regression-private"));

  story.images[0].src = "/images/missing.svg";
  save();
  const failed = spawnSync(process.execPath, [build], {cwd: fixture, encoding: "utf8"});
  assert.notEqual(failed.status, 0);
  assert.match(failed.stderr, /Missing local article image for regression-image/);
  assert.equal(read("dist/images/test/nested/sample.svg"), bytes);
  console.log("Verified bilingual home/topic/archive routes, ordered exact topic counts and empty states, drafts excluded, and local image guards.");
} finally {
  fs.rmSync(fixture, {recursive: true, force: true});
}
