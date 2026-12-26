export type RoadSchedule = {
  purpose: "through" | "home";
  laps: number;
  step: number;
  wideView: boolean;
  pace: [elapsed: number, pose: number, rate: number][];
  phases: [vehicle: number, phase: number][];
};

export type RoadSchedules = Record<string, RoadSchedule>;

// The road baker rounds the curve to ten decimal places. Adding the
// parking interval can leave extra precision in the elapsed time.
export const paceScale = 1e10;
type Entry = [string, Omit<RoadSchedule, "pace"> & { pace: number }, sharedCurve?: string];
type Packed = { courses: Entry[]; exactTimes: Record<number, number> };

function read48(data: DataView, start: number) {
  return data.getUint32(start, true) + data.getUint16(start + 4, true) * 2 ** 32;
}

export function decodeRoadSchedules(bytes: Uint8Array): RoadSchedules {
  const size = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(0, true);
  const start = 4 + size;
  const header: Entry[] | Packed = JSON.parse(new TextDecoder().decode(bytes.subarray(4, start)));
  const courses = Array.isArray(header) ? header : header.courses;
  const exactTimes = Array.isArray(header) ? undefined : header.exactTimes;
  // Both formats group like bytes by column for gzip. The baker keeps
  // Float64 triples. The web export uses 6 + 2 + 6 bytes per distinct row.
  const stride = exactTimes ? 14 : 24;
  if ((bytes.length - start) % stride) throw new Error("Invalid road pace length");
  const rows = new Uint8Array(bytes.length - start);
  let source = start;
  for (let column = 0; column < stride; column++) {
    for (let i = column; i < rows.length; i += stride) rows[i] = bytes[source++];
  }
  const view = new DataView(rows.buffer);
  const schedules: RoadSchedules = {};
  let offset = 0;
  for (const [course, metadata, sharedCurve] of courses) {
    const count = metadata.pace;
    if (sharedCurve !== undefined) {
      const pace = schedules[sharedCurve]?.pace;
      if (!pace || pace.length !== count) throw new Error("Missing shared road curve");
      schedules[course] = { ...metadata, pace };
      continue;
    }
    if (!Number.isSafeInteger(count) || count < 2 || offset + count * stride > rows.length)
      throw new Error(`Invalid pace length for road course ${course}`);
    const pace: RoadSchedule["pace"] = new Array(count);
    let elapsed = 0;
    let pose = 0;
    for (let i = 0; i < count; i++, offset += stride) {
      if (exactTimes) {
        elapsed += read48(view, offset);
        pose += view.getUint16(offset + 6, true);
        pace[i] = [
          exactTimes[offset / stride] ?? elapsed / paceScale,
          pose,
          read48(view, offset + 8) / paceScale,
        ];
      } else {
        pace[i] = [
          view.getFloat64(offset, true),
          view.getFloat64(offset + 8, true),
          view.getFloat64(offset + 16, true),
        ];
      }
    }
    schedules[course] = { ...metadata, pace };
  }
  if (offset !== rows.length) throw new Error("Unclaimed road schedule bytes");
  return schedules;
}
