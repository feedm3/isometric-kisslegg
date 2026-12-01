import { Footprints, MapPin, Tags } from "lucide-react";

type Props = {
  labels: boolean;
  poi: boolean;
  playing: boolean;
  ready: boolean;
  errors: string[];
  toggleLabels: () => void;
  togglePoi: () => void;
  togglePlaying: () => void;
};

export function ViewOptions({
  labels,
  poi,
  playing,
  ready,
  errors,
  toggleLabels,
  togglePoi,
  togglePlaying,
}: Props) {
  const switches = [
    { title: "Ortsnamen", icon: Tags, checked: labels, toggle: toggleLabels },
    { title: "Sehenswürdigkeiten & Lokale", icon: MapPin, checked: poi, toggle: togglePoi },
    {
      title: "Leben auf der Karte",
      icon: Footprints,
      checked: playing,
      toggle: togglePlaying,
      disabled: !ready,
    },
  ];
  return (
    <section className="view-options" aria-label="Kartenansicht">
      <h2>Kartenansicht</h2>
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
      {errors.map((message) => (
        <small role="status" key={message}>
          {message}
        </small>
      ))}
    </section>
  );
}
