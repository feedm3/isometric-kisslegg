import { afterAll, afterEach, expect, test, vi } from "vitest";
import { packMembers, prepareBundles, selectPairs } from "../scripts/map-bundles.mjs";
import { bundleMember, bundlePart, deliveryGroup } from "../src/lib/map-bundle";
import { bundledBytes, loadTile, unloadTile } from "../src/lib/map-bundle-loader";

const checkRelease = vi.hoisted(() => vi.fn());
vi.mock("../src/lib/map-release", () => ({ checkMapRelease: checkRelease }));
vi.hoisted(() => {
  // The loader fixtures share the first two rows. Other rows have individual URLs.
  vi.stubEnv("NEXT_PUBLIC_MAP_TILE_PAIRS", JSON.stringify({ "5/0": { "0": 1 } }));
  vi.stubEnv("NEXT_PUBLIC_MAP_VERSIONS", JSON.stringify({ "5/0": "0123456789abcdef0123" }));
});
afterAll(() => vi.unstubAllEnvs());
afterEach(() => vi.unstubAllGlobals());

test("small terrain neighbours share a file across signed mask boundaries", () => {
  const cells = [-66, -65, -2, -1, 0, 1, 62, 63, 64].map((row) => `region/3/-3/${row}.webp`);
  const masks = JSON.parse(JSON.stringify(selectPairs(new Set(cells), () => 2048)));
  const members = cells.map((path) => bundleMember(path, masks));
  expect(members.map((member) => member?.slot)).toEqual([0, 1, 0, 1, 0, 1, 0, 1, undefined]);
  expect(members.map((member) => member?.path)).toEqual(
    [-33, -33, -1, -1, 0, 0, 31, 31, undefined].map((i) =>
      i === undefined ? undefined : `region/3/-3/${i}.bundle`,
    ),
  );
  expect(bundleMember("region/3/3/-2.webp", masks)).toBeUndefined();
  expect(bundleMember("inspection-region/5/-3/0.webp", masks)).toBeUndefined();
});

test("a large or unreachable neighbour never rides along with an inspection image", () => {
  const files = new Map([
    ["inspection/4/0.webp", 800],
    ["inspection/4/1.webp", 24000],
    ["inspection/4/2.webp", 1000],
    ["inspection/4/3.webp", 2000],
    ["inspection/4/5.webp", 500],
  ]);
  const masks = selectPairs(new Set(files.keys()), (name: string) => files.get(name));
  expect([...files.keys()].map((name) => bundleMember(name, masks)?.path)).toEqual([
    undefined,
    undefined,
    "inspection/4/1.bundle",
    "inspection/4/1.bundle",
    undefined,
  ]);
  expect(deliveryGroup("inspection/4/1.bundle")).toBe(deliveryGroup("inspection/4/0.webp"));
  expect(deliveryGroup("inspection/4/1.bundle")).not.toBe(deliveryGroup("inspection/12/0.webp"));
  expect(deliveryGroup("region/3/-1/0.webp")).not.toBe(deliveryGroup("region/3/0/0.webp"));
  expect(deliveryGroup("region/3/-1/0.webp")).not.toBe(deliveryGroup("region/2/-1/0.webp"));
});

test("town pairs limit the extra download in either direction and skip missing neighbours", () => {
  const sizes = [14848, 14848, 14850, 3100, 4000, 16100, 1150];
  const tiles = sizes.map((_, row) => `5/28/${row}.webp`);
  const masks = selectPairs(new Set(tiles), (path: string) => sizes[tiles.indexOf(path)]);
  expect(tiles.map((path) => bundleMember(path, masks)?.path)).toEqual([
    "5/28/0.bundle",
    "5/28/0.bundle",
    undefined,
    undefined,
    undefined,
    undefined,
    undefined,
  ]);
});

test("a new town single changes only its own strip version, including any pairs there", () => {
  const small = ["5/28/14.webp", "5/28/15.webp"];
  const other = ["5/32/14.webp", "5/32/15.webp"];
  const large = ["5/30/22.webp", "5/30/23.webp"];
  const before = prepareBundles(new Set([...small, ...other]), 4);
  const after = prepareBundles(new Set([...small, ...other, ...large]), 4);
  expect(small.every((name) => after.members.has(name))).toBe(true);
  expect(large.some((name) => after.members.has(name))).toBe(false);
  expect(deliveryGroup("5/28/7.bundle")).toBe("5/7");
  expect(deliveryGroup(large[1])).toBe("5/7");
  expect(after.versions["5/7"]).toMatch(/^[a-f0-9]{20}$/);
  expect(after.versions["5/7"]).not.toEqual(before.versions["5/7"]);
  expect(after.versions["5/8"]).toEqual(before.versions["5/8"]);
});

test("extending the rail grid changes only the cache key for that level", () => {
  const overview = "network-tracks/2/-14/2.webp";
  const track = "network-tracks/4/-58/11.webp";
  const neighbour = "network-tracks/4/-57/11.webp";
  const before = prepareBundles(new Set([overview, track]), 4).versions;
  const after = prepareBundles(new Set([overview, track, neighbour]), 4).versions;
  const far = deliveryGroup(overview) as string;
  const near = deliveryGroup(track) as string;
  expect(after[far]).toMatch(/^[a-f0-9]{20}$/);
  expect(after[far]).toEqual(before[far]);
  expect(after[near]).not.toEqual(before[near]);
});

test("negative rail coordinates address sparse quadrants without crossing the origin", () => {
  const tiles = ["-2/-2", "-1/-2", "-2/-1", "-1/-1"].map((xy) =>
    bundleMember(`network-tracks/5/${xy}.webp`),
  );
  expect(tiles.map((tile) => tile?.slot)).toEqual([0, 1, 2, 3]);
  expect([...new Set(tiles.map((tile) => tile?.path))]).toEqual(["network-tracks/5/-1/-1.bundle"]);
  const parts: Buffer[] = [];
  parts[1] = Buffer.from([9, 8]);
  parts[3] = Buffer.from([4, 5, 6]);
  const bytes = Uint8Array.from(packMembers(parts)).buffer;
  expect([...bundlePart(bytes, 3)]).toEqual([4, 5, 6]);
  expect(() => bundlePart(bytes, 2)).toThrow();
  expect(() => bundlePart(bytes.slice(0, -1), 1)).toThrow();
});

test("distant town strips and shared tree models have independent cache keys", () => {
  expect(deliveryGroup("5/0/4.bundle")).not.toBe(deliveryGroup("5/10/4.bundle"));
  expect(deliveryGroup("regional-geometry/-1/0.pack")).not.toBe(
    deliveryGroup("regional-geometry/trees.pack"),
  );
  expect(deliveryGroup("cycling-art/1.bundle")).not.toBe("cycling-art");
  expect(bundleMember("regional-geometry/-10/2.pack")).toBeUndefined();
});

const response = () =>
  new Response(Uint8Array.from(packMembers([Buffer.from("north"), Buffer.from("south")])));

test("large town tiles use the same immutable prefix as adjacent bundles", async () => {
  const fetcher = vi.fn(async (path: string) =>
    path.endsWith(".bundle") ? response() : new Response("large town tile"),
  );
  vi.stubGlobal("fetch", fetcher);
  const tile = { dataset: {} } as HTMLImageElement;
  loadTile(tile, "5/0/2.webp");
  await vi.waitFor(() => expect(tile.src).toMatch(/^blob:/));
  expect(await (await originalFetch(tile.src)).text()).toBe("large town tile");
  expect(fetcher).toHaveBeenCalledWith(
    "/_atlas/0123456789abcdef0123/map/5/0/2.webp",
    expect.anything(),
  );
  await bundledBytes("5/0/1.webp");
  expect(fetcher).toHaveBeenCalledWith(
    "/_atlas/0123456789abcdef0123/map/5/0/0.bundle",
    expect.anything(),
  );
  unloadTile(tile);
  await expect(originalFetch(tile.src)).rejects.toThrow();
});

test("cancelling one tile keeps the shared download alive for the other", async () => {
  const request = Promise.withResolvers<Response>();
  const fetcher = vi.fn((_path: string, _init: RequestInit) => request.promise);
  vi.stubGlobal("fetch", fetcher);
  const controller = new AbortController();
  const north = bundledBytes("5/0/0.webp", controller.signal);
  const south = bundledBytes("5/0/1.webp");
  controller.abort();
  expect(fetcher).toHaveBeenCalledTimes(1);
  expect(fetcher.mock.calls[0][1].signal?.aborted).toBe(false);
  request.resolve(response());
  await expect(north).rejects.toMatchObject({ name: "AbortError" });
  expect(new TextDecoder().decode(await south)).toBe("south");
});

test("abandoning a download cancels it and a failed replacement can retry", async () => {
  const fetcher = vi
    .fn((_path: string, _init: RequestInit) => Promise.resolve(response()))
    .mockImplementationOnce(
      (_path, init) =>
        new Promise((_resolve, reject) => {
          init.signal?.addEventListener("abort", () => reject(init.signal?.reason));
        }),
    )
    .mockResolvedValueOnce(new Response(null, { status: 503 }));
  vi.stubGlobal("fetch", fetcher);
  const controller = new AbortController();
  const old = bundledBytes("5/0/0.webp", controller.signal);
  controller.abort();
  const replacement = bundledBytes("5/0/1.webp");
  await expect(old).rejects.toMatchObject({ name: "AbortError" });
  await expect(replacement).rejects.toThrow("Missing map bundle");
  expect(new TextDecoder().decode(await bundledBytes("5/0/0.webp"))).toBe("north");
});

test("magnified subtiles keep the same image URL until the last one unloads", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => response()),
  );
  const tile = () => ({ dataset: {} }) as HTMLImageElement;
  const first = tile();
  const second = tile();
  loadTile(first, "5/0/0.webp");
  loadTile(second, "5/0/0.webp");
  await vi.waitFor(() => expect(first.src).toMatch(/^blob:/));
  expect(second.src).toBe(first.src);
  unloadTile(first);
  expect(await (await originalFetch(second.src)).text()).toBe("north");
  unloadTile(second);
  await expect(originalFetch(second.src)).rejects.toThrow();
});

const originalFetch = globalThis.fetch;

test("failed shared tiles both signal an error and a new view can recover", async () => {
  const fetcher = vi
    .fn(async () => response())
    .mockResolvedValueOnce(new Response(null, { status: 503 }));
  vi.stubGlobal("fetch", fetcher);
  const tile = () => Object.assign(new EventTarget(), { dataset: {} }) as HTMLImageElement;
  const first = tile();
  const second = tile();
  const errors = vi.fn();
  for (const image of [first, second]) {
    image.addEventListener("error", errors);
    loadTile(image, "5/0/0.webp");
  }
  await vi.waitFor(() => expect(errors).toHaveBeenCalledTimes(2));
  expect(checkRelease).toHaveBeenCalled();
  expect(fetcher).toHaveBeenCalledTimes(1);
  const retry = tile();
  loadTile(retry, "5/0/0.webp");
  unloadTile(first);
  unloadTile(second);
  await vi.waitFor(() => expect(retry.src).toMatch(/^blob:/));
  unloadTile(retry);
  expect(fetcher).toHaveBeenCalledTimes(2);
});
