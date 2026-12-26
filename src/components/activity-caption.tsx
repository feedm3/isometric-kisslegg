import { CarFront, LocateFixed, MapPin, Maximize, Plane, X } from "lucide-react";
import type { MapActivity } from "../lib/map-activities";
import type { Tracking } from "../lib/map-follow";

export function ActivityCaption({
  activity,
  detail,
  tracking,
  enterFullscreen,
  dismiss,
}: {
  activity: MapActivity | null;
  detail?: string;
  tracking: Tracking;
  enterFullscreen?: () => void;
  dismiss: () => void;
}) {
  if (!activity) return null;
  const following = !!tracking && !!activity.pointAt;
  if (!activity.picked && !activity.discovery && !activity.ambient && !following) return null;
  const Icon = activity.landmarkAt
    ? Plane
    : activity.drive
      ? CarFront
      : following
        ? LocateFixed
        : MapPin;
  const close = following ? "Verfolgung beenden" : "Szenentitel schließen";
  return (
    <div className={following ? "drive-follow" : "discovery-caption"}>
      <Icon size={18} aria-hidden="true" />
      <div role="status">
        <strong>{activity.title}</strong>
        {detail && <small>{detail}</small>}
      </div>
      {activity.landmarkAt && enterFullscreen && (
        <button
          type="button"
          aria-label="Rundflug im Vollbild"
          title="Rundflug im Vollbild"
          onClick={enterFullscreen}
        >
          <Maximize size={16} aria-hidden="true" />
        </button>
      )}
      <button type="button" aria-label={close} title={close} onClick={dismiss}>
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}
