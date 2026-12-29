import drives from "../data/resident-drives.json";
import { lazyLoop } from "./lazy-loop";
import type { LoopManifest } from "./looping-scene";
import { checkMapRelease } from "./map-release";
import { cameraTrack, driveCamera, driverPosition } from "./resident-drives-camera";
import type { StreetScene, View } from "./street-sprites";

const manifests: Record<string, () => Promise<{ default: LoopManifest }>> = {
  "kleine-feierabendrunde": () => import("../data/resident-drives/kleine-feierabendrunde.json"),
  "grosse-landpartie": () => import("../data/resident-drives/grosse-landpartie.json"),
  "einkauf-im-viertel": () => import("../data/resident-drives/einkauf-im-viertel.json"),
  "besuch-beim-gartenfest": () => import("../data/resident-drives/besuch-beim-gartenfest.json"),
};

function nearby(view: View, point?: number[]) {
  // Allow for the silhouette and roughly one second's driving into view.
  const margin = 32;
  return (
    !!point &&
    point[0] >= view.left - margin &&
    point[0] <= view.right + margin &&
    point[1] >= view.top - margin &&
    point[1] <= view.bottom + margin
  );
}

export function residentDrive(id: string) {
  const drive = drives.find((trip) => trip.id === id);
  if (!drive || !Object.hasOwn(manifests, id))
    throw new Error(`Unknown neighbourhood drive: ${id}`);
  const { title } = drive;
  const label = `${title} folgen`;
  const load = lazyLoop(manifests[id], `resident-drive-${id}/actors`, undefined, "resident-drive");

  return async (
    pane: HTMLElement,
    signal: AbortSignal,
    refresh: () => void,
    report: (failed: boolean) => void,
  ): Promise<StreetScene> => {
    signal.throwIfAborted();
    const camera = cameraTrack(drive);
    let paint: StreetScene | undefined;
    let request: AbortController | undefined;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let failed = false;
    let invalid = false;

    function attach() {
      const controller = new AbortController();
      request = controller;
      const slot = document.createElement("div");
      slot.dataset.sceneTitle = title;
      load(slot, controller.signal, refresh)
        .then((scene) => {
          if (controller.signal.aborted || signal.aborted) return;
          const car = slot.querySelector<HTMLCanvasElement>(`canvas[data-route="${id}"]`);
          if (!car) {
            // This released sprite book cannot produce the registered car on a later retry.
            invalid = true;
            throw new Error(`Missing car for neighbourhood drive: ${id}`);
          }
          car.dataset.mapActivity = id;
          const driver = slot.querySelector<HTMLCanvasElement>(`canvas[data-route="${id}-driver"]`);
          if (driver) driver.dataset.mapActivity = id;
          car.removeAttribute("aria-hidden");
          car.setAttribute("role", "button");
          car.setAttribute("aria-label", label);
          car.tabIndex = 0;
          pane.append(slot);
          paint = scene;
          if (failed) report(false);
          failed = false;
          refresh();
        })
        .catch(() => {
          if (controller.signal.aborted || signal.aborted) return;
          controller.abort();
          checkMapRelease();
          if (!failed) report(true);
          failed = true;
          if (!invalid) {
            retry = setTimeout(() => {
              retry = undefined;
              if (wanted) refresh();
            }, 30000);
          }
        })
        .finally(() => {
          if (!paint && request === controller) request = undefined;
        });
    }

    let previousView: View | undefined;
    let checked = -1;
    let wanted = false;
    function hide() {
      previousView = undefined;
      wanted = false;
      if (!paint) {
        request?.abort();
        request = undefined;
      }
      paint?.hide?.();
    }
    signal.addEventListener(
      "abort",
      () => {
        clearTimeout(retry);
        request?.abort();
        paint = undefined;
        if (failed) report(false);
      },
      { once: true },
    );
    const draw = (elapsed: number, view: View) => {
      const quarter = Math.floor(elapsed * 4);
      if (previousView !== view || checked !== quarter) {
        previousView = view;
        checked = quarter;
        const time = (elapsed + drive.phase) % drive.period;
        const visible =
          nearby(view, driveCamera(camera, time)) ||
          (drive.walking && nearby(view, driverPosition(drive.walking, time)));
        if (!visible && wanted) hide();
        wanted = !!visible;
      }
      if (!wanted) return;
      if (paint) paint(elapsed, view);
      else if (!request && !retry && !invalid && !signal.aborted) attach();
    };
    return Object.assign(draw, { hide });
  };
}
