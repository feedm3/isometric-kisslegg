// A 32-bit mask describes 64 rows in one signed column. Only small vertical
// neighbours share a download. Large images stay individually addressable.
export type PairMasks = Record<string, Record<string, number>>;
const publishedPairs: PairMasks = JSON.parse(process.env.NEXT_PUBLIC_MAP_TILE_PAIRS || "{}");

export function surveyPair(path: string) {
  const tile = /^(region\/3|inspection-region\/[56]|inspection)\/(-?\d+)\/(-?\d+)\.webp$/.exec(
    path,
  );
  if (!tile) return;
  const [, level, column, row] = tile;
  const pair = Math.floor(Number(row) / 2);
  return {
    key: `${level}/${Math.floor(pair / 32)}`,
    column,
    bit: 1 << (pair & 31),
    path: `${level}/${column}/${pair}.bundle`,
    slot: Number(row) & 1,
  };
}

// Both the exporter and browser address the original files. Signed grid
// coordinates must round toward minus infinity.
export function bundleMember(path: string, pairs = publishedPairs) {
  const pair = surveyPair(path);
  if (pair && (pairs[pair.key]?.[pair.column] ?? 0) & pair.bit) return pair;
  const tile = /^(5|network-tracks\/5)\/(-?\d+)\/(-?\d+)\.webp$/.exec(path);
  if (tile) {
    const [, folder, column, row] = tile;
    const x = Number(column);
    const y = Number(row);
    // A phone generally sees more rows than columns. Pair vertically and
    // keep the sparse rail layer in small two-by-two patches.
    if (folder === "5") return { path: `5/${x}/${Math.floor(y / 2)}.bundle`, slot: y & 1 };
    return {
      path: `${folder}/${Math.floor(x / 2)}/${Math.floor(y / 2)}.bundle`,
      slot: (x & 1) + 2 * (y & 1),
    };
  }
  const model = /^(concrete-works\/models|cycling-art)\/(\d+)\.rgba\.webp$/.exec(path);
  if (model) {
    const index = Number(model[2]);
    return { path: `${model[1]}/${Math.floor(index / 2)}.bundle`, slot: index % 2 };
  }
}

// Each story and its supporting scenery can be rebaked independently.
export const sceneFolders = ["encounters", "scene-dressing"];

// A patch to one part of town shouldn't expire every other close-up.
export function deliveryGroup(path: string) {
  const parts = path.split("/");
  if (sceneFolders.includes(parts[0])) return `${parts[0]}/${parts[1]}`;
  // The regional overview is a single pyramid. A village or street update
  // only invalidates a strip at the zoom level where its bytes changed.
  if (parts[0] === "region" && Number(parts[1]) <= 1) return "region/overview";
  if (parts[0] === "region" || parts[0] === "inspection-region")
    return `${parts[0]}/${parts[1]}/${Math.floor(Number(parts[2]) / 8)}`;
  if (parts[0] === "inspection") return `inspection/${Math.floor(Number(parts[1]) / 4)}`;
  if (path === "regional-geometry/trees.pack") return path;
  if (parts[0] === "regional-geometry" || (parts[0] === "5" && path.endsWith(".bundle")))
    return `${parts[0]}/${Math.floor(Number(parts[1]) / 4)}`;
  if (parts[0] === "network-tracks") return `${parts[0]}/${parts[1]}`;
  if (path.endsWith(".bundle")) return `${parts.slice(0, -1).join("/")}/models.bundle`;
}

// Four little-endian end offsets, followed by the untouched WebP
// streams. Empty slots keep sparse boundary cells at their usual coordinates.
export function bundlePart(bytes: ArrayBuffer, slot: number) {
  const header = new DataView(bytes, 0, 16);
  const start = slot ? header.getUint32(slot * 4 - 4, true) : 16;
  const end = header.getUint32(slot * 4, true);
  if (
    start < 16 ||
    end <= start ||
    end > bytes.byteLength ||
    header.getUint32(12, true) !== bytes.byteLength
  )
    throw Error("Missing or incomplete map bundle member");
  return new Uint8Array(bytes, start, end - start);
}
