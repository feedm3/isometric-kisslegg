import { WORLD_LOOP_SECONDS } from "./map-clock";
import { containsPoint } from "./map-footprint";
import type { RoadSchedule } from "./road-schedules";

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

function lapTime(schedule: RoadSchedule, elapsed: number, phase: number) {
  const lapSeconds = WORLD_LOOP_SECONDS / schedule.laps;
  return (((elapsed + phase) % lapSeconds) + lapSeconds) % lapSeconds;
}

export function roadPosition(schedule: RoadSchedule, elapsed: number, phase: number) {
  return interpolate(schedule.pace, lapTime(schedule, elapsed, phase));
}

// Each patch covers only part of a journey. The baker checks that the curve
// never reverses. Keep the knots strictly outside the patch so we include
// the whole entry and exit curves, even when a car parks on a boundary.
export function roadPatchPosition(schedule: RoadSchedule, firstPose: number, lastPose: number) {
  const { pace } = schedule;
  let before = 0;
  let after = pace.length - 1;
  while (before + 1 < after && pace[before + 1][1] < firstPose) before++;
  while (after - 1 > before && pace[after - 1][1] > lastPose) after--;
  const enter = pace[before][0];
  const leave = pace[after][0];
  function position(elapsed: number, phase: number) {
    const time = lapTime(schedule, elapsed, phase);
    if (time < enter || time > leave) return;
    return interpolate(pace, time);
  }
  // Keep the entire second containing an arrival or departure. A phase can
  // wrap inside that second, so also check the beginning of the next lap.
  const lap = WORLD_LOOP_SECONDS / schedule.laps;
  return Object.assign(position, {
    visits(second: number, phase: number) {
      const time = lapTime(schedule, second, phase);
      return (time <= leave && time + 1 >= enter) || time + 1 >= lap + enter;
    },
  });
}

function interpolate(pace: RoadSchedule["pace"], withinLap: number) {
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
