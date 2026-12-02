import atlas from "../data/atlas.json";
import railway from "../data/railway.json";
import station from "../data/station.json";
import { servicePeriod, trainService } from "./train-service";

// At smaller scales a carriage occupies only a few CSS pixels.
export const trainMaskZoom = 0;
export const trainMaskScale = 2 ** (trainMaskZoom - atlas.nativeZoom);

const timetable = [
  { id: "ice", title: "ICE", cars: 4, arrival: 0, dwell: 12 },
  { id: "arverio", title: "Arverio", cars: 3, arrival: servicePeriod / 2, dwell: 14 },
  { id: "bodo", title: "bodo-Regionalzug", cars: 2, arrival: 16, dwell: 18 },
] as const;

export const trains = timetable.map(({ id, title, cars, arrival, dwell }) => {
  const routeIndex = station.services.findIndex((route) => route.id === id);
  const { stop, length, pitch, platformY, points } = station.services[routeIndex];
  const route = railway[id];
  const exit = route[route.length - 1][0];
  // The bodo's baked track is measured towards Reute. The same two coupled
  // cabs run backwards into Kißlegg and forwards home without changing pose.
  const entry = id === "bodo" ? exit : route[0][0];
  const position = trainService(entry, stop, exit, arrival, dwell);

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
  return {
    id,
    title,
    cars,
    pitch,
    platformY,
    routeIndex,
    length,
    position,
    railPose,
    point(elapsed: number) {
      const distance = position(elapsed);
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
