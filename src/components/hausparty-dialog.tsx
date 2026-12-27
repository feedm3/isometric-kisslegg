import { Radio, RotateCcw, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import {
  drawHausparty,
  HAUSPARTY_HEIGHT,
  HAUSPARTY_WIDTH,
  hauspartyChapters,
} from "../lib/hausparty-art";
import { WORLD_LOOP_SECONDS } from "../lib/map-clock";

export default function HauspartyDialog({
  seconds,
  playing,
  dismiss,
}: {
  seconds: () => number;
  playing: boolean;
  dismiss: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const localStart = useRef<number | null>(null);
  const [local, setLocal] = useState(false);
  const [chapter, setChapter] = useState<(typeof hauspartyChapters)[number]>(hauspartyChapters[0]);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const node = dialog.current;
    node?.showModal();
    closeButton.current?.focus();
    return () => node?.close();
  }, []);

  useEffect(() => {
    const node = canvas.current;
    if (!node) return;
    const context = node.getContext("2d");
    if (!context) {
      // Keep the text and close button for browsers that cannot allocate Canvas 2D.
      window.setTimeout(() => setFailed(true), 0);
      return;
    }
    const density = Math.min(2, Math.max(1, window.devicePixelRatio || 1));
    node.width = Math.round(HAUSPARTY_WIDTH * density);
    node.height = Math.round(HAUSPARTY_HEIGHT * density);
    context.setTransform(node.width / HAUSPARTY_WIDTH, 0, 0, node.height / HAUSPARTY_HEIGHT, 0, 0);
    let frame = 0;
    let previous = Number.NEGATIVE_INFINITY;
    const paint = (now: number) => {
      if (now - previous >= 1000 / 30 || !playing) {
        const start = localStart.current;
        const phase =
          local && start !== null
            ? Math.min(WORLD_LOOP_SECONDS - 0.001, (now - start) / 1000)
            : seconds();
        drawHausparty(context, phase);
        setChapter(
          hauspartyChapters.findLast(({ start }) => start <= phase) ?? hauspartyChapters[0],
        );
        node.dataset.phase = phase.toFixed(2);
        previous = now;
      }
      if (playing && !document.hidden) frame = requestAnimationFrame(paint);
    };
    const sync = () => {
      cancelAnimationFrame(frame);
      if (!document.hidden) paint(performance.now());
    };
    document.addEventListener("visibilitychange", sync);
    sync();
    return () => {
      document.removeEventListener("visibilitychange", sync);
      cancelAnimationFrame(frame);
      node.width = node.height = 0;
    };
  }, [local, playing, seconds]);

  return (
    <dialog
      className="hausparty-dialog"
      ref={dialog}
      aria-labelledby="hausparty-title"
      onClose={dismiss}
      onCancel={(event) => {
        event.preventDefault();
        dismiss();
      }}
    >
      <div className="hausparty-heading">
        <div>
          <span>FIKTIVE SZENE · ACHWEG</span>
          <h2 id="hausparty-title">Hausparty am Achweg</h2>
        </div>
        <button ref={closeButton} type="button" onClick={dismiss} aria-label="Hausparty schließen">
          <X size={20} aria-hidden="true" />
        </button>
      </div>
      <canvas
        ref={canvas}
        className="hausparty-canvas"
        role="img"
        aria-label="Illustriertes Schnittmodell mit Tanzfläche, Lounge und Buffet"
      />
      {failed && (
        <p role="status">Die Animation konnte auf diesem Gerät nicht gezeichnet werden.</p>
      )}
      <div className="hausparty-footer">
        <div>
          <strong>{chapter.label}</strong>
          <small>Fünf Akte in zwölf Minuten. Der Innenraum ist frei erfunden.</small>
        </div>
        {playing && (
          <button
            type="button"
            onClick={() => {
              localStart.current = local ? null : performance.now();
              setLocal(!local);
            }}
          >
            {local ? (
              <Radio size={16} aria-hidden="true" />
            ) : (
              <RotateCcw size={16} aria-hidden="true" />
            )}
            {local ? "Zur Kartenzeit" : "Von Anfang"}
          </button>
        )}
      </div>
    </dialog>
  );
}
