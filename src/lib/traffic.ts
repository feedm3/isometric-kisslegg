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

// The baker groups the 24 bytes of each Float64 pace triple by byte position
// for gzip. Restore them once per timetable, before any animation begins.
export function decodeRoadSchedules(bytes: Uint8Array): RoadSchedules {
  const header = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const start = 4 + header.getUint32(0, true);
  type Entry = [string, Omit<RoadSchedule, "pace"> & { pace: number }];
  const courses: Entry[] = JSON.parse(new TextDecoder().decode(bytes.subarray(4, start)));
  const rows = new Uint8Array(bytes.length - start);
  let source = start;
  for (let column = 0; column < 24; column++) {
    for (let i = column; i < rows.length; i += 24) rows[i] = bytes[source++];
  }
  const view = new DataView(rows.buffer);
  const schedules: RoadSchedules = {};
  let offset = 0;
  for (const [course, metadata] of courses) {
    const count = metadata.pace;
    if (!Number.isSafeInteger(count) || count < 2 || offset + count * 24 > rows.length)
      throw new Error(`Invalid pace length for road course ${course}`);
    const pace: RoadSchedule["pace"] = new Array(count);
    for (let i = 0; i < count; i++, offset += 24) {
      pace[i] = [
        view.getFloat64(offset, true),
        view.getFloat64(offset + 8, true),
        view.getFloat64(offset + 16, true),
      ];
    }
    schedules[course] = { ...metadata, pace };
  }
  if (offset !== rows.length) throw new Error("Unclaimed road schedule bytes");
  return schedules;
}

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
