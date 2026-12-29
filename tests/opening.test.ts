import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { expect, test } from "vitest";
import { prioritizeOpening } from "../scripts/opening.mjs";

test("the opening reorders only Next's async head scripts, using their exported sizes", ({
  onTestFinished,
}) => {
  const directory = mkdtempSync(join(tmpdir(), "atlas-opening-"));
  onTestFinished(() => rmSync(directory, { recursive: true }));
  const chunks = join(directory, "_next/static/chunks");
  mkdirSync(chunks, { recursive: true });
  const sizes = {
    main: 73000,
    justOver: 16385,
    boundary: 16384,
    helper: 5100,
    runtime: 32000,
    bridge: 32000,
  };
  for (const [name, bytes] of Object.entries(sizes)) {
    writeFileSync(join(chunks, `${name}.js`), " ".repeat(bytes));
  }

  // Body bootstrap, polyfills and preloads keep their existing priority promotion.
  // Only the six async chunks exist on disk, so looking up any other size fails.
  function page(order: string[], promoted = false) {
    const priority = promoted ? ' fetchpriority="high"' : "";
    const script = (name: string, attrs = 'async=""') =>
      `<script${priority} src="/_next/static/chunks/${name}.js" ${attrs}></script>`;
    return [
      "<html><head>",
      `<link rel="preload" as="script" fetchPriority="${promoted ? "high" : "low"}" href="/_next/static/chunks/boot.js"/>`,
      script(order[0]),
      '<meta name="viewport" content="width=device-width"/>',
      script(order[1]),
      script("polyfill", 'noModule=""'),
      script(order[2]),
      '<script src="https://example.org/shared.js" async=""></script>',
      script(order[3]),
      "<script>window.ready = false</script>",
      script(order[4]),
      script("deferred", 'defer=""'),
      script(order[5]),
      "</head><body>",
      script("boot"),
      "</body></html>",
    ].join("\n");
  }
  const original = page(["main", "justOver", "boundary", "helper", "runtime", "bridge"]);
  const expected = page(["helper", "boundary", "main", "runtime", "bridge", "justOver"], true);
  expect(prioritizeOpening(original, {}, directory)).toBe(expected);
});
