// Several sheets or meshes can finish in one frame. A regular clock tick
// also consumes ready artwork, so cancel the queued draw on paint or hide.
export function sceneRefresh(refresh: () => void) {
  let frame: number | undefined;
  return {
    request() {
      frame ??= requestAnimationFrame(() => {
        frame = undefined;
        refresh();
      });
    },
    cancel() {
      if (frame !== undefined) cancelAnimationFrame(frame);
      frame = undefined;
    },
  };
}
