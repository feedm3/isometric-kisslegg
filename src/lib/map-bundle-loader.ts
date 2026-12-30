import { fetchMapAsset, isStaticExport, mapAsset } from "./map-asset";
import { bundleMember, bundlePart } from "./map-bundle";
import { checkMapRelease } from "./map-release";

type Pending = { users: number; controller: AbortController; result: Promise<ArrayBuffer> };
const pending = new Map<string, Pending>();

// Each visible member owns a share of the request. Panning away from one
// tile must not interrupt a neighbour that is still on screen.
async function readMember(
  member: NonNullable<ReturnType<typeof bundleMember>>,
  signal?: AbortSignal,
  priority?: RequestPriority,
) {
  signal?.throwIfAborted();
  const { path, slot } = member;
  let entry = pending.get(path);
  if (!entry) {
    const controller = new AbortController();
    const result = fetchMapAsset(path, { signal: controller.signal, priority }).then((response) => {
      if (!response.ok) throw Error(`Missing map bundle: ${path}`);
      return response.arrayBuffer();
    });
    entry = { users: 0, controller, result };
    pending.set(path, entry);
  }
  const active = entry;
  active.users++;
  function release() {
    if (--active.users === 0) {
      pending.delete(path);
      active.controller.abort();
    }
  }
  signal?.addEventListener("abort", release, { once: true });
  try {
    const bytes = await active.result;
    signal?.throwIfAborted();
    return bundlePart(bytes, slot);
  } finally {
    signal?.removeEventListener("abort", release);
    if (!signal?.aborted) release();
  }
}

export function bundledBytes(path: string, signal?: AbortSignal, priority?: RequestPriority) {
  const member = isStaticExport && bundleMember(path);
  if (member) return readMember(member, signal, priority);
}

// Four magnified grid tiles may show different quarters of one WebP.
// Keep one URL and one browser decode until the last tile disappears.
type TileSource = {
  controller: AbortController;
  ready: Promise<string>;
  users: number;
  url?: string;
};
const sources = new Map<string, TileSource>();

function tileSource(path: string, priority: RequestPriority) {
  if (!isStaticExport) return;
  const cached = sources.get(path);
  if (cached) return cached;
  const member = bundleMember(path);
  // Town close-ups can be evicted mid-zoom. Keep the same cancellation
  // boundary for a single WebP as for a pair, including its CSS edge.
  if (!member && !path.startsWith("5/")) return;
  const controller = new AbortController();
  const { signal } = controller;
  const image = member
    ? readMember(member, signal, priority).then((part) => new Blob([part], { type: "image/webp" }))
    : fetchMapAsset(path, { signal, priority }).then((response) => {
        if (!response.ok) throw Error(`Missing map tile: ${path}`);
        return response.blob();
      });
  const source: TileSource = {
    controller,
    users: 0,
    ready: image.then((blob) => {
      signal.throwIfAborted();
      source.url = URL.createObjectURL(blob);
      return source.url;
    }),
  };
  sources.set(path, source);
  return source;
}

const loading = new WeakMap<HTMLImageElement, TileSource>();

export function loadTile(image: HTMLImageElement, path: string) {
  // Unlike <img>, a low-priority fetch stays low after it enters the viewport.
  // Town tiles precede the drag margin. The sparse track overlay can follow.
  const source = tileSource(
    path,
    image.fetchPriority === "high" ? "high" : path.startsWith("network-tracks/") ? "low" : "auto",
  );
  if (!source) {
    image.src = mapAsset(path);
    return;
  }
  image.dataset.tile = path;
  loading.set(image, source);
  source.users++;
  void source.ready.then(
    (url) => {
      if (loading.get(image) === source) image.src = url;
    },
    () => {
      if (loading.get(image) !== source) return;
      if (sources.get(path) === source) sources.delete(path);
      checkMapRelease();
      image.dispatchEvent(new Event("error"));
    },
  );
}

export function unloadTile(image: HTMLImageElement) {
  image.onload = image.onerror = null;
  const source = loading.get(image);
  if (!source) return;
  loading.delete(image);
  if (--source.users) return;
  const path = image.dataset.tile;
  if (path && sources.get(path) === source) sources.delete(path);
  source.controller.abort();
  if (source.url) URL.revokeObjectURL(source.url);
}
