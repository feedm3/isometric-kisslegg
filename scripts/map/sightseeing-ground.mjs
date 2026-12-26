import { registerHooks } from "node:module";
import { extname } from "node:path";
import { WORLD_LOOP_SECONDS } from "../../src/lib/map-clock.ts";

// The app's bundler resolves these relative imports without file
// extensions. Use the same TypeScript modules in Node without a bundler.
registerHooks({
  resolve(specifier, context, next) {
    const relative = specifier.startsWith("./") || specifier.startsWith("../");
    return next(relative && !extname(specifier) ? `${specifier}.ts` : specifier, context);
  },
});
const { flightRise, sightseeingPoint } = await import("../../src/lib/sightseeing.ts");

// Sample the ground directly beneath the pilot. Sunlight displaces the
// shadow sideways, so using it here would select the wrong gardens.
const step = Number(process.argv[2]);
const count = WORLD_LOOP_SECONDS / step;
if (!Number.isSafeInteger(count) || count <= 0) throw Error("Invalid flight sampling interval");
const ground = Array.from({ length: count }, (_, i) => {
  const [x, y] = sightseeingPoint(i * step);
  return [x, y + flightRise];
});
process.stdout.write(JSON.stringify(ground));
