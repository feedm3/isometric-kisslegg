# Host the atlas

Publish the export atomically. Hosts with multi-release storage can retain old
asset directories so an already-open atlas can continue fetching its own version
after a release. The atlas offers to reload the current view if a request fails
and it confirms a newer release.

## Cloudflare Pages

Cloudflare Pages builds the atlas directly from [GitHub](https://github.com/feedm3/isometric-kisslegg).
Pushes to `main` publish [the atlas](https://isometric-kisslegg.dietenberger.me/).
Other branches in this repository get [preview deployments](https://developers.cloudflare.com/pages/configuration/git-integration/github-integration/).
GitHub Actions runs the checks. No deployment credentials belong in the repository.

Use the repository root, no framework preset, `pnpm build` and output directory
`out`. Pages reads Node.js from `.node-version`. Set `PNPM_VERSION` to the version
in `package.json` for production and previews. The canonical URL, sitemap and
link previews use the public address even on a preview build.

Add the [custom domain](https://developers.cloudflare.com/pages/configuration/custom-domains/)
to Pages before pointing the `isometric-kisslegg` CNAME at the assigned
`pages.dev` hostname. Keep the existing nameservers. The project is entirely
static, with no Pages Functions or visitor analytics script. The build stops at
19,500 files or 24 MiB per file, below the [free plan limits](https://developers.cloudflare.com/pages/platform/limits/).

## Cache and security headers

`scripts/hosting.mjs` generates `out/_headers`. The local preview reads it too.

| Address | Rule |
| --- | --- |
| `/`, `index.html`, `404.html`, `atlas-release.json` | Revalidate on every visit |
| `/_atlas/<version>/…`, `/_next/static/…` | Cache for one year, immutable |
| `/favicon.ico`, `/robots.txt`, `/sitemap.xml` | Cache for one day |
| A missing file under the two versioned prefixes | 404 with `no-store` |
| Every response | `X-Content-Type-Options`, `Referrer-Policy` and a `Permissions-Policy` that keeps location to the atlas itself |

The build writes a Content-Security-Policy into each HTML file with the hashes
of that build's inline scripts, so it applies on any host. It allows scripts
from the atlas and those hashes only. The top-level `404.html` prevents
missing files from being served as the application. Check the live release
marker, a versioned tile and a removed tile after changing the hosting rules.

After changing the emblem or town centre artwork, run `pnpm build`,
`pnpm review:run node scripts/brand.mjs` and `pnpm build` again. The script redraws
the icons and captures the town centre without the atlas controls for link previews.
