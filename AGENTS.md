# Isometric Kißlegg

Maintain a self-contained, static German-language town atlas. Use English
identifiers and documentation. Use pnpm, TypeScript, React, Next.js App Router
and Biome for the browser application.

- By default, commit and push the task's changes directly after the required
  checks pass, without asking for confirmation. If the changes need the user's
  review, wait for that review first. A push to `main` publishes to Cloudflare Pages.
- The whole atlas runs on one [12-minute UTC loop](docs/rendering.md#the-12-minute-world-loop) (720 seconds). Synchronize every animation, journey, interaction between actors and follow camera with the shared map clock. Fit shorter cycles into 720 seconds an exact number of times. Verify continuity across 719.99 → 0.01 seconds, pause and live resume.
- Before finishing a task that changes the repository, bump `version` in `package.json` once for the whole task. Use a patch for fixes, performance, artwork or maintenance, a minor for new features, and a major for breaking changes. Check the latest base branch to avoid reusing a version. Verify the fresh export shows that version in the “Über die Karte” dialog and include the bump when committing the task.
- Run `pnpm test:lint`, `pnpm test:types`, `pnpm test` and `pnpm build` for application changes. Run `pnpm test:e2e` against the fresh export for interaction or rendering changes.
- Read [the renderer guide](docs/rendering.md) before changing map assets, coordinate systems, occlusion or traffic routes.
- For every new or changed model or scene, follow the [scale check](docs/rendering.md#checking-model-scale). Compare the painted subject and its props with a known size at the same zoom. Record the measurement, verify base and close views and explain any deliberate exaggeration.
- Change the generator and regenerate affected outputs together. Keep the public map usable from a fresh checkout without a geodata download.
- Keep source provenance, modification notices and licences current in [ATTRIBUTION.md](ATTRIBUTION.md). Reuse existing survey archives. For new review screenshots, frame captures, traces and comparison exports, run the foreground job with `pnpm review:run` and write disposable files to `$ATLAS_REVIEW_DIR`. Save only the evidence needed for delivery before the command exits. Use the existing checkout for reviews and the shared Playwright installation for browsers. Keep Git worktrees outside disposable directories and remove temporary worktrees through Git after verifying their changes are preserved.
- Register every watchable activity with its renderer, German title, location and camera view in `src/lib/map-activities.ts`. The scene list and shareable hash links come from these registrations.
- For new models or scenes, follow the [asset delivery and verification guide](docs/rendering.md#adding-models-and-scenes). Use viewport bounds, a base representation, versioned asset URLs and a close-zoom browser witness.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->
