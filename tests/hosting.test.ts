import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, expect, test } from "vitest";
import miss from "../scripts/cloudflare-miss.mjs";
import {
  checkExport,
  exportLimits,
  measureExport,
  protectDocument,
} from "../scripts/export-checks.mjs";
import {
  contentSecurityPolicy,
  headersFile,
  matchHeaders,
  parseHeadersFile,
  securityHeaders,
  vercelRoutes,
} from "../scripts/hosting.mjs";
import vercel from "../vercel.json";

const scratch = mkdtempSync(join(tmpdir(), "atlas-hosting-"));
afterAll(() => rmSync(scratch, { recursive: true }));

// What Vercel sends for an existing file: every route before the filesystem
// phase that matches the whole path contributes, later routes win.
function vercelHeaders(path: string) {
  const headers: Record<string, string> = {};
  for (const route of vercel.routes) {
    if ("handle" in route) break;
    if (!route.src || !new RegExp(`^(?:${route.src})$`).test(path)) continue;
    for (const [name, value] of Object.entries(route.headers ?? {}))
      headers[name.toLowerCase()] = value;
  }
  return headers;
}

const paths = [
  "/",
  "/index.html",
  "/404.html",
  "/atlas-release.json",
  "/favicon.ico",
  "/robots.txt",
  "/sitemap.xml",
  "/third-party-notices.txt",
  "/_atlas/0123456789abcdef0123/map/4/14/7.webp",
  "/_atlas/0123456789abcdef0123/map/road-life/index.json",
  "/_next/static/chunks/0rig1ji8b8zod.css",
  "/_next/static/media/dm-sans-latin-400-normal.0471snlmja818.woff2",
];

test("vercel.json carries exactly the routes generated from the shared hosting rules", () => {
  expect(vercel.routes).toEqual(vercelRoutes());
});

test("the published _headers file gives every path the headers Vercel sends", () => {
  const published = parseHeadersFile(headersFile());
  for (const path of paths) {
    const headers = matchHeaders(published, path);
    expect(headers, path).toEqual(vercelHeaders(path));
    // A comma would mean two rules set the same header: Cloudflare joins them.
    expect(headers["cache-control"] ?? "", path).not.toMatch(/immutable,|revalidate,|, public/);
    for (const [name, value] of Object.entries(securityHeaders))
      expect(headers[name.toLowerCase()], `${name} on ${path}`).toBe(value);
  }
  const cache = (path: string) => matchHeaders(published, path)["cache-control"];
  expect(cache("/")).toBe("public, max-age=0, must-revalidate");
  expect(cache("/atlas-release.json")).toBe("public, max-age=0, must-revalidate");
  expect(cache(paths[8])).toBe("public, max-age=31536000, immutable");
  expect(cache(paths[10])).toBe("public, max-age=31536000, immutable");
  // Unnamed files keep the host default, which revalidates.
  expect(cache("/third-party-notices.txt")).toBeUndefined();
  // Only the versioned directories may ever be immutable.
  expect(cache("/_atlasfoo/x.webp")).toBeUndefined();
  expect(cache("/map/overview.webp")).toBeUndefined();
});

test("the _headers reader follows Cloudflare's joining and detaching rules", () => {
  const rules = parseHeadersFile(
    "# comment\n/*\n  X-A: one\n  Cache-Control: public\n/static/*\n  X-A: two\n  ! Cache-Control\n  Cache-Control: immutable\n",
  );
  expect(matchHeaders(rules, "/static/app.js")).toEqual({
    "x-a": "one, two",
    "cache-control": "immutable",
  });
  expect(matchHeaders(rules, "/page")).toEqual({ "x-a": "one", "cache-control": "public" });
  expect(() => parseHeadersFile("/a/*/b/*\n  X: y\n")).toThrow("More than one splat");
  expect(() => parseHeadersFile("  X: y\n")).toThrow("Header without a path");
});

test("a missing versioned asset is answered by the Cloudflare fallback without being stored", async () => {
  const seen: string[] = [];
  const env = {
    ASSETS: {
      fetch: async (request: Request) => {
        seen.push(new URL(request.url).pathname);
        return new Response("<h1>404</h1>", {
          status: 404,
          headers: { "Content-Type": "text/html", "Cache-Control": "public, max-age=3600" },
        });
      },
    },
  };
  for (const [path, cache] of [
    ["/_atlas/removed/map/station/trains.pack", "no-store"],
    ["/_next/static/chunks/missing.js", "no-store"],
    ["/nowhere", "public, max-age=0, must-revalidate"],
  ]) {
    const response = await miss.fetch(new Request(`https://atlas.example${path}`), env);
    expect(response.status, path).toBe(404);
    expect(response.headers.get("Cache-Control"), path).toBe(cache);
    expect(response.headers.get("Content-Type")).toBe("text/html");
    expect(response.headers.get("X-Content-Type-Options")).toBe("nosniff");
    expect(await response.text()).toBe("<h1>404</h1>");
  }
  expect(seen).toHaveLength(3);
});

test("the export stops before a host's file-count or file-size limit", () => {
  const folder = join(scratch, "export");
  mkdirSync(join(folder, "_atlas", "deep"), { recursive: true });
  writeFileSync(join(folder, "index.html"), "<html></html>");
  writeFileSync(join(folder, "_atlas", "a.webp"), Buffer.alloc(300));
  writeFileSync(join(folder, "_atlas", "deep", "b.webp"), Buffer.alloc(700));
  const totals = measureExport(folder);
  expect(totals).toEqual({
    files: 3,
    bytes: 1013,
    largest: { path: join(folder, "_atlas", "deep", "b.webp"), bytes: 700 },
  });
  expect(checkExport(totals, { files: 3, fileBytes: 700 })).toBe(totals);
  expect(() => checkExport(totals, { files: 2, fileBytes: 700 })).toThrow("The export has 3 files");
  expect(() => checkExport(totals, { files: 3, fileBytes: 699 })).toThrow(/b\.webp has 700 bytes/);
  // The real thresholds leave room below Cloudflare's 20,000 files and 25 MiB.
  expect(exportLimits.files).toBeLessThan(20_000);
  expect(exportLimits.fileBytes).toBeLessThan(25 * 1024 * 1024);
});

test("a document declares a policy that names its own inline scripts and no others", () => {
  const page =
    '<!DOCTYPE html><html><head><meta charSet="utf-8"/><script src="/_next/static/a.js" async=""></script></head>' +
    "<body><script>alert('Hello, world.');</script><script>alert('Hello, world.');</script></body></html>";
  const secured = protectDocument(page);
  const policy = /<meta http-equiv="Content-Security-Policy" content="([^"]+)"\/>/.exec(secured);
  // The published example hash from the CSP specification.
  expect(policy?.[1]).toContain(
    "script-src 'self' 'sha256-qznLcsROx4GACP2dm0UCKCzCG+HiZ1guq6ZZDob/Tng=';",
  );
  expect(policy?.[1]).not.toContain("unsafe-eval");
  expect(policy?.[1].match(/sha256-/g)).toHaveLength(1);
  // The declaration precedes the first script it has to govern.
  expect(secured.indexOf("Content-Security-Policy")).toBeLessThan(secured.indexOf("<script"));
  expect(secured.replace(policy?.[0] ?? "", "")).toBe(page);
  expect(() => protectDocument("<html><head><script>x</script></head></html>")).toThrow(
    "charset declaration",
  );
});

test("only a Vercel preview build admits the Vercel toolbar", () => {
  const page =
    '<!DOCTYPE html><html><head><meta charSet="utf-8"/></head><body><script>alert(1)</script></body></html>';
  const policy = (environment?: string) =>
    /http-equiv="Content-Security-Policy" content="([^"]+)"/.exec(
      protectDocument(page, environment),
    )?.[1] ?? "";
  const strict = policy();
  expect(strict).toBe(contentSecurityPolicy(["bhHHL3z2vDgxUt0W3dWQOrprscmda2Y5pLsLg4GF+pI="]));
  expect(strict).not.toMatch(/vercel|pusher|frame-src|https?:|wss?:/);
  for (const environment of ["production", "development", "Preview", ""])
    expect(policy(environment), environment).toBe(strict);

  const directives = (text: string) =>
    new Map(
      text.split("; ").map((directive) => {
        const [name, ...sources] = directive.split(" ");
        return [name, sources];
      }),
    );
  const preview = directives(policy("preview"));
  const added = new Map<string, string[]>();
  for (const [name, sources] of preview) {
    const before = directives(strict).get(name) ?? [];
    // Every production source survives in place and nothing is dropped.
    expect(sources.slice(0, before.length), name).toEqual(before);
    if (sources.length > before.length) added.set(name, sources.slice(before.length));
  }
  expect([...preview.keys()].slice(0, directives(strict).size)).toEqual([
    ...directives(strict).keys(),
  ]);
  // The toolbar loads a script from vercel.live, frames it and talks to its live channel.
  expect(Object.fromEntries(added)).toEqual({
    "script-src": ["https://vercel.live"],
    "style-src": ["https://vercel.live"],
    "img-src": ["https://vercel.live", "https://vercel.com"],
    "font-src": ["https://vercel.live", "https://assets.vercel.com"],
    "connect-src": ["https://vercel.live", "wss://ws-us3.pusher.com"],
    "frame-src": ["https://vercel.live"],
  });
  // Opening the preview to the toolbar must not open it to inline or evaluated script.
  expect(preview.get("script-src")?.join(" ")).not.toMatch(/unsafe|\*/);
});
