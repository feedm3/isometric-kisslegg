import { LocateFixed, Pause, Play, Scan, X } from "lucide-react";
import { WORLD_LOOP_SECONDS } from "../lib/map-clock";
import type { RouteState, routePreview } from "../lib/route-preview";
import { routeTime } from "../lib/route-section";

export function RouteTimeline({
  state,
  controls,
  title,
  preview,
  dismiss,
}: {
  state: RouteState;
  controls: ReturnType<typeof routePreview>;
  title: string;
  preview: boolean;
  dismiss: () => void;
}) {
  const { time, status, playing, speed, following, intervals, ready } = state;
  return (
    <section className="route-timeline" aria-label="Streckenverlauf">
      <div className="route-heading">
        <div>
          <strong>{title}</strong>
          <span>{status}</span>
        </div>
        <b>
          {routeTime(time)} <small>/ 12:00</small>
        </b>
        <button type="button" aria-label="Verfolgung beenden" onClick={dismiss}>
          <X size={17} />
        </button>
      </div>
      {ready && (
        <>
          <div className="route-slider">
            <div aria-hidden="true">
              {intervals.map(({ start, end, kind }) => (
                <i
                  key={start}
                  className={kind}
                  style={{
                    left: `${(100 * start) / WORLD_LOOP_SECONDS}%`,
                    width: `${(100 * (end - start)) / WORLD_LOOP_SECONDS}%`,
                  }}
                />
              ))}
            </div>
            <input
              type="range"
              min={0}
              max={WORLD_LOOP_SECONDS}
              step={0.25}
              value={time}
              aria-label="Zeit in der Schleife"
              aria-valuetext={`${routeTime(time)} · ${status}`}
              onChange={(event) => controls.seek(event.currentTarget.valueAsNumber)}
            />
          </div>
          <div className="route-actions">
            <button
              type="button"
              aria-label={playing ? "Wiedergabe pausieren" : "Strecke abspielen"}
              onClick={controls.toggle}
            >
              {playing ? <Pause size={16} /> : <Play size={16} />}
            </button>
            <select
              aria-label="Abspieltempo"
              value={speed}
              onChange={(event) => controls.speed(Number(event.target.value))}
            >
              {[1, 4, 12].map((rate) => (
                <option key={rate} value={rate}>
                  {rate}×
                </option>
              ))}
            </select>
            <button
              type="button"
              aria-pressed={following}
              onClick={following ? controls.detach : controls.follow}
            >
              <LocateFixed size={15} />
              Folgen
            </button>
            <button type="button" onClick={controls.fit}>
              <Scan size={15} />
              Gesamte Strecke
            </button>
          </div>
          <div className="route-legend">
            {preview && (
              <div className="route-key">
                <span>Bisher</span>
                <span>Danach</span>
              </div>
            )}
            {intervals.some((i) => i.kind === "stop") && <span className="stop">Halt</span>}
            {intervals.some((i) => i.kind === "away") && <span className="away">Außerhalb</span>}
          </div>
        </>
      )}
    </section>
  );
}
