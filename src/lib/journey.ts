import journeys from "../data/driver-journeys.json";
import type drives from "../data/resident-drives.json";
import { cameraTrack, driveCamera, driverPosition } from "./resident-drives-camera";
import type { View } from "./street-sprites";

export type StoryAt = (elapsed: number) => { point: number[]; status: string; actor?: string };

function story(storyAt: StoryAt) {
  return { storyAt, pointAt: (elapsed: number) => storyAt(elapsed).point };
}

// The two neighbourhood visits already ship an independent drive timetable and
// walk. Keep the entrance in view while the driver is inside.
export function residentJourney(drive: (typeof drives)[number]) {
  const walk = drive.walking;
  if (!walk)
    return { pointAt: (elapsed: number) => driveCamera(cameraTrack(drive), elapsed + drive.phase) };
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
    const point = driveCamera(cameraTrack(drive), time);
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

// Only these four scenes consist entirely of a car and its own driver.
// The pizza recipient and other shoppers can remain at their own sites.
export function errandApproach(name: string) {
  if (
    name !== "einkaufsfahrt" &&
    name !== "besorgung-aldi" &&
    name !== "besorgung-netto" &&
    name !== "besorgung-edeka"
  )
    return;
  const trip = journeys[name];
  return (elapsed: number, view: View) => {
    const [x, y] = driveCamera(cameraTrack(trip), elapsed + trip.phase);
    // At most 88 native pixels from driver to parked car, four seconds
    // at 34 px/s, plus one full 32 px cell for the body and its shadow.
    const margin = 256;
    return (
      x >= view.left - margin &&
      x <= view.right + margin &&
      y >= view.top - margin &&
      y <= view.bottom + margin
    );
  };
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
  return story((elapsed) => {
    const time = (elapsed + trip.phase) % trip.period;
    const point = driveCamera(cameraTrack(trip), time);
    if (time < trip.outbound)
      return {
        point,
        actor: driver,
        status: pizza ? "Mit der Pizza zum Auto" : "Auf dem Weg zum Auto",
      };
    for (const visit of trip.visits) {
      if (time < visit.walk)
        return {
          point,
          actor: car,
          status: pizza
            ? "Pizza unterwegs"
            : local
              ? "Auf dem Parkplatz"
              : "Auf dem Weg zum Einkauf",
        };
      if (time < visit.enter)
        return { point, actor: driver, status: pizza ? "Zur Haustür" : "Zu Fuß zum Eingang" };
      if (time < visit.back)
        return pizza
          ? { point, actor: driver, status: "Pizzaübergabe" }
          : { point, status: "Im Laden" };
      if (time < visit.depart) return { point, actor: driver, status: "Zurück zum Auto" };
    }
    if (time < trip.home) return { point, actor: car, status: "Rückfahrt" };
    if (time < trip.parked)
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
