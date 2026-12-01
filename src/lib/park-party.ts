import party from "../data/party.json";
import { loadSprites, type StreetScene, streetSprite } from "./street-sprites";

export async function parkParty(pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> {
  const stage = new Image();
  stage.src = "/map/party-decor.png";
  const [book] = await Promise.all([
    loadSprites(party, "/map/party.bin", "/map/party.png", signal),
    stage.decode(),
  ]);
  signal.throwIfAborted();
  stage.alt = "";
  stage.className = "party-decor";
  for (const [key, value] of Object.entries(party.decor)) {
    stage.style.setProperty(key, `${value}px`);
  }
  pane.append(stage);
  const guests = party.routes.map((route) => ({
    ...route,
    draw: streetSprite(book, pane, "party-guest", route.id, party),
  }));
  let elapsed = 0;
  return (dt, view) => {
    elapsed += dt;
    for (const guest of guests) {
      const phase = (elapsed / guest.period + guest.phase) % 1;
      const position = phase * guest.length;
      const pose = Math.floor(position);
      guest.draw(
        guest.offset + pose,
        1,
        view,
        guest.offset + ((pose + 1) % guest.length),
        position - pose,
      );
    }
  };
}
