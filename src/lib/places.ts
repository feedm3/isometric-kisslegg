import catalog from "../../data/places.json";
import atlas from "../data/atlas.json";
import region from "../data/region.json";

import { containsPoint } from "./map-footprint";

export const points = { ...region.points, ...atlas.points };
export type PlaceId = Exclude<keyof typeof points, "junction">;
export type Section = "landmark" | "scenes" | "food";
export type Place = {
  id: string;
  name: string;
  kind: string;
  group: string;
  url: string;
  note?: string;
  address?: string;
  village?: string;
};
export function isMapped(place: Place): place is Place & { id: PlaceId } {
  return place.id !== "junction" && Object.hasOwn(points, place.id);
}
export const places = (catalog as Place[]).filter(isMapped).filter(({ id }) => {
  const [x, y] = points[id];
  return containsPoint(x, y);
});
