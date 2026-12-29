import encounters from "../src/data/encounters.json" with { type: "json" };
import gardens from "../src/data/neighbourhood.json" with { type: "json" };
import drives from "../src/data/resident-drives.json" with { type: "json" };
import airfield from "../src/data/gliders.json" with { type: "json" };

// Crop widths are CSS pixels at the scene's camera zoom. Only thumbnail capture
// uses the optional custom view. Browser tests always open the public hash.
/** @type {Record<string, {selector: string, width: number, offsetX?: number, offsetY?: number, view?: string, captureTime?: Date}>} */
export const sceneShots = {
  glasfaser: {
    selector: "canvas.fibre-works",
    width: 380,
    offsetX: 20,
    offsetY: -32,
    captureTime: new Date(29600),
  },
  "hausparty-am-achweg": {
    selector: 'canvas.achweg-party',
    width: 336,
    offsetX: 76,
    offsetY: -34,
    captureTime: new Date(456000),
  },
  feuerwehr: {
    selector: 'canvas[data-route="feuerwehr-lf20"]',
    width: 710,
    offsetY: 110,
    captureTime: new Date(1500),
  },
  regenbogen: {
    selector: 'canvas[data-route="regenbogen"]',
    width: 458,
    offsetY: 41,
    captureTime: new Date(1375),
  },
  karottenflitzer: {
    selector: 'canvas[data-route="karottenflitzer"]',
    width: 368,
    offsetY: 8,
    captureTime: new Date(3125),
  },
  amtsschimmel: {
    selector: 'canvas[data-route="amtsschimmel"]',
    width: 423,
    captureTime: new Date(4000),
  },
  loewenmaehne: {
    selector: 'canvas[data-route="loewenmaehne"]',
    width: 420,
    captureTime: new Date(2625),
  },
  tubablasen: {
    selector: 'canvas[data-route="tubablasen"]',
    width: 395,
    captureTime: new Date(3250),
  },
  trockenspringen: {
    selector: 'canvas[data-route="trockenspringen"]',
    width: 480,
    captureTime: new Date(1250),
  },
  "la-ola": {
    selector: 'canvas[data-route="la-ola"]',
    width: 387,
    captureTime: new Date(1500),
  },
  ballregen: {
    selector: 'canvas[data-route="ballregen"]',
    width: 427,
    captureTime: new Date(3625),
  },
  rundflug: { selector: ".sightseeing-plane", width: 78, captureTime: new Date(696500) },
  ballonfahrt: { selector: ".balloon-envelope", width: 310, offsetY: 14, captureTime: new Date(30000) },
  "gans-schoen-verliebt": {
    selector: ".balloon-duet",
    width: 152,
    offsetX: -4,
    offsetY: -44,
    captureTime: new Date(33720),
  },
  silberschwarm: { selector: ".fish-shoal", width: 175, captureTime: new Date(720000) },
  zugweide: {
    selector: 'canvas[data-route="zugweide-kuh-schreck"]',
    width: 584,
    offsetY: -102,
    captureTime: new Date(62600),
  },
  "der-biber-sitzt-am-laengeren-hebel": {
    selector: 'canvas[data-route="der-biber-sitzt-am-laengeren-hebel"]',
    width: 558,
    offsetX: -11,
    captureTime: new Date(5350),
  },
  skatepark: {
    selector: 'canvas[data-map-activity="skatepark"]',
    width: 340,
    offsetY: 10,
    captureTime: new Date(1500),
  },
  rasenmaeher: {
    selector: 'canvas[data-map-activity="rasenmaeher"]',
    width: 335,
    captureTime: new Date(4500),
  },
  spitalmauer: {
    selector: 'img[src*="/spital-wall/"]',
    width: 316,
    view: "?view=344,5397,5.75",
  },
  burgermoos: { selector: 'canvas[data-route="burgermoos-56699497-1"]', width: 181 },
  torflore: {
    selector: 'canvas[data-map-activity="torflore"]',
    width: 215,
    offsetY: 15,
    captureTime: new Date(3300),
  },
  "wald-dinos": {
    selector: 'canvas[data-route="sauropod-1"]',
    width: 710,
    offsetY: -30,
    view: "?view=-5083,-1030,6",
    captureTime: new Date(1500),
  },
  "baerenexpress": {
    selector: 'canvas[data-route="baerenexpress"]',
    width: 320,
    captureTime: new Date(1750),
  },
  "strohhutdieb": {
    selector: 'canvas[data-route="strohhutdieb"]',
    width: 209,
    captureTime: new Date(2000),
  },
  "knapp-am-haken-vorbei": {
    selector: 'canvas[data-route="knapp-am-haken-vorbei"]',
    width: 280,
    captureTime: new Date(0),
  },
  "notenflug": {
    selector: 'canvas[data-route="notenflug"]',
    width: 145,
    captureTime: new Date(2750),
  },
  schlossstoerche: {
    selector: 'canvas[data-route="schlossstoerche"]',
    width: 108,
    captureTime: new Date(2300),
  },
  "apfel-im-hut": {
    selector: 'canvas[data-route="apfel-im-hut"]',
    width: 238,
    captureTime: new Date(2125),
  },
  "platsch-am-obersee": {
    selector: 'canvas[data-route="platsch-am-obersee"]',
    width: 298,
    captureTime: new Date(0),
  },
  betonwerk: { selector: '.works-actor[data-route="fahrmischer"]', width: 530, offsetY: -112 },
  "hotel-yoga": { selector: '.venue-actor[data-route^="yoga-"]', width: 200 },
  klaeranlage: { selector: '.venue-actor[data-route="sample-bottle"]', width: 155 },
  strandbad: { selector: '.venue-actor[data-route^="swimmer-"]', width: 130 },
  "schlosspark-spielplatz": { selector: '.venue-actor[data-route="tower"]', width: 185 },
  "pizza-express": {
    selector: '.venue-actor[data-route="punto"]',
    width: 176,
    offsetX: -39,
    captureTime: new Date(334000),
  },
  parkfest: { selector: '.party-guest[data-route="guitar-3"]', width: 280 },
  ice: { selector: 'canvas[data-route="ice"]', width: 220 },
  arverio: { selector: 'canvas[data-route="arverio"]', width: 175 },
  bodo: { selector: 'canvas[data-route="bodo"]', width: 165 },
  "schlosspark-enten": { selector: ".pond-duck", width: 65 },
  grundschule: { selector: '.schoolyard-person[data-route^="climb-"]', width: 195 },
  fahrradschule: { selector: '.cycling-lesson[data-route^="child-"]', width: 130 },
  "bikepark-runden": { selector: ".bike-rider", width: 53, offsetY: 3 },
  segelflug: {
    selector: ".sailplane",
    width: 435,
    view: `?view=${airfield.point.join(",")},6`,
    captureTime: new Date(0), // The first glider is still on the launch strip.
  },
};

for (const { id, name } of airfield.fleet) {
  sceneShots[id] = { selector: `.sailplane[data-model="${name}"]`, width: 122 };
}

for (const { id, bounds, discovery } of gardens) {
  if (!discovery) continue;
  const [left, top, right, bottom] = bounds[0];
  sceneShots[id] = {
    selector: `.neighbourhood-resident[data-route^="${id}-"]`,
    width: Math.max(100, (right - left) * 7, (bottom - top) * 10),
  };
}
sceneShots.hofrennen.captureTime = new Date(0);
sceneShots.hofrennen.offsetY = 16;
const moments = {
  schafweide: 3000,
  flunkyball: 2875,
  realschule: 2750,
  pausenaufsicht: 2667,
  beinschuss: 3000,
  sandkoepfe: 750,
  froschkoenig: 3500,
  huehnerzirkus: 2250,
  maulwurfspost: 4875,
  "ufo-landung": 3375,
  schneckenrennen: 2500,
  sonnenblumenwunder: 4375,
  zirkusschaf: 1875,
  heuballett: 2480,
  entenlift: 2650,
  sockenkarussell: 220,
  seegespenst: 2750,
  flugschwein: 3125,
  zwergenstart: 2500,
  zauberhase: 3750,
  dackelflug: 2750,
  "endlich-da": 1750,
  glanzparade: 1780,
  gummistiefel: 1500,
  bienenbart: 3000,
  bluetenregen: 3000,
  eisnase: 3125,
  handstand: 2120,
  hatschi: 2375,
  hochzeitsfoto: 3000,
  "fliegende-scheibe": 2250,
};
for (const { id, bounds: [left, top, right, bottom] } of encounters) {
  sceneShots[id] ??= {
    selector: `canvas[data-map-activity="${id}"]`,
    width: Math.max((right - left) * 10, (bottom - top) * 13),
    captureTime: new Date(moments[id] ?? 0),
  };
}
for (const { id } of drives) {
  sceneShots[id] = {
    selector: `.resident-drive[data-route="${id}"]`,
    width: 128,
    captureTime: id === "besuch-beim-gartenfest" ? new Date(88500) : undefined,
  };
}
for (const key of ["aldi", "feneberg", "edeka", "netto"]) {
  sceneShots[`einkauf-${key}`] = {
    selector: `.shopping-actor[data-route="${key}-driver"]`,
    width: 190,
    captureTime: new Date(0),
  };
}
// The bodo train passes the lowered barriers. The geese are over the Neues
// Schloss with level wings, when the strip of wing frames is centred on the skein.
sceneShots.bahnuebergang = {
  selector: ".level-crossing",
  width: 170,
  offsetY: 8,
  captureTime: new Date(348250),
};
sceneShots.graugaense = {
  view: "?view=1975,990,5",
  selector: ".bird-flock canvas",
  width: 240,
  offsetX: -74,
  offsetY: -118,
  captureTime: new Date(307850),
};

// Freeze moving actors at a repeatable point on the world clock.
export const shotTime = new Date("2026-01-01T10:00:10Z");

// Runs in the browser. Choose the closest visible canvas with painted pixels.
export function paintedFrame({ selector, width, offsetX = 0, offsetY = 0 }) {
  const nodes = [...document.querySelectorAll(selector)];
  const map = document.querySelector(".map-canvas").getBoundingClientRect();
  const cx = map.left + map.width / 2;
  const cy = map.top + map.height / 2;
  const height = Math.round((width * 48) / 68);
  const candidates = nodes
    .filter((actor) => {
      if (!actor.checkVisibility({ opacityProperty: true, visibilityProperty: true }))
        return false;
      const rect = actor.getBoundingClientRect();
      if (
        rect.right < map.left ||
        rect.left > map.right ||
        rect.bottom < map.top ||
        rect.top > map.bottom
      )
        return false;
      if (actor instanceof HTMLImageElement) return actor.complete && actor.naturalWidth > 0;
      const pixels = actor
        .getContext("2d")
        .getImageData(0, 0, actor.width, actor.height).data;
      return pixels.some((channel, index) => index % 4 === 3 && channel > 0);
    })
    .map((node) => {
      if (node instanceof HTMLImageElement) return { x: cx, y: cy };
      const rect = node.getBoundingClientRect();
      return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
    });
  candidates.sort((a, b) => Math.hypot(a.x - cx, a.y - cy) - Math.hypot(b.x - cx, b.y - cy));
  if (!candidates.length) return null;
  const [actor] = candidates;
  return {
    x: Math.round(Math.max(map.left, Math.min(map.right - width, actor.x + offsetX - width / 2))),
    y: Math.round(Math.max(map.top, Math.min(map.bottom - height, actor.y + offsetY - height / 2))),
    width,
    height,
  };
}
