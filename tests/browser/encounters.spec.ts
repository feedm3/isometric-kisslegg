import { expect, type Response, test } from "@playwright/test";
import loops from "../../src/data/encounter-loops.json";
import encounters from "../../src/data/encounters.json";
import { painted } from "./neighbourhood-helpers";

const beaver = "der-biber-sitzt-am-laengeren-hebel";
// Published colours: the painters' poster tones after the atlas light grade
// (`sun.tones` in scripts/map/sun.py).
const details = [
  ["skatepark", "Sitz, Platz, Kickflip!", [246, 123, 55]], // terrier’s helmet
  ["schafweide", "Ein Lamm macht Freudensprünge", [254, 244, 213]],
  ["rasenmaeher", "Mäh gegen Maschine", [245, 112, 66]],
  [beaver, "Biberproblem gelöst!", [232, 44, 72]], // red microphone
  ["flunkyball", "Flunkyball – drei gegen drei", [245, 110, 49]], // ball
  ["feuerwehr", "Löschübung mit Badeente", [249, 214, 39]], // yellow duck
  ["regenbogen", "Ein Fuchs auf Höhenflug", [246, 122, 43]], // plush fox
  ["karottenflitzer", "Rennschnecke gegen Karottenflitzer", [215, 83, 63]], // shell
  ["amtsschimmel", "Der Amtsschimmel stempelt ab", [208, 68, 75]], // halter
  ["loewenmaehne", "Die Mähne macht den Abflug", [249, 199, 84]], // lion
  ["tubablasen", "Die Tuba blubbert!", [220, 155, 61]], // tuba
  ["trockenspringen", "Skispringen ohne Schnee", [241, 108, 59]], // helmet
  ["la-ola", "La-Ola mit Bratwurst", [45, 125, 92]], // green team strip
  ["ballregen", "Spiel, Satz und Regenschirm", [230, 241, 91]], // tennis ball
  ["realschule", "Landeplatz Lehrerfrisur", [255, 249, 232]], // paper
  ["pausenaufsicht", "Die Pausenaufsicht hebt ab", [174, 59, 112]], // skipping rope
  ["beinschuss", "Zweimal ausgetrickst!", [237, 95, 61]], // left player's bib
  ["sandkoepfe", "Kopfball beim Volleyball", [250, 214, 57]], // volleyball
  ["endlich-da", "Da bist du ja!", [215, 64, 87]], // heart balloon
  ["baerenexpress", "Einmal um den Bären, bitte!", [199, 63, 56]], // locomotive
  ["glanzparade", "Den hält doch keiner!", [255, 249, 238]], // football
  ["strohhutdieb", "Wer hat meinen Strohhut?", [187, 108, 69]], // horse
  ["gummistiefel", "Kuckuck, Mama!", [205, 70, 67]], // wellington
  ["bienenbart", "Ein Bart aus Bienen", [41, 143, 132]], // hive
  ["knapp-am-haken-vorbei", "Knapp am Haken vorbei", [175, 79, 66]], // boat
  ["frosch-mit-vorsprung", "Ein Sprung Vorsprung", [134, 152, 157]], // wing
  ["zwei-biber-ein-ast", "Zwei Biber, ein Ast", [127, 85, 63]], // beaver
  ["notenflug", "Die fliegenden Noten", [220, 155, 61]], // tuba
  ["eisnase", "Eine Nase voll Erdbeereis", [50, 144, 143]], // parasol
  ["bluetenregen", "Opa blüht auf", [64, 84, 99]], // suit
  ["schlossstoerche", "Klappern auf dem Schlossdach", [255, 249, 231]], // stork plumage
  ["apfel-im-hut", "Ein Apfel im Hut", [189, 79, 89]], // striped awning
  ["platsch-am-obersee", "Platsch! Eine Arschbombe im Obersee", [249, 199, 65]], // duck ring
  ["handstand", "Papa, so geht das!", [52, 129, 131]], // father's jersey
  ["hatschi", "Hatschi, kleines Kälbchen!", [172, 92, 61]], // chestnut flank
  ["hochzeitsfoto", "Alle mal lächeln!", [67, 85, 99]], // groom's suit
  ["fliegende-scheibe", "Fang die Scheibe!", [243, 119, 76]], // orange disc
  ["doppelpass", "Doppelpass auf dem Bolzplatz", [245, 230, 196]], // ball and cone stripes
  ["kaffeepause-am-see", "Kaffeepause am Zellersee", [95, 140, 166]], // bicycle frame
  ["torflore", "Ein Maulwurf fährt mit", [195, 88, 65]],
  ["heuballett", "Kater auf der Rolle", [232, 132, 67]],
  ["entenlift", "Die Badeente fährt Riesenrad", [250, 214, 72]],
  ["sockenkarussell", "Eine Maus im Schleudergang", [215, 78, 104]],
  ["froschkoenig", "Krone auf Zungenspitze", [115, 174, 76]],
  ["huehnerzirkus", "Seiltanz auf dem Frühstücksei", [204, 101, 63]],
  ["maulwurfspost", "Liebesbrief per Maulwurfspost", [202, 75, 71]],
  ["ufo-landung", "Einmal Allgäuer, bitte!", [172, 217, 104]],
  ["schneckenrennen", "Boxenstopp im Schneckentempo", [215, 83, 63]],
  ["sonnenblumenwunder", "Ein Tropfen zu viel", [55, 132, 136]],
  ["zirkusschaf", "Wolle fliegt durch den Reifen", [254, 244, 213]],
  ["seegespenst", "Wer trägt da das Papierschiff?", [210, 74, 77]],
  ["flugschwein", "Schwein im Anflug", [84, 171, 177]],
  ["zwergenstart", "Wasser marsch!", [44, 111, 145]],
  ["zauberhase", "Und jetzt die Möhre!", [73, 75, 95]],
  ["dackelflug", "Vier Pfoten über dem Boden", [177, 97, 63]],
] as const;

test("the airfield does not request distant encounters", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  const responses: Response[] = [];
  page.on("response", (response) => {
    if (response.url().includes("/map/encounters/")) responses.push(response);
  });
  await page.goto("/#segelflug");
  await expect(page.locator(".sailplane").first()).toBeAttached();
  await page.waitForLoadState("networkidle");
  expect(responses).toEqual([]);
});

for (const [id, title, colour] of details) {
  test(`${id} animates at inspection zoom and opens from its painted detail`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    const responses: Response[] = [];
    page.on("response", (response) => {
      if (response.url().includes(`/map/encounters/${id}/`)) responses.push(response);
    });
    const site = encounters.find((entry) => entry.id === id);
    if (!site) throw Error(`Missing encounter ${id}`);
    await page.clock.setFixedTime(new Date(0));
    await page.goto(`/?view=${site.point.join(",")},6`);
    const artwork = page.locator(`canvas[data-map-activity="${id}"]`);
    await expect(artwork).toBeInViewport();
    await expect
      .poll(() =>
        artwork.evaluate(
          (canvas: HTMLCanvasElement) => canvas.width / canvas.getBoundingClientRect().width,
        ),
      )
      .toBeCloseTo(id === "flunkyball" ? 1 : 1.5, 1); // 8 or 12 detail samples per 8 CSS pixels
    for (const tier of ["actors", "close"]) {
      expect(
        responses.some((r) =>
          new RegExp(`/_atlas/[a-f0-9]+/map/encounters/${id}/${tier}.rgba.webp$`).test(r.url()),
        ),
      ).toBe(true);
    }
    if (id === "torflore") {
      const tiles = page.locator('img.scene-decor-tile[src*="/torflore/"]');
      const east = page.locator('img.scene-decor-tile[src$="/torflore/moor-east.webp"]');
      // The eastern marsh is outside the initial map beside the sidebar.
      await expect(tiles).toHaveCount(3);
      await expect(east).toHaveCount(0);
      await page.setViewportSize({ width: 2400, height: 900 });
      await expect(tiles).toHaveCount(4);
      await expect(east).toBeInViewport();
      await expect(page.locator('img.scene-base-decor[src$="/torflore/moor.webp"]')).toBeHidden();
      const bend = page.locator('img.scene-decor-tile[src$="/torflore/moor-right.webp"]');
      await expect(bend).toBeInViewport();
      // Trace both bright steel running surfaces against the dark sleepers
      // along the last stretch before the rails disappear behind the crown.
      const gaps = await bend.evaluate((img: HTMLImageElement) => {
        const canvas = document.createElement("canvas");
        canvas.width = img.naturalWidth;
        canvas.height = img.naturalHeight;
        const ctx = canvas.getContext("2d");
        if (!ctx) throw Error("No 2D context");
        ctx.drawImage(img, 0, 0);
        const pixels = ctx.getImageData(414, 506, 92, 84).data;
        let missing = 0;
        for (let y = 0; y < 84; y++) {
          const steel = [];
          for (let x = 0; x < 92; x++) {
            const i = 4 * (92 * y + x);
            if (pixels[i + 1] > 180 && pixels[i + 3] > 245) steel.push(x);
          }
          if (!steel.length || steel[steel.length - 1] - steel[0] < 24) missing++;
        }
        return missing;
      });
      expect(gaps).toBe(0);
    }
    // Measure the WebP bodies even with the frozen page clock.
    const sizes = await Promise.all(responses.map(async (r) => (await r.body()).length));
    const bytes = sizes.reduce((n, size) => n + size, 0);
    expect(Math.min(...sizes), id).toBeGreaterThan(0);
    if (id === "torflore") {
      const scenery = sizes.reduce(
        (n, size, i) => (responses[i].url().includes("/torflore/moor") ? n + size : n),
        0,
      );
      expect(scenery).toBeLessThan(1_000_000);
      // 48 poses of the loaded trolley each carry their own sun shadow: 72.0 KB.
      expect(bytes - scenery).toBeLessThan(73_000);
    } else if (id === beaver) {
      // The base and close sheets cover all 96 poses of the press conference.
      expect(bytes).toBeLessThan(140_000);
    } else if (id === "flunkyball") {
      // Two throws, 96 poses of six players with their shadows.
      expect(bytes).toBeLessThan(95_000);
    } else if (id === "karottenflitzer") {
      // The turning pedal car has 48 different views of its mesh and shadow.
      expect(bytes).toBeLessThan(78_000);
    } else {
      const waterScene = id === "platsch-am-obersee" || id === "knapp-am-haken-vorbei";
      expect(bytes, id).toBeLessThan(waterScene ? 70_000 : 60_000);
    }

    const prop = await artwork.evaluate((canvas: HTMLCanvasElement, rgb) => {
      const box = canvas.getBoundingClientRect();
      const pixels = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
      if (!pixels) throw Error("No canvas");
      for (let i = 0; i < pixels.length; i += 4) {
        if (pixels[i + 3] !== 255 || !rgb.every((v, k) => Math.abs(v - pixels[i + k]) < 3))
          continue;
        const pixel = i / 4;
        return {
          x: box.x + (((pixel % canvas.width) + 0.5) * box.width) / canvas.width,
          y: box.y + ((Math.floor(pixel / canvas.width) + 0.5) * box.height) / canvas.height,
        };
      }
      throw Error("Close-up prop missing");
    }, colour);
    await page.mouse.click(prop.x, prop.y);
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
    await expect(page.locator(".discovery-caption")).toContainText(title);
    await expect(page.locator(".actor-highlight")).toBeAttached();
    const frame = () => artwork.evaluate((canvas: HTMLCanvasElement) => canvas.toDataURL());
    const still = await frame();
    await page.clock.setFixedTime(new Date(1500));
    await expect.poll(frame).toBe(still);
    await page.emulateMedia({ reducedMotion: "no-preference" });
    await expect.poll(frame).not.toBe(still);
  });
}

test("the sausage comes back over the crowd and lands before the clock wraps", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(718_500);
  await page.goto("/?view=-1490,406.5,6");
  const crowd = page.locator('canvas[data-map-activity="la-ola"]');
  // Follow the painted sausage on the second throw. The return flight reuses
  // earlier poses, including the rest on the left across the world seam.
  const sausage = () =>
    crowd.evaluate((canvas: HTMLCanvasElement) => {
      const { width, height } = canvas;
      const pixels = canvas.getContext("2d")?.getImageData(0, 0, width, height).data;
      if (!pixels || width < 190) return null;
      let left = 0;
      let top = 0;
      let count = 0;
      for (let i = 0; i < pixels.length; i += 4) {
        if (
          pixels[i] !== 189 ||
          pixels[i + 1] !== 88 ||
          pixels[i + 2] !== 59 ||
          pixels[i + 3] < 250
        )
          continue;
        left += (i / 4) % width;
        top += Math.floor(i / 4 / width);
        count++;
      }
      if (count < 10) return null;
      return [left / count / width, top / count / height];
    });
  await expect.poll(sausage).toEqual([expect.closeTo(0.42, 1), expect.closeTo(0.06, 1)]);
  for (const time of [719_990, 720_010]) {
    await page.clock.setFixedTime(time);
    await expect.poll(sausage).toEqual([expect.closeTo(0.19, 1), expect.closeTo(0.68, 1)]);
  }
  await page.clock.setFixedTime(723_000);
  await expect.poll(sausage).toEqual([expect.closeTo(0.66, 1), expect.closeTo(0.68, 1)]);
});

test("the base dog scene works without the close-up sheet and comes back on a later visit", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const detail = "**/map/encounters/fliegende-scheibe/close.rgba.webp";
  await page.route(detail, (route) => route.abort());
  const site = encounters.find((entry) => entry.id === "fliegende-scheibe");
  if (!site) throw Error("Missing dog scene");
  await page.goto(`/?view=${site.point.join(",")},6`);
  const dog = page.locator('canvas[data-map-activity="fliegende-scheibe"]');
  await expect.poll(() => painted(dog)).toBe(true);
  // The base crop, which includes the thrown disc and the sun shadows.
  await expect(dog).toHaveJSProperty("width", loops["fliegende-scheibe"].frame.width);
  await page.unroute(detail);
  await page.goto("/#segelflug");
  await expect(dog).toBeHidden();
  await page.goto("/#fliegende-scheibe");
  await expect.poll(() => painted(dog)).toBe(true);
  await expect(page.locator(".discovery-caption")).toContainText("Fang die Scheibe!");
  await expect(page.locator(".actor-highlight")).toBeAttached();
});

test("the market stays animated on the fallback and upgrades after a return visit", async ({
  page,
}) => {
  const close = "**/map/encounters/apfel-im-hut/close.rgba.webp";
  await page.route(close, (route) => route.abort());
  await page.goto("/#apfel-im-hut");
  const market = page.locator('canvas[data-map-activity="apfel-im-hut"]');
  const snapshot = () => market.evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await expect.poll(() => painted(market)).toBe(true);
  await page.waitForLoadState("networkidle");
  await expect.poll(() => market.evaluate((c: HTMLCanvasElement) => c.width)).toBeLessThan(60);
  const initial = await snapshot();
  await expect.poll(snapshot).not.toBe(initial);
  await page.goto("/#segelflug");
  await expect(market).toBeHidden();
  await page.unroute(close);
  await page.goto("/#apfel-im-hut");
  await expect.poll(() => market.evaluate((c: HTMLCanvasElement) => c.width)).toBeGreaterThan(240);
  await expect.poll(() => painted(market)).toBe(true);
  await page.goto("/#segelflug");
  await expect(market).toBeHidden();
  await expect.poll(() => market.evaluate((c: HTMLCanvasElement) => c.width)).toBeLessThan(60);
});

test("the Stolzensee label clears the egg and the three chicks throughout the act", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#huehnerzirkus");
  const label = page.locator(".settlement-name span").filter({ hasText: "Stolzensee" });
  const stage = page.locator('canvas[data-map-activity="huehnerzirkus"]');
  await expect(stage).toBeInViewport();
  await expect(label).toHaveCount(0);
  // From the scene at zoom 6, back out to the first half-step with names.
  for (let i = 0; i < 5; i++)
    await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect(label).toBeInViewport();
  await expect(stage).toBeInViewport();
  const a = await label.boundingBox();
  const b = await stage.boundingBox();
  if (!a || !b) throw new Error("Missing Stolzensee scene or label");
  expect(a.y).toBeGreaterThan(b.y + b.height);
  const bottom = await page
    .locator(".actor-highlight")
    .evaluate(
      (ring) =>
        ring.getBoundingClientRect().y +
        Number.parseFloat(getComputedStyle(ring, "::before").height) / 2,
    );
  expect(a.y).toBeGreaterThan(bottom + 4);
});

test("the Burgermoos clearing stays visible at the trail and without detail tiles", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  let failures = 0;
  await page.route("**/torflore/moor-detail.webp", (route) => {
    failures++;
    return route.abort();
  });
  await page.goto("/?view=-3205.81%2C3246.54%2C3.75");
  const base = page.locator('img.scene-base-decor[src$="/torflore/moor.webp"]');
  await expect(base).toBeInViewport();
  await expect(page.locator('canvas[data-map-activity="torflore"]')).toBeInViewport();
  await page.goto("/?view=-3218,3154,6");
  await page.waitForLoadState("networkidle");
  await expect(base).toBeVisible();
  await expect(page.locator('img.scene-decor-tile[src*="/torflore/"]')).toHaveCount(0);
  await expect(base).toHaveJSProperty("complete", true);
  expect(await base.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(300);
  await page.setViewportSize({ width: 1550, height: 900 });
  await page.waitForLoadState("networkidle");
  expect(failures).toBe(1);
  await page.unroute("**/torflore/moor-detail.webp");
  await page.evaluate(() => {
    location.hash = "segelflug";
  });
  await expect(base).toBeHidden();
  await page.evaluate(() => {
    location.hash = "torflore";
  });
  await expect(base).toBeInViewport();
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.getByRole("button", { name: "Vergrößern" }).click();
  await expect(
    page.locator('img.scene-decor-tile[src$="/torflore/moor-detail.webp"]'),
  ).toBeVisible();
});

test.describe("Burgermoos on Retina screens", () => {
  test.use({ deviceScaleFactor: 2, reducedMotion: "reduce" });
  test("the trail uses the base and slow detail replaces it as a whole", async ({ page }) => {
    const base = page.locator('img.scene-base-decor[src$="/torflore/moor.webp"]');
    const tiles = page.locator('img.scene-decor-tile[src*="/torflore/"]');
    await page.goto("/?view=-3205.81%2C3246.54%2C3.75", { waitUntil: "domcontentloaded" });
    // The scene attaches its ground image only after the lazy sprite bundle and
    // poses have loaded. Wait for that scene, not for unrelated map requests.
    await expect(base).toBeAttached({ timeout: 12_000 });
    await expect(base).toBeInViewport();
    await expect(tiles).toHaveCount(0);

    const rail = page.locator('img.scene-decor-tile[src$="/torflore/moor-right.webp"]');
    const pending = Promise.withResolvers<void>();
    let detailRequested = false;
    await page.route("**/torflore/moor-detail.webp", async (route) => {
      detailRequested = true;
      await pending.promise;
      await route.continue();
    });
    try {
      await page.goto("/?view=-3218,3154,6", { waitUntil: "domcontentloaded" });
      await expect.poll(() => detailRequested, { timeout: 12_000 }).toBe(true);
      await expect(rail).toHaveJSProperty("complete", true);
      expect(await rail.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(
        0,
      );
      await expect(rail).toBeHidden();
      await expect(base).toBeInViewport();
    } finally {
      pending.resolve();
    }
    await expect(base).toBeHidden();
    await expect(rail).toBeVisible();
  });
});

test("the press conference opens first with just its headline and follows the world clock", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(719990));
  await page.goto("/");
  const first = page.getByRole("list", { name: "Szenen" }).getByRole("button").first();
  await expect(first).toHaveAccessibleName(/Biberproblem gelöst!/);
  await first.click();
  await expect(page).toHaveURL(new RegExp(`#${beaver}$`));
  const actor = page.locator(`canvas[data-map-activity="${beaver}"]`);
  await expect(actor).toBeInViewport();
  await page.waitForLoadState("networkidle");
  const frame = () => actor.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  const afterPaint = () =>
    page.evaluate(
      () =>
        new Promise<void>((resolve) =>
          requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
        ),
    );
  const before = await frame();
  await page.clock.setFixedTime(new Date(720010));
  await afterPaint();
  expect(await frame()).toBe(before);
  const caption = page.locator(".discovery-caption");
  await expect(caption).toHaveText("Biberproblem gelöst!");
  await expect(caption.getByRole("button")).toHaveAccessibleName("Szenentitel schließen");
  await page.getByRole("button", { name: "Optionen", exact: true }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  await page.clock.setFixedTime(new Date(748000));
  await afterPaint();
  expect(await frame()).toBe(before);
  await motion.click();
  await expect.poll(frame).not.toBe(before);
});

for (const [width, height] of [
  [320, 640],
  [375, 550],
]) {
  test(`the headline leaves the press conference visible on a ${width}×${height} phone`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height });
    await page.clock.setFixedTime(new Date(25000));
    await page.goto(`/#${beaver}`);
    const caption = page.locator(".discovery-caption");
    await expect(caption).toHaveText("Biberproblem gelöst!");
    await expect(caption).toBeInViewport({ ratio: 1 });
    const actor = page.locator(`canvas[data-map-activity="${beaver}"]`);
    await expect(actor).toBeInViewport({ ratio: 0.99 });
    // The detail canvas can replace the preview between two boundingBox calls.
    // Read both rectangles in the same frame, resolving the current actor each time.
    await expect
      .poll(() =>
        actor.evaluateAll(([canvas]) => {
          const headline = document.querySelector(".discovery-caption")?.getBoundingClientRect();
          const scene = canvas?.getBoundingClientRect();
          return headline?.height && scene?.height ? scene.top - headline.bottom : 0;
        }),
      )
      .toBeGreaterThan(0);
  });
}
