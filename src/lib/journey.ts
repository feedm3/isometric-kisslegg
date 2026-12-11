import journeys from "../data/driver-journeys.json";
import type drives from "../data/resident-drives.json";
import { WORLD_LOOP_SECONDS } from "./map-clock";
import { driveCamera, driverPosition } from "./resident-drives-camera";

export type StoryAt = (elapsed: number) => { point: number[]; status: string; actor?: string };

function story(storyAt: StoryAt) {
  return { storyAt, pointAt: (elapsed: number) => storyAt(elapsed).point };
}

// The two neighbourhood visits already ship an independent drive timetable and
// walk. Keep the entrance in view while the driver is inside.
export function residentJourney(drive: (typeof drives)[number]) {
  const walk = drive.walking;
  if (!walk)
    return { pointAt: (elapsed: number) => driveCamera(drive.camera, elapsed + drive.phase) };
  const door = walk.track[walk.track.length - 1];
  const arrival = walk.start + door[0];
  const leave = arrival + walk.dwell;
  const finish = leave + door[0];
  const car = `resident-drive-${drive.id}/actors:${drive.id}`;
  const driver = `${car}-driver`;
  return story((elapsed) => {
    const time = (elapsed + drive.phase) % drive.period;
    const stop = drive.stops.find((s) => time >= s.start && time < s.end);
    if (time >= arrival && time < leave) {
      return {
        point: door.slice(1),
        status: stop?.label ?? "Am Ziel",
        actor: walk.outside ? driver : undefined,
      };
    }
    const foot = driverPosition(walk, time);
    if (foot)
      return {
        point: foot,
        actor: driver,
        status:
          time >= leave
            ? "Zurück zum Auto"
            : walk.outside
              ? "Zu Fuß zum Gartenfest"
              : "Zu Fuß zum Laden",
      };
    const point = driveCamera(drive.camera, time);
    // The parking spot and the footpath start at opposite sides of the car.
    // Ease across the short gap during the second reserved for getting out/in.
    const gap = Math.min(Math.abs(time - walk.start), Math.abs(time - finish));
    if (gap < 1) {
      const t = gap * gap * (3 - 2 * gap);
      for (let i = 0; i < 2; i++) point[i] = walk.track[0][i + 1] * (1 - t) + point[i] * t;
    }
    return {
      point,
      actor: car,
      status: stop?.label ?? (time > finish ? "Auf dem Heimweg" : "Unterwegs"),
    };
  });
}

// These pairs share a timetable. A separate shopper or pizza recipient at the
// same location still has an independent route and must not take over a trip.
export function venueJourney(name: string, route?: string) {
  if (!Object.hasOwn(journeys, name)) return;
  const trip = journeys[name as keyof typeof journeys];
  if (route && route !== trip.car && route !== trip.driver) return;
  const car = `${name}/actors:${trip.car}`;
  const driver = `${name}/actors:${trip.driver}`;
  const pizza = name === "pizza-express";
  const local = name.startsWith("shopping-");
  const stages = trip.stages;
  return story((elapsed) => {
    const time = (elapsed + trip.phase) % WORLD_LOOP_SECONDS;
    const point = driveCamera(trip.camera, time);
    if (time < stages.outbound)
      return {
        point,
        actor: driver,
        status: pizza ? "Mit der Pizza zum Auto" : "Auf dem Weg zum Auto",
      };
    if (time < stages.walk)
      return {
        point,
        actor: car,
        status: pizza ? "Pizza unterwegs" : local ? "Auf dem Parkplatz" : "Auf dem Weg zum Einkauf",
      };
    const enter = "inside" in stages ? stages.inside : stages.delivery;
    if (time < enter)
      return { point, actor: driver, status: pizza ? "Zur Haustür" : "Zu Fuß zum Eingang" };
    if (time < stages.back)
      return pizza
        ? { point, actor: driver, status: "Pizzaübergabe" }
        : { point, status: "Im Laden" };
    if (time < stages.return) return { point, actor: driver, status: "Zurück zum Auto" };
    if (time < ("home" in stages ? stages.home : stages.parked))
      return { point, actor: car, status: "Rückfahrt" };
    if (time < stages.parked)
      return {
        point,
        actor: driver,
        status: pizza ? "Zurück zur Pizzeria" : "Mit dem Einkauf zur Tür",
      };
    return {
      point,
      actor: car,
      status: pizza ? "Zurück an der Pizzeria" : local ? "Geparkt" : "Wieder am Ausgangspunkt",
    };
  });
}
