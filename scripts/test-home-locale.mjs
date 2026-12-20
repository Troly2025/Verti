import { strict as assert } from "node:assert";
import worker from "../src/home-locale.mjs";

const assetRequests = [];
const assets = { ASSETS: { fetch(request) {
  assetRequests.push(request);
  return new Response("asset");
}}};
for (const host of ["verti.ch", "www.verti.ch"]) {
  for (const method of ["GET", "HEAD"]) {
    for (const path of ["/", "/index.html"]) {
      const response = await worker.fetch(new Request("https://"+host+path+"?utm_source=test",{method}), assets);
      assert.equal(response.status,302);
      assert.equal(response.headers.get("location"),"https://"+host+"/en/?utm_source=test");
      assert.equal(response.headers.get("cache-control"),"no-store");
    }
  }
}
for (const [host,path] of [
  ["verti.vn","/"], ["www.verti.vn","/"], ["verti.vn","/en/"], ["verti.ch","/vi/"],
  ["verti.ch","/en/articles/article/"], ["verti.ch","/articles/article/"], ["verti.vn","/articles/article/"],
  ["verti.ch","/en/topics/topic/"], ["verti.ch","/style.css"],
]) {
  const req = new Request("https://"+host+path);
  const response = await worker.fetch(req,assets);
  assert.equal(await response.text(),"asset");
  assert.equal(assetRequests.at(-1),req);
}
assert.equal(assetRequests.length,9);
console.log("Verified language defaults, explicit edition links, query preservation and untouched deep links.");
