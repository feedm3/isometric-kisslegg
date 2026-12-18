import { version } from "../../package.json";
import Atlas from "../components/atlas";
import { MapCredits } from "../components/atlas-info";
import { OpeningMap } from "../components/opening-map";
import { mapAsset } from "../lib/map-asset";
import { sceneBounds } from "../lib/scene-bounds";

export default function Home() {
  const build = process.env.CF_PAGES_COMMIT_SHA || process.env.ATLAS_RELEASE;
  const label = build ? `${version} · ${build.slice(0, 8)}` : version;
  return (
    <>
      <noscript>
        <main className="atlas-fallback">
          <h1>Kißlegg im Allgäu</h1>
          {/* biome-ignore lint/performance/noImgElement: The static preview works without a JavaScript image loader. */}
          <img
            src={mapAsset("brand/share.jpg")}
            width={1200}
            height={630}
            alt="Ortsmitte von Kißlegg mit Neuem Schloss, Wochenmarkt und Kirche"
          />
          <p>Aktiviere JavaScript, um die Karte zu bewegen und die Szenen zu entdecken.</p>
          <details>
            <summary>Kartennachweise · © OpenStreetMap-Mitwirkende · LGL-BW</summary>
            <MapCredits />
          </details>
        </main>
      </noscript>
      <Atlas sceneBounds={sceneBounds} version={label} />
      <OpeningMap />
    </>
  );
}
