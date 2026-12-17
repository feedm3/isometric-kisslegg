import wall from "../data/spital-wall.json";
import { staticScenery } from "./static-scenery";

export function spitalWall(pane: HTMLElement, signal: AbortSignal) {
  return staticScenery(pane, signal, "spital-wall", wall);
}
