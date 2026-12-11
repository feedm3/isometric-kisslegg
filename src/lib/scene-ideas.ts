import atlas from "../data/atlas.json";
import { containsPoint } from "./map-footprint";
import { formatMapView, type MapView, maximumZoom, minimumZoom } from "./map-url";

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
    view.zoom >= minimumZoom &&
    view.zoom <= maximumZoom &&
    typeof idea.description === "string" &&
    idea.description.trim() &&
    typeof idea.showInSidebar === "boolean"
  );
}

type Collection = { ideas: SceneIdea[]; temporary: boolean };
export type IdeaInput = Omit<SceneIdea, "id">;

export function loadIdeas(): Collection {
  try {
    const ideas = JSON.parse(localStorage.getItem(storageKey) ?? "[]");
    if (Array.isArray(ideas) && ideas.every(validIdea)) return { ideas, temporary: false };
  } catch {
    // Storage can be blocked or contain unreadable data. Preserve any previous copy.
  }
  return { ideas: [], temporary: true };
}

export function watchIdeas(refresh: (collection: Collection) => void) {
  function sync() {
    const current = loadIdeas();
    if (!current.temporary) refresh(current);
  }
  function changed(event: StorageEvent) {
    if (event.key === storageKey || event.key === null) sync();
  }
  window.addEventListener("storage", changed);
  window.addEventListener("pageshow", sync);
  // Catch edits made while this tab was working on its own draft.
  sync();
  return () => {
    window.removeEventListener("storage", changed);
    window.removeEventListener("pageshow", sync);
  };
}

// A draft owns its original snapshot. Never apply its list index to a newer
// collection: another tab may have inserted, changed or deleted an idea.
export async function updateIdea(
  snapshot: Collection,
  original: SceneIdea | undefined,
  input: IdeaInput | null,
) {
  function commit() {
    const stored = snapshot.temporary ? snapshot : loadIdeas();
    const ideas = [...(stored.temporary ? snapshot.ideas : stored.ideas)];
    const index = ideas.findIndex((idea) => idea.id === original?.id);
    if (original && JSON.stringify(ideas[index]) !== JSON.stringify(original))
      return { ...stored, conflict: true };

    if (input === null) {
      if (index >= 0) ideas.splice(index, 1);
    } else if (original) {
      ideas[index] = { id: original.id, ...input };
    } else {
      ideas.push({ id: (ideas.at(-1)?.id ?? 0) + 1, ...input });
    }

    if (!stored.temporary) {
      try {
        localStorage.setItem(storageKey, JSON.stringify(ideas));
        return { ideas, temporary: false, conflict: false };
      } catch {
        // Preserve the full collection in memory for immediate export.
      }
    }
    return { ideas, temporary: true, conflict: false };
  }

  // Serialize the read/modify/write across tabs when Web Locks are available.
  try {
    if (!snapshot.temporary && navigator.locks)
      return await navigator.locks.request(storageKey, commit);
  } catch {
    // Some privacy settings also block the lock manager.
  }
  return commit();
}

export function exportIdeas(ideas: SceneIdea[], version: string) {
  const data = {
    atlas: "Isometric Kißlegg",
    version,
    instructions:
      "Implement each scene near its point. Adjust the placement to fit the terrain and artwork. Register it in src/lib/map-activities.ts. For showInSidebar=true use ambient=false and add a guide thumbnail. For false use ambient=true and excludeFromSurprise=true so visitors must discover it on the map.",
    coordinates: `Native atlas pixels at zoom ${atlas.nativeZoom}, x right, y down. Open each relative link on the atlas to inspect the site.`,
    scenes: ideas.map(({ description, showInSidebar, view }, i) => ({
      number: i + 1,
      description,
      showInSidebar,
      point: [view.x, view.y],
      link: `/?view=${formatMapView(view)}`,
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
