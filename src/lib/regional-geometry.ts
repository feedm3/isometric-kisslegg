import geometry from "../data/geometry.json";
import { fetchMapAsset } from "./map-asset";
import { surveyGutter } from "./map-tile-source";

// Geometry cells are in native map pixels. The camera always sees the same
// orthographic projection; only the last rasterization depends on zoom/DPR.
const cellSize = geometry.span;
const lightSide = 33;
const treeless = new Set(geometry.treeless);
type Surface = [string, number, string | Path2D, number?];
type Face = [number[], number[], number[], number, number, number];
type Crown = [number, number, number, number, number, number, number];
type Elevations = [number, number, string];
// Compact cells append path units per native pixel and difference both grids.
type Pack = [Surface[], string, string, Face[], Crown[], Elevations, number?];
type TreeFace = [number[], number[], number[]];
type MeshRange = { first: number; count: number };
type TileMesh = { vertices: Float32Array; faces?: MeshRange; trees?: MeshRange };
type TileLookup = (left: number, top: number, span: number) => TileMesh | undefined;
type Cell = {
  paths: Surface[];
  pathUnits: number;
  shadows: Path2D;
  illumination: Uint8Array;
  light: HTMLCanvasElement;
  dark: HTMLCanvasElement;
  mesh: TileLookup;
  ground: { offset: number; range: number; values: Uint8Array<ArrayBuffer> };
};

async function unpack<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetchMapAsset(`regional-geometry/${path}.pack`, { signal });
  if (!response.ok || !response.body) throw Error(`Missing geometry cell ${path}`);
  return new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).json();
}

// Word counts in a single cell buffer. Solid faces carry xyz, u, three
// material parameters and RGB. Tree vertices need only xyz and RGB.
// Use byte offsets for colour so the packing is independent of byte order.
const faceStride = 8;
const treeStride = 4;
const wordSize = Float32Array.BYTES_PER_ELEMENT;

function paint(bytes: Uint8ClampedArray, slot: number, color: number[]) {
  const offset = slot * wordSize;
  bytes[offset] = color[0];
  bytes[offset + 1] = color[1];
  bytes[offset + 2] = color[2];
}

// Each nibble holds an inclusive tile coordinate in the 16 × 16 finest grid.
// Older packs omit this hint and always draw.
export function touchesTile(bounds: number, x: number, y: number, span: number) {
  const step = cellSize / 16;
  return (
    (bounds & 15) * step < x + span &&
    ((bounds >> 4) & 15) * step < y + span &&
    ((bounds >> 8) & 15) * step >= x &&
    (bounds >> 12) * step >= y
  );
}

// A 512px cell covers 16 × 16 finest tiles. Keep just the first and last
// relevant triangle per tile (eight bytes per populated stream). A contiguous draw
// preserves the source order for overlapping faces at equal depth.
export function meshIndex(
  vertices: Float32Array,
  vertexStride = faceStride,
  firstVertex = 0,
  originX = 0,
  originY = 0,
  size = cellSize,
) {
  const step = cellSize / 16;
  const columns = size / step;
  const ranges = new Uint32Array(columns * columns * 2);
  // Cover the whole projected triangle with a pixel of slack at seams.
  const low = (a: number, b: number, c: number, offset: number) =>
    Math.max(0, Math.floor((Math.min(vertices[a], vertices[b], vertices[c]) - offset - 1) / step));
  const high = (a: number, b: number, c: number, offset: number) =>
    Math.min(
      columns - 1,
      Math.floor((Math.max(vertices[a], vertices[b], vertices[c]) - offset + 1) / step),
    );
  for (let a = 0; a < vertices.length; a += vertexStride * 3) {
    const b = a + vertexStride;
    const c = b + vertexStride;
    const left = low(a, b, c, originX);
    const top = low(a + 1, b + 1, c + 1, originY);
    const right = high(a, b, c, originX);
    const bottom = high(a + 1, b + 1, c + 1, originY);
    for (let y = top; y <= bottom; y++) {
      for (let x = left; x <= right; x++) {
        const i = (y * columns + x) * 2;
        if (!ranges[i + 1]) ranges[i] = a / vertexStride;
        ranges[i + 1] = a / vertexStride + 3;
      }
    }
  }
  // Zoom 4 and 5 tiles cover several complete rows and columns.
  return (left: number, top: number, span: number) => {
    let first = Infinity;
    let end = 0;
    for (let y = (top - originY) / step; y < (top - originY + span) / step; y++) {
      for (let x = (left - originX) / step; x < (left - originX + span) / step; x++) {
        const i = (y * columns + x) * 2;
        if (!ranges[i + 1]) continue;
        first = Math.min(first, ranges[i]);
        end = Math.max(end, ranges[i + 1]);
      }
    }
    return end ? { first: firstVertex + first, count: end - first } : undefined;
  };
}

// Each instance scales one shared tree model to its observed crown dimensions.
function writeTrees(vertices: Float32Array, trees: Crown[], models: TreeFace[][]) {
  const bytes = new Uint8ClampedArray(vertices.buffer, vertices.byteOffset, vertices.byteLength);
  let start = 0;
  const [a, b, c, d, metresToPixels] = geometry.camera;
  for (const [px, py, base, height, radiusX, radiusY, variant] of trees) {
    for (const [points, indices, color] of models[variant]) {
      for (const id of indices) {
        const x = points[id * 3] * radiusX;
        const y = points[id * 3 + 1] * radiusY;
        const z = points[id * 3 + 2] * height;
        vertices[start] = px + metresToPixels * (a * x - b * y);
        vertices[start + 1] = py - metresToPixels * (c * (b * x + a * y) + d * z);
        vertices[start + 2] = base + z;
        paint(bytes, start + 3, color);
        start += treeStride;
      }
    }
  }
}

export function decodeSurveyGrid(data: string, differenced: boolean) {
  const raw = atob(data);
  const grid = new Uint8Array(raw.length);
  // The byte store wraps negative and positive differences modulo 256.
  for (let i = 0; i < raw.length; i++) {
    grid[i] = raw.charCodeAt(i) + (differenced && i ? grid[i - 1] : 0);
  }
  return grid;
}

// Canvas magnifies the whole grid, including its outer samples, to the
// cell. Keep two extra source pixels on each side for interpolation at
// fractional device scales. Black is neutral for both blend operations.
export function tileLighting(grid: Uint8Array, x: number, y: number, span: number) {
  const scale = lightSide / cellSize;
  const left = Math.max(0, Math.floor(x * scale) - 2);
  const top = Math.max(0, Math.floor(y * scale) - 2);
  const right = Math.min(lightSide, Math.ceil((x + span) * scale) + 2);
  const bottom = Math.min(lightSide, Math.ceil((y + span) * scale) + 2);
  let light = false;
  let dark = false;
  for (let row = top; row < bottom; row++) {
    for (let col = left; col < right; col++) {
      const sample = grid[row * lightSide + col];
      light ||= sample > 128;
      dark ||= sample < 128;
      if (light && dark) return { light, dark };
    }
  }
  return { light, dark };
}

function buildMesh(
  faces: Face[],
  trees: Crown[],
  models: TreeFace[][],
  treeSizes: number[],
  x: number,
  y: number,
  size: number,
): TileLookup {
  const faceVertices = faces.reduce((total, [, indices]) => total + indices.length, 0);
  const crownVertices = trees.reduce((total, tree) => total + treeSizes[tree[6]], 0);
  const split = faceVertices * faceStride;
  const vertices = new Float32Array(split + crownVertices * treeStride);
  const bytes = new Uint8ClampedArray(vertices.buffer);
  let cursor = 0;
  for (const [points, indices, color, kind, base, phase] of faces) {
    for (const id of indices) {
      const start = id * 4;
      vertices[cursor] = points[start];
      vertices[cursor + 1] = points[start + 1];
      vertices[cursor + 2] = points[start + 2];
      vertices[cursor + 3] = points[start + 3];
      vertices[cursor + 4] = kind;
      // Roof inlays use the same material slot as an interpolated row count.
      vertices[cursor + 5] = kind >= 19 && kind <= 21 && id < 2 ? 0 : base;
      vertices[cursor + 6] = phase;
      paint(bytes, cursor + 7, color);
      cursor += faceStride;
    }
  }
  const crowns = vertices.subarray(split);
  writeTrees(crowns, trees, models);
  // A tree draw starts after the face records, in units of tree vertices.
  // Culling the two ranges separately skips the rest of the buildings
  // when the same tile also contains a tree.
  const buildings = split
    ? meshIndex(vertices.subarray(0, split), faceStride, 0, x, y, size)
    : undefined;
  const canopy = crowns.length
    ? meshIndex(crowns, treeStride, split / treeStride, x, y, size)
    : undefined;
  return (left, top, span) => {
    const faces = buildings?.(left, top, span);
    const trees = canopy?.(left, top, span);
    return faces || trees ? { vertices, faces, trees } : undefined;
  };
}

// At close zoom a phone may only see a few of the cell's 256 tiles.
// Expand vertices on first use, in blocks aligned to the largest mesh tile.
// Keep the original survey order within each block, including shared edges.
export function cellMesh(faces: Face[], trees: Crown[], models: TreeFace[][]): TileLookup {
  const treeSizes = models.map((model) =>
    model.reduce((total, [, indices]) => total + indices.length, 0),
  );
  const words =
    faces.reduce((n, face) => n + face[1].length * faceStride, 0) +
    trees.reduce((n, tree) => n + treeSizes[tree[6]] * treeStride, 0);
  if (words * wordSize < 64 * 1024)
    return buildMesh(faces, trees, models, treeSizes, 0, 0, cellSize);
  const columns = 4;
  const size = cellSize / columns;
  type Block = { faces: Face[]; trees: Crown[] };
  const pending: (Block | undefined)[] = [];
  const ready: TileLookup[] = [];
  function cover(
    left: number,
    top: number,
    right: number,
    bottom: number,
    add: (block: Block) => void,
  ) {
    const first = (value: number) => Math.max(0, Math.floor((Math.fround(value) - 1) / size));
    const last = (value: number) =>
      Math.min(columns - 1, Math.floor((Math.fround(value) + 1) / size));
    for (let y = first(top); y <= last(bottom); y++) {
      for (let x = first(left); x <= last(right); x++) {
        const index = y * columns + x;
        pending[index] ??= { faces: [], trees: [] };
        add(pending[index]);
      }
    }
  }
  for (const face of faces) {
    const [points] = face;
    let left = Infinity,
      top = Infinity,
      right = -Infinity,
      bottom = -Infinity;
    for (let i = 0; i < points.length; i += 4) {
      left = Math.min(left, points[i]);
      top = Math.min(top, points[i + 1]);
      right = Math.max(right, points[i]);
      bottom = Math.max(bottom, points[i + 1]);
    }
    cover(left, top, right, bottom, (block) => block.faces.push(face));
  }
  const [a, b, c, d, scale] = geometry.camera;
  for (const tree of trees) {
    // Every template fits [-1, 1] on both horizontal axes and [0, 1] in height.
    const [x, y, , height, rx, ry] = tree;
    const dx = scale * (a * rx + b * ry);
    const dy = scale * c * (b * rx + a * ry);
    cover(x - dx, y - dy - scale * d * height, x + dx, y + dy, (block) => block.trees.push(tree));
  }
  return (left, top, span) => {
    const x = Math.floor(left / size);
    const y = Math.floor(top / size);
    const i = y * columns + x;
    const block = pending[i];
    if (block) {
      ready[i] = buildMesh(block.faces, block.trees, models, treeSizes, x * size, y * size, size);
      pending[i] = undefined;
    }
    return ready[i]?.(left, top, span);
  };
}

function decodeCell(
  [paths, shadows, light, faces, trees, [offset, range, values], pathUnits = 1]: Pack,
  models: TreeFace[][],
): Cell {
  // The regional rasterizer adds a signed terrain illumination value per RGB
  // channel. Two tiny interpolated grayscale images reproduce that operation.
  const differenced = pathUnits !== 1;
  const illumination = decodeSurveyGrid(light, differenced);
  function lighting(sign: number) {
    const shade = document.createElement("canvas");
    shade.width = shade.height = lightSide;
    const ctx = shade.getContext("2d");
    if (!ctx) throw Error("Missing canvas");
    const data = ctx.createImageData(lightSide, lightSide);
    for (let i = 0; i < illumination.length; i++) {
      const delta = Math.max(0, sign * (illumination[i] - 128));
      const j = i * 4;
      data.data[j] = data.data[j + 1] = data.data[j + 2] = delta;
      data.data[j + 3] = 255;
    }
    ctx.putImageData(data, 0, 0);
    return shade;
  }
  return {
    paths,
    pathUnits,
    shadows: new Path2D(shadows),
    illumination,
    light: lighting(1),
    dark: lighting(-1),
    mesh: cellMesh(faces, trees, models),
    ground: { offset, range, values: decodeSurveyGrid(values, differenced) },
  };
}

const vertexSource = `
attribute vec4 point;
attribute vec3 material;
attribute vec3 color;
uniform vec4 view;
varying highp vec2 parameters;
varying highp vec3 style;
varying highp vec3 rgb;
varying highp vec2 groundUv;
void main() {
  vec2 p = (point.xy - view.xy) / view.z;
  gl_Position = vec4(p.x*2.0-1.0,1.0-p.y*2.0,-point.z/512.0,1.0);
  // Coplanar ink wins over centimetre rounding of the supporting plane.
  if (material.x >= 19.0 && material.x <= 21.0) gl_Position.z -= 0.02 / 512.0;
  groundUv=(point.xy * (32.0 / ${cellSize.toFixed(1)}) + 0.5) / 33.0;
  parameters = point.zw; style = material; rgb = color / 255.0;
}`;
const fragmentSource = `
precision highp float;
varying vec2 parameters;
varying vec3 style;
varying vec3 rgb;
varying vec2 groundUv;
uniform sampler2D elevation;
uniform vec2 groundRange;
uniform vec4 view;

// Match scripts/map/facades.py. The low four bits select the material. The
// other bits count roof courses, storeys and fittings, or encode wall height.
// Gable roles 3 and 4 count 5 cm steps from the shared eave to the ridge.
float inlayTone(float kind, float u, float v, float span) {
  if (kind == 21.0) {
    float r = length(2.0 * vec2(u, v) - 1.0);
    if (r > 1.0) discard;
    float rim = (1.0 - r) * span;
    if (rim < 0.18) return 1.36;
    if (rim < 0.31) return 0.58;
    if (span < 3.2 && r < 0.22) return r < 0.16 ? 0.62 : 1.26;
    return 0.81 + 0.17 * u + 0.08 * v;
  }
  u *= span;
  float x = fract(u), y = fract(v);
  float edge = min(min(x, 1.0 - x), min(y, 1.0 - y));
  if (kind == 19.0) {
    // At village zoom the seam is narrower than one sample. Blend its
    // coverage to avoid dotted lines, including on single-density screens.
    float line = clamp(0.5 + (0.024 - edge) * view.w, 0.0, min(1.0, 0.048 * view.w));
    return mix(y < 0.17 ? 1.13 : 1.0, 1.72, line);
  }
  if (edge < 0.065) return 0.63;
  return y < 0.63 ? 1.17 : 0.95;
}

float roofTone(float role, float rows, float u, float z, float span) {
  if (role == 2.0) {
    float edge = min(u, span - u);
    if (edge < 0.16) return 1.09;
    if (edge < 0.31) return 0.77;
    float seam = mod(u, 1.54);
    return seam < 0.09 ? 0.91 : (seam < 0.18 ? 1.035 : 1.0);
  }
  float row = z * rows / span;
  if (row < 0.23) return 0.66;
  if (row > rows - 0.27) return 1.13;
  if (role == 1.0) {
    float seam = mod(u, 0.84);
    return seam < 0.085 ? 0.88 : (seam < 0.17 ? 1.06 : 1.0);
  }
  if (fract(row) < 0.16) return 0.925;
  float joint = mod(u + floor(row) * 0.32, 0.64);
  return joint < 0.095 ? 0.95 : (joint < 0.22 ? 1.035 : 1.0);
}

vec3 house(float n, bool entrance, float u, float z, float width) {
  bool boxes = n >= 64.0;
  bool shutters = mod(n, 64.0) >= 32.0;
  float levels = mod(n, 32.0);
  float count = max(1.0, floor(width / 3.25 + 0.5));
  float pitch = width / count;
  float bay = floor(u / pitch);
  float x = u - pitch * (bay + 0.5);
  float side = abs(x);
  if (entrance && bay == floor(count * 0.5) && z < 2.51) {
    if (side < 0.78) {
      if (side > 0.63 || z > 2.28) return vec3(0.78);
      if (z < 0.13 || side > 0.55) return vec3(0.44);
      if (side < 0.44 && z > 1.28 && z < 2.02)
        return z < 1.83 ? vec3(0.28, 0.43, 0.52) : vec3(0.42, 0.56, 0.65);
      if (x > 0.24 && x < 0.5 && z > 1.01 && z < 1.12) return vec3(1.04, 0.87, 0.48);
      if (side < 0.42 && z > 0.28 && z < 0.96) return vec3(0.49, 0.40, 0.32);
      return vec3(0.63, 0.52, 0.43);
    }
    return vec3(z < 0.48 ? 0.82 : 1.0);
  }
  if (z < 0.48) return vec3(0.82);
  float level = mod(z, 3.0);
  if (z >= levels * 3.0 || level < 0.58 || level > 2.51) return vec3(1.0);
  if (boxes && side < 0.74 && level > 0.62 && level < 1.13) {
    if (level < 0.84) return vec3(0.73, 0.43, 0.28);
    float sprig = mod(x + 0.74, 0.36);
    if (abs(sprig - 0.18) + abs(level - 1.01) < 0.14) return vec3(0.95, 0.34, 0.32);
    if (level < 0.97) return vec3(0.36, 0.53, 0.27);
  }
  if (side >= 0.82) {
    if (shutters && pitch >= 2.95 && side < 1.32 && level > 1.0 && level < 2.4) {
      if (side > 0.9 && side < 1.24 && mod(level, 0.23) < 0.06) return vec3(0.32, 0.48, 0.42);
      return vec3(0.40, 0.59, 0.52);
    }
    if (side < 0.91 && level > 0.86 && level < 2.5) return vec3(0.89);
    return vec3(1.0);
  }
  if (level <= 0.86) return vec3(1.0);
  if (level >= 2.42) return vec3(0.86);
  if (level < 0.97) return vec3(1.13);
  if (side < 0.055) return vec3(0.95);
  if (x < -0.65 || level > 2.25) return vec3(0.38);
  if (x > 0.68 || level < 1.08) return vec3(0.78);
  if (level > 1.91) return level < 2.0 ? vec3(0.90) : vec3(0.50, 0.63, 0.72);
  return x < 0.0 ? vec3(0.4182, 0.51, 0.5916) : vec3(0.451, 0.55, 0.638);
}

vec3 hall(float n, bool entrance, float u, float z, float width) {
  float gate = min(width * 0.36, 2.1);
  float side = abs(u - width * 0.5);
  float eave = n * 0.5;
  float high = min(eave - 0.18, 4.0);
  if (entrance && side < gate && z < high) {
    if (z > high - 0.15 || side > gate - 0.12 || z < 0.15) return vec3(0.44);
    if (z > 1.55 && z < 1.96 && side < gate - 0.33 && mod(side, 0.85) > 0.12)
      return vec3(0.32, 0.45, 0.55);
    return vec3(mod(z, 0.52) < 0.06 ? 0.56 : 0.73);
  }
  if (z < 0.44) return vec3(0.78);
  if (eave - z > 0.0 && eave - z < 0.19) return vec3(0.67);
  if (n >= 8.0 && u > 0.65 && u < width - 0.65 && eave - z > 0.55 && eave - z < 1.6
      && (!entrance || side > gate + 0.18 || eave >= 6.0)) {
    if (mod(u, 1.3) < 0.11 || eave - z > 1.49) return vec3(0.9);
    return vec3(0.43, 0.55, 0.63);
  }
  if (width > 9.0 && side > gate && mod(u, 6.0) < 0.16) return vec3(0.87);
  return vec3(mod(u, 0.62) < 0.075 ? 0.94 : 1.0);
}

vec3 attic(bool timber, float rise, float u, float z, float width) {
  float side = abs(u - width * 0.5);
  float below = rise * (1.0 - 2.0 * side / width) - z;
  if (below < 0.13) return vec3(0.55);
  if (below < 0.28) return vec3(timber ? 0.78 : 0.86);
  if (timber) {
    if (z < 0.12) return vec3(0.70);
    if (side < min(width * 0.14, 1.26) && z > 0.42 && z < min(1.43, rise * 0.52)) {
      if (side < 0.07 || z < 0.52) return vec3(0.72);
      return vec3(mod(side, 0.27) < 0.16 ? 0.46 : 0.78);
    }
    return vec3(mod(u, 0.38) < 0.06 ? 0.78 : 0.95);
  }
  float centre = 0.43 * rise;
  float v = abs(z - centre);
  if (rise < 2.575 || width < 5.295) {
    float radius = length(vec2(side, v));
    if (radius < 0.22) return vec3(0.33, 0.41, 0.42);
    return vec3(radius < 0.34 ? 0.81 : 1.0);
  }
  if (width > 10.205 && rise > 3.175) side = abs(side - 1.0);
  if (side < 0.57 && centre - z > 0.57 && centre - z < 0.68) return vec3(0.70);
  if (side < 0.49 && v < 0.57) {
    if (side > 0.385 || v > 0.49) return vec3(0.86);
    if (side < 0.04 || abs(z - centre - 0.18) < 0.04) return vec3(0.91);
    return z > centre - 0.33 ? vec3(0.36, 0.49, 0.59) : vec3(0.29, 0.39, 0.45);
  }
  return vec3(1.0);
}

vec3 facadeTint(float kind, float u, float z, float width) {
  float n = floor(kind / 16.0);
  float role = kind - n * 16.0;
  if (role <= 2.0) return vec3(roofTone(role, n, u, z, width));
  if (role == 3.0 || role == 4.0) return attic(role == 4.0, n * 0.05, u, z, width);
  if (role == 6.0 || role == 7.0) return house(n, role == 7.0, u, z, width);
  if (role == 9.0 || role == 11.0) {
    float gate = min(width * 0.39, role == 9.0 ? 2.05 : 1.48);
    float side = abs(u - width * 0.5);
    float height = mod(n, 16.0) * 0.5;
    if (side < gate + 0.14 && z < height + 0.14) {
      if (side > gate || z > height) return vec3(0.54);
      if (side < 0.055 || z > height - 0.15 || z < 0.12) return vec3(0.42);
      if (side < 0.28 && z > 0.93 && z < 1.07) return vec3(0.34);
      if (role == 11.0) {
        if (height > 2.2 && z > 1.4 && z < 1.67 && side > 0.14 && side < gate - 0.18)
          return vec3(0.39, 0.51, 0.60);
        return vec3(mod(z, 0.43) < 0.07 ? 0.63 : 0.79);
      }
      if (abs(side - gate * z / height) < 0.09 || z < 0.27) return vec3(0.86);
      return vec3(mod(side, 0.4) < 0.05 ? 0.54 : 0.64);
    }
  }
  if (role == 14.0 || role == 15.0) return hall(n, role == 15.0, u, z, width);
  if (role == 12.0) return vec3(mod(z, 1.35) < 0.095 ? 0.80 : 1.0);
  if (role == 13.0) {
    float pitch = width / max(1.0, floor(width / 3.5 + 0.5));
    return vec3(mod(u + 0.14, pitch) < 0.28 ? 1.0 : 0.58);
  }
  if (z < 0.44) return vec3(0.78);
  if (role == 8.0 || role == 9.0) {
    float vent = (n - 16.0) * 0.5;
    if (n >= 16.0 && z > vent + 0.31 && z < vent + 0.94 && u > 0.7 && u < width - 0.7
        && mod(u, 2.6) > 0.48 && mod(u, 2.6) < 1.88)
      return vec3(mod(u, 0.26) < 0.065 ? 0.73 : 0.45);
    if (width > 8.0 && mod(u, 4.0) < 0.19) return vec3(0.77);
    return vec3(mod(u, 0.52) < 0.07 ? 0.86 : 1.0);
  }
  return vec3(1.0);
}

void main() {
  float z=parameters.x, u=parameters.y, relative=z-style.y, tone=1.0;
  if (z < groundRange.x + texture2D(elevation, groundUv).r*groundRange.y - 0.05) discard;
  float kind = floor(style.x + 0.5);
  vec3 colour = rgb;
  if (kind >= 19.0 && kind <= 21.0) {
    tone = inlayTone(kind, u, style.y, style.z);
  } else if (kind >= 5.0) {
    colour *= facadeTint(kind, u, relative, max(style.z, 0.01));
  } else if (kind==1.0) {
    float level=mod(relative,3.0), bay=mod(u,3.25);
    if(relative>1.0 && level>0.9 && level<2.35 && bay>0.65 && bay<1.95)
      tone=bay<1.72 && level>1.02?0.49:0.74;
    else if(relative<0.7) tone=0.84;
  } else if (kind==2.0 && mod(u+float(int(z*2.0))*0.4,1.3)<0.19) tone=0.95;
  gl_FragColor=vec4(colour*tone,1.0);
}`;

// A single scratch context paints a tile once. Each retained tile owns only a
// flat canvas; panning and scene animation do not redraw stationary geometry.
function createPainter() {
  const options: WebGLContextAttributes = {
    antialias: true,
    alpha: true,
    depth: true,
    preserveDrawingBuffer: false,
  };
  // A driver may expose WebGL 2 but fail to link the survey shader.
  // A canvas cannot switch context types once the first one was granted.
  for (const kind of ["webgl2", "webgl"] as const) {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 1;
    const gl =
      kind === "webgl2"
        ? canvas.getContext("webgl2", options)
        : canvas.getContext("webgl", options);
    if (!gl) continue;
    try {
      return configurePainter(canvas, gl);
    } catch (error) {
      releaseContext(gl);
      if (kind === "webgl") throw error;
    }
  }
  throw Error("WebGL unavailable");
}

function releaseContext(gl: WebGLRenderingContext | WebGL2RenderingContext) {
  if (!gl.isContextLost()) gl.getExtension("WEBGL_lose_context")?.loseContext();
  gl.canvas.width = gl.canvas.height = 0;
}

function configurePainter(
  canvas: HTMLCanvasElement,
  gl: WebGLRenderingContext | WebGL2RenderingContext,
) {
  const gl2 = "fenceSync" in gl ? gl : undefined;
  const program = gl.createProgram();
  if (!program) throw Error("WebGL unavailable");
  for (const [type, source] of [
    [gl.VERTEX_SHADER, vertexSource],
    [gl.FRAGMENT_SHADER, fragmentSource],
  ] as const) {
    const shader = gl.createShader(type);
    if (!shader) throw Error("WebGL unavailable");
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  // Keep attribute zero enabled even on tree-only draws.
  gl.bindAttribLocation(program, 0, "point");
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error("Survey shader unavailable");
  // biome-ignore lint/correctness/useHookAtTopLevel: WebGL program binding.
  gl.useProgram(program);
  const point = gl.getAttribLocation(program, "point");
  const material = gl.getAttribLocation(program, "material");
  const color = gl.getAttribLocation(program, "color");
  gl.enableVertexAttribArray(point);
  gl.enableVertexAttribArray(color);
  let activeStride = 0;
  function layout(stride: number) {
    if (activeStride === stride) return;
    const tree = stride === treeStride;
    const bytes = stride * wordSize;
    // The disabled material attribute defaults to (0,0,0), the untextured
    // surface. Its unused fourth point coordinate has no effect on a tree.
    if (tree) gl.disableVertexAttribArray(material);
    else {
      gl.enableVertexAttribArray(material);
      gl.vertexAttribPointer(material, 3, gl.FLOAT, false, bytes, 4 * wordSize);
    }
    gl.vertexAttribPointer(point, tree ? 3 : 4, gl.FLOAT, false, bytes, 0);
    // Read a full aligned word. The shader consumes only its RGB bytes.
    gl.vertexAttribPointer(color, 4, gl.UNSIGNED_BYTE, false, bytes, bytes - wordSize);
    activeStride = stride;
  }
  gl.enable(gl.DEPTH_TEST);
  gl.depthFunc(gl.LEQUAL);
  const view = gl.getUniformLocation(program, "view");
  // Nearest-first tile delivery can alternate between four blocks at a
  // junction. Rebind the existing buffers instead of uploading on every turn.
  const buffers = new Map<Float32Array, WebGLBuffer>();
  let previous: Float32Array | undefined;
  function bind(vertices: Float32Array) {
    if (vertices === previous) return;
    let buffer = buffers.get(vertices);
    if (buffer) {
      buffers.delete(vertices);
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    } else {
      if (buffers.size === 4) {
        const oldest = buffers.keys().next().value as Float32Array;
        buffer = buffers.get(oldest);
        buffers.delete(oldest);
      }
      buffer ??= gl.createBuffer() ?? undefined;
      if (!buffer) throw Error("Missing geometry buffer");
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);
    }
    buffers.set(vertices, buffer);
    previous = vertices;
    // Attribute pointers capture the array buffer bound at setup time.
    activeStride = 0;
  }
  let previousGround: Cell["ground"] | undefined;
  const texture = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, texture);
  for (const param of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T])
    gl.texParameteri(gl.TEXTURE_2D, param, gl.CLAMP_TO_EDGE);
  for (const param of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER])
    gl.texParameteri(gl.TEXTURE_2D, param, gl.LINEAR);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  const groundRange = gl.getUniformLocation(program, "groundRange");
  // Prepare both vertex layouts and resolve one pixel while the first
  // survey cell is in flight. The tiny scratch upload is evicted first.
  const split = 3 * faceStride;
  const triangles = new Float32Array(split + 3 * treeStride);
  triangles[faceStride] = triangles[2 * faceStride + 1] = 2;
  triangles[split + treeStride] = triangles[split + 2 * treeStride + 1] = 2;
  bind(triangles);
  layout(faceStride);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, 1, 1, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, null);
  gl.uniform4f(view, 0, 0, 1, 1);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  layout(treeStride);
  gl.drawArrays(gl.TRIANGLES, split / treeStride, 3);
  gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 0, 0, 1, 1);
  const fence = gl2?.fenceSync(gl2.SYNC_GPU_COMMANDS_COMPLETE, 0);
  gl.flush();
  // The first synchronous canvas copy can wait hundreds of ms for the GPU.
  // Poll once per frame with a zero timeout. WebGL 1, lost contexts and
  // drivers that never signal can all use the regular synchronous draw.
  let preparing: Promise<void> | undefined;
  let finish: (() => void) | undefined;
  if (gl2 && fence) {
    preparing = new Promise((resolve) => {
      const done = () => {
        cancelAnimationFrame(frame);
        window.clearTimeout(timer);
        if (!gl2.isContextLost()) gl2.deleteSync(fence);
        preparing = finish = undefined;
        resolve();
      };
      const check = () => {
        if (!gl2.isContextLost() && gl2.clientWaitSync(fence, 0, 0) === gl2.TIMEOUT_EXPIRED)
          frame = requestAnimationFrame(check);
        else done();
      };
      let frame = requestAnimationFrame(check);
      const timer = window.setTimeout(done, 600);
      finish = done;
    });
  }
  const draw = (cell: Cell, range: TileMesh, x: number, y: number, span: number, side: number) => {
    const { vertices } = range;
    const { ground } = cell;
    if (gl.isContextLost()) throw Error("Survey context lost");
    if (canvas.width !== side || canvas.height !== side) canvas.width = canvas.height = side;
    bind(vertices);
    if (previousGround !== ground) {
      gl.texImage2D(
        gl.TEXTURE_2D,
        0,
        gl.LUMINANCE,
        33,
        33,
        0,
        gl.LUMINANCE,
        gl.UNSIGNED_BYTE,
        ground.values,
      );
      gl.uniform2f(groundRange, ground.offset, ground.range);
      previousGround = ground;
    }
    gl.viewport(0, 0, side, side);
    // Approximate the projected pitch of a 1.15 × 1.65 m division in
    // framebuffer samples, along and across the ground plane.
    const [, , tilt, , scale] = geometry.camera;
    const pitch = ((1.15 + 1.65 * tilt) / 2) * scale;
    gl.uniform4f(view, x, y, span, (pitch * side) / span);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (range.faces) {
      layout(faceStride);
      gl.drawArrays(gl.TRIANGLES, range.faces.first, range.faces.count);
    }
    if (range.trees) {
      layout(treeStride);
      gl.drawArrays(gl.TRIANGLES, range.trees.first, range.trees.count);
    }
    if (gl.isContextLost()) throw Error("Survey context lost");
    return canvas;
  };
  return {
    draw,
    get preparing() {
      return preparing;
    },
    lost: () => gl.isContextLost(),
    close() {
      finish?.();
      releaseContext(gl);
    },
  };
}

export class RegionalGeometry {
  private cells = new Map<string, Cell>();
  private pending = new Map<
    string,
    { load: Promise<Cell>; abort: AbortController; users: number }
  >();
  private painter = createPainter();
  private nextRecovery = 0;
  private nextPaint = Promise.resolve();

  private drawMesh(...args: Parameters<typeof this.painter.draw>) {
    if (this.painter.preparing) return;
    try {
      return this.painter.draw(...args);
    } catch (error) {
      if (!this.painter.lost() || performance.now() < this.nextRecovery) throw error;
      // A load queue can contain dozens of tiles. Try a single replacement for
      // that queue and keep its decoded survey cells through GPU eviction.
      this.nextRecovery = performance.now() + 10_000;
      this.painter.close();
      this.painter = createPainter();
      if (!this.painter.preparing) return this.painter.draw(...args);
    }
  }
  private abort = new AbortController();
  private trees?: Promise<TreeFace[][]>;

  private async read(key: string, signal: AbortSignal) {
    const data = unpack<Pack>(key, signal);
    const needsTrees = !treeless.has(key);
    if (needsTrees) {
      this.trees ??= unpack<TreeFace[][]>("trees", this.abort.signal).catch((error) => {
        this.trees = undefined;
        throw error;
      });
    }
    // Let open ground paint independently, even if a neighbour is still
    // waiting for its crowns or that shared download failed.
    const [pack, templates] = await Promise.all([data, needsTrees ? this.trees : undefined]);
    signal.throwIfAborted();
    const cell = decodeCell(pack, templates ?? []);
    this.cells.set(key, cell);
    if (this.cells.size > 6) this.cells.delete(this.cells.keys().next().value as string);
    return cell;
  }

  private async cell(key: string, signal: AbortSignal) {
    signal.throwIfAborted();
    const cached = this.cells.get(key);
    if (cached) {
      this.cells.delete(key);
      this.cells.set(key, cached);
      return cached;
    }
    let entry = this.pending.get(key);
    if (!entry) {
      const abort = new AbortController();
      entry = { abort, users: 0, load: this.read(key, abort.signal) };
      this.pending.set(key, entry);
    }
    const active = entry;
    active.users++;
    let released = false;
    const release = () => {
      if (released) return;
      released = true;
      if (--active.users === 0) {
        active.abort.abort();
        if (this.pending.get(key) === active) this.pending.delete(key);
      }
    };
    signal.addEventListener("abort", release, { once: true });
    try {
      return await active.load;
    } finally {
      signal.removeEventListener("abort", release);
      release();
    }
  }
  // Neighbours often share a decoded cell. Even without a mesh, flushing
  // a whole batch of terrain canvases can delay the very first touch.
  // Start the timer before painting so its delay overlaps this tile.
  private queueTurn(signal: AbortSignal) {
    const turn = this.nextPaint;
    this.nextPaint = turn.then(() => {
      // Inactive tabs can throttle each timer for a second or longer.
      if (document.hidden || signal.aborted || this.abort.signal.aborted) return;
      return new Promise<void>((resume) => window.setTimeout(resume, 0));
    });
    return turn;
  }

  async paint(x: number, y: number, span: number, signal: AbortSignal) {
    const col = Math.floor(x / cellSize),
      row = Math.floor(y / cellSize);
    const cell = await this.cell(`${col}/${row}`, signal);
    const left = x - col * cellSize,
      top = y - row * cellSize;
    const range = cell.mesh(left, top, span);
    await this.queueTurn(signal);
    this.abort.signal.throwIfAborted();
    signal.throwIfAborted();
    const size = Math.ceil(256 * Math.min(2, window.devicePixelRatio || 1));
    // On a warm GPU resolve before allocating the tile. During startup paint
    // the ground in parallel and let mesh-free tiles finish immediately.
    let mesh = range && this.drawMesh(cell, range, left, top, span, size);
    const canvas = document.createElement("canvas");
    // At fractional zoom the browser can sample the sky at a shared edge.
    // Keep the entire survey area at its original scale, with two extra
    // device pixels under the next tile on the right and bottom.
    const edge = surveyGutter;
    canvas.width = canvas.height = size + edge;
    canvas.className = "regional-detail";
    canvas.style.display = "block";
    canvas.style.width = canvas.style.height = `${(256 * canvas.width) / size}px`;
    const ctx = canvas.getContext("2d", { alpha: false });
    if (!ctx) throw Error("Canvas unavailable");
    const scale = size / span;
    ctx.fillStyle = "#bdca94";
    ctx.fillRect(0, 0, size, size);
    // Scale integer ground paths in the context. No point decoding in JS.
    // Mesh positions, tile bounds, lighting and stroke widths use native pixels.
    const pathScale = scale / cell.pathUnits;
    ctx.setTransform(pathScale, 0, 0, pathScale, -left * scale, -top * scale);
    ctx.lineJoin = "round";
    for (const surface of cell.paths) {
      const bounds = surface[3];
      if (bounds !== undefined && !touchesTile(bounds, left, top, span)) continue;
      // Parse only visible paths and reuse them across neighbouring tiles.
      if (typeof surface[2] === "string") surface[2] = new Path2D(surface[2]);
      const [color, width, path] = surface;
      if (width) {
        ctx.strokeStyle = color;
        ctx.lineWidth = width * cell.pathUnits;
        ctx.stroke(path);
      } else {
        ctx.fillStyle = color;
        ctx.fill(path, "evenodd");
      }
    }
    ctx.setTransform(scale, 0, 0, scale, -left * scale, -top * scale);
    const { light, dark } = tileLighting(cell.illumination, left, top, span);
    if (light) {
      ctx.globalCompositeOperation = "lighter";
      ctx.drawImage(cell.light, 0, 0, cellSize, cellSize);
    }
    // All base terrain colours exceed the largest negative shade magnitude.
    if (dark) {
      ctx.globalCompositeOperation = "difference";
      ctx.drawImage(cell.dark, 0, 0, cellSize, cellSize);
    }
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = "rgba(0,0,0,.24)";
    ctx.setTransform(pathScale, 0, 0, pathScale, -left * scale, -top * scale);
    ctx.fill(cell.shadows);
    ctx.resetTransform();
    if (range && !mesh) {
      const release = () => {
        canvas.width = canvas.height = 0;
      };
      signal.addEventListener("abort", release, { once: true });
      try {
        // A neighbour can replace a lost context while we wait. A new
        // painter prepares its own scratch buffer, once for the whole queue.
        while (!mesh) {
          await this.painter.preparing;
          await this.queueTurn(signal);
          this.abort.signal.throwIfAborted();
          signal.throwIfAborted();
          mesh = this.drawMesh(cell, range, left, top, span, size);
        }
      } catch (error) {
        release();
        throw error;
      } finally {
        signal.removeEventListener("abort", release);
      }
    }
    // The scratch buffer must be copied in the same turn as its draw.
    if (mesh) ctx.drawImage(mesh, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(canvas, size - 1, 0, 1, size, size, 0, edge, size);
    ctx.drawImage(canvas, 0, size - 1, canvas.width, 1, 0, size, canvas.width, edge);
    return canvas;
  }
  close() {
    this.abort.abort();
    for (const entry of this.pending.values()) entry.abort.abort();
    this.pending.clear();
    this.cells.clear();
    this.painter.close();
  }
}
