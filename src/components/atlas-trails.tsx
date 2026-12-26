import {
  ChevronLeft,
  ChevronRight,
  Footprints,
  LocateFixed,
  Map as MapIcon,
  X,
} from "lucide-react";
import { useEffect, useRef } from "react";
import { trails, type Visit } from "../lib/discovery-trails";
import { mapAsset } from "../lib/map-asset";
import "./atlas-trails.css";

export { trailStop } from "../lib/discovery-trails";

type Travel = (visit: Visit) => void;

export function TrailMenu({
  bookmarks,
  travel,
}: {
  bookmarks: Record<string, number>;
  travel: Travel;
}) {
  return (
    <>
      <p className="trail-intro">
        Von Szene zu Szene durch Kißlegg. Bleib an jedem Ort, so lange du magst.
      </p>
      <ul className="trails">
        {trails.map((trail) => {
          const index = bookmarks[trail.id] ?? 0;
          return (
            <li key={trail.id}>
              <button type="button" onClick={() => travel({ trail, index })}>
                {/* biome-ignore lint/performance/noImgElement: Reuse the static guide crops on demand. */}
                <img
                  alt=""
                  width="68"
                  height="48"
                  src={mapAsset(`guide/${trail.preview}-1.webp`)}
                  srcSet={[2, 3]
                    .map((d) => `${mapAsset(`guide/${trail.preview}-${d}.webp`)} ${d}x`)
                    .join(", ")}
                />
                <span>
                  <strong>{trail.title}</strong>
                  <small>
                    {index
                      ? `Weiter bei Station ${index + 1} von ${trail.stops.length}`
                      : trail.description}
                  </small>
                </span>
                <ChevronRight className="trail-arrow" size={18} aria-hidden="true" />
              </button>
            </li>
          );
        })}
      </ul>
    </>
  );
}

export function TrailCard({
  visit,
  travel,
  exit,
  finish,
  hint,
  away,
}: {
  visit: Visit;
  travel: Travel;
  exit: () => void;
  finish: () => void;
  hint?: string;
  away: boolean;
}) {
  const { trail, index } = visit;
  const stop = trail.stops[index];
  const last = index === trail.stops.length - 1;
  const next = useRef<HTMLButtonElement>(null);
  const previous = useRef<HTMLButtonElement>(null);
  const step = (direction: 1 | -1) => {
    if (direction === 1 && last) finish();
    else if (index + direction >= 0) travel({ trail, index: index + direction });
  };
  useEffect(() => {
    // Keep an enabled Back button usable for several steps. Reacquire
    // focus when a return button, menu or disabled Back gives it up.
    if (visit.index && document.activeElement === previous.current) return;
    next.current?.focus({ preventScroll: true });
  }, [visit]);
  return (
    <section
      className="trail-card"
      aria-label={`Streifzug · ${trail.title}`}
      onKeyDown={(event) => {
        if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
        if (event.key === "Escape") exit();
        else if (event.key === "ArrowLeft") step(-1);
        else if (event.key === "ArrowRight") step(1);
        else return;
        event.stopPropagation();
        event.preventDefault();
      }}
    >
      <div className="trail-head">
        <Footprints size={15} aria-hidden="true" />
        <span>{trail.title}</span>
        <span className="trail-progress">
          {index + 1} von {trail.stops.length}
        </span>
        <button type="button" aria-label="Streifzug beenden" onClick={exit}>
          <X size={16} aria-hidden="true" />
        </button>
      </div>
      <div className="trail-controls">
        <button
          type="button"
          ref={previous}
          disabled={!index}
          aria-label="Vorige Station"
          onClick={() => step(-1)}
        >
          <ChevronLeft size={20} aria-hidden="true" />
        </button>
        <div role="status" aria-atomic="true">
          {away ? (
            <button type="button" className="trail-return" onClick={() => travel({ trail, index })}>
              <LocateFixed size={14} aria-hidden="true" /> Zur Szene
            </button>
          ) : (
            <>
              <strong>{stop.caption}</strong>
              {hint && <small>{hint}</small>}
            </>
          )}
        </div>
        <button
          type="button"
          ref={next}
          aria-label={last ? "Alle Streifzüge" : "Nächste Station"}
          title={last ? "Alle Streifzüge" : "Nächste Station"}
          onClick={() => step(1)}
        >
          {last ? (
            <MapIcon size={18} aria-hidden="true" />
          ) : (
            <ChevronRight size={20} aria-hidden="true" />
          )}
        </button>
      </div>
    </section>
  );
}
