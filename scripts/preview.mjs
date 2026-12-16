import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import sirv from "sirv";
import { matchHeaders, parseHeadersFile } from "./hosting.mjs";

const port = Number(process.env.ATLAS_PREVIEW_PORT || 4186);
const published = parseHeadersFile(readFileSync("out/_headers", "utf8"));
const serve = sirv("out", { dev: true, etag: true });
const notFound = readFileSync("out/404.html");
const server = createServer((req, res) => {
  let path;
  try {
    path = new URL(req.url, "http://localhost").pathname;
  } catch {
    res.writeHead(400).end();
    return;
  }
  res.setHeader("Cache-Control", "public, max-age=0, must-revalidate");
  for (const [key, value] of Object.entries(matchHeaders(published, path)))
    res.setHeader(key, value);
  serve(req, res, () => {
    // Pages overrides matching cache rules on 404s, including obsolete asset hashes.
    res.writeHead(404, { "Cache-Control": "no-store", "Content-Type": "text/html; charset=utf-8" });
    res.end(notFound);
  });
});
server.listen(port, "127.0.0.1", () => {
  console.log(`Atlas preview at http://127.0.0.1:${server.address().port}`);
});
