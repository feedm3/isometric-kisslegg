# Isometric Kißlegg

[Explore the live map](https://isometric-kisslegg.dietenberger.me/) · [Follow the ICE](https://isometric-kisslegg.dietenberger.me/#ice) · [Find the dinosaurs](https://isometric-kisslegg.dietenberger.me/#wald-dinos)

An illustrated map of Kißlegg im Allgäu, Germany. Watch a train leave the
station, follow a pizza delivery or wander through the Schlosspark. Scenes
repeat on a [shared 12-minute loop](docs/town-life.md#the-shared-twelve-minute-cycle),
so you can catch the next train if you miss it.

[![Kißlegg town centre and lake in the interactive atlas](docs/atlas.webp)](https://isometric-kisslegg.dietenberger.me/)

The map is in German. Open **Entdecken** to browse scenes or choose
**Überrasch mich** for a surprise. Select a moving person, animal or vehicle
to follow it. Drag the map to stop following. Take the **Rundflug im
Doppeldecker** for an aerial tour, or choose **Streifzüge** to explore at
your own pace.

## Run locally

Next.js exports a static site. Leaflet displays the pre-rendered map tiles
and the browser animates the scenes. The repository includes all assets,
so you can run it without API keys or geodata downloads.

Use Node.js 26 and pnpm 12.25.1 (`mise install` sets up both).

```sh
pnpm install --frozen-lockfile
pnpm dev
```

Open the URL printed by Next.js. For a static export, run `pnpm build` and
serve `out/` with `pnpm preview` at [localhost:4186](http://localhost:4186).

## Guides

- [Explore the map](docs/atlas-guide.md) or [collect scene ideas](docs/atlas-guide.md#collect-scene-ideas)
- [Contribute and run tests](CONTRIBUTING.md) or [rebuild the map](docs/rendering.md)
- [Deploy the static site](docs/hosting.md)
- [Audit the coding agent instructions](docs/prompt-audit.md)

## License

The code is [MIT licensed](LICENSE). See [sources and reuse](ATTRIBUTION.md)
for the separate terms covering map data and artwork.
