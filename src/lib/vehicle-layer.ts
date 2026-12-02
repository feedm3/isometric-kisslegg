import atlas from "../data/atlas.json";
import { detailCodes } from "./model-art";
import { loadSprites, type StreetScene, streetSprite } from "./street-sprites";
import { Traffic, vehicleOpacity } from "./traffic";

const glazes = [undefined, "#36566350", "#e8ddbe60", "#283f444a", undefined, "#ce87504a"];

export async function vehicleLayer(
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
): Promise<StreetScene> {
  const { routes, step } = atlas.traffic;
  const spritesheet = await loadSprites(
    atlas.traffic,
    "/map/traffic.bin",
    "/map/cars.webp",
    signal,
  );
  const modelCode = detailCodes("traffic-models.bin", signal, refresh);
  const book = {
    ...spritesheet,
    model(frame: number) {
      const code = modelCode(frame);
      if (code) return { path: `vehicle-art/town-${Math.abs(code)}.webp`, clipped: code < 0 };
    },
  };
  const model = new Traffic(routes, step);
  const sprites = model.cars.map((car, index) =>
    streetSprite(book, pane, "vehicle", String(car.route), {
      density: atlas.traffic.density,
      positionScale: atlas.traffic.positionScale,
      glaze: glazes[index % glazes.length],
    }),
  );
  // The junction owns a stateful crossing reservation. Keep its last state
  // offscreen and resume with a bounded step rather than replaying missed frames.
  let previous: number | undefined;
  const paint: StreetScene = (seconds, view) => {
    model.advance(seconds - (previous ?? seconds));
    previous = seconds;
    model.cars.forEach((car, index) => {
      const route = routes[car.route];
      const pose = Math.floor(car.pose);
      const alpha = vehicleOpacity(car.route, car.pose, route.length, step);
      const next = Math.min(pose + 1, route.length - 1);
      sprites[index](route.offset + pose, alpha, view, route.offset + next, car.pose - pose);
    });
  };
  paint.hide = () => {
    for (const sprite of sprites) sprite.hide();
  };
  return paint;
}
