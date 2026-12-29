import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import atlas from "../src/data/atlas.json";
import { mapActivities } from "../src/lib/map-activities";
import { sceneBounds } from "../src/lib/scene-bounds";
import { objectZoom, poseHold, visibility } from "../src/lib/scene-visibility";
import { woodlandMotion } from "../src/lib/woodland-motion";

const activities = mapActivities(sceneBounds);
const scale = (zoom: number) => 2 ** (zoom - atlas.nativeZoom);

test("places with scenery stay on the map until they are hard to make out", () => {
  const places = [
    "wald-dinos",
    "torflore",
    "betonwerk",
    "parkfest",
    "hausparty-am-achweg",
    "grundschule",
    "fahrradschule",
    "klaeranlage",
    "strandbad",
    "apfel-im-hut",
    "ufo-landung",
    "einkauf-aldi",
    "einkauf-feneberg",
    "einkauf-netto",
    "einkauf-edeka",
  ];
  for (const id of places) {
    const layer = activities.find((activity) => activity.id === id)?.layer;
    if (!layer) throw Error(`Missing scene ${id}`);
    const [left, top, right, bottom] = layer.bounds[0];
    const extent = Math.max(right - left, bottom - top);
    for (let zoom = -2; zoom <= 3; zoom += 0.25) {
      const pixels = extent * scale(zoom);
      const shown = visibility(zoom, layer.minZoom);
      if (pixels >= 30) expect(shown, `${id} at zoom ${zoom}`).toBe(1);
      if (pixels < 16) expect(shown, `${id} at zoom ${zoom}`).toBe(0);
    }
  }
});

test("stories without scenery stay while their figures can be made out", () => {
  for (const id of ["knapp-am-haken-vorbei", "platsch-am-obersee"]) {
    const layer = activities.find((activity) => activity.id === id)?.layer;
    if (!layer) throw Error(`Missing scene ${id}`);
    expect(visibility(1, layer.minZoom), id).toBe(1);
  }
});

test("a person leaves the wide view before a lorry does", () => {
  const person = 6,
    lorry = 27;
  expect(visibility(2, objectZoom(person))).toBe(1);
  expect(visibility(1.25, objectZoom(person))).toBe(0);
  expect(visibility(0.5, objectZoom(lorry))).toBe(1);
  expect(visibility(-0.5, objectZoom(lorry))).toBe(0);
});

test("a held dinosaur pose never lags visibly behind the world clock", () => {
  const { routes } = JSON.parse(
    gunzipSync(readFileSync("public/map/encounters/wald-dinos/herd.pack")).toString(),
  );
  for (const route of routes) {
    const { track } = route;
    const at = (time: number) => {
      const { cursor } = woodlandMotion(route, track.length, time);
      const from = track[Math.floor(cursor)],
        to = track[(Math.floor(cursor) + 1) % track.length];
      return [0, 1].map((axis) => from[axis] + (to[axis] - from[axis]) * (cursor % 1));
    };
    for (const zoom of [2.25, 1, 0, -1]) {
      const hold = poseHold(scale(zoom));
      for (let time = 0; time < 720; time += 0.5) {
        const [x, y] = at(time),
          [nx, ny] = at((time + hold) % 720);
        expect(Math.hypot(nx - x, ny - y) * scale(zoom)).toBeLessThan(0.8);
      }
    }
  }
});
