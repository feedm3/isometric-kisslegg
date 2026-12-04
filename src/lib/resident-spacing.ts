import type { View } from "./street-sprites";

// The bake records the native-pixel distance to the nearest earlier instance of
// the same gesture, including residents on the other side of a cell boundary.
export function minimumRepeatDistance(view: View) {
  const scale = view.scale ?? 1;
  const padding = 2 * (view.padding ?? 0);
  const shortSide = Math.min(view.right - view.left, view.bottom - view.top) - padding;
  return Math.min(460 / scale, Math.max(240 / scale, 0.85 * shortSide));
}
