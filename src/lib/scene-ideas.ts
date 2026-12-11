import atlas from "../data/atlas.json";
import { containsPoint } from "./map-footprint";
import { type MapView, maximumZoom } from "./map-url";

export type SceneIdea = {
  id: number;
  view: MapView;
  description: string;
  showInSidebar: boolean;
};

const storageKey = "isometric-kisslegg.scene-ideas.v1";

function validIdea(idea: SceneIdea) {
  const view = idea?.view;
  return (
    Number.isSafeInteger(idea?.id) &&
    Number.isFinite(view?.x) &&
    Number.isFinite(view?.y) &&
    containsPoint(view.x, view.y) &&
    Number.isFinite(view.zoom) &&
    view.zoom >= -5 &&
    view.zoom <= maximumZoom &&
    typeof idea.description === "string" &&
    idea.description.trim() &&
    typeof idea.showInSidebar === "boolean"
  );
}

export function loadIdeas(): { ideas: SceneIdea[]; temporary: boolean } {
  try {
    const ideas = JSON.parse(localStorage.getItem(storageKey) ?? "[]");
    if (Array.isArray(ideas) && ideas.every(validIdea)) return { ideas, temporary: false };
  } catch {
    // Storage can be blocked or contain unreadable data. Preserve any previous copy.
  }
  return { ideas: [], temporary: true };
}

export function storeIdeas(ideas: SceneIdea[]) {
  localStorage.setItem(storageKey, JSON.stringify(ideas));
}

export function exportIdeas(ideas: SceneIdea[], version: string) {
  const data = {
    atlas: "Isometric Kißlegg",
    version,
    instructions:
      "Implement each scene near its point. Adjust the placement to fit the terrain and artwork. Register it in src/lib/map-activities.ts with ambient set to the inverse of showInSidebar.",
    coordinates: `Native atlas pixels at zoom ${atlas.nativeZoom}, x right, y down. Open each relative link on the atlas to inspect the site.`,
    scenes: ideas.map(({ description, showInSidebar, view: { x, y, zoom } }, i) => ({
      number: i + 1,
      description,
      showInSidebar,
      point: [x, y],
      link: `/?view=${x},${y},${zoom}`,
    })),
  };
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  const url = URL.createObjectURL(blob);
  link.href = url;
  link.download = "kisslegg-szenenideen.json";
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
