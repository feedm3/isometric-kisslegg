// Run after scene.py. Local fixtures are intercepted by Playwright, with no external requests.
import { writeFile, stat } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "@playwright/test";

const directory = resolve(".cache/renderer-benchmark");
const software = process.env.BENCH_SOFTWARE === "1";
const browser = await chromium.launch({
  args: software
    ? ["--use-gl=angle", "--use-angle=swiftshader", "--disable-accelerated-2d-canvas"]
    : [],
  channel: process.env.PLAYWRIGHT_CHROME_CHANNEL || undefined,
});
const results = [];
const modes = ["raster-1", "raster-2", "webgl"];
// Rotate the draw order so each renderer runs first, second and third.
const cases = [0, 1, 2].flatMap((trial) =>
  [1, 4].flatMap((throttle) =>
    modes.map((_, slot) => ({
      trial: trial + 1,
      throttle,
      mode: modes[(slot + trial + (throttle === 4 ? 1 : 0)) % modes.length],
    })),
  ),
);
try {
  for (const { trial, throttle, mode } of cases) {
    const file = mode === "webgl" ? "mesh.gz" : mode + ".webp";
    const page = await browser.newPage({
      viewport: { width: 960, height: 640 },
      deviceScaleFactor: 1,
    });
    await page.route("http://127.0.0.1:4197/**", (route) =>
      new URL(route.request().url()).pathname === "/"
        ? route.fulfill({
            contentType: "text/html",
            body: '<style>*{margin:0}</style><canvas width="960" height="640"></canvas>',
          })
        : route.fulfill({ path: resolve(directory, file) }),
    );
    const session = await page.context().newCDPSession(page);
    await session.send("Emulation.setCPUThrottlingRate", { rate: throttle });
    await page.goto("http://127.0.0.1:4197/");
    const init = await page.evaluate(
      async ({ mode, file }) => {
        const start = performance.now(),
          canvas = document.querySelector("canvas");
        let draw, renderer, msaa, flush;
        if (mode === "webgl") {
          const gl = canvas.getContext("webgl2", { antialias: true, alpha: false });
          if (!gl) throw Error("WebGL2 unavailable");
          const pipe = gl.createProgram();
          for (const [type, src] of [
            [
              gl.VERTEX_SHADER,
              `#version 300 es
layout(location=0) in vec3 position; layout(location=1) in vec4 color;
uniform vec3 camera;out vec4 material;
void main(){material=color;gl_Position=vec4((position.xy-camera.xy)*camera.z*vec2(1./480.,-1./320.),-position.z/256.,1.);}`,
            ],
            [
              gl.FRAGMENT_SHADER,
              `#version 300 es
precision highp float;in vec4 material;out vec4 pixel;void main(){pixel=material;}`,
            ],
          ]) {
            const shader = gl.createShader(type);
            gl.shaderSource(shader, src);
            gl.compileShader(shader);
            if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS))
              throw Error(gl.getShaderInfoLog(shader));
            gl.attachShader(pipe, shader);
          }
          gl.linkProgram(pipe);
          if (!gl.getProgramParameter(pipe, gl.LINK_STATUS))
            throw Error(gl.getProgramInfoLog(pipe));
          gl.useProgram(pipe);
          const compressed = await fetch(file);
          const data = await new Response(
            compressed.body.pipeThrough(new DecompressionStream("gzip")),
          ).arrayBuffer();
          const [vertices, indices] = new Uint32Array(data, 0, 2);
          gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
          gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(data, 8, vertices * 16), gl.STATIC_DRAW);
          gl.enableVertexAttribArray(0);
          gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 16, 0);
          gl.enableVertexAttribArray(1);
          gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 16, 12);
          gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
          gl.bufferData(
            gl.ELEMENT_ARRAY_BUFFER,
            new Uint32Array(data, 8 + vertices * 16, indices),
            gl.STATIC_DRAW,
          );
          gl.enable(gl.DEPTH_TEST);
          gl.depthFunc(gl.LEQUAL);
          gl.clearColor(189 / 255, 202 / 255, 148 / 255, 1);
          flush = () => gl.finish();
          const camera = gl.getUniformLocation(pipe, "camera");
          draw = (x, y, k) => {
            gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
            gl.uniform3f(camera, x, y, k);
            gl.drawElements(gl.TRIANGLES, indices, gl.UNSIGNED_INT, 0);
          };
          const info = gl.getExtension("WEBGL_debug_renderer_info");
          renderer = info
            ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL)
            : gl.getParameter(gl.RENDERER);
          msaa = gl.getParameter(gl.SAMPLES);
        } else {
          const ctx = canvas.getContext("2d", { alpha: false });
          const image = new Image();
          image.src = file;
          await image.decode();
          flush = () => ctx.getImageData(0, 0, 1, 1);
          draw = (x, y, k) => {
            ctx.setTransform(k, 0, 0, k, 480 - k * x, 320 - k * y);
            ctx.drawImage(image, 0, 0, 2048, 1536);
          };
        }
        draw(1024, 768, 2);
        // Force completion for the cold-start measure only, outside the animation loop.
        flush();
        const readyMs = performance.now() - start;
        const image = canvas.toDataURL("image/png");
        window.drawScene = draw;
        return { image, readyMs, renderer, msaa };
      },
      { mode, file },
    );
    await writeFile(
      resolve(directory, mode + (software ? "-software.png" : ".png")),
      Buffer.from(init.image.split(",")[1], "base64"),
    );
    await session.send("Performance.enable");
    const taskTime = async () =>
      (await session.send("Performance.getMetrics")).metrics.find(
        (metric) => metric.name === "TaskDuration",
      ).value;
    const before = await taskTime();
    const motion = await page.evaluate(async () => {
      const times = [];
      let previous, first;
      await new Promise((resolve) => {
        const frame = (t) => {
          first ??= t;
          if (previous !== undefined) times.push(t - previous);
          previous = t;
          const phase = (t - first) / 1000;
          window.drawScene(
            1024 + 160 * Math.sin(phase * 1.7),
            768 + 90 * Math.cos(phase * 2),
            1.25 + 0.7 * Math.sin(phase * 2.7),
          );
          if (t - first >= 5000) resolve();
          else requestAnimationFrame(frame);
        };
        requestAnimationFrame(frame);
      });
      const elapsed = previous - first;
      times.sort((a, b) => a - b);
      return {
        fps: (times.length * 1000) / elapsed,
        p95FrameMs: times[Math.floor(0.95 * times.length)],
        elapsed,
      };
    });
    const { image, ...diagnostics } = init;
    results.push({
      mode,
      trial,
      throttle,
      browser: browser.version(),
      bytes: (await stat(resolve(directory, file))).size,
      mainThreadMs: ((await taskTime()) - before) * 1000,
      ...diagnostics,
      ...motion,
    });
    await page.close();
  }
} finally {
  await browser.close();
}
await writeFile(
  resolve(directory, software ? "results-software.json" : "results.json"),
  JSON.stringify(results, null, 2),
);
console.table(results.map(({ renderer, ...row }) => row));
