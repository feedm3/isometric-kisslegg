import atlas from "../data/atlas.json";
import railway from "../data/railway.json";
import timetable from "../data/railway-turnbacks.json";
import station from "../data/station.json";
import { cloudMargin, tileCoverage } from "./map-footprint";
import { trainService } from "./train-service";

// At smaller scales a carriage occupies only a few CSS pixels.
export const trainMaskZoom = 0;
export const trainMaskScale = 2 ** (trainMaskZoom - atlas.nativeZoom);

const formations = [
  { id: "ice", title: "ICE" },
  { id: "arverio", title: "Arverio" },
  { id: "bodo", title: "bodo-Regionalzug" },
] as const;

export const trains = formations.map(({ id, title }) => {
  const routeIndex = station.services.findIndex((route) => route.id === id);
  const { stop, length, pitch, platformY, points } = station.services[routeIndex];
  const route = railway[id];
  const service = timetable.services[id];
  const { cars } = service;
  // The through formations meet at separate platforms and use different single
  // tracks between calls. The shuttle stays on the Reute branch in both halves.
  const position = trainService(stop, service);

  function railPose(distance: number) {
    let low = 0,
      high = route.length - 1;
    while (high - low > 1) {
      const mid = (low + high) >>> 1;
      if (route[mid][0] <= distance) low = mid;
      else high = mid;
    }
    const [at, x, y, heading] = route[low];
    const [next, nx, ny] = route[high];
    const fraction = Math.min(1, Math.max(0, (distance - at) / (next - at)));
    return {
      x: x + fraction * (nx - x),
      y: y + fraction * (ny - y),
      heading,
    };
  }
  function cameraPoint(distance: number) {
    if (distance < 0 || distance >= length) {
      const { x, y } = railPose(distance);
      return [x, y];
    }
    const i = Math.floor(distance / station.cameraStep);
    const mix =
      (distance - i * station.cameraStep) /
      Math.min(station.cameraStep, length - i * station.cameraStep);
    const [x, y] = points[i];
    const [nextX, nextY] = points[i + 1];
    return [x + (nextX - x) * mix, y + (nextY - y) * mix];
  }
  return {
    id,
    title,
    cars,
    pitch,
    platformY,
    routeIndex,
    stationRoute(coach: number) {
      return 3 * routeIndex + (coach === 0 ? 0 : coach === cars - 1 ? 2 : 1);
    },
    length,
    position,
    railPose,
    // A directly selected coach is already visible. The guide's conservative
    // cloud margin would otherwise send the camera back to an empty station.
    actor: { id, title, pointAt: (elapsed: number) => cameraPoint(position(elapsed)), zoom: 3.5 },
    followPoint(elapsed: number) {
      const distance = position(elapsed);
      const half = (cars * pitch) / 2;
      const head = railPose(distance - half);
      const tail = railPose(distance + half);
      // The centre can already be on clear land while a cab is still under
      // the feathered cloud edge. Only the camera waits for the full train.
      const coverage = tileCoverage(
        Math.min(head.x, tail.x) - cloudMargin,
        Math.min(head.y, tail.y) - cloudMargin,
        Math.max(head.x, tail.x) + cloudMargin,
        Math.max(head.y, tail.y) + cloudMargin,
      );
      if (coverage === "inside") return cameraPoint(distance);
    },
  };
});

// Cull sections individually, including close views near a remote track.
export const railBounds = Object.values(railway).flatMap((route) =>
  route.slice(1).map(([, x, y], i) => {
    const [, prevX, prevY] = route[i];
    return [
      Math.min(x, prevX) - 48,
      Math.min(y, prevY) - 48,
      Math.max(x, prevX) + 48,
      Math.max(y, prevY) + 48,
    ];
  }),
);
