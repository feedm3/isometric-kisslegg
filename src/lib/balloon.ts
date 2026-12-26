import { paintBasket, paintEnvelope } from "./balloon-art";
import { paintDuet } from "./balloon-duet";
import { balloonAt, balloonRide, DUET_PERIOD, gooseStory } from "./balloon-route";
import { bindActor } from "./map-actor";
import type { StreetScene, View } from "./street-sprites";

type Brush = CanvasRenderingContext2D;

// Keep the large fabric surface static. The two small moving canvases share
// its basket origin, even across a zoom or a change of camera.
function piece(
  body: HTMLElement,
  name: string,
  actor: { id: string; title: string },
  left: number,
  top: number,
  width: number,
  height: number,
  draw: (ctx: Brush, t: number) => void,
) {
  const canvas = document.createElement("canvas");
  canvas.className = name;
  canvas.width = canvas.height = 1;
  canvas.hidden = true;
  Object.assign(canvas.style, {
    left: `${left}px`,
    top: `${top}px`,
    width: `${width}px`,
    height: `${height}px`,
  });
  bindActor(canvas, actor);
  body.append(canvas);
  const ctx = canvas.getContext("2d");
  let density = 0;
  let last = -1;
  function hide() {
    if (!density) return;
    canvas.hidden = true;
    canvas.width = canvas.height = 1;
    density = 0;
  }
  function paint(x: number, y: number, view: View, target: number, t: number) {
    if (
      !ctx ||
      x + left > view.right ||
      x + left + width < view.left ||
      y + top > view.bottom ||
      y + top + height < view.top
    )
      return hide();
    // Keep an existing texture through the gesture. A newly exposed piece
    // needs only a preview on the way out, never a full Retina canvas.
    const next = view.zooming && density ? density : view.deferDetail ? 1 : target;
    if (density !== next) {
      density = next;
      canvas.width = width * density;
      canvas.height = height * density;
      ctx.setTransform(density, 0, 0, density, -left * density, -top * density);
      canvas.hidden = false;
    } else {
      if (t === last) return;
      ctx.clearRect(left, top, width, height);
    }
    last = t;
    draw(ctx, t);
  }
  return { paint, hide };
}

function basket(c: Brush, t: number) {
  const burn = t % 15;
  const heat =
    burn < 2.8 ? Math.sin((Math.PI * burn) / 2.8) * (0.9 + 0.1 * Math.sin(burn * 32)) : 0;
  // The passenger greets the goose, reaches after the flower and cheers.
  const start = t < 12 ? 2 : t < 28 ? 18 : 32;
  const u = (t - start) / 4;
  const wave =
    u > 0 && u < 1 ? Math.sin(Math.PI * u) * (0.78 - 0.22 * Math.cos(6 * Math.PI * u)) : 0;
  paintBasket(c, heat, wave);
}

export function balloon(pane: HTMLElement): StreetScene {
  const shadow = document.createElement("div");
  const body = document.createElement("div");
  shadow.className = "balloon-shadow";
  body.className = "balloon";
  pane.append(shadow, body);
  const fabric = piece(body, "balloon-envelope", balloonRide, -34, -80, 68, 74, paintEnvelope);
  const birds = piece(body, "balloon-duet", gooseStory, 2, -22, 29, 38, paintDuet);
  const passengers = piece(body, "balloon-basket", balloonRide, -6, -19, 12, 23, basket);
  function hideBody() {
    fabric.hide();
    birds.hide();
    passengers.hide();
  }
  function hide() {
    hideBody();
    shadow.hidden = true;
  }
  function paint(seconds: number, view: View) {
    const { x, y, shadeX, shadeY } = balloonAt(seconds);
    const shade =
      shadeX + 44 >= view.left &&
      shadeX - 44 <= view.right &&
      shadeY + 29 >= view.top &&
      shadeY - 29 <= view.bottom;
    if (shadow.hidden === shade) shadow.hidden = !shade;
    if (shade) shadow.style.transform = `translate3d(${shadeX - 44}px,${shadeY - 29}px,0)`;
    // The shadow can cross the viewport well before the balloon.
    if (x + 34 < view.left || x - 34 > view.right || y + 16 < view.top || y - 80 > view.bottom)
      return hideBody();
    const d = Math.min(16, Math.ceil(view.density ?? 1));
    // Keep the flight itself at display rate. An eight-pixel goose at
    // the opening zoom needs fewer wing poses than the basket close-up.
    const scale = view.scale ?? 1;
    const fps = scale < 0.5 ? 6 : scale < 2 ? 15 : 30;
    const frame = Math.floor(seconds * fps) / fps;
    const t = frame % DUET_PERIOD;
    fabric.paint(x, y, view, Math.min(12, d), 0);
    birds.paint(x, y, view, d, frame);
    const moving = t < 6 || (t >= 15 && t < 22) || (t >= 30 && t < 36);
    passengers.paint(x, y, view, d, moving ? t : 0);
    body.style.transform = `translate3d(${x}px,${y}px,0)`;
  }
  return Object.assign(paint, { hide });
}
