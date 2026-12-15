import type { Page } from "@playwright/test";

export async function touch(page: Page, type: string, radius: number, offset = 0) {
  await page.locator(".map-canvas").evaluate(
    (map, { type, radius, offset }) => {
      const rect = map.getBoundingClientRect();
      const touches = radius
        ? [-1, 1].map((side, identifier) => ({
            target: map,
            identifier,
            clientX: rect.x + rect.width / 2 + offset + side * radius,
            clientY: rect.y + rect.height / 2,
          }))
        : [];
      map.dispatchEvent(
        Object.assign(new Event(type, { bubbles: true, cancelable: true }), {
          touches,
          targetTouches: touches,
          changedTouches: touches,
        }),
      );
    },
    { type, radius, offset },
  );
}
