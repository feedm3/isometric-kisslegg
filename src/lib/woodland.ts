import { fetchMapAsset } from "./map-asset";
import { loadMapTexture } from "./map-texture";
import { sceneRefresh } from "./scene-refresh";
import { poseHold } from "./scene-visibility";
import { groundOrder, type StreetScene, type View } from "./street-sprites";
import { type Itinerary, woodlandMotion } from "./woodland-motion";

type Mesh = {
  poses: number[][];
  faces: number[];
  standing: number[];
  neck: number[];
  bite?: number[];
};
type Route = Itinerary & {
  id: string;
  track: number[][];
  hinge: [number, number];
  cycles: number;
  stiffness: number;
  samplesPerMetre: number;
  width: number;
  above: number;
  below: number;
  base: Mesh;
};
type Survey = {
  routes: Route[];
  scale: number;
  vertical: number;
  ground: number;
  shadowX: number;
  shadowY: number;
};
function restore(mesh: Mesh) {
  const [first, ...rest] = mesh.poses;
  for (const pose of [...rest, mesh.standing]) {
    for (let i = 0; i < pose.length; i++) pose[i] += first[i];
  }
  return mesh;
}

const folder = "encounters/wald-dinos";
// Half the close-up sampling rate keeps a quarter of the pixels per animal.
const closeDensity = 12;
const zoomDensity = closeDensity / 2;
// Pack through the same clamped bytes as ImageData, in native byte order.
const shadow = new Uint32Array(new Uint8ClampedArray([39, 42, 29, 81]).buffer)[0];

async function unpack(name: string, signal: AbortSignal) {
  const response = await fetchMapAsset(`${folder}/${name}.pack`, { signal });
  if (!response.ok || !response.body) throw Error("Missing woodland geometry");
  return new Response(response.body.pipeThrough(new DecompressionStream("gzip")));
}

// Millimetre keyframes share a vertex index across the whole step. Rotate the
// interpolated joints onto the route before projecting the sun and the body.
function paint(
  model: Mesh,
  gait: number,
  route: Route,
  motion: ReturnType<typeof woodlandMotion>,
  origin: (i: number) => number,
  survey: Survey,
  density: number,
  ox: number,
  oy: number,
  image: ImageData,
  depth: Float32Array,
  vertices: Float32Array,
) {
  const pose = gait * model.poses.length;
  const i = Math.floor(pose);
  const a = model.poses[i],
    b = model.poses[(i + 1) % model.poses.length];
  const f = (pose - i) / 1000,
    g = 0.001 - f;
  const scale = survey.scale * density;
  const { cursor, rest, pitch, yaw, sway } = motion;
  const [pivot, rise] = route.hinge;
  const cp = Math.cos(pitch),
    sp = Math.sin(pitch);
  const cy = Math.cos(yaw),
    sy = Math.sin(yaw);
  const x0 = origin(0),
    y0 = origin(1),
    z0 = origin(2);
  for (let j = 0, k = 0; j < a.length; j += 3, k += 7) {
    let u = a[j] * g + b[j] * f,
      v = a[j + 1] * g + b[j + 1] * f,
      z = a[j + 2] * g + b[j + 2] * f;
    if (rest) {
      u += rest * (model.standing[j] / 1000 - u);
      v += rest * (model.standing[j + 1] / 1000 - v);
      z += rest * (model.standing[j + 2] / 1000 - z);
      const weight = model.neck[j / 3] / 255;
      if (weight) {
        if (motion.bite && model.bite) {
          u += (motion.bite * model.bite[j]) / 1000;
          v += (motion.bite * model.bite[j + 1]) / 1000;
          z += (motion.bite * model.bite[j + 2]) / 1000;
        }
        const x = u - pivot,
          h = z - rise;
        const forward = cp * x + sp * h;
        u += weight * (cy * forward - sy * v - x);
        v += weight * (sy * forward + cy * v - v);
        z += weight * (cp * h - sp * x - h);
      }
      // The tail counterbalances the head without disturbing planted feet.
      if (u < -pivot && z > 0.45) v += 0.055 * (u + pivot) * sway;
    }
    // Sample the spine along the curve. A planted foot stays at the same
    // distance on the path until lift-off, even while the hips turn.
    const n = route.track.length;
    // The upper body follows a wider arc than the feet. This keeps the
    // skull and the end of the tail from curling around a tight bend.
    const bend = 1 - route.stiffness * Math.min(1, z / 1.3);
    const pos = (cursor + bend * u * route.samplesPerMetre + n) % n;
    const index = Math.floor(pos),
      mix = pos - index;
    const from = route.track[index],
      to = route.track[(index + 1) % n];
    const x =
      (from[0] + (to[0] - from[0]) * mix - x0) / (survey.scale * bend) -
      v * (from[4] + (to[4] - from[4]) * mix);
    const groundHeight = from[2] + (to[2] - from[2]) * mix - z0;
    const y =
      ((from[1] + (to[1] - from[1]) * mix - y0) / (survey.scale * bend) +
        groundHeight * survey.vertical) /
        survey.ground +
      v * (from[3] + (to[3] - from[3]) * mix);
    vertices[k] = ox + x * scale;
    vertices[k + 1] = oy + (y * survey.ground - (z + groundHeight) * survey.vertical) * scale;
    vertices[k + 2] = z + groundHeight;
    vertices[k + 3] = ox + (x + z * survey.shadowX) * scale;
    vertices[k + 4] =
      oy +
      (y + z * survey.shadowY) * survey.ground * scale -
      groundHeight * survey.vertical * scale;
    vertices[k + 5] = x;
    vertices[k + 6] = y;
  }
  const pixels = new Uint32Array(image.data.buffer);
  const rgba = new Uint8ClampedArray([0, 0, 0, 255]);
  const colour = new Uint32Array(rgba.buffer);
  pixels.fill(0);
  const { width, height } = image;
  // Same depth convention as the atlas baker: highest world Z wins. The
  // buffer starts with the measured canopy, so a moving neck can emerge
  // above a young tree while its legs are still hidden.
  function triangle(i: number, j: number, k: number, shade: number, ink: number) {
    const p = i + shade,
      q = j + shade,
      t = k + shade;
    const x = vertices[p],
      y = vertices[p + 1];
    const x1 = vertices[q],
      y1 = vertices[q + 1],
      x2 = vertices[t],
      y2 = vertices[t + 1];
    const dx = x1 - x,
      dy = y1 - y,
      ex = x2 - x,
      ey = y2 - y;
    const det = dx * ey - dy * ex;
    if (Math.abs(det) < 0.001) return;
    const x0 = Math.max(0, Math.ceil(Math.min(x, x1, x2) - 0.5));
    const y0 = Math.max(0, Math.ceil(Math.min(y, y1, y2) - 0.5));
    const right = Math.min(width - 1, Math.floor(Math.max(x, x1, x2) - 0.5));
    const bottom = Math.min(height - 1, Math.floor(Math.max(y, y1, y2) - 0.5));
    if (right < x0 || bottom < y0) return;
    const z = vertices[i + 2],
      dz = vertices[j + 2] - z,
      ez = vertices[k + 2] - z;
    const du = ey / det,
      dv = -dy / det;
    // Clip each scanline against the three barycentric half-planes.
    // u, v and 1-u-v must all be >= -1e-6 at the pixel centre.
    const dw = (dy - ey) / det;
    const invU = 1 / du,
      invV = 1 / dv,
      invW = 1 / dw;
    const span = right - x0;
    for (let row = y0; row <= bottom; row++) {
      let u = ((x0 + 0.5 - x) * ey - (row + 0.5 - y) * ex) / det;
      let v = ((row + 0.5 - y) * dx - (x0 + 0.5 - x) * dy) / det;
      let first = 0,
        last = span;
      const a = (-1e-6 - u) * invU;
      const b = (-1e-6 - v) * invV;
      const c = (u + v - 1.000001) * invW;
      if (du > 0) first = Math.max(first, a);
      else if (du < 0) last = Math.min(last, a);
      if (dv > 0) first = Math.max(first, b);
      else if (dv < 0) last = Math.min(last, b);
      if (dw > 0) first = Math.max(first, c);
      else if (dw < 0) last = Math.min(last, c);
      first = Math.ceil(first);
      last = Math.floor(last);
      if (first > last) continue;
      const base = row * width + x0;
      const end = base + last;
      if (shade) {
        // A projected shadow has one colour and one height, even where
        // many faces overlap. Never overwrite the canopy or a higher body.
        for (let index = base + first; index <= end; index++) {
          if (depth[index] > -0.1 || pixels[index] === shadow) continue;
          depth[index] = -0.1;
          pixels[index] = shadow;
        }
        continue;
      }
      u += first * du;
      v += first * dv;
      for (let index = base + first; index <= end; index++, u += du, v += dv) {
        const h = z + u * dz + v * ez;
        if (h < depth[index]) continue;
        depth[index] = h;
        pixels[index] = ink;
      }
    }
  }
  const faces = model.faces;
  for (let j = 0; j < faces.length; j += 7) {
    const a = faces[j] * 7,
      b = faces[j + 1] * 7,
      c = faces[j + 2] * 7,
      d = faces[j + 3] * 7;
    const ux = vertices[c + 5] - vertices[a + 5],
      uy = vertices[c + 6] - vertices[a + 6],
      uz = vertices[c + 2] - vertices[a + 2];
    const vx = vertices[d + 5] - vertices[b + 5],
      vy = vertices[d + 6] - vertices[b + 6],
      vz = vertices[d + 2] - vertices[b + 2];
    const nx = uy * vz - uz * vy,
      ny = uz * vx - ux * vz,
      nz = ux * vy - uy * vx;
    const length = Math.sqrt(nx * nx + ny * ny + nz * nz);
    if (!length) continue;
    const side = ny * survey.vertical + nz * survey.ground < 0 ? -1 : 1;
    const sunlight = ((-0.36 * nx + 0.48 * ny + 0.8 * nz) * side) / length;
    const tone = 0.64 + 0.5 * Math.max(0, sunlight) + (0.09 * nz * side) / length;
    rgba[0] = faces[j + 4] * tone;
    rgba[1] = faces[j + 5] * tone;
    rgba[2] = faces[j + 6] * tone;
    triangle(a, b, c, 3, shadow);
    triangle(c, d, a, 3, shadow);
    triangle(a, b, c, 0, colour[0]);
    triangle(c, d, a, 0, colour[0]);
  }
}

export async function woodland(
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
  { id, title, bounds }: { id: string; title: string; bounds: number[] },
): Promise<StreetScene> {
  const [left, top, right, bottom] = bounds;
  const [survey, mask, decor] = await Promise.all([
    unpack("herd", signal).then((response) => response.json() as Promise<Survey>),
    unpack("canopy", signal).then((response) => response.arrayBuffer()),
    loadMapTexture(`${folder}/undergrowth.rgba.webp`, signal),
  ]);
  signal.throwIfAborted();
  const canopy = new Uint16Array(mask);
  decor.className = "scene-base-decor";
  decor.setAttribute("aria-hidden", "true");
  Object.assign(decor.style, {
    left: `${left}px`,
    top: `${top}px`,
    width: `${right - left}px`,
    height: `${bottom - top}px`,
  });
  pane.append(decor);
  const meshes = sceneRefresh(refresh);
  let wasZooming = false;
  let immediateUpgrades = Infinity;
  let releaseTime = 0;
  let finishing = false;
  const refinement = sceneRefresh(() => {
    // Complete the same world pose. A new camera or clock tick cancels
    // this pass and draws the newer view instead.
    finishing = true;
    try {
      refresh();
    } finally {
      finishing = false;
    }
  });
  // Touchend can run just before the browser's animation callbacks.
  // Leave one paint opportunity between the two resolution changes.
  const afterPaint = sceneRefresh(refinement.request);
  const walkers = survey.routes.map((route) => {
    restore(route.base);
    const canvas = document.createElement("canvas");
    canvas.className = "venue-actor";
    canvas.dataset.route = route.id;
    canvas.dataset.mapActivity = id;
    canvas.tabIndex = 0;
    canvas.title = title;
    canvas.setAttribute("role", "button");
    canvas.setAttribute("aria-label", title);
    const context = canvas.getContext("2d");
    if (!context) throw Error("Missing canvas");
    const ctx = context;
    const width = route.width * 2,
      height = route.above + route.below;
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    pane.append(canvas);
    let detail: Mesh | undefined;
    let loading: AbortController | undefined;
    let image: ImageData | undefined;
    let depth = new Float32Array(0),
      vertices = new Float32Array(0);
    let lastTime = -1;
    let stationaryDepth: Float32Array | undefined;
    let lastStop = -1;
    function release() {
      loading?.abort();
      loading = undefined;
      detail = undefined;
    }
    function hide() {
      release();
      canvas.hidden = true;
      if (image) {
        canvas.width = canvas.height = 0;
        image = undefined;
        stationaryDepth = undefined;
        depth = vertices = new Float32Array(0);
      }
    }
    function draw(elapsed: number, view: View) {
      const motion = woodlandMotion(route, route.track.length, elapsed);
      const { cursor } = motion;
      const index = Math.floor(cursor);
      const from = route.track[index],
        to = route.track[(index + 1) % route.track.length];
      const at = (i: number) => from[i] + (to[i] - from[i]) * (cursor - index);
      const x = at(0),
        y = at(1),
        z = at(2);
      const l = x - route.width,
        t = y - route.above;
      if (l > view.right || t > view.bottom || l + width < view.left || t + height < view.top) {
        hide();
        return;
      }
      canvas.hidden = false;
      const requested = view.density ?? 1;
      const padding = view.padding ?? 0;
      const hold = poseHold(view.scale ?? 1);
      if (
        hold ||
        requested <= 1 ||
        l > view.right - padding ||
        t > view.bottom - padding ||
        l + width < view.left + padding ||
        t + height < view.top + padding
      )
        release();
      else if (!loading && !view.deferDetail) {
        const controller = new AbortController();
        loading = controller;
        void unpack(route.id, controller.signal)
          .then((response) => response.json())
          .then((mesh) => {
            if (controller.signal.aborted) return;
            detail = restore(mesh);
            lastTime = -1;
            meshes.request();
          })
          .catch(() => {
            /* The low-poly gait remains available until the next visit. */
          });
      }
      const target = detail
        ? Math.min(closeDensity, Math.ceil(requested))
        : hold && requested <= 1
          ? 1
          : 2;
      const density = view.zooming ? Math.min(zoomDensity, target) : target;
      // Only postpone upgrades of existing previews. Newly revealed
      // animals and changes of visibility always take effect immediately.
      if (detail && image && canvas.width < width * density) {
        if (!immediateUpgrades) {
          releaseTime = elapsed;
          afterPaint.request();
          return;
        }
        immediateUpgrades--;
      }
      // Reuse a paused pose if it already meets the preview resolution.
      // New mesh arrivals invalidate lastTime above.
      if (view.zooming && detail && lastTime === elapsed && canvas.width >= width * density) return;
      if (!image || canvas.width !== width * density) {
        canvas.width = width * density;
        canvas.height = height * density;
        image = ctx.createImageData(canvas.width, canvas.height);
        depth = new Float32Array(canvas.width * canvas.height);
        stationaryDepth = undefined;
      } else if (lastTime === elapsed || Math.abs(elapsed - lastTime) < hold) return;
      lastTime = elapsed;
      const model = detail ?? route.base;
      const length = (model.poses[0].length / 3) * 7;
      if (vertices.length < length) vertices = new Float32Array(length);
      canvas.style.transform = `translate(${l}px,${t}px)`;
      canvas.style.zIndex = groundOrder(y);
      // Only the animal moves while browsing. Reuse the surveyed depth
      // until the feet move, the clock jumps to another stop or zoom changes.
      if (motion.rest === 1 && stationaryDepth && cursor === lastStop) {
        depth.set(stationaryDepth);
      } else {
        // The canopy has two samples per native pixel. Adjacent output
        // rows often sample exactly the same heights before mesh painting.
        let previousRow: number | undefined;
        const stride = image.width;
        for (let row = 0; row < image.height; row++) {
          const start = Math.floor((t - top + (row + 0.5) / density) * 2) * (right - left) * 2;
          const offset = row * stride;
          if (start === previousRow) {
            depth.copyWithin(offset, offset - stride, offset);
            continue;
          }
          previousRow = start;
          for (let col = 0; col < stride; col++) {
            const value = canopy[start + Math.floor((l - left + (col + 0.5) / density) * 2)];
            depth[offset + col] = value ? value / 10 + 10 - z - 0.2 : -1;
          }
        }
        stationaryDepth = motion.rest === 1 ? depth.slice() : undefined;
        lastStop = cursor;
      }
      paint(
        model,
        ((cursor / route.track.length) * route.cycles) % 1,
        route,
        motion,
        at,
        survey,
        density,
        route.width * density,
        route.above * density,
        image,
        depth,
        vertices,
      );
      ctx.putImageData(image, 0, 0);
    }
    return { draw, hide };
  });
  const hide = () => {
    meshes.cancel();
    afterPaint.cancel();
    refinement.cancel();
    wasZooming = false;
    for (const actor of walkers) actor.hide();
  };
  signal.addEventListener("abort", hide, { once: true });
  return Object.assign(
    (elapsed: number, view: View) => {
      meshes.cancel();
      afterPaint.cancel();
      refinement.cancel();
      immediateUpgrades =
        wasZooming && !view.zooming && (view.density ?? 1) > zoomDensity ? 1 : Infinity;
      wasZooming = !!view.zooming;
      if (finishing && !view.zooming) elapsed = releaseTime;
      for (const actor of walkers) actor.draw(elapsed, view);
    },
    { hide, unloadable: true },
  );
}
