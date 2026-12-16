import { CarFront, LocateFixed, MapPin, X } from "lucide-react";
import type { MapActivity } from "../lib/map-activities";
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
        {activity.id === beaverInterview && (
          <details className="press-note">
            <summary>Bildschirmzeitung · Satire</summary>
            <article>
              <h2>Schultes und Biber brechen Gespräche ab</h2>
              <p>Eine Stellungnahme des Bibers liegt uns bislang nicht vor.</p>
              <p>
                <b>Unser Mikrofon ebenfalls nicht.</b>
              </p>
            </article>
          </details>
        )}
      </div>
      <button type="button" aria-label={close} title={close} onClick={dismiss}>
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}
