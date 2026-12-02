import { createServer } from "node:http";
import sirv from "sirv";
import hosting from "../vercel.json" with { type: "json" };

const port = Number(process.env.ATLAS_PREVIEW_PORT || 4186);
const filesystem = hosting.routes.findIndex((route) => route.handle === "filesystem");
if (filesystem < 0) throw Error("Missing static file routing phase");
const compile = (route) => ({ ...route, pattern: new RegExp(`^(?:${route.src})$`) });
const before = hosting.routes.slice(0, filesystem).map(compile);
const after = hosting.routes.slice(filesystem + 1).map(compile);
const serve = sirv("out", { dev: true, etag: true });
const server = createServer((req, res) => {
  let path;
  try {
    path = new URL(req.url, "http://localhost").pathname;
  } catch {
    res.writeHead(400).end();
    return;
  }
  res.setHeader("Cache-Control", "public, max-age=0, must-revalidate");
  for (const route of before) {
    if (route.pattern.test(path)) {
      for (const [key, value] of Object.entries(route.headers)) res.setHeader(key, value);
    }
  }
  serve(req, res, () => {
    const missing = after.find((route) => route.pattern.test(path));
    res.writeHead(missing?.status ?? 404, missing?.headers ?? { "Cache-Control": "no-store" }).end();
  });
});
server.listen(port, "127.0.0.1", () => {
  console.log(`Atlas preview at http://127.0.0.1:${server.address().port}`);
});
