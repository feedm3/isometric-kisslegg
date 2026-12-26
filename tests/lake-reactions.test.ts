import { expect, test } from "vitest";
import loops from "../src/data/encounter-loops.json";
import { closeSplash, crest, dart, shoals, swimPhase, tilt, wake } from "../src/lib/lake-motion";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";

// Pose numbers from the three scene painters. Read playback timing from
// the exported routes, independently of the fish animation.
for (const [id, school, pose, pass] of [
  ["knapp-am-haken-vorbei", shoals[0], 4, 2],
  ["platsch-am-obersee", shoals[1], 1, 1],
  ["seegespenst", shoals[2], 44, 0],
] as const) {
  const route = loops[id].routes[0];
  const contact = (pose / route.length - route.phase) * route.period;
  const near = contact + pass * route.period;
  const centre = (time: number) => {
    const wave = wake(school, time, 0);
    return wave && dart(wave, 0, 0);
  };

  test(`${id} only sends fish away on the close pass, with time to regroup`, () => {
    const reactions = [];
    for (let time = contact; time < WORLD_LOOP_SECONDS; time += route.period) {
      expect(centre(time + 0.1)).toBeUndefined();
      const peak = centre(time + 0.65);
      if (peak) {
        expect(peak.y).toBeGreaterThan(2);
        reactions.push(time);
      }
      expect(centre(time + 2.2)).toBeUndefined();
    }
    expect(reactions).toHaveLength(WORLD_LOOP_SECONDS / school.period);
    for (const [lap, time] of reactions.entries()) {
      expect(time).toBeCloseTo(near + lap * school.period, 6);
    }
    expect(centre(719.99)).toBeUndefined();
    expect(centre(0.01)).toBeUndefined();
    expect(centre(near + 0.65 + WORLD_LOOP_SECONDS)?.y).toBeCloseTo(centre(near + 0.65)?.y ?? 0, 6);
  });

  test(`${id} turns the nearer flank first and spreads the two sides apart`, () => {
    const early = wake(school, near + 0.24, 0);
    const peak = wake(school, near + 0.65, 0);
    if (!early || !peak) throw Error("The wake missed the school");
    expect(dart(early, 0, -3)?.y).toBeGreaterThan(0);
    expect(dart(early, 0, 3)).toBeUndefined();
    const left = dart(peak, -4, 0);
    const right = dart(peak, 4, 0);
    if (!left || !right) throw Error("The school did not split");
    expect(right.x - left.x).toBeGreaterThan(1.5);
  });

  test(`${id} sends a short wake ahead of the turn, then the fish steer back`, () => {
    const early = wake(school, near + 0.1, 0);
    const turning = wake(school, near + 0.5, 0);
    const returning = wake(school, near + 1.25, 0);
    if (!early || !turning || !returning) throw Error("Missing close pass");
    const first = crest(early, false);
    const front = crest(turning, false);
    const rear = crest(turning, true);
    if (!first || !front || !rear) throw Error("Missing wavefront");
    expect(dart(early, 0, 0)).toBeUndefined();
    expect(crest(early, true)).toBeUndefined();
    expect(front.radius).toBeGreaterThan(first.radius + 3);
    expect(front.radius).toBeGreaterThan(rear.radius);
    expect(front.radius).toBeLessThan(Math.hypot(early.contact.dx, early.contact.dy) - 3);
    expect(crest(returning, false)).toBeUndefined();
    expect(crest(returning, true)).toBeUndefined();
    expect(wake(school, near + route.period + 0.5, 0)).toBeUndefined();

    const out = dart(turning, 0, 0);
    const back = dart(returning, 0, 0);
    if (!out || !back) throw Error("Missing turn");
    expect(out.shine).toBeGreaterThan(0.9);
    expect(back.shine).toBe(0);
    // At zero base heading, the fish face along the offset while fleeing
    // and against it when rejoining the rest of the school.
    const outward = ({ x, y, turn }: typeof out) => x * Math.cos(turn) + y * Math.sin(turn);
    expect(outward(out)).toBeGreaterThan(0);
    expect(outward(back)).toBeLessThan(0);
  });
}

test("tap range is circular on the lake, including behind the fish", () => {
  const school = shoals[0];
  const x = school.x + 12 * Math.sin(swimPhase(school, 0));
  const y = school.y + 8 * tilt;
  expect(closeSplash(school, 0, x + 17, y)).toBeDefined();
  expect(closeSplash(school, 0, x + 19, y)).toBeUndefined();
  expect(closeSplash(school, 0, x, y - 11)).toBeDefined();
  expect(closeSplash(school, 0, x, y - 12)).toBeUndefined();
});
