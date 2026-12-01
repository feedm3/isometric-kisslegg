import station from "../data/station.json";
import { trainService } from "./train-service";

const timetable = [
  { id: "ice", title: "ICE", cars: 4, speed: 11, dwell: 12, phase: 1 },
  { id: "arverio", title: "Arverio", cars: 3, speed: 9, dwell: 14, phase: -8 },
  { id: "bodo", title: "bodo-Regionalzug", cars: 2, speed: 10, dwell: 10, phase: -9 },
];

export const trains = timetable.map(({ id, title, cars, speed, dwell, phase }) => {
  const routeIndex = station.services.findIndex((route) => route.id === id);
  const { stop, length, pitch, platformY, points } = station.services[routeIndex];
  const margin = (cars * pitch) / 2;
  const position = trainService(margin, stop, length - margin, speed, dwell, phase);
  return {
    id,
    title,
    cars,
    pitch,
    platformY,
    routeIndex,
    length,
    position,
    point(elapsed: number) {
      const distance = position(elapsed);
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
