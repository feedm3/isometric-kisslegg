import { expect, test, vi } from "vitest";
import type { MapTexture } from "../src/lib/map-texture";
import { blockSprite, type PackedMask } from "../src/lib/sprite-occlusion";

test("packed cuts follow the visible body over the rim and shadow without reading every pose", () => {
  const cell = 9;
  const image = { width: cell * 8, height: cell * 8 } as MapTexture;
  const pixels = () => new Uint8ClampedArray(cell * cell * 4);
  const body = pixels();
  const shown = pixels();
  // The left pixel wins each equal-distance tie on an odd column.
  for (const [row, pattern] of ["10101", "01100", "00111"].entries()) {
    for (let col = 0; col < pattern.length; col++) {
      const alpha = ((row + 3) * cell + col * 2) * 4 + 3;
      body[alpha] = col === 0 ? 1 : 255;
      if (pattern[col] === "1") shown[alpha] = body[alpha];
    }
  }
  let samples = body;
  let cut = pixels();
  const read = vi.fn(() => ({ data: samples }));
  const allocate = vi.fn(() => ({ data: pixels() }));
  const scratch = {
    clearRect() {},
    getImageData: read,
    createImageData: allocate,
    putImageData: ({ data }: ImageData) => {
      cut = data;
    },
  } as unknown as CanvasRenderingContext2D;
  const target = { drawImage() {} } as unknown as CanvasRenderingContext2D;
  const paint = vi.fn(() => {
    samples = shown;
  });
  function draw(mask?: PackedMask) {
    blockSprite(
      target,
      image,
      0,
      1,
      cell,
      2,
      16,
      scratch,
      paint,
      () => {
        samples = body;
      },
      [0, 0, cell, cell],
      mask,
    );
    return Array.from({ length: cell }, (_, y) =>
      Array.from({ length: cell }, (_, x) => (cut[(y * cell + x) * 4 + 3] ? "#" : ".")).join(""),
    );
  }

  const expected = [
    "..##..##.",
    "..##..##.",
    "..##..##.",
    "..##..##.",
    "##....###",
    "####.....",
    "####.....",
    "####.....",
    "####.....",
  ];
  // Three station poses share the same heading. The second cuts the
  // middle of the body and the third hides the whole vehicle.
  const bytes = new Uint8Array([255, 0xd5, 0, 255, 0x70, 0]);
  expect(draw({ bytes, column: 1, stride: 3 })).toEqual(expected);
  expect(draw({ bytes, column: 2, stride: 3 })).toEqual(Array(cell).fill("#########"));
  expect(draw({ bytes, column: 0, stride: 3 })).toEqual(Array(cell).fill("........."));
  // Road patches keep each mask contiguous after the heading byte.
  expect(draw({ bytes: new Uint8Array([8, 0xd5, 0x70]), column: 1, stride: 1 })).toEqual(expected);
  expect(read).toHaveBeenCalledOnce();
  expect(allocate).toHaveBeenCalledOnce();
  expect(paint).not.toHaveBeenCalled();
  // Baked actors supply painted pixels, even if they reuse the same image.
  expect(draw()).toEqual(expected);
  expect(paint).toHaveBeenCalledOnce();
});
