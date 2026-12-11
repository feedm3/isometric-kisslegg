import { WORLD_LOOP_SECONDS } from "./map-clock";
import { containsPoint } from "./map-footprint";

export type RoadSchedule = {
  purpose: "through" | "home";
  laps: number;
  step: number;
  wideView: boolean;
  pace: [elapsed: number, pose: number, rate: number][];
  phases: [vehicle: number, phase: number][];
};

export type RoadSchedules = Record<string, RoadSchedule>;

export type RoadLookup = (course: string, pose: number) => number[] | undefined | null;

// The canvas may be replaced at every patch edge or disappear behind a roof.
// Follow the vehicle's timetable across the live patches, independent of artwork.
export function roadCamera(
  lookup: RoadLookup,
  course: string,
  schedule: RoadSchedule,
  phase: number,
) {
  let previous = -1;
  return (elapsed: number) => {
    const pose = roadPosition(schedule, elapsed, phase);
    // Both ends of the route are offstage. A resumed tab may skip the exit.
    if (pose < previous - 1) return null;
    previous = pose;
    const point = lookup(course, pose);
    return point && !containsPoint(point[0], point[1]) ? null : point;
  };
}

export function roadPosition(schedule: RoadSchedule, elapsed: number, phase: number) {
  const lapSeconds = WORLD_LOOP_SECONDS / schedule.laps;
  const withinLap = (((elapsed + phase) % lapSeconds) + lapSeconds) % lapSeconds;
  const { pace } = schedule;
  let left = 0;
  let right = pace.length - 1;
  while (left + 1 < right) {
    const middle = (left + right) >>> 1;
    if (pace[middle][0] <= withinLap) left = middle;
    else right = middle;
  }
  const [startTime, startPose, startRate] = pace[left];
  const [endTime, endPose, endRate] = pace[right];
  const duration = endTime - startTime;
  const u = (withinLap - startTime) / duration;
  const span = endPose - startPose;
  const initial = startRate * duration;
  const final = endRate * duration;
  const quadratic = 3 * span - 2 * initial - final;
  const cubic = initial + final - 2 * span;
  return startPose + u * (initial + u * (quadratic + u * cubic));
}
