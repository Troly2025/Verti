// Only the undecorated homepage has a host-specific default.
export default {
  fetch(request, env) {
    const url = new URL(request.url);
    if ((request.method === "GET" || request.method === "HEAD") &&
        (url.hostname === "verti.ch" || url.hostname === "www.verti.ch") &&
        (url.pathname === "/" || url.pathname === "/index.html")) {
      url.pathname = "/en/";
      return new Response(null, {status: 302, headers: {
        Location: url.toString(),
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
      }});
    }
    return env.ASSETS.fetch(request);
  },
};
