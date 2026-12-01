import railway from "../data/railway.json";
import station from "../data/station.json";
import { trainService } from "./train-service";

const timetable = [
  { id: "ice", title: "ICE", cars: 4, speed: 11, dwell: 12, phase: 1, exitTime: 240 },
  { id: "arverio", title: "Arverio", cars: 3, speed: 9, dwell: 14, phase: -8, exitTime: 272 },
  {
    id: "bodo",
    title: "bodo-Regionalzug",
    cars: 2,
    speed: 10,
    dwell: 10,
    phase: -9,
    exitTime: 258,
  },
] as const;

export const trains = timetable.map(({ id, title, cars, speed, dwell, phase, exitTime }) => {
  const routeIndex = station.services.findIndex((route) => route.id === id);
  const { stop, length, pitch, platformY, points } = station.services[routeIndex];
  const route = railway[id];
  const position = trainService(
    route[0][0],
    stop,
    route[route.length - 1][0],
    speed,
    dwell,
    phase,
    exitTime,
  );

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
      bearing: Math.atan2(ny - y, nx - x),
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
    readyLayer(elapsed: number) {
      const distance = position(elapsed);
      return distance < 0 || distance > length ? "bahnhof-route" : "bahnhof";
    },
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
