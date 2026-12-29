import coverage from "../src/data/rail-masks.json" with { type: "json" };
import timetable from "../src/data/railway-turnbacks.json" with { type: "json" };
import station from "../src/data/station.json" with { type: "json" };

/**
 * trainService stays between the station stop and each terminal, including
 * dwell and reversal. Cameras only affect which coaches can be seen.
 * @returns {Set<string>}
 */
export function unusedRailMasks() {
  const unused = new Set();
  for (const [id, pages] of Object.entries(coverage)) {
    const train = station.services.find((service) => service.id === id);
    const excursions = timetable.services[id]?.excursions;
    if (!train?.coaches?.length || !excursions?.length) continue;
    const centers = [train.stop, ...excursions.map(({ terminal }) => terminal)];
    const shifts = train.coaches.map(({ shift }) => shift);
    if (!centers.every(Number.isFinite) || !shifts.every(Number.isFinite)) continue;
    const min = Math.min(...centers) + Math.min(...shifts);
    const max = Math.max(...centers) + Math.max(...shifts);
    // Match railMasks.at on signed distances. Allow one extra quarter-metre
    // sample at each end in case interpolation rounds across a page edge.
    const slots = 128 * 4;
    const first = Math.floor((Math.round(min * 4) - 1) / slots);
    const last = Math.floor((Math.round(max * 4) + 1) / slots);
    for (const page of pages) {
      if (page < first || page > last) unused.add(`rail-masks/${id}-${page}.pack`);
    }
  }
  return unused;
}
