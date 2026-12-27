import { describe, expect, it } from "vitest";
import site from "../src/data/achweg.json";
import { paintOverhead } from "../src/lib/achweg-overhead";
import { paintAchwegParty } from "../src/lib/hausparty-art";

function drawing(seconds: number, render = paintAchwegParty) {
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
  render(ctx, seconds);
  return commands;
}

describe("house party on the map", () => {
  it("keeps the overhead light and dance poses periodic in the atlas clock", () => {
    expect(drawing(0, paintOverhead)).toEqual(drawing(720, paintOverhead));
    expect(drawing(0.25, paintOverhead)).toEqual(drawing(720.25, paintOverhead));
    expect(drawing(519, paintOverhead)).not.toEqual(drawing(520.25, paintOverhead));
  });

  it("uses the same pose across each 720-second clock wrap", () => {
    expect(drawing(0)).toEqual(drawing(720));
    expect(drawing(719.75)).toEqual(drawing(-0.25));
    expect(drawing(0.25)).toEqual(drawing(720.25));
  });

  it("stages a busier party and clips the terrace separately from the windows", () => {
    expect(site.deckOccluders.length).toBeGreaterThan(0);
    expect(drawing(458).length).toBeGreaterThan(drawing(0).length);
    expect(drawing(458)).toContainEqual(["globalCompositeOperation", "destination-out"]);
    expect(drawing(458).filter(([name]) => name === "clip")).toHaveLength(site.windows.length);
  });
});
