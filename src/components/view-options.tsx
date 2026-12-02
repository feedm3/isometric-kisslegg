import { Footprints, Layers, MapPin, Tags } from "lucide-react";

type Props = {
  labels: boolean;
  poi: boolean;
  playing: boolean;
  ready: boolean;
  toggleLabels: () => void;
  togglePoi: () => void;
  togglePlaying: () => void;
};

export function ViewOptions({
  labels,
  poi,
  playing,
  ready,
  toggleLabels,
  togglePoi,
  togglePlaying,
}: Props) {
  const switches = [
    { title: "Ortsnamen", icon: Tags, checked: labels, toggle: toggleLabels },
    { title: "Sehenswürdigkeiten", icon: MapPin, checked: poi, toggle: togglePoi },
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
        <Layers size={17} aria-hidden="true" /> Ebenen
      </button>
      <section id="view-options" popover="auto" className="view-options" aria-label="Ebenen">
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
    </>
  );
}
