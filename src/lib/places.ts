import atlas from "../data/atlas.json";
import region from "../data/region.json";

import { containsPoint } from "./map-footprint";

export const points = { ...region.points, ...atlas.points };
export type PlaceId = Exclude<keyof typeof points, "junction">;
export type Place = {
  id: string;
  name: string;
  kind: string;
  group: string;
  listed?: boolean;
  url: string;
  note?: string;
};
// In the static app only the old hash needs to survive for food entries.
// Local development and tests can read the original survey directly.
type CatalogEntry = Place | { id: string; group: "food" };
const catalog: CatalogEntry[] = process.env.NEXT_PUBLIC_MAP_CATALOG
  ? JSON.parse(process.env.NEXT_PUBLIC_MAP_CATALOG)
  : require("../../data/places.json");
export const restaurantIds = new Set(
  catalog.filter(({ group }) => group === "food").map(({ id }) => id),
);

function isMapped(place: CatalogEntry): place is Place & { id: PlaceId } {
  return place.group !== "food" && place.id !== "junction" && Object.hasOwn(points, place.id);
}
export const places = catalog.filter(isMapped).filter(({ id }) => {
  const [x, y] = points[id];
  return containsPoint(x, y);
});
