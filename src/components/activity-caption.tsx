import { CarFront, LocateFixed, MapPin, Image as Picture, X } from "lucide-react";
import { useRef } from "react";
import type { MapActivity } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import type { Tracking } from "../lib/map-follow";
import { beaverInterview } from "../lib/scene-guide";

export function ActivityCaption({
  activity,
  tracking,
  dismiss,
}: {
  activity: MapActivity | null;
  tracking: Tracking;
  dismiss: () => void;
}) {
  if (!activity) return null;
  const following = !!tracking && !!activity.pointAt;
  if (!activity.picked && !activity.discovery && !activity.ambient && !following) return null;
  const Icon = activity.drive ? CarFront : following ? LocateFixed : MapPin;
  const close = following ? "Verfolgung beenden" : "Szenentitel schließen";
  return (
    <div className={following ? "drive-follow" : "discovery-caption"}>
      <Icon size={18} aria-hidden="true" />
      <div>
        <div role="status">
          <strong>{activity.title}</strong>
        </div>
        {activity.id === beaverInterview && <PressNote />}
      </div>
      <button type="button" aria-label={close} title={close} onClick={dismiss}>
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}

function PressNote() {
  const cartoon = useRef<HTMLDialogElement>(null);
  return (
    <>
      <details className="press-note">
        <summary>Bildschirmzeitung · Satire</summary>
        <article>
          <p>
            Krattenmachers Pressekonferenz am Neuen Schloss musste nach zwölf Sekunden aus
            technischen Gründen abgebrochen werden.
          </p>
          <button type="button" aria-haspopup="dialog" onClick={() => cartoon.current?.showModal()}>
            <Picture size={16} aria-hidden="true" />
            Karikatur ansehen
          </button>
        </article>
      </details>
      <dialog ref={cartoon} className="info-dialog press-cartoon" aria-labelledby="cartoon-title">
        <div className="dialog-heading">
          <h2 id="cartoon-title">
            <small>KI-Karikatur · Satire</small>Biberproblem gelöst!
          </h2>
          <button
            type="button"
            aria-label="Karikatur schließen"
            onClick={() => cartoon.current?.close()}
          >
            <X />
          </button>
        </div>
        {/* biome-ignore lint/performance/noImgElement: This standalone WebP uses the atlas asset version. */}
        <img
          loading="lazy"
          src={mapAsset(`encounters/${beaverInterview}/karikatur.webp`)}
          width={1536}
          height={1024}
          alt="Ein Biber nagt Dieter Krattenmacher bei der Pressekonferenz das Rednerpult weg. Der Bauhof hat schon drei Ersatzpulte dabei."
        />
      </dialog>
    </>
  );
}
