import { expect, test, vi } from "vitest";
import { fetchMapAsset } from "../src/lib/map-asset";
import { loadMapTexture } from "../src/lib/map-texture";

vi.mock("../src/lib/map-asset", () => ({
  isStaticExport: true,
  fetchMapAsset: vi.fn(),
  mapImage: () => ({
    src: "",
    async decode() {
      if ((await (await fetch(this.src)).text()) === "!") throw Error("Damaged image");
    },
  }),
}));

test("a damaged companion can recover while its neighbour keeps the first sheet", async () => {
  vi.mocked(fetchMapAsset)
    .mockResolvedValueOnce(new Response("a!"))
    .mockResolvedValueOnce(new Response("ab"));
  const scene = new AbortController();
  const first = new AbortController();
  const second = new AbortController();
  const cell = (start: number, controller: AbortController) =>
    loadMapTexture(
      `scene-dressing/test/close.pack#${start},1.webp`,
      controller.signal,
      "auto",
      scene.signal,
    );

  await cell(0, first);
  await expect(cell(1, second)).rejects.toThrow("Damaged image");
  second.abort();
  await cell(1, new AbortController());
  first.abort();
  // The old first cell has gone away. Its replacement can reuse the repaired pack.
  await cell(0, new AbortController());
  expect(fetchMapAsset).toHaveBeenCalledTimes(2);
});
