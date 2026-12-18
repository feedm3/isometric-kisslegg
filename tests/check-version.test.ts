import { expect, test } from "vitest";
import { checkVersion } from "../scripts/check-version.mjs";

test("a feature or breaking release resets the smaller components", () => {
  for (const next of ["1.9.10", "1.10.0", "2.0.0"]) {
    expect(() => checkVersion("1.9.9", next)).not.toThrow();
  }
});

test("rebasing exposes a reused version, a downgrade or multiple bumps", () => {
  for (const next of ["1.9.9", "1.9.8", "1.9.11", "1.10.1", "2.1.0", "1.9.10-rc.1"]) {
    expect(() => checkVersion("1.9.9", next)).toThrow(/Expected one bump/);
  }
});
