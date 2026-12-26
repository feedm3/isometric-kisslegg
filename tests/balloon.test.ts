import { expect, test } from "vitest";
import { duetPose } from "../src/lib/balloon-duet";
import { gooseBill } from "../src/lib/balloon-goose";
import {
  balloonApproaching,
  balloonAt,
  balloonBounds,
  balloonPoint,
  duetPoint,
} from "../src/lib/balloon-route";
import { groundMetres } from "../src/lib/cast-shadow";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { limitToLand, needsClouds } from "../src/lib/map-footprint";
import { sightseeingPoint } from "../src/lib/sightseeing";

test("the balloon circles the whole region with both cameras and the shadow in clear sky", () => {
  let length = 0,
    closest = Infinity,
    climb = 0;
  const gaps: number[] = [];
  const extent = [Infinity, Infinity, -Infinity, -Infinity];
  const rise = 3.8 * Math.cos((38 * Math.PI) / 180);
  let previous = balloonAt(-0.1);
  for (let frame = 0; frame < WORLD_LOOP_SECONDS * 10; frame++) {
    const time = frame / 10;
    const current = balloonAt(time);
    const { x, y, height, shadeX, shadeY } = current;
    const [u, v] = sightseeingPoint(time);
    closest = Math.min(closest, Math.hypot(x - u, y - 37 - v));
    extent[0] = Math.min(extent[0], x);
    extent[1] = Math.min(extent[1], y);
    extent[2] = Math.max(extent[2], x);
    extent[3] = Math.max(extent[3], y);
    const dh = height - previous.height;
    length += Math.hypot(...groundMetres(x - previous.x, y - previous.y + rise * dh));
    climb = Math.max(climb, Math.abs(dh) * 10);
    previous = current;
    const covered = balloonBounds.some(
      ([l, t, r, b]) => x - 34 >= l && y - 80 >= t && shadeX + 44 <= r && shadeY + 29 <= b,
    );
    const ready = (left: number, top: number) =>
      balloonApproaching(time - 3, { left, top, right: left + 5, bottom: top + 5 });
    const safe = [balloonPoint(time), duetPoint(time)].every(([cx, cy]) => {
      const land = limitToLand(cx, cy);
      return land.x === cx && land.y === cy;
    });
    if (
      !covered ||
      !safe ||
      !ready(x - 34, y - 80) ||
      !ready(shadeX + 44, shadeY + 29) ||
      needsClouds(x - 34, y - 80, shadeX + 44, shadeY + 29)
    )
      gaps.push(time);
  }
  expect(gaps.slice(0, 5)).toEqual([]);
  expect(extent[0]).toBeLessThan(-4400);
  expect(extent[1]).toBeLessThan(-1500);
  expect(extent[2]).toBeGreaterThan(7100);
  expect(extent[3]).toBeGreaterThan(6200);
  expect(length).toBeGreaterThan(11000);
  expect(length).toBeLessThan(12000);
  expect(climb).toBeLessThan(0.5);
  expect(closest).toBeGreaterThan(450);
});

test("the goose flies nose first through every turn, even during the dive and the clock wrap", () => {
  const tilt = Math.sin((38 * Math.PI) / 180);
  let worst = 0;
  let prev = duetPose(WORLD_LOOP_SECONDS - 1 / 30);
  let basket = balloonAt(-1 / 30);
  for (let i = 0; i < WORLD_LOOP_SECONDS * 30; i++) {
    const t = i / 30;
    const next = duetPose(t);
    const anchor = balloonAt(t);
    // Measure the direction of the actual breast from successive map positions.
    // A turn to tuck the flower under a wing may turn the bill, never the body.
    const dx = anchor.x + next.x - basket.x - prev.x;
    const dy = anchor.y + next.y - basket.y - prev.y;
    const { forwardX, forwardY } = next.bird;
    const delta = Math.atan2(dy, dx) - Math.atan2(forwardY * tilt, forwardX);
    worst = Math.max(worst, Math.abs(Math.atan2(Math.sin(delta), Math.cos(delta))));
    prev = next;
    basket = anchor;
  }
  expect((worst * 180) / Math.PI).toBeLessThan(14);
});

test("the loose flower returns to the moving bill and passes between the birds without jumping", () => {
  const gap = (t: number) => {
    const p = duetPose(t);
    const [x, y] = gooseBill(p.bird);
    return Math.hypot(p.x + x - p.fx, p.y + y - p.fy);
  };
  for (let lap = 0; lap < 720; lap += 45) {
    expect(gap(lap + 18.55)).toBeLessThan(0.01);
    expect(gap(lap + 22)).toBeGreaterThan(0.5);
    expect(gap(lap + 25)).toBeLessThan(0.01);
    expect(gap(lap + 32)).toBeLessThan(0.01);
    expect(gap(lap + 39.7)).toBeLessThan(0.01);
    for (const t of [12.4, 18.55, 25, 32, 39.7, 42.3, 45]) {
      const a = duetPose(lap + t - 0.0001);
      const b = duetPose((lap + t + 0.0001) % 720);
      expect(Math.hypot(a.fx - b.fx, a.fy - b.fy), String(lap + t)).toBeLessThan(0.01);
    }
  }
});
