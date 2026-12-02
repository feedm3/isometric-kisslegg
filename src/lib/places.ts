import catalog from "../../data/places.json";
import atlas from "../data/atlas.json";
import region from "../data/region.json";

import { containsPoint } from "./map-footprint";

export const points = { ...region.points, ...atlas.points };
export type PlaceId = Exclude<keyof typeof points, "junction">;
export type Section = "landmark" | "scenes";
export type Place = {
  id: string;
  name: string;
  kind: string;
  group: string;
  listed?: boolean;
  url: string;
  note?: string;
};
export function isMapped(place: Place): place is Place & { id: PlaceId } {
  return place.id !== "junction" && Object.hasOwn(points, place.id);
}
export const places = (catalog as Place[]).filter(isMapped).filter(({ id, group }) => {
  const [x, y] = points[id];
  return group !== "food" && containsPoint(x, y);
});
