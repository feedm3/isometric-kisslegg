import { missing, securityHeaders, versioned } from "./hosting.mjs";

// Cloudflare serves every file of the export without running this Worker, free
// of charge and with the rules in out/_headers. Only a request that matches no
// file arrives here. Answer it with the 404 page and make sure a missing
// content-addressed asset is never stored: _headers does not reach this response.
export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    const page = await env.ASSETS.fetch(request);
    const headers = new Headers(page.headers);
    for (const [name, value] of Object.entries(securityHeaders)) headers.set(name, value);
    headers.set(
      "Cache-Control",
      versioned.some((prefix) => pathname.startsWith(prefix))
        ? missing.headers["Cache-Control"]
        : "public, max-age=0, must-revalidate",
    );
    return new Response(page.body, { status: 404, headers });
  },
};
