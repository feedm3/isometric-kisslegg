import { defineConfig } from "vitest/config";
// The exhaustive route checks need several times longer on a shared runner.
export default defineConfig({ test: { include: ["tests/*.test.ts"], testTimeout: 20_000 } });
