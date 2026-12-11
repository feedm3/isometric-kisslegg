import { PartyPopper } from "lucide-react";
import { type CSSProperties, useEffect, useRef, useState } from "react";

const storageKey = "isometric-kisslegg.all-scenes";
const sequenceMs = 3000;

export function useSceneUnlock() {
  const [state, setState] = useState<"locked" | "celebrating" | "unlocked">("locked");
  const clicks = useRef<number[]>([]);

  useEffect(() => {
    try {
      if (localStorage.getItem(storageKey) === "1") setState("unlocked");
    } catch {
      // Visitors with disabled storage can still discover the complete guide.
    }
  }, []);

  useEffect(() => {
    if (state !== "celebrating") return;
    const timeout = window.setTimeout(() => setState("unlocked"), 5000);
    return () => window.clearTimeout(timeout);
  }, [state]);

  function tryUnlock() {
    if (state !== "locked") return false;
    const now = performance.now();
    clicks.current = clicks.current.filter((time) => now - time <= sequenceMs);
    clicks.current.push(now);
    if (clicks.current.length < 4) return false;
    setState("celebrating");
    try {
      localStorage.setItem(storageKey, "1");
    } catch {
      // Keep the guide open for this visit even if the storage quota is full.
    }
    return true;
  }

  return { unlocked: state !== "locked", celebrating: state === "celebrating", tryUnlock };
}

const colours = ["#f3bd55", "#db6549", "#6db68e", "#669ed1", "#ce719c"];
const confetti = Array.from({ length: 36 }, (_, i) => ({
  backgroundColor: colours[i % colours.length],
  left: `${(i * 37) % 100}%`,
  animationDelay: `${(i * 173) % 580}ms`,
  animationDuration: `${1350 + ((i * 79) % 880)}ms`,
  "--drift": `${((i * 29) % 135) - 67}px`,
  "--turn": `${i % 2 ? 540 : -630}deg`,
}));

export function SceneCelebration({ count }: { count: number }) {
  return (
    <div className="scene-celebration" role="status">
      <div className="confetti" aria-hidden="true">
        {confetti.map((style) => (
          <i key={style.left} style={style as CSSProperties} />
        ))}
      </div>
      <div className="unlock-message">
        <PartyPopper size={28} aria-hidden="true" />
        <span>
          <strong>Glückwunsch, Spürnase!</strong>Du hast alle {count} Szenen freigeschaltet.
        </span>
      </div>
    </div>
  );
}
