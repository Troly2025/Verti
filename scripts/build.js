/* VERTI offline static site generator. Built-in Node.js modules only. */
function build() {
  const fs = require("node:fs");
  const { locales, editions, topics } = require("./site-locales.js");
  const path = require("node:path");
  const root = process.cwd();
  const out = path.join(root, "dist");
  const read = (p) => JSON.parse(fs.readFileSync(path.join(root, p), "utf8"));
  const site = read("content/site.json");
  const entries = read("content/articles.json").articles;
  const categories = site.categories;
  const langs = Object.keys(locales);
  const translated = langs.filter(lang => lang !== "vi" && lang !== "en");
  for (const category of categories) {
    for (const lang of translated) {
      const entry = topics[category.id]?.[lang];
      if (!entry) throw new Error("Missing category localization: "+category.id+"/"+lang);
      [category.name[lang], category.description[lang]] = entry;
    }
  }
  const articleEditions = Object.fromEntries(translated.map(lang => {
    const folder = path.join(root, "content", "translations", lang);
    const bySlug = new Map();
    if (fs.existsSync(folder)) {
      for (const file of fs.readdirSync(folder).filter(file=>file.endsWith(".json")).sort()) {
        for (const [slug, edition] of Object.entries(read("content/translations/"+lang+"/"+file))) {
          if (bySlug.has(slug)) throw new Error("Duplicate article translation: "+lang+"/"+slug);
          bySlug.set(slug, edition);
        }
      }
    }
    return [lang, bySlug];
  }));
  const categoryIds = categories.map(c => c.id);
  if (new Set(categoryIds).size !== categoryIds.length || categoryIds.some(id => typeof id !== "string" || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id))) {
    throw new Error("Invalid or duplicate editorial coverage category ID");
  }
  const escape = (value) => String(value ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");
  const safeUrl = (v) => {
    const str = String(v ?? "");
    if (str.startsWith("/") && !str.startsWith("//")) return str;
    if (/^https:\/\/[^\s<>"']+$/i.test(str)) return str;
    throw new Error("Unsafe or invalid link: " + str);
  };
  const prefix = (lang) => lang === "vi" ? "/" : "/"+lang+"/";
  const homePath = (lang) => lang === "vi" ? "/vi/" : prefix(lang);
  const articlePath = (a,lang) => prefix(lang) + "articles/" + a.slug + "/";
  const topicPath = (category, lang) => prefix(lang) + "topics/" + category.id + "/";
  const dateOnly = (s,lang) => new Date(s).toLocaleDateString(locales[lang][1], {timeZone:"UTC",day:"2-digit",month:"long",year:"numeric"});
  const write = (relative, body) => {
    const dest = path.join(out,relative);
    fs.mkdirSync(path.dirname(dest),{recursive:true});
    fs.writeFileSync(dest,body);
  };
  const published = [];
  const used = new Set();
  const localImages = new Set();
  function localImagePath(src) {
    if (!src.startsWith("/")) return null;
    const url = new URL(src, "https://verti.ch");
    const relative = decodeURIComponent(url.pathname).slice(1);
    if (url.origin !== "https://verti.ch" ||
        !/^images\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_-]+\.[A-Za-z0-9]+$/.test(relative) ||
        !src.startsWith("/images/")) {
      throw new Error("Invalid local article image path: " + src);
    }
    return relative;
  }
  const nonblank = value => typeof value === "string" && value.trim().length > 0;
  const knownSlugs = new Set(entries.map(article => article.slug));
  for (const lang of translated) {
    for (const slug of articleEditions[lang].keys()) {
      if (!knownSlugs.has(slug)) throw new Error("Translation without source article: "+lang+"/"+slug);
    }
  }
  for (const a of entries) {
    if (a.status !== "published") continue;
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(a.slug || "")) throw new Error("Invalid article slug: " + a.slug);
    if (used.has(a.slug)) throw new Error("Duplicate slug: " + a.slug);
    used.add(a.slug);
    if (!categories.some(c=>c.id===a.category)) throw new Error("Invalid category: " + a.category);
    if (!a.date || isNaN(Date.parse(a.date))) throw new Error("Invalid article date: " + a.slug);
    if (!a.title?.vi || !a.title?.en || !a.summary?.vi || !a.summary?.en) throw new Error("Missing bilingual title/summary: "+a.slug);
    if (!a.body?.vi?.length || !a.body?.en?.length) throw new Error("Missing verified bilingual body: " + a.slug);
    if (!a.source?.url || !a.source?.name) throw new Error("Missing source: "+a.slug);
    safeUrl(a.source.url);
    if (a.facebookPost) safeUrl(a.facebookPost);
    if (a.facebookReel) safeUrl(a.facebookReel);
    for (const img of a.images || []) {
      const src = safeUrl(img.src);
      if (!img.alt?.vi || !img.alt?.en || !img.credit) throw new Error("Image alt/credit missing: " + a.slug);
      const relative = localImagePath(src);
      if (relative) {
        const file = path.join(root, "src", relative);
        if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {
          throw new Error("Missing local article image for " + a.slug + ": " + relative);
        }
        localImages.add(relative);
      }
    }
    for (const lang of translated) {
      if (!articleEditions[lang].has(a.slug)) continue;
      const edition = articleEditions[lang].get(a.slug);
      const assert = (condition, kind) => {
        if (!condition) throw new Error("Incomplete article translation ("+kind+"): "+lang+"/"+a.slug);
      };
      assert(edition && nonblank(edition.title) && nonblank(edition.summary), "title and summary");
      assert(Array.isArray(edition.body) && edition.body.length===a.body.en.length, "body section count");
      edition.body.forEach((sec, i) => {
        const source = a.body.en[i];
        assert(sec && (source.heading ? nonblank(sec.heading) : !sec.heading) &&
          Array.isArray(sec.paragraphs) && sec.paragraphs.length===(source.paragraphs||[]).length &&
          sec.paragraphs.every(nonblank), "body section "+(i+1));
      });
      const attach = (list, labels, key) => {
        assert(Array.isArray(labels) && labels.length===list.length && labels.every(nonblank), key);
        list.forEach((item,i)=>{ item[key][lang] = labels[i]; });
      };
      attach(a.images||[], edition.imageAlts, "alt");
      attach(a.references||[], edition.referenceLabels, "label");
      a.title[lang] = edition.title; a.summary[lang] = edition.summary; a.body[lang] = edition.body;
    }
    published.push(a);
  }
  published.sort((a,b) => new Date(b.date) - new Date(a.date));
  const available = (article,lang) => lang==="vi" || lang==="en" || articleEditions[lang].has(article.slug);
  const byLanguage = Object.fromEntries(langs.map(lang => [lang, published.filter(article=>available(article,lang))]));
  const byCategory = new Map(categories.map(category => [category.id, []]));
  for (const article of published) byCategory.get(article.category).push(article);
  const baseStrings = {
    vi: {
      navLatest:"Tin mới", navTopics:"Chuyên mục", navAbout:"Giới thiệu", navArchive:"Tất cả bài",
      kicker:"Bản tin độc lập · Việt Nam và thế giới",
      lead:"Thông tin được kiểm chứng và biên tập dễ hiểu về WIPO, WTO, sở hữu trí tuệ và công nghệ tiên phong.",
      action:"Khám phá bài viết", follow:"Theo dõi Facebook", section:"Tin mới nhất", coverage:"Lĩnh vực theo dõi",
      emptyTitle:"Bài viết đang được chuẩn bị", emptyBody:"Website đã sẵn sàng tiếp nhận các bài báo đã kiểm chứng. Chưa có bài nào được công bố trên kho GitHub.",
      all:"Xem toàn bộ bài viết", archiveTitle:"Kho bài viết", archiveLead:"Các tin tức và phân tích đã xuất bản, phân loại theo thời gian.",
      topicCount:n=>n+" bài đã đăng", topicEmptyTitle:"Chưa có bài viết", topicEmptyBody:"Chuyên mục này chưa có bài nào được xuất bản.",
      topicReturn:"Tất cả chuyên mục", read:"Đọc bài", source:"Nguồn gốc", fb:"Bài Facebook", reel:"Xem Reel", home:"Trang chủ",
      published:"Ngày đăng", related:"Tin khác", imageCredit:"Nguồn ảnh",
      aboutTitle:"Một góc nhìn độc lập.", about:"VERTI tổng hợp và biên tập thông tin từ các nguồn công khai, đáng tin cậy. Đây không phải là kênh thông tin chính thức của WIPO, WTO hoặc cơ quan nhà nước.",
      principlesTitle:"Dữ kiện trước tiêu đề.", principles:"Thông tin được kiểm chứng trước khi xuất bản. Bài báo nêu rõ nguồn, thời điểm và liên kết tham khảo.",
      note:"Bản tin độc lập · Song ngữ Việt–Anh", notFound:"Không tìm thấy nội dung"
    },
    en: {
      navLatest:"Latest", navTopics:"Coverage", navAbout:"About", navArchive:"All stories",
      kicker:"Independent publication · Viet Nam & the world",
      lead:"Verified developments and clear analysis on WIPO, WTO, intellectual property and frontier technologies.",
      action:"Explore stories", follow:"Follow on Facebook", section:"Latest stories", coverage:"Editorial coverage",
      emptyTitle:"Stories are being prepared", emptyBody:"The platform is ready for verified news and analysis. No articles have yet been published from the GitHub repository.",
      all:"Browse all stories", archiveTitle:"Article archive", archiveLead:"Published news and analysis, sorted by date.",
      topicCount:n=>n+(n===1?" published story":" published stories"), topicEmptyTitle:"No stories yet", topicEmptyBody:"No stories have been published in this topic yet.",
      topicReturn:"All topics", read:"Read story", source:"Primary source", fb:"Facebook post", reel:"Watch Reel", home:"Home",
      published:"Published", related:"More stories", imageCredit:"Image credit",
      aboutTitle:"An independent perspective.", about:"VERTI curates and explains information from trustworthy public sources. It is not an official channel of WIPO, WTO or any government body.",
      principlesTitle:"Evidence before headlines.", principles:"Information is checked before publication. Each article identifies its source, date and supporting references.",
      note:"Independent publication · Vietnamese–English", notFound:"Content not found"
    }
  };
  const strings = Object.fromEntries(langs.map(lang=>[lang,{...baseStrings[lang],...editions[lang]}]));
  const routeLinks = (getPath, allowed=langs) => Object.fromEntries(allowed.map(lang=>[lang,getPath(lang)]));
  const canonical = (lang,uri) => lang==="vi" && (uri==="/" || uri==="/vi/") ? "https://verti.vn/" : site.origin+uri;
  const topicLabel = (cat,lang) => translated.includes(lang) ? cat.name[lang] : cat.label;
  function h(title,description,lang,uri,links,kind="website",image="") {
    const url = canonical(lang,uri);
    const alt = Object.entries(links).map(([language,relative])=>'<link rel="alternate" hreflang="'+language+'" href="'+escape(canonical(language,relative))+'">').join("");
    const safeTitle = escape(title);
    const safeDescription = escape(description);
    const json = JSON.stringify({"@context":"https://schema.org","@type":kind === "article" ? "NewsArticle" : "WebSite",headline:title,name:kind === "article" ? title:"VERTI",url,description,inLanguage:lang}).replace(/</g,"\\u003c");
    return '<!doctype html><html lang="'+lang+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0b182d">'+
    '<title>'+safeTitle+' | VERTI</title><meta name="description" content="'+safeDescription+'">'+
    '<link rel="canonical" href="'+escape(url)+'">'+alt+
    '<meta property="og:type" content="'+(kind==="article"?"article":"website")+'"><meta property="og:title" content="'+safeTitle+'"><meta property="og:description" content="'+safeDescription+'"><meta property="og:url" content="'+escape(url)+'">'+
    '<meta property="og:locale" content="'+locales[lang][2]+'">'+(image?'<meta property="og:image" content="'+escape(image)+'">':'')+
    '<link rel="icon" type="image/svg+xml" href="/favicon.svg"><link rel="stylesheet" href="/style.css"><script type="application/ld+json">'+json+'</script></head><body>';
  }
  function header(lang,links) {
    const s = strings[lang];
    const selector = langs.map(code=>{
      const [nativeName,,,flagArt] = locales[code];
      const flag = '<svg viewBox="0 0 36 24" class="lang-flag" aria-hidden="true" focusable="false">'+flagArt+'</svg>';
      const badge = flag+'<span class="lang-code" aria-hidden="true">'+code.toUpperCase()+'</span>';
      const url = links[code];
      return url ? '<a class="lang-option'+(lang===code?' active':'')+'" href="'+escape(url)+'" lang="'+code+'" hreflang="'+code+'" title="'+nativeName+'" aria-label="'+nativeName+'"'+(lang===code?' aria-current="page"':'')+'>'+badge+'</a>' :
        '<span class="lang-option lang-unavailable" title="'+escape(nativeName+' · '+s.unavailable)+'" aria-disabled="true" aria-label="'+escape(nativeName+' · '+s.unavailable)+'">'+badge+'</span>';
    }).join("");
    return '<a class="skip" href="#main">'+s.skip+'</a><header class="site-header"><div class="shell header-row"><a class="logo" href="'+homePath(lang)+'">VER<span>TI</span><small>INSIGHT &amp; INNOVATION</small></a>'+
    '<nav aria-label="'+s.navigation+'"><a href="'+homePath(lang)+'#latest">'+s.navLatest+'</a><a href="'+homePath(lang)+'#coverage">'+s.navTopics+'</a><a href="'+homePath(lang)+'#mission">'+s.navAbout+'</a><a href="'+prefix(lang)+'archive/">'+s.navArchive+'</a><a href="'+homePath(lang)+'#contact">'+contactTitle(lang)+'</a></nav>'+
    '<div class="lang" role="group" aria-label="'+s.choose+'">'+selector+'</div></div></header>';
  }
  const contactTitle = lang => strings[lang].contact;
  function contactLinks() {
    return '<ul class="contact-links"><li><a href="'+escape(safeUrl(site.contact.whatsapp.url))+'"><strong>WhatsApp:</strong> '+escape(site.contact.whatsapp.number)+'</a></li><li><strong>Zalo:</strong> '+escape(site.contact.zalo.number)+'</li></ul>';
  }
  function contactSection(lang) {
    return '<section id="contact" class="contact-panel" aria-labelledby="contact-title"><h2 id="contact-title">'+contactTitle(lang)+'</h2>'+contactLinks()+'</section>';
  }
  function footer(lang) {
    return '<footer><div class="shell foot"><div>© '+new Date().getUTCFullYear()+' VERTI · verti.ch</div><p>'+strings[lang].note+'</p><div class="foot-contact"><a href="'+homePath(lang)+'#contact"><strong>'+contactTitle(lang)+'</strong></a>'+contactLinks()+'</div><div class="footlinks"><a href="https://www.wipo.int/" target="_blank" rel="noopener noreferrer">WIPO</a><a href="https://www.wto.org/" target="_blank" rel="noopener noreferrer">WTO</a><a href="'+safeUrl(site.facebook)+'" target="_blank" rel="noopener noreferrer">Facebook</a></div></div></footer></body></html>';
  }
  function card(a,lang,heading="h3") {
    const cat = categories.find(c=>c.id===a.category);
    const s = strings[lang];
    const img = a.images?.length ? '<img loading="lazy" src="'+escape(safeUrl(a.images[0].src))+'" alt="'+escape(a.images[0].alt[lang])+'">' : '<div class="card-art"><span>'+escape(topicLabel(cat,lang))+' / VERTI</span></div>';
    return '<article class="story-card"><a href="'+articlePath(a,lang)+'">'+img+'<div class="story-details"><p class="meta">'+escape(cat.name[lang])+' · '+dateOnly(a.date,lang)+'</p><'+heading+'>'+escape(a.title[lang])+'</'+heading+'><p class="excerpt">'+escape(a.summary[lang])+'</p><span class="read">'+s.read+' →</span></div></a></article>';
  }
  const all = (lang,limit=0) => byLanguage[lang].slice(0,limit || undefined).map(a=>card(a,lang)).join("");
  function imoiBanner(lang) {
    const adLabel = strings[lang].ad;
    return '<aside class="imoi-banner" aria-labelledby="imoi-banner-brand">' +
      '<div class="imoi-brand"><span class="imoi-ad">'+adLabel+'</span>' +
      '<div id="imoi-banner-brand"><svg viewBox="0 0 48 48" class="imoi-mark" aria-hidden="true" focusable="false"><rect width="48" height="48" rx="13" fill="#e74740"/><path d="M14 25 24 15 34 25v10h-7v-8h-6v8h-7Z" fill="#fff"/></svg><strong>imoi.ch</strong></div></div>' +
      '<ul class="imoi-locales" role="list">' +
      '<li lang="fr"><a href="https://imoi.ch/" rel="sponsored"><small>FR</small><span>Immobilier en Suisse</span><span aria-hidden="true">↗</span></a></li>' +
      '<li lang="de"><a href="https://imoi.ch/" rel="sponsored"><small>DE</small><span>Immobilien in der Schweiz</span><span aria-hidden="true">↗</span></a></li>' +
      '<li lang="en"><a href="https://imoi.ch/" rel="sponsored"><small>EN</small><span>Real estate in Switzerland</span><span aria-hidden="true">↗</span></a></li>' +
      '</ul></aside>';
  }
  function home(lang) {
    const s=strings[lang]; const uri=prefix(lang); const switches=routeLinks(homePath);
    const cards=byLanguage[lang].length?'<div class="stories">'+all(lang,9)+'</div>':
      '<div class="empty"><div class="dot"></div><h3>'+s.emptyTitle+'</h3><p>'+s.emptyBody+'</p></div>';
    const categoryCards=categories.map((c,i)=>'<a class="topic" href="'+topicPath(c,lang)+'"><span class="topic-no">'+String(i+1).padStart(2,"0")+' / '+escape(topicLabel(c,lang))+'</span><h3>'+escape(c.name[lang])+'</h3><p>'+escape(c.description[lang])+'</p><span class="topic-card-count">'+s.topicCount(byCategory.get(c.id).filter(a=>available(a,lang)).length)+' <span aria-hidden="true">→</span></span></a>').join("");
    const heroTags=s.tags.map((tag,i)=>'<span>0'+(i+1)+' / '+escape(tag)+'</span>').join("");
    return h(s.title,s.lead,lang,uri,switches)+header(lang,switches)+
      '<section class="hero"><div class="shell hero-inner"><p class="kicker">'+s.kicker+'</p><h1>'+s.hero+'</h1><p class="hero-desc">'+s.lead+'</p><div class="hero-actions"><a class="btn gold" href="#latest">'+s.action+'</a><a class="btn outline" target="_blank" rel="noopener noreferrer" href="'+safeUrl(site.facebook)+'">'+s.follow+'</a></div><div class="hero-tags">'+heroTags+'</div></div></section>'+
      '<main id="main" class="shell main">'+imoiBanner(lang)+'<section id="latest" class="latest"><div class="section-head"><div><p class="eyebrow">'+s.newsroom+'</p><h2>'+s.section+'</h2></div><a class="all-link" href="'+uri+'archive/">'+s.all+' →</a></div>'+cards+'</section>'+
      '<section id="coverage" class="coverage"><div class="section-head"><div><p class="eyebrow">'+s.coverageLabel+'</p><h2>'+s.coverage+'</h2></div></div><div class="topics">'+categoryCards+'</div></section>'+
      '<section id="mission" class="mission"><div><p class="eyebrow">'+s.aboutLabel+'</p><h2>'+s.aboutTitle+'</h2><p>'+s.about+'</p></div><div><p class="eyebrow">'+s.principlesLabel+'</p><h2>'+s.principlesTitle+'</h2><p>'+s.principles+'</p></div></section>'+contactSection(lang)+'</main>'+footer(lang);
  }
  function archive(lang) {
    const s=strings[lang], uri=prefix(lang)+"archive/";
    const switches = routeLinks(code=>prefix(code)+"archive/");
    return h(s.archiveTitle,s.archiveLead,lang,uri,switches)+header(lang,switches)+
    '<main id="main" class="shell article-shell"><p class="eyebrow">VERTI / ARCHIVE</p><h1 class="page-title">'+s.archiveTitle+'</h1><p class="page-lead">'+s.archiveLead+'</p>'+
    (byLanguage[lang].length?'<div class="stories">'+all(lang)+'</div>':'<div class="empty"><h2>'+s.emptyTitle+'</h2><p>'+s.emptyBody+'</p></div>')+
    '</main>'+footer(lang);
  }
  function renderTopic(category,lang) {
    const s = strings[lang], uri = topicPath(category,lang), articles = byCategory.get(category.id).filter(article=>available(article,lang));
    const name = category.name[lang], description = category.description[lang];
    const list = articles.length
      ? '<div class="stories">'+articles.map(a=>card(a,lang,"h2")).join("")+'</div>'
      : '<div class="empty"><h2>'+s.topicEmptyTitle+'</h2><p>'+s.topicEmptyBody+'</p></div>';
    const switches = routeLinks(code=>topicPath(category,code));
    return h(name,description,lang,uri,switches)+header(lang,switches)+
      '<main id="main" class="shell article-shell topic-page"><nav class="breadcrumbs" aria-label="'+s.breadcrumb+'"><a href="'+homePath(lang)+'#coverage">'+s.topicReturn+'</a> / <span aria-current="page">'+escape(name)+'</span></nav>'+
      '<p class="eyebrow">'+escape(topicLabel(category,lang))+'</p><h1 class="page-title">'+escape(name)+'</h1><p class="page-lead">'+escape(description)+'</p>'+
      '<p class="topic-list-count">'+s.topicCount(articles.length)+'</p>'+list+
      '<p class="topic-back"><a class="all-link" href="'+prefix(lang)+'archive/">'+s.all+' →</a></p></main>'+footer(lang);
  }
  function renderArticle(a,lang) {
    const s=strings[lang],cat=categories.find(c=>c.id===a.category), uri=articlePath(a,lang);
    const figures=(a.images||[]).map(img=>'<figure><img loading="lazy" src="'+escape(safeUrl(img.src))+'" alt="'+escape(img.alt[lang])+'"><figcaption>'+s.imageCredit+': '+escape(img.credit)+'</figcaption></figure>').join("");
    const paragraphs=(a.body[lang]||[]).map(sec=>'<section class="article-section">'+(sec.heading?'<h2>'+escape(sec.heading)+'</h2>':'')+(sec.paragraphs||[]).map(p=>'<p>'+escape(p)+'</p>').join("")+'</section>').join("");
    const links='<aside class="source"><h2>'+s.source+'</h2><a rel="noopener noreferrer" target="_blank" href="'+safeUrl(a.source.url)+'">'+escape(a.source.name)+' ↗</a>'+
      (a.references||[]).map(r=>'<a rel="noopener noreferrer" target="_blank" href="'+escape(safeUrl(r.url))+'">'+escape(r.label[lang])+' ↗</a>').join("")+
      (a.facebookPost?'<a rel="noopener noreferrer" target="_blank" href="'+safeUrl(a.facebookPost)+'">'+s.fb+' ↗</a>':'')+
      (a.facebookReel?'<a rel="noopener noreferrer" target="_blank" href="'+safeUrl(a.facebookReel)+'">'+s.reel+' ↗</a>':'')+'</aside>';
    const json = JSON.stringify({"@context":"https://schema.org","@type":"NewsArticle",headline:a.title[lang],datePublished:a.date,description:a.summary[lang],mainEntityOfPage:site.origin+uri,isAccessibleForFree:true,author:{"@type":"Organization",name:"VERTI"},publisher:{"@type":"Organization",name:"VERTI"},citation:a.source.url}).replace(/</g,"\\u003c");
    const image = a.images?.[0]?.src;
    const switches = routeLinks(code=>articlePath(a,code),langs.filter(code=>available(a,code)));
    const related = byLanguage[lang].filter(x=>x.slug!==a.slug).slice(0,3);
    return h(a.title[lang], a.summary[lang], lang, uri, switches, "article", image ? new URL(image, site.origin).href : "")+
      header(lang,switches)+
      '<main id="main" class="shell article-shell"><nav class="breadcrumbs" aria-label="'+s.breadcrumb+'"><a href="'+homePath(lang)+'">'+s.home+'</a> / '+escape(cat.name[lang])+'</nav>'+
      '<p class="eyebrow">'+escape(topicLabel(cat,lang))+' / '+s.published+' '+dateOnly(a.date,lang)+'</p><h1 class="page-title">'+escape(a.title[lang])+'</h1><p class="page-lead">'+escape(a.summary[lang])+'</p>'+
      '<div class="article-layout"><article class="article-body">'+figures+paragraphs+'</article>'+links+'</div>'+
      (related.length ? '<div class="read-more"><h2>'+s.related+'</h2><div class="stories">'+related.map(x=>card(x,lang)).join("")+'</div></div>' : '')+'</main>'+
      '<script type="application/ld+json">'+json+'</script>'+footer(lang);
  }
  fs.rmSync(out,{recursive:true,force:true}); fs.mkdirSync(out,{recursive:true});
  fs.copyFileSync(path.join(root,"src/style.css"),path.join(out,"style.css"));
  fs.copyFileSync(path.join(root,"src/favicon.svg"),path.join(out,"favicon.svg"));
  for (const relative of localImages) {
    fs.mkdirSync(path.dirname(path.join(out, relative)), {recursive:true});
    fs.copyFileSync(path.join(root, "src", relative), path.join(out, relative));
  }
  for (const lang of langs) {
    const pre=prefix(lang).slice(1);
    write(pre+"index.html",home(lang));
    write(pre+"archive/index.html",archive(lang));
    for (const category of categories) write(topicPath(category,lang).slice(1)+"index.html",renderTopic(category,lang));
    for (const a of byLanguage[lang]) write(pre+"articles/"+a.slug+"/index.html",renderArticle(a,lang));
  }
  write("vi/index.html",home("vi"));
  const urls=langs.flatMap(lang=>[prefix(lang),prefix(lang)+"archive/",...categories.map(c=>topicPath(c,lang)),...byLanguage[lang].map(a=>articlePath(a,lang))]);
  write("sitemap.xml",'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+urls.map(x=>"<url><loc>"+escape((x === "/" ? "https://verti.vn" : site.origin)+x)+"</loc></url>").join("")+"</urlset>");
  write("robots.txt","User-agent: *\nAllow: /\nSitemap: "+site.origin+"/sitemap.xml\n");
  const rssItems=published.slice(0,30).map(a=>'<item><title>'+escape(a.title.vi)+'</title><link>'+escape(site.origin+articlePath(a,"vi"))+'</link><guid>'+escape(site.origin+articlePath(a,"vi"))+'</guid><pubDate>'+new Date(a.date).toUTCString()+'</pubDate><description>'+escape(a.summary.vi)+'</description></item>').join("");
  write("rss.xml",'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>VERTI</title><link>'+site.origin+'</link><description>Vietnamese and English science, IP and world trade news</description><language>vi</language>'+rssItems+'</channel></rss>');
  if (fs.existsSync(path.join(root,"src/_redirects"))) fs.copyFileSync(path.join(root,"src/_redirects"),path.join(out,"_redirects"));
  write("_headers","/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n");
  console.log("VERTI: "+langs.map(lang=>lang.toUpperCase()+" "+byLanguage[lang].length).join(", ")+" articles; total canonical pages "+urls.length);
}
build();
