import { Footprints, Layers, Tags } from "lucide-react";

type Props = {
  labels: boolean;
  playing: boolean;
  ready: boolean;
  toggleLabels: () => void;
  togglePlaying: () => void;
};

export function ViewOptions({ labels, playing, ready, toggleLabels, togglePlaying }: Props) {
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
