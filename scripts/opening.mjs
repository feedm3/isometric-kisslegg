import { statSync } from "node:fs";
import { join } from "node:path";
import atlas from "../src/data/atlas.json" with { type: "json" };
import { homeView } from "../src/lib/home-view.ts";

// Runs before the stylesheet, when the viewport layout is still unknown.
// Only the centre is guaranteed to be visible on every screen.
function preloadCenter(url) {
  if (location.hash || new URLSearchParams(location.search).has("view")) return;
  const link = document.createElement("link");
  link.rel = "preload";
  link.as = "image";
  link.fetchPriority = "high";
  link.href = url;
  document.head.append(link);
}

// On connection-limited clients the small scripts clear slots quickly for the
// centre tile and CSS. Start the largest remaining downloads first so they
// overlap. Only swap Next's identical async slots, leaving other tags in place.
function orderAsyncChunks(head, directory) {
  const slot = /<script src="(\/_next\/static\/chunks\/[\w.~-]+\.js)" async=""><\/script>/g;
  const scripts = Array.from(head.matchAll(slot), ([tag, path]) => ({
    tag,
    bytes: statSync(join(directory, path)).size,
  }));
  const small = 16 * 1024;
  scripts.sort(({ bytes: a }, { bytes: b }) => (a <= small || b <= small ? a - b : b - a));
  let next = 0;
  return head.replace(slot, () => scripts[next++].tag);
}

export function prioritizeOpening(html, versions, directory = "out") {
  const level = Math.round(homeView.zoom);
  const span = 256 * 2 ** (atlas.nativeZoom - level);
  const x = Math.floor(homeView.x / span);
  const y = Math.floor(homeView.y / span);
  const url = `/_atlas/${versions[level]}/map/${level}/${x}/${y}.webp`;
  const preload = `<script>(${preloadCenter})(${JSON.stringify(url)})</script>`;
  // Next emits async scripts and a low-priority bootstrap preload. The map
  // needs all these chunks to accept input. Leave lazy scene imports alone.
  return html
    .replace(/<head>[\s\S]*?<\/head>/, (head) => orderAsyncChunks(head, directory))
    .replace('<link rel="stylesheet"', (link) => preload + link)
    .replaceAll(
      '<script src="/_next/static/chunks/',
      '<script fetchpriority="high" src="/_next/static/chunks/',
    )
    .replace(
      '<link rel="preload" as="script" fetchPriority="low"',
      '<link rel="preload" as="script" fetchPriority="high"',
    );
}
