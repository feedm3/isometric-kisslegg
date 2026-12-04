import { CarFront, MapPin, X } from "lucide-react";
import type { MapActivity } from "../lib/map-activities";

export function ActivityCaption({
  activity,
  driveStatus,
  dismiss,
}: {
  activity: MapActivity | null;
  driveStatus: string | null;
  dismiss: () => void;
}) {
  if (!activity) return null;
  const driving = !!activity.drive && driveStatus !== null;
  if (!driving && !activity.discovery) return null;
  const Icon = driving ? CarFront : MapPin;
  const close = driving ? "Verfolgung beenden" : "Szenentitel schließen";
  return (
    <div className={driving ? "drive-follow" : "discovery-caption"}>
      <Icon size={18} aria-hidden="true" />
      <div role="status">
        <strong>{activity.title}</strong>
        {driving && <span>{driveStatus}</span>}
      </div>
      <button type="button" aria-label={close} title={close} onClick={dismiss}>
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}
