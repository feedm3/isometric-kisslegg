// An old open tab may still reference a hash removed by the latest static deployment.
// All failed requests share one check; healthy sessions never fetch the release file.
let changed = false;
let checking = false;
let nextCheck = 0;
let deferred: number | undefined;
const listeners = new Set<() => void>();

export function checkMapRelease() {
  const local = document.querySelector<HTMLMetaElement>('meta[name="atlas-release"]')?.content;
  if (!local || changed || checking) return;
  const wait = nextCheck - performance.now();
  if (wait > 0) {
    // A real deployment can follow a transient error during the cooldown.
    // Schedule one trailing check only if another asset actually fails.
    deferred ??= window.setTimeout(() => {
      deferred = undefined;
      checkMapRelease();
    }, wait);
    return;
  }
  window.clearTimeout(deferred);
  deferred = undefined;
  checking = true;
  void fetch("/atlas-release.json", { cache: "no-cache", signal: AbortSignal.timeout(8000) })
    .then(async (response) => {
      if (!response.ok) return;
      const { release } = await response.json();
      if (typeof release === "string" && /^[a-f0-9-]{36}$/i.test(release) && release !== local) {
        changed = true;
        for (const listener of listeners) listener();
      }
    })
    .catch(() => {
      // The app keeps its normal retry path while offline or on the same release.
    })
    .finally(() => {
      nextCheck = performance.now() + 30000;
      checking = false;
    });
}

export function relayResourceError(event: Event) {
  const node = event.target;
  const src =
    node instanceof HTMLImageElement || node instanceof HTMLScriptElement
      ? node.getAttribute("src")
      : node instanceof HTMLLinkElement
        ? node.getAttribute("href")
        : undefined;
  if (!src) return;
  const url = new URL(src, location.href);
  if (
    url.origin === location.origin &&
    (url.pathname.startsWith("/_atlas/") || url.pathname.startsWith("/_next/static/"))
  )
    checkMapRelease();
}

export function onMapUpdate(listener: () => void) {
  listeners.add(listener);
  if (changed) listener();
  // Capturing also observes script/link failures from the dynamic chunk loader.
  window.addEventListener("error", relayResourceError, true);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("error", relayResourceError, true);
  };
}
