import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, expect, test } from "vitest";
import {
  checkExport,
  exportLimits,
  measureExport,
  protectDocument,
} from "../scripts/export-checks.mjs";
import {
  headersFile,
  matchHeaders,
  parseHeadersFile,
  securityHeaders,
} from "../scripts/hosting.mjs";

const scratch = mkdtempSync(join(tmpdir(), "atlas-hosting-"));
afterAll(() => rmSync(scratch, { recursive: true }));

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

test("Pages headers protect every response and cache only versioned assets for a year", () => {
  const published = parseHeadersFile(headersFile());
  for (const path of paths) {
    const headers = matchHeaders(published, path);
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
  expect(policy?.[1]).not.toMatch(/unsafe-eval|https?:|wss?:|frame-src/);
  expect(policy?.[1]).toContain("connect-src 'self';");
  expect(policy?.[1].match(/sha256-/g)).toHaveLength(1);
  // The declaration precedes the first script it has to govern.
  expect(secured.indexOf("Content-Security-Policy")).toBeLessThan(secured.indexOf("<script"));
  expect(secured.replace(policy?.[0] ?? "", "")).toBe(page);
  expect(() => protectDocument("<html><head><script>x</script></head></html>")).toThrow(
    "charset declaration",
  );
});
