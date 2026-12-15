import { CarFront, LocateFixed, MapPin, X } from "lucide-react";
import type { MapActivity } from "../lib/map-activities";
import type { Tracking } from "../lib/map-follow";

export function ActivityCaption({
  activity,
  tracking,
  driveStatus,
  dismiss,
}: {
  activity: MapActivity | null;
  tracking: Tracking;
  driveStatus: string | null;
  dismiss: () => void;
}) {
  if (!activity) return null;
  const following = !!tracking && !!activity.pointAt;
  if (!activity.picked && !activity.discovery && !activity.ambient && !following) return null;
  const Icon = activity.drive ? CarFront : following ? LocateFixed : MapPin;
  const close = following ? "Verfolgung beenden" : "Szenentitel schließen";
  // A train or skein beyond the map counts down to its return.
  const status =
    tracking === "waiting"
      ? (activity.arrival && driveStatus) || "Wartet auf Rückkehr"
      : driveStatus || activity.location || "Unterwegs";
  return (
    <div className={following ? "drive-follow" : "discovery-caption"}>
      <Icon size={18} aria-hidden="true" />
      <div role="status">
        <strong>{activity.title}</strong>
        {following && <span>{status}</span>}
      </div>
      <button type="button" aria-label={close} title={close} onClick={dismiss}>
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}
