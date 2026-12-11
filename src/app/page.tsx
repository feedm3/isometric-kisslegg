import { version } from "../../package.json";
import Atlas from "../components/atlas";
import { OpeningMap } from "../components/opening-map";
import { sceneBounds } from "../lib/scene-bounds";

export default function Home() {
  const build = process.env.VERCEL_GIT_COMMIT_SHA || process.env.ATLAS_RELEASE;
  const label = build ? `${version} · ${build.slice(0, 8)}` : version;
  return (
    <>
      <Atlas sceneBounds={sceneBounds} version={label} />
      <OpeningMap />
    </>
  );
}
