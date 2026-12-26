import geometry from "../data/geometry.json";
import { fetchMapAsset } from "./map-asset";

// Geometry cells are in native map pixels. The camera always sees the same
// orthographic projection; only the last rasterization depends on zoom/DPR.
const cellSize = geometry.span;
type Surface = [string, number, string];
type Face = [number[], number[], number[], number, number, number];
type Crown = [number, number, number, number, number, number, number];
type Elevations = [number, number, string];
type Pack = [Surface[], string, string, Face[], Crown[], Elevations];
type TreeFace = [number[], number[], number[]];
type Cell = {
  paths: [string, number, Path2D][];
  shadows: Path2D;
  light: HTMLCanvasElement;
  dark: HTMLCanvasElement;
  vertices: Float32Array;
  mesh: ReturnType<typeof meshIndex> | undefined;
  ground: { offset: number; range: number; values: Uint8Array<ArrayBuffer> };
};

async function unpack<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetchMapAsset(`regional-geometry/${path}.pack`, { signal });
  if (!response.ok || !response.body) throw Error(`Missing geometry cell ${path}`);
  return new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).json();
}

const vertexStride = 10;

// A 512px cell covers 16 × 16 finest tiles. Keep just the first and last
// relevant triangle per tile (2 KiB per populated cell). A contiguous draw
// preserves the source order for overlapping faces at equal depth.
export function meshIndex(vertices: Float32Array) {
  const columns = 16;
  const step = cellSize / columns;
  const ranges = new Uint32Array(columns * columns * 2);
  // Cover the whole projected triangle with a pixel of slack at seams.
  const low = (a: number, b: number, c: number) =>
    Math.max(0, Math.floor((Math.min(vertices[a], vertices[b], vertices[c]) - 1) / step));
  const high = (a: number, b: number, c: number) =>
    Math.min(columns - 1, Math.floor((Math.max(vertices[a], vertices[b], vertices[c]) + 1) / step));
  for (let a = 0; a < vertices.length; a += vertexStride * 3) {
    const b = a + vertexStride;
    const c = b + vertexStride;
    const left = low(a, b, c);
    const top = low(a + 1, b + 1, c + 1);
    const right = high(a, b, c);
    const bottom = high(a + 1, b + 1, c + 1);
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
    for (let y = top / step; y < (top + span) / step; y++) {
      for (let x = left / step; x < (left + span) / step; x++) {
        const i = (y * columns + x) * 2;
        if (!ranges[i + 1]) continue;
        first = Math.min(first, ranges[i]);
        end = Math.max(end, ranges[i + 1]);
      }
    }
    return end ? { first, count: end - first } : undefined;
  };
}

// Each instance scales one shared tree model to its observed crown dimensions.
function writeTrees(vertices: Float32Array, start: number, trees: Crown[], models: TreeFace[][]) {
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
        vertices[start + 7] = color[0];
        vertices[start + 8] = color[1];
        vertices[start + 9] = color[2];
        start += vertexStride;
      }
    }
  }
}

function decodeCell(
  [paths, shadows, light, faces, trees, [offset, range, values]]: Pack,
  models: TreeFace[][],
): Cell {
  const treeSizes = models.map((model) =>
    model.reduce((total, [, indices]) => total + indices.length, 0),
  );
  const faceVertices = faces.reduce((total, [, indices]) => total + indices.length, 0);
  const crownVertices = trees.reduce((total, tree) => total + treeSizes[tree[6]], 0);
  const vertices = new Float32Array((faceVertices + crownVertices) * vertexStride);
  let cursor = 0;
  for (const [points, indices, color, kind, base, phase] of faces) {
    for (const id of indices) {
      const start = id * 4;
      vertices[cursor] = points[start];
      vertices[cursor + 1] = points[start + 1];
      vertices[cursor + 2] = points[start + 2];
      vertices[cursor + 3] = points[start + 3];
      vertices[cursor + 4] = kind;
      vertices[cursor + 5] = base;
      vertices[cursor + 6] = phase;
      vertices[cursor + 7] = color[0];
      vertices[cursor + 8] = color[1];
      vertices[cursor + 9] = color[2];
      cursor += vertexStride;
    }
  }
  writeTrees(vertices, cursor, trees, models);
  // The regional rasterizer adds a signed terrain illumination value per RGB
  // channel. Two tiny interpolated grayscale images reproduce that operation.
  const illumination = atob(light);
  function lighting(sign: number) {
    const shade = document.createElement("canvas");
    shade.width = shade.height = 33;
    const ctx = shade.getContext("2d");
    if (!ctx) throw Error("Missing canvas");
    const data = ctx.createImageData(33, 33);
    for (let i = 0; i < illumination.length; i++) {
      const delta = Math.max(0, sign * (illumination.charCodeAt(i) - 128));
      data.data.set([delta, delta, delta, 255], i * 4);
    }
    ctx.putImageData(data, 0, 0);
    return shade;
  }
  return {
    paths: paths.map(([color, width, d]) => [color, width, new Path2D(d)]),
    shadows: new Path2D(shadows),
    light: lighting(1),
    dark: lighting(-1),
    vertices,
    mesh: vertices.length ? meshIndex(vertices) : undefined,
    ground: { offset, range, values: Uint8Array.from(atob(values), (c) => c.charCodeAt(0)) },
  };
}

const vertexSource = `
attribute vec4 point;
attribute vec3 material;
attribute vec3 color;
uniform vec3 view;
varying highp vec2 parameters;
varying highp vec3 style;
varying highp vec3 rgb;
varying highp vec2 groundUv;
void main() {
  vec2 p = (point.xy - view.xy) / view.z;
  gl_Position = vec4(p.x*2.0-1.0,1.0-p.y*2.0,-point.z/512.0,1.0);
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

// Match scripts/map/facades.py. The low four bits select the wall type.
// The remaining bits count window rows or half-metres of gate height.
float facadeTone(float kind, float u, float z, float width, inout vec3 colour) {
  float n = floor(kind / 16.0);
  float role = kind - n * 16.0;
  if (role == 6.0 || role == 7.0) {
    bool shutters = n >= 32.0;
    if (shutters) n -= 32.0;
    float count = max(1.0, floor(width / 3.25 + 0.5));
    float pitch = width / count;
    float x = mod(u, pitch) - pitch * 0.5;
    float side = abs(x);
    if (role == 7.0 && abs(u - pitch * (floor(count * 0.5) + 0.5)) < 0.78 && z < 2.45) {
      if (side > 0.63 || z > 2.28) return 0.78;
      if (side < 0.44 && z > 1.28 && z < 2.02) return 0.43;
      return x < 0.46 ? 0.57 : 0.68;
    }
    if (z < 0.48) return 0.82;
    float level = mod(z, 3.0);
    if (z < n * 3.0 && level > 0.86 && level < 2.42) {
      if (side >= 0.82) {
        bool entrance = role == 7.0 && z < 3.0 && floor(u / pitch) == floor(count * 0.5);
        if (shutters && !entrance && pitch >= 2.95 && side < 1.32 && level > 1.0 && level < 2.4) {
          colour *= vec3(0.66, 0.96, 0.86);
          return 0.61;
        }
        return 1.0;
      }
      if (level < 0.97) return 1.13;
      if (side < 0.055) return 0.95;
      if (x < -0.65 || level > 2.25) return 0.38;
      if (x > 0.68 || level < 1.08) return 0.78;
      colour *= vec3(0.82, 1.0, 1.16);
      return x < 0.0 ? 0.51 : 0.55;
    }
    return 1.0;
  }
  if (role == 9.0 || role == 11.0) {
    float gate = min(width * 0.39, role == 9.0 ? 2.05 : 1.48);
    float side = abs(u - width * 0.5);
    float height = n * 0.5;
    if (side < gate + 0.14 && z < height + 0.14) {
      if (side > gate || z > height) return 0.54;
      if (side < 0.055 || z > height - 0.15) return 0.42;
      if (role == 11.0) return mod(z, 0.43) < 0.07 ? 0.63 : 0.79;
      return abs(side - gate * z / height) < 0.09 ? 0.86 : 0.64;
    }
  }
  if (role == 14.0 || role == 15.0) {
    float gate = min(width * 0.36, 2.1);
    float side = abs(u - width * 0.5);
    float high = min(n * 0.5 - 0.18, 4.0);
    if (role == 15.0 && side < gate && z < high) {
      if (z > high - 0.15 || side > gate - 0.12) return 0.48;
      return mod(z, 0.52) < 0.06 ? 0.63 : 0.73;
    }
    if (n >= 12.0 && u > 0.65 && u < width - 0.65 && z > n * 0.5 - 1.6 && z < n * 0.5 - 0.55)
      return mod(u, 1.3) < 0.11 ? 0.9 : 0.55;
    return z < 0.44 ? 0.78 : 1.0;
  }
  if (role == 12.0) return mod(z, 1.35) < 0.095 ? 0.80 : 1.0;
  if (role == 13.0) {
    float pitch = width / max(1.0, floor(width / 3.5 + 0.5));
    return mod(u + 0.14, pitch) < 0.28 ? 1.0 : 0.58;
  }
  if (z < 0.44) return 0.78;
  if ((role == 8.0 || role == 9.0) && mod(u, 0.52) < 0.07) return 0.88;
  return 1.0;
}

void main() {
  float z=parameters.x, u=parameters.y, relative=z-style.y, tone=1.0;
  if (z < groundRange.x + texture2D(elevation, groundUv).r*groundRange.y - 0.05) discard;
  float kind = floor(style.x + 0.5);
  vec3 colour = rgb;
  if (kind >= 5.0) {
    tone = facadeTone(kind, u, relative, max(style.z, 0.01), colour);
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
  const canvas = document.createElement("canvas");
  const gl = canvas.getContext("webgl", {
    antialias: true,
    alpha: true,
    depth: true,
    preserveDrawingBuffer: false,
  });
  if (!gl) throw Error("WebGL unavailable");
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
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error("Survey shader unavailable");
  // biome-ignore lint/correctness/useHookAtTopLevel: WebGL program binding.
  gl.useProgram(program);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  for (const [name, size, offset] of [
    ["point", 4, 0],
    ["material", 3, 4],
    ["color", 3, 7],
  ] as const) {
    const attr = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(attr);
    gl.vertexAttribPointer(attr, size, gl.FLOAT, false, 40, offset * 4);
  }
  gl.enable(gl.DEPTH_TEST);
  gl.depthFunc(gl.LEQUAL);
  const view = gl.getUniformLocation(program, "view");
  let previous: Float32Array | undefined;
  const texture = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, texture);
  for (const param of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T])
    gl.texParameteri(gl.TEXTURE_2D, param, gl.CLAMP_TO_EDGE);
  for (const param of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER])
    gl.texParameteri(gl.TEXTURE_2D, param, gl.LINEAR);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  const groundRange = gl.getUniformLocation(program, "groundRange");
  const draw = (cell: Cell, x: number, y: number, span: number, side: number) => {
    const { vertices, ground } = cell;
    if (gl.isContextLost()) throw Error("Survey context lost");
    const range = cell.mesh?.(x, y, span);
    if (!range) return;
    if (canvas.width !== side || canvas.height !== side) canvas.width = canvas.height = side;
    if (previous !== vertices) {
      gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);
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
      previous = vertices;
    }
    gl.viewport(0, 0, side, side);
    gl.uniform3f(view, x, y, span);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, range.first, range.count);
    if (gl.isContextLost()) throw Error("Survey context lost");
    return canvas;
  };
  return {
    draw,
    lost: () => gl.isContextLost(),
    close() {
      if (!gl.isContextLost()) gl.getExtension("WEBGL_lose_context")?.loseContext();
      canvas.width = canvas.height = 0;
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

  private drawMesh(cell: Cell, left: number, top: number, span: number, size: number) {
    try {
      return this.painter.draw(cell, left, top, span, size);
    } catch (error) {
      if (!this.painter.lost() || performance.now() < this.nextRecovery) throw error;
      // A load queue can contain dozens of tiles. Try a single replacement for
      // that queue and keep its decoded survey cells through GPU eviction.
      this.nextRecovery = performance.now() + 10_000;
      this.painter.close();
      this.painter = createPainter();
      return this.painter.draw(cell, left, top, span, size);
    }
  }
  private abort = new AbortController();
  private trees?: Promise<TreeFace[][]>;

  private async read(key: string, signal: AbortSignal) {
    const pack = await unpack<Pack>(key, signal);
    if (pack[4].length) {
      this.trees ??= unpack<TreeFace[][]>("trees", this.abort.signal).catch((error) => {
        this.trees = undefined;
        throw error;
      });
    }
    const templates = this.trees ? await this.trees : [];
    signal.throwIfAborted();
    const cell = decodeCell(pack, templates);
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
  async paint(x: number, y: number, span: number, signal: AbortSignal) {
    const col = Math.floor(x / cellSize),
      row = Math.floor(y / cellSize);
    const cell = await this.cell(`${col}/${row}`, signal);
    signal.throwIfAborted();
    const size = Math.ceil(256 * Math.min(2, window.devicePixelRatio || 1));
    const left = x - col * cellSize,
      top = y - row * cellSize;
    // Resolve the GPU pass before allocating a tile backing store. Failed GPU
    // allocation can fall straight back to the existing regional image.
    const mesh = cell.vertices.length ? this.drawMesh(cell, left, top, span, size) : undefined;
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = size;
    canvas.className = "regional-detail";
    canvas.style.width = canvas.style.height = "256px";
    const ctx = canvas.getContext("2d", { alpha: false });
    if (!ctx) throw Error("Canvas unavailable");
    const scale = size / span;
    ctx.fillStyle = "#bdca94";
    ctx.fillRect(0, 0, size, size);
    ctx.setTransform(scale, 0, 0, scale, -left * scale, -top * scale);
    ctx.lineJoin = "round";
    for (const [color, width, path] of cell.paths) {
      if (width) {
        ctx.strokeStyle = color;
        ctx.lineWidth = width;
        ctx.stroke(path);
      } else {
        ctx.fillStyle = color;
        ctx.fill(path, "evenodd");
      }
    }
    ctx.globalCompositeOperation = "lighter";
    ctx.drawImage(cell.light, 0, 0, cellSize, cellSize);
    // All base terrain colours exceed the largest negative shade magnitude.
    ctx.globalCompositeOperation = "difference";
    ctx.drawImage(cell.dark, 0, 0, cellSize, cellSize);
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = "rgba(0,0,0,.24)";
    ctx.fill(cell.shadows);
    ctx.resetTransform();
    if (mesh) ctx.drawImage(mesh, 0, 0);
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
