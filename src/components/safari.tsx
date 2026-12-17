import { ArrowRight, Binoculars, Check, PawPrint, RotateCcw, Trophy, X } from "lucide-react";
import { useState } from "react";
import type { MapActivity } from "../lib/map-activities";

// Each clue works on a still frame, even when the map opens paused.
const stops = [
  {
    id: "schlossstoerche",
    zoom: 7.25,
    question: "Wie viele Küken sitzen im Nest?",
    choices: ["Zwei", "Drei"],
    answer: "Zwei",
    detail: "Rechts vom Storch kuscheln sich zwei Küken ins Nest.",
  },
  {
    id: "skatepark",
    question: "Welche Farbe hat der Helm des Hundes?",
    choices: ["Blau", "Orange"],
    answer: "Orange",
    detail: "Der Terrier trägt einen orangefarbenen Helm.",
  },
  {
    id: "frosch-mit-vorsprung",
    zoom: 7.25,
    question: "Was blüht um den Reiher herum?",
    choices: ["Tulpen", "Seerosen"],
    answer: "Seerosen",
    detail: "Zwischen den Seerosen versteckt sich ein Frosch.",
  },
  {
    id: "zwei-biber-ein-ast",
    question: "Was wächst am Ast der Biber?",
    choices: ["Blätter", "Äpfel"],
    answer: "Blätter",
    detail: "Am Zweig hängen noch grüne Blätter.",
  },
  {
    id: "wald-dinos",
    // Frame the two long-necked dinosaurs with room for the question above them.
    bounds: [-5183, -1180, -4862, -974],
    question: "Was ist bei den größten Dinos besonders lang?",
    choices: ["Hals", "Ohren"],
    answer: "Hals",
    detail: "Mit ihrem langen Hals erreichen sie die Baumkronen.",
  },
];

export type SafariStep = { index: number; score: number; key: number };

export function safariScene(activities: MapActivity[], index: number) {
  const { id, zoom, bounds } = stops[index];
  const scene = activities.find((entry) => entry.id === id);
  if (!scene) throw Error(`Missing safari scene #${id}`);
  if (bounds) return { ...scene, view: { bounds } };
  if (zoom && "point" in scene.view) return { ...scene, view: { ...scene.view, zoom } };
  return scene;
}

export function SafariStart({ start }: { start: () => void }) {
  return (
    <button type="button" className="safari-start" onClick={start}>
      <Binoculars size={24} aria-hidden="true" />
      <span>
        Tiersafari starten
        <small>{stops.length} Bilderrätsel auf der Karte</small>
      </span>
      <ArrowRight size={18} aria-hidden="true" />
    </button>
  );
}

function focusHeading(node: HTMLHeadingElement | null) {
  node?.focus({ preventScroll: true });
}

export function Safari({
  step: { index, score },
  location,
  visit,
  dismiss,
}: {
  step: SafariStep;
  location: string;
  visit: (index: number, score: number) => void;
  dismiss: () => void;
}) {
  const stop = stops[index];
  const [answer, setAnswer] = useState<string>();
  const [finished, setFinished] = useState(false);
  const correct = answer === stop.answer;
  const total = score + Number(correct);
  const last = index === stops.length - 1;
  return (
    <section className="safari" aria-label="Tiersafari">
      <div className="safari-progress">
        {finished ? (
          <Trophy size={17} aria-hidden="true" />
        ) : (
          <PawPrint size={17} aria-hidden="true" />
        )}
        {finished ? "Tiersafari geschafft!" : `${index + 1} von ${stops.length} · ${location}`}
      </div>
      <button
        type="button"
        className="safari-close"
        aria-label="Tiersafari beenden"
        onClick={dismiss}
      >
        <X size={18} aria-hidden="true" />
      </button>
      <h2 key={finished ? "result" : answer} tabIndex={-1} ref={focusHeading}>
        {finished
          ? `${total} von ${stops.length} richtig`
          : answer
            ? `${correct ? "Richtig!" : "Leider daneben."} ${stop.detail}`
            : stop.question}
      </h2>
      <div className="safari-actions">
        {finished ? (
          <button type="button" onClick={() => visit(0, 0)}>
            <RotateCcw size={16} aria-hidden="true" /> Nochmal spielen
          </button>
        ) : answer ? (
          <button
            type="button"
            onClick={() => (last ? setFinished(true) : visit(index + 1, total))}
          >
            {last ? "Ergebnis" : "Weiter"}
            {last ? (
              <Check size={17} aria-hidden="true" />
            ) : (
              <ArrowRight size={17} aria-hidden="true" />
            )}
          </button>
        ) : (
          stop.choices.map((choice) => (
            <button type="button" key={choice} onClick={() => setAnswer(choice)}>
              {choice}
            </button>
          ))
        )}
      </div>
    </section>
  );
}
