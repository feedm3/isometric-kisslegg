import { describe, expect, it } from "vitest";
import { drawHausparty, hauspartyChapters } from "../src/lib/hausparty-art";

function drawing(seconds: number) {
  const commands: (string | number)[][] = [];
  const ctx = new Proxy(
    {},
    {
      get(_target, key) {
        return (...args: number[]) => commands.push([String(key), ...args]);
      },
      set(_target, key, value: string | number) {
        commands.push([String(key), value]);
        return true;
      },
    },
  ) as CanvasRenderingContext2D;
  drawHausparty(ctx, seconds);
  return commands;
}

describe("house-party cutaway", () => {
  it("uses the same scene on both sides of each 720-second clock wrap", () => {
    expect(drawing(0)).toEqual(drawing(720));
    expect(drawing(719.75)).toEqual(drawing(-0.25));
    expect(drawing(0.25)).toEqual(drawing(720.25));
  });

  it("has sorted chapters and visibly distinct opening and finale", () => {
    const starts = hauspartyChapters.map(({ start }) => start);
    expect(starts).toEqual([...starts].sort((a, b) => a - b));
    expect(starts[0]).toBe(0);
    expect(starts.at(-1)).toBeLessThan(720);
    expect(drawing(508).length).toBeGreaterThan(drawing(0).length);
  });
});
