# Isometric Kißlegg

Maintain a self-contained, static German-language town atlas. Use English
identifiers and documentation. Use pnpm, TypeScript, React, Next.js App Router
and Biome for the browser application.

- Run `pnpm test:lint`, `pnpm test:types`, `pnpm test` and `pnpm build` for application changes. Run `pnpm test:e2e` against the fresh export for interaction or rendering changes.
- Read [the renderer guide](docs/rendering.md) before changing map assets, coordinate systems, occlusion or traffic routes.
- Change the generator and regenerate affected outputs together. Keep the public map usable from a fresh checkout without a geodata download.
- Keep source provenance, modification notices and licences current in [ATTRIBUTION.md](ATTRIBUTION.md). Store original survey archives and temporary screenshots in the ignored cache.
- Register every watchable activity with its renderer, German title, location and camera view in `src/lib/map-activities.ts`. The scene list and shareable hash links come from these registrations.
- For new models or scenes, follow the [asset delivery and verification guide](docs/rendering.md#adding-models-and-scenes). Use viewport bounds, a base representation, versioned asset URLs and a close-zoom browser witness.
