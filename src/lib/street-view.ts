import type { View } from "./street-sprites";

// The camera that street life last culled against. A scene that loads in
// stages reads it to request the artwork under the visitor before its first
// paint, without widening the loader signature every scene shares.
let current: View | undefined;

export function shareStreetView(view: View | undefined) {
  current = view;
}

export function streetView() {
  return current;
}
