import { afterEach, expect, test, vi } from "vitest";
import { bikeRiders } from "../src/lib/bike-riders";

const start = { left: 3700, top: 3300, right: 3740, bottom: 3330, density: 21 };
const south = { left: 3630, top: 3440, right: 3670, bottom: 3480, density: 21 };

function open() {
  class Element {
    hidden = false;
    style = { transform: "", width: "", height: "", padding: "" };
    dataset = {};
    width = 0;
    height = 0;
    closest = vi.fn();
    setAttribute = vi.fn();
    removeAttribute = vi.fn();
    clearRect = vi.fn();
    setTransform = vi.fn();
    getContext() {
      const noop = () => {};
      return {
        canvas: this,
        clearRect: this.clearRect,
        setTransform: this.setTransform,
        beginPath: noop,
        moveTo: noop,
        lineTo: noop,
        closePath: noop,
        ellipse: noop,
        stroke: noop,
        fill: noop,
      };
    }
  }
  vi.stubGlobal("document", { createElement: () => new Element() });
  const nodes: Element[] = [];
  const pane = { append: (node: Element) => nodes.push(node), prepend: vi.fn() };
  const paint = bikeRiders(pane as unknown as HTMLElement);
  const [shadow, first, , second, , third] = nodes;
  return { paint, shadow, first, second, third };
}

afterEach(() => {
  vi.unstubAllGlobals();
});

test("the cropped painting keeps the 22 px rotation and picking box at every density", () => {
  const { paint, first } = open();
  for (let density = 1; density <= 24; density++) {
    paint(1, { ...start, density });
    const [top, side, bottom] = first.style.padding.split(" ").map(Number.parseFloat);
    const [sx, , , sy, dx, dy] = first.setTransform.mock.lastCall ?? [];
    expect(first.style.width).toBe("22px");
    expect(first.style.height).toBe("22px");
    expect(first.width).toBeLessThan(22 * density);
    expect(first.width / density + 2 * side).toBe(22);
    expect(first.height / density + top + bottom).toBe(22);
    // The logical ground point of the unrotated bicycle stays at (11, 16).
    expect(side + (11 * sx + dx) / density).toBe(11);
    expect(top + (16 * sy + dy) / density).toBe(16);
  }
});

test("a pan between pedal beats reveals the right rider without advancing the pose", () => {
  const { paint, shadow, first, second, third } = open();
  paint(0, start);
  const pose = first.style.transform;
  expect(first.clearRect).toHaveBeenCalledOnce();
  expect(shadow.hidden).toBe(false);
  expect(second.clearRect).not.toHaveBeenCalled();
  paint(0.05, south);
  expect(first.hidden).toBe(true);
  expect(shadow.hidden).toBe(true);
  expect(second.hidden).toBe(false);
  expect(second.clearRect).toHaveBeenCalledOnce();
  paint(0.05, start);
  expect(first.hidden).toBe(false);
  expect(shadow.hidden).toBe(false);
  expect(first.style.transform).toBe(pose);
  expect(first.clearRect).toHaveBeenCalledOnce();
  expect(second.hidden).toBe(true);
  expect(third.clearRect).not.toHaveBeenCalled();
});

test("the upper edge of a backflip and its ground shadow survive separate paused views", () => {
  const { paint, first, shadow } = open();
  paint(1, south);
  expect(first.hidden).toBe(true);
  // During the first flip the centre is near y=3301 and the ground is at y=3319.
  paint(1, { ...start, top: 3270, bottom: 3289 });
  expect(first.hidden).toBe(false);
  expect(first.style.transform).toContain("rotate(");
  paint(1, { ...start, top: 3319 });
  expect(shadow.hidden).toBe(false);
  expect(shadow.style.transform).toContain("scale(");
  paint(2, { ...start, right: 3780 });
  expect(first.hidden).toBe(false);
  expect(shadow.hidden).toBe(true);
  expect(first.style.transform).not.toContain("rotate(");
});

test("after a long seek, the lap seam and a scene release restore the paused rider", () => {
  const { paint, shadow, first } = open();
  paint(0.01, start);
  const pose = first.style.transform;
  paint(22, start);
  expect(first.hidden).toBe(true);
  paint(719.99, start);
  expect(first.hidden).toBe(false);
  expect(first.style.transform).not.toBe(pose);
  paint(0.01, start);
  expect(first.style.transform).toBe(pose);
  paint.hide?.();
  expect(first.width).toBe(1);
  first.clearRect.mockClear();
  paint(0.01, start);
  expect(first.clearRect).toHaveBeenCalledOnce();
  expect(first.style.transform).toBe(pose);
  expect(shadow.hidden).toBe(false);
});
