import { Footprints, LocateFixed, Maximize, SlidersHorizontal, Tags } from "lucide-react";
import { useRef } from "react";
import { useLocation } from "./use-location";

type Props = {
  labels: boolean;
  playing: boolean;
  ready: boolean;
  toggleLabels: () => void;
  togglePlaying: () => void;
  showLocation: (point: number[] | null) => void;
  enterFullscreen?: () => void;
};

export function ViewOptions({
  labels,
  playing,
  ready,
  toggleLabels,
  togglePlaying,
  showLocation,
  enterFullscreen,
}: Props) {
  const { locate, message, pending } = useLocation(showLocation);
  const panel = useRef<HTMLElement>(null);
  function runAction(action: () => void) {
    panel.current?.hidePopover();
    action();
  }
  const switches = [
    { title: "Ortsnamen", icon: Tags, checked: labels, toggle: toggleLabels },
    {
      title: "Leben auf der Karte",
      icon: Footprints,
      checked: playing,
      toggle: togglePlaying,
      disabled: !ready,
    },
  ];
  return (
    <>
      <button type="button" className="view-trigger tool" popoverTarget="view-options">
        <SlidersHorizontal size={17} aria-hidden="true" /> Optionen
      </button>
      <section
        ref={panel}
        id="view-options"
        popover="auto"
        className="view-options"
        aria-label="Optionen"
      >
        {enterFullscreen && (
          <button type="button" disabled={!ready} onClick={() => runAction(enterFullscreen)}>
            <Maximize size={17} aria-hidden="true" />
            Vollbild
          </button>
        )}
        <button
          type="button"
          disabled={!ready || pending}
          aria-busy={pending}
          onClick={() => runAction(locate)}
        >
          <LocateFixed size={17} aria-hidden="true" />
          Mein Standort
        </button>
        {switches.map(({ title, icon: Icon, checked, toggle, disabled }) => (
          <button
            key={title}
            type="button"
            role="switch"
            aria-checked={checked}
            disabled={disabled}
            onClick={toggle}
          >
            <Icon size={17} />
            <span>{title}</span>
            <span className="switch">
              <i />
            </span>
          </button>
        ))}
      </section>
      <div role="status" className="location-message">
        {message}
      </div>
    </>
  );
}
