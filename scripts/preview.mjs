import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import sirv from "sirv";
import hosting from "../vercel.json" with { type: "json" };
import miss from "./cloudflare-miss.mjs";
import { matchHeaders, parseHeadersFile } from "./hosting.mjs";

// ATLAS_PREVIEW_HOST=cloudflare serves the export the way Cloudflare's static
// assets do: the generated out/_headers on every file and the fallback Worker
// for everything else. The default follows vercel.json.
const host = process.env.ATLAS_PREVIEW_HOST || "vercel";
if (host !== "vercel" && host !== "cloudflare") throw Error(`Unknown preview host: ${host}`);
const port = Number(process.env.ATLAS_PREVIEW_PORT || 4186);
const filesystem = hosting.routes.findIndex((route) => route.handle === "filesystem");
if (filesystem < 0) throw Error("Missing static file routing phase");
const compile = (route) => ({ ...route, pattern: new RegExp(`^(?:${route.src})$`) });
const before = hosting.routes.slice(0, filesystem).map(compile);
const after = hosting.routes.slice(filesystem + 1).map(compile);
const published = host === "cloudflare" && parseHeadersFile(readFileSync("out/_headers", "utf8"));
const serve = sirv("out", { dev: true, etag: true });
const assets = {
  // Cloudflare's "404-page" handling for a path without a file.
  fetch: async () =>
    new Response(readFileSync("out/404.html"), {
      status: 404,
      headers: { "Content-Type": "text/html; charset=utf-8" },
    }),
};
const server = createServer((req, res) => {
  let path;
  try {
    path = new URL(req.url, "http://localhost").pathname;
  } catch {
    res.writeHead(400).end();
    return;
  }
  res.setHeader("Cache-Control", "public, max-age=0, must-revalidate");
  if (published) {
    for (const [key, value] of Object.entries(matchHeaders(published, path)))
      res.setHeader(key, value);
    serve(req, res, async () => {
      const response = await miss.fetch(new Request(new URL(req.url, "http://localhost")), {
        ASSETS: assets,
      });
      // Nothing from _headers reaches a response written by the Worker.
      for (const name of res.getHeaderNames()) res.removeHeader(name);
      res.writeHead(response.status, Object.fromEntries(response.headers));
      res.end(Buffer.from(await response.arrayBuffer()));
    });
    return;
  }
  for (const route of before) {
    if (route.pattern.test(path)) {
      for (const [key, value] of Object.entries(route.headers)) res.setHeader(key, value);
    }
  }
  serve(req, res, () => {
    const missing = after.find((route) => route.pattern.test(path));
    for (const [key, value] of Object.entries(missing?.headers ?? { "Cache-Control": "no-store" }))
      res.setHeader(key, value);
    res.writeHead(missing?.status ?? 404).end();
  });
});
server.listen(port, "127.0.0.1", () => {
  console.log(`Atlas preview at http://127.0.0.1:${server.address().port}`);
});
