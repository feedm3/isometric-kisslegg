import {
  Bird,
  CarFront,
  DoorOpen,
  HotAirBalloon,
  LocateFixed,
  MapPin,
  Maximize,
  Plane,
  X,
} from "lucide-react";
import type { MapActivity } from "../lib/map-activities";
import type { Tracking } from "../lib/map-follow";

export function ActivityCaption({
  activity,
  detail,
  tracking,
  enterFullscreen,
  openInterior,
  switchCamera,
  dismiss,
}: {
  activity: MapActivity | null;
  detail?: string;
  tracking: Tracking;
  enterFullscreen?: () => void;
  openInterior?: () => void;
  switchCamera: (target: string) => void;
  dismiss: () => void;
}) {
  if (!activity) return null;
  const following = !!activity.pointAt && !!tracking;
  if (!activity.picked && !activity.discovery && !activity.ambient && !following) return null;
  const ride = activity.id === "ballonfahrt";
  const story = activity.id === "gans-schoen-verliebt";
  const Camera = ride ? Bird : HotAirBalloon;
  const fullscreen = ride
    ? "Ballonfahrt im Vollbild"
    : story
      ? "Gänsegeschichte im Vollbild"
      : "Rundflug im Vollbild";
  const FlightIcon = ride ? HotAirBalloon : story ? Bird : Plane;
  const Icon = activity.landmarkAt
    ? FlightIcon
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
      {(ride || story) && (
        <button
          type="button"
          className="camera-switch"
          title={ride ? "Zur Gans am Ballonkorb" : "Zurück zur Ballonfahrt"}
          aria-label={ride ? "Zur Gans am Ballonkorb" : "Zurück zur Ballonfahrt"}
          onClick={() => switchCamera(ride ? "gans-schoen-verliebt" : "ballonfahrt")}
        >
          <Camera size={17} aria-hidden="true" />
          {ride ? "Gans" : "Ballon"}
        </button>
      )}
      {openInterior && (
        <button type="button" className="camera-switch" onClick={openInterior}>
          <DoorOpen size={17} aria-hidden="true" />
          Ins Haus
        </button>
      )}
      {activity.landmarkAt && enterFullscreen && (
        <button type="button" aria-label={fullscreen} title={fullscreen} onClick={enterFullscreen}>
          <Maximize size={16} aria-hidden="true" />
        </button>
      )}
      <button type="button" aria-label={close} title={close} onClick={dismiss}>
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}
