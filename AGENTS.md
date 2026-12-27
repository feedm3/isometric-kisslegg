# Isometric Kißlegg

This GitHub repository is public. `"private": true` in `package.json` only
prevents npm publication. Keep credentials, private data and unlicensed
reference images out of commits, pull requests and CI logs.

Keep the atlas static and self-contained. Write German UI copy and English
documentation and identifiers. A fresh checkout builds without geodata downloads.

## Delivery

- Outside contributors work on a fork branch and submit a PR to upstream
  `main`. When the owner assigns implementation in the upstream checkout,
  commit and push directly to `main` after checks pass unless review is pending.
  Do not open a PR or enable branch protection for owner tasks.
  Pushing to upstream `main` publishes to Cloudflare Pages.
- Bump `package.json` once per task against the latest base. Follow the
  [version rules](CONTRIBUTING.md#submit-a-change), run
  `pnpm check:version <base-ref>` and verify the version in
  “Über die Karte” on the fresh export.
- For application changes run `pnpm check` and `pnpm build`. For interaction or
  rendering changes follow with `pnpm test:e2e`. See [checks](CONTRIBUTING.md#checks)
  for setup and focused tests. For generator changes run the
  [Python suite](CONTRIBUTING.md#geometry-and-generated-assets).
- Use the existing checkout and shared Playwright installation for reviews.
  Run captures, traces and comparison exports with `pnpm review:run` and
  [keep review files disposable](CONTRIBUTING.md#review-files).
- Keep [live browser checks out of visitor counts](docs/hosting.md#visitor-counts).
  Use WebDriver automation or block the analytics beacon before navigation.

## Map changes

- Before editing assets, coordinates, occlusion or routes, read the
  [renderer guide](docs/rendering.md). Reuse survey archives. Commit generators
  and affected outputs together and update [source and licence notices](ATTRIBUTION.md).
- Synchronize animation, journeys, interactions and follow cameras to the
  [720-second UTC loop](docs/rendering.md#the-12-minute-world-loop). Shorter
  cycles must divide it exactly. Check 719.99 → 0.01, pause and live resume.
- For new or changed models and scenes, [record scale](docs/rendering.md#checking-model-scale)
  against a known size at the same zoom, including props. Check base and close
  views and explain exaggeration. For additions follow [asset delivery](docs/rendering.md#adding-models-and-scenes)
  including viewport bounds, base art, versioned URLs and a close-zoom browser witness.
- Register watchable activities in `src/lib/map-activities.ts` with renderer,
  German title, location and camera view. This supplies the scene list and hash links.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->
