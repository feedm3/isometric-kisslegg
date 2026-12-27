"use client";
import { BookOpen, Dices, Footprints, Info, Map as MapIcon, Minus, Plus, X } from "lucide-react";
import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import type { Visit } from "../lib/discovery-trails";
import type { AtlasMap } from "../lib/map";
import type { MapActivity, SceneBounds } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import type { Tracking } from "../lib/map-follow";
import { checkMapRelease, onMapUpdate } from "../lib/map-release";
import { readMapLink, replaceMapTarget } from "../lib/map-url";
import { type PlaceId, places } from "../lib/places";
import type { RouteState } from "../lib/route-preview";
import { ActivityCaption } from "./activity-caption";
import { AtlasInfo } from "./atlas-info";
import { PlaceGuide } from "./place-guide";
import { useLocation } from "./use-location";
import { ViewOptions } from "./view-options";

const HauspartyDialog = lazy(() => import("./hausparty-dialog"));

type Editor = NonNullable<AtlasMap["editor"]> & typeof import("./atlas-editor");

type Fullscreen = { title?: string } | null;
type Watched = MapActivity & { visit?: Visit; away?: boolean };

export default function Atlas({
  sceneBounds,
  version,
}: {
  sceneBounds: SceneBounds;
  version: string;
}) {
  const host = useRef<HTMLElement>(null);
  const api = useRef<AtlasMap | null>(null);
  const info = useRef<HTMLDialogElement>(null);
  const [selected, select] = useState<PlaceId | null>(null);
  const [drawer, setDrawer] = useState(false);
  const [guideReady, setGuideReady] = useState(false);
  // Skip the hidden list on phones. Once opened, keep the same guide
  // through orientation changes so its theme and scroll position survive.
  useEffect(() => {
    if (guideReady) return;
    const narrow = window.matchMedia("(max-width:760px)");
    const prepare = () => setGuideReady(true);
    if (drawer || !narrow.matches) return prepare();
    narrow.addEventListener("change", prepare);
    return () => narrow.removeEventListener("change", prepare);
  }, [drawer, guideReady]);
  const [editor, setEditor] = useState<Editor | null>(null);
  const [placing, setPlacing] = useState(true);
  const [route, setRoute] = useState<RouteState | null>(null);
  const [preview, setPreview] = useState(true);
  const [sidebarHidden, setSidebarHidden] = useState(false);
  const openButton = useRef<HTMLButtonElement>(null);
  const infoButton = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  function toggleGuide(open: boolean) {
    flushSync(() => {
      setSidebarHidden(!open);
      setDrawer(open);
    });
    (open ? closeButton : openButton).current?.focus({ preventScroll: true });
  }
  const [labels, setLabels] = useState(true);
  const [playing, setPlaying] = useState(false);
  const [sceneErrors, setSceneErrors] = useState<string[]>([]);
  const [activities, setActivities] = useState<MapActivity[] | null>(null);
  const [waitingTrains, setWaitingTrains] = useState<Set<string>>(new Set());
  const [tracking, setTracking] = useState<Tracking>(false);
  const [fullscreen, setFullscreen] = useState<Fullscreen>(null);
  const [watchedActivity, setWatchedActivity] = useState<Watched | null>(null);
  const visit = watchedActivity?.visit;
  const [partyOpen, setPartyOpen] = useState(false);
  const closeParty = useCallback(() => setPartyOpen(false), []);
  const partySeconds = useCallback(() => api.current?.seconds() ?? 0, []);
  const trailPicker = useRef<HTMLDialogElement>(null);
  const [trailUI, setTrailUI] = useState<typeof import("./atlas-trails")>();
  const [trailError, setTrailError] = useState(false);
  const [bookmarks, setBookmarks] = useState<Record<string, number>>({});
  const location = useLocation((point) => {
    if (point) {
      replaceMapTarget("");
      select(null);
      setWatchedActivity(null);
      setDrawer(false);
    }
    api.current?.locate(point);
  });
  const { cancel: cancelLocation } = location;
  const placeIdeas = useCallback((value: boolean) => {
    api.current?.editor?.setPlacing(value);
    setPlacing(value);
    if (value) {
      api.current?.saveView();
      setWatchedActivity(null);
    } else setDrawer(false);
  }, []);
  const openEditor = useCallback(() => {
    placeIdeas(true);
    setSidebarHidden(false);
    setDrawer(true);
  }, [placeIdeas]);
  const watched = watchedActivity?.away ? null : (watchedActivity?.id ?? null);
  const ready = activities !== null;
  const landmarkAt = watchedActivity?.landmarkAt;
  const [landmark, setLandmark] = useState("");
  const [failed, setFailed] = useState(false);
  const [releaseChanged, setReleaseChanged] = useState(false);
  useEffect(() => onMapUpdate(() => setReleaseChanged(true)), []);
  const [zoom, setZoom] = useState([true, true]);
  const guideHeading = useRef<HTMLHeadingElement>(null);
  const openPlace = useCallback((id: PlaceId) => {
    replaceMapTarget(id);
    select(id);
    setWatchedActivity(null);
    setSidebarHidden(false);
    setDrawer(true);
    api.current?.focus(id);
  }, []);
  const openActivity = useCallback(
    (activity: Watched, { moveCamera = true, focusMap = true } = {}) => {
      if (api.current?.editor) {
        api.current.editor.setPlacing(false);
        setPlacing(false);
      }
      replaceMapTarget(activity.id);
      if (activity.landmarkAt) setLandmark(activity.landmarkAt(api.current?.seconds() ?? 0));
      select(null);
      // Keep the current stop when someone taps its actor for a closer look.
      setWatchedActivity((current) =>
        activity.picked && current?.visit && current.id === activity.id
          ? { ...activity, visit: current.visit }
          : activity,
      );
      setDrawer(false);
      if (moveCamera) api.current?.watch(activity);
      if (focusMap && !activity.visit && window.matchMedia("(max-width:760px)").matches) {
        host.current?.focus({ preventScroll: true });
      }
    },
    [],
  );
  // Keep the guide independent of live captions and camera motion.
  const watchScene = useCallback(
    (activity: MapActivity) => {
      if (tracking && watched === activity.id && activity.pointAt) {
        api.current?.saveView();
        setWatchedActivity(null);
      } else openActivity(activity);
    },
    [openActivity, tracking, watched],
  );
  const showScenes = useCallback(() => {
    api.current?.saveView();
    flushSync(() => select(null));
    guideHeading.current?.focus({ preventScroll: true });
  }, []);
  const openRegion = useCallback(() => {
    replaceMapTarget("region");
    select(null);
    setWatchedActivity(null);
    setDrawer(false);
    api.current?.showRegion();
  }, []);
  useEffect(() => {
    const node = host.current;
    if (!node) return;
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    function syncMotion() {
      setPlaying(!motion.matches);
      api.current?.motion(!motion.matches);
    }
    function syncLocation(moveCamera: boolean) {
      setFullscreen(null);
      const { target, view } = readMapLink(new URL(window.location.href));
      const activity = api.current?.activities.find((entry) => entry.id === target);
      const id = places.find((p) => p.id === target)?.id;
      if (activity) openActivity(activity, { moveCamera });
      else if (target === "region") openRegion();
      else if (id) openPlace(id);
      else {
        select(null);
        setWatchedActivity(null);
        setDrawer(false);
        if (view) api.current?.restore(view);
        else api.current?.home();
      }
    }
    // Include the map in the initial script requests, but evaluate Leaflet only
    // in the browser. The static export also renders this component on Node.
    let disposed = false;
    async function start(node: HTMLElement) {
      const { createMap } = require("../lib/map") as typeof import("../lib/map");
      // Only a visit to the idea editor needs its form, route player and Leaflet overlays.
      const editing = new URLSearchParams(window.location.search).get("editMode") === "true";
      const tools = editing ? await import("./atlas-editor") : null;
      if (disposed) return;
      const url = new URL(window.location.href);
      const { target, view } = readMapLink(url);
      const map = createMap(node, {
        editor: tools,
        sceneBounds,
        initial: target,
        initialView: view,
        pickActivity: (activity) => {
          openActivity(activity);
          setFullscreen((mode) => mode && { title: activity.title });
        },
        routeChanged: setRoute,
        emptyTap: () => setFullscreen(null),
        village: () => {
          replaceMapTarget("");
          select(null);
          setWatchedActivity(null);
          setDrawer(false);
        },
        cancelLocation,
        manualPan: () => {
          select(null);
          setWatchedActivity((current) => (current?.visit ? { ...current, away: true } : null));
        },
        sceneError: (message, failed) =>
          setSceneErrors((previous) => {
            if (previous.includes(message) === failed) return previous;
            return failed ? [...previous, message] : previous.filter((entry) => entry !== message);
          }),
        trackingChanged: setTracking,
        zoomChanged: (a, b) => setZoom((last) => (last[0] === a && last[1] === b ? last : [a, b])),
      });
      api.current = map;
      setEditor(tools && map.editor ? { ...tools, ...map.editor } : null);
      syncMotion();
      setActivities(map.activities);
      // createMap has already framed and started following the linked activity.
      if (target) syncLocation(false);
    }
    void start(node).catch(() => {
      if (disposed) return;
      checkMapRelease();
      setFailed(true);
    });
    motion.addEventListener("change", syncMotion);
    const onPopState = () => syncLocation(true);
    window.addEventListener("popstate", onPopState);
    return () => {
      disposed = true;
      motion.removeEventListener("change", syncMotion);
      window.removeEventListener("popstate", onPopState);
      api.current?.destroy();
      api.current = null;
    };
  }, [cancelLocation, openActivity, openPlace, openRegion, sceneBounds]);
  useEffect(() => {
    if (ready) api.current?.showNames(labels);
  }, [ready, labels]);
  useEffect(() => {
    const map = api.current;
    if (!map || !activities || editor) return;
    const trains = activities.filter((activity) => activity.group === "rail");
    // Match the camera's pickup point, including the cloud margin.
    const update = () => {
      const now = map.seconds();
      if (landmarkAt) setLandmark(landmarkAt(now));
      const away = trains.filter((train) => !train.pointAt?.(now)).map((train) => train.id);
      setWaitingTrains((previous) =>
        previous.size === away.length && away.every((id) => previous.has(id))
          ? previous
          : new Set(away),
      );
    };
    update();
    if (!playing) return;
    const timer = window.setInterval(update, 1000);
    return () => window.clearInterval(timer);
  }, [activities, editor, playing, landmarkAt]);
  function showInfo(showCredits: boolean) {
    const dialog = info.current;
    if (!dialog) return;
    const credits = dialog.querySelector("details");
    if (credits) credits.open = showCredits;
    dialog.showModal();
    if (showCredits && credits) {
      credits.querySelector("summary")?.focus({ preventScroll: true });
      credits.scrollIntoView({ block: "start" });
    } else dialog.scrollTop = 0;
  }
  function showTrails() {
    trailPicker.current?.showModal();
    if (trailUI) return;
    setTrailError(false);
    import("./atlas-trails").then(setTrailUI).catch(() => {
      checkMapRelease();
      setTrailError(true);
    });
  }
  function travel(visit: Visit) {
    const scene = trailUI?.trailStop(api.current?.activities ?? [], visit);
    if (!scene) return;
    trailPicker.current?.close();
    setBookmarks((marks) => ({ ...marks, [visit.trail.id]: visit.index }));
    openActivity({ ...scene, visit });
  }
  function enterFullscreen() {
    setFullscreen({});
    host.current?.focus({ preventScroll: true });
  }
  const exitFullscreen = useCallback(() => {
    setFullscreen(null);
    host.current?.focus({ preventScroll: true });
  }, []);
  function dismiss() {
    api.current?.saveView();
    setWatchedActivity(null);
    host.current?.focus({ preventScroll: true });
  }
  function overview() {
    replaceMapTarget("");
    select(null);
    setWatchedActivity(null);
    setDrawer(false);
    api.current?.showTownOverview();
  }
  return (
    <main
      data-fullscreen={!!fullscreen || undefined}
      onKeyDown={(event) => {
        // Keep visible controls in the tab order above the mobile sheet.
        // Leave the map itself available for pointer and touch gestures.
        if (event.key !== "Tab" || !drawer || fullscreen || event.defaultPrevented) return;
        if (!window.matchMedia("(max-width:760px)").matches) return;
        const start = infoButton.current;
        const end = closeButton.current;
        const sheet = end?.closest("aside");
        if (!start || !end || !sheet) return;
        const target = event.target as HTMLElement;
        const boundary = event.shiftKey ? end : start;
        if (target !== boundary && !target.closest(".map-frame")) return;
        const top = sheet.getBoundingClientRect().top;
        const controls = event.currentTarget.querySelectorAll<HTMLElement>(
          ".map-frame :is(button,input,select):enabled",
        );
        const visible = Array.from(controls).filter((control) => {
          const box = control.getBoundingClientRect();
          return control.tabIndex >= 0 && box.height > 0 && box.bottom <= top;
        });
        const stops = [start, ...visible, end];
        const index = stops.indexOf(target);
        event.preventDefault();
        const next =
          index < 0 ? (event.shiftKey ? start : end) : stops[index + (event.shiftKey ? -1 : 1)];
        next.focus({ preventScroll: true });
      }}
      className={editor ? (placing ? "atlas editing placing" : "atlas editing") : "atlas"}
    >
      <header className="masthead">
        <button
          type="button"
          className="brand"
          onClick={overview}
          disabled={!ready}
          aria-label="Kißlegg – zur Kartenübersicht"
        >
          <span className="emblem">
            <MapIcon size={28} strokeWidth={1.6} />
          </span>
          <span className="brand-name">Kißlegg</span>
        </button>
        <span className="mast-divider" />
        <h1 className="atlas-title">
          <span>Kißlegg · </span>Isometrischer Ortsatlas
        </h1>
        {!editor && (
          <button
            type="button"
            className="surprise-button"
            disabled={!ready}
            aria-label="Überrasch mich"
            title="Überrasch mich"
            onClick={() => {
              const next = api.current?.surprise(watchedActivity?.title);
              if (next) openActivity({ ...next, discovery: true });
            }}
          >
            <Dices size={19} aria-hidden="true" />
            <span>Überrasch mich</span>
          </button>
        )}
        <button
          type="button"
          ref={infoButton}
          className="info-button"
          aria-label="Über die Karte"
          onClick={() => showInfo(false)}
        >
          <Info size={17} />
          <span>Über die Karte</span>
        </button>
      </header>
      <div className={`workspace${sidebarHidden ? " sidebar-hidden" : ""}`}>
        <section
          className="map-frame"
          data-trail={visit?.trail.id}
          data-flight={!!landmarkAt || undefined}
          style={failed ? { backgroundImage: `url(${mapAsset("overview.webp")})` } : undefined}
          aria-label="Isometrische Karte von Kißlegg"
        >
          <section
            ref={host}
            className="map-canvas"
            aria-label="Ortskarte, mit Pfeiltasten verschieben, mit Plus und Minus zoomen"
            aria-description={
              editor && placing
                ? "Mit der Eingabetaste die Kartenmitte markieren."
                : "Mit der Eingabetaste zu den Figuren und Fahrzeugen. Mit Pfeiltasten wechseln, mit Eingabetaste auswählen, mit Escape zur Karte zurückkehren."
            }
          >
            <div className="opening-map" aria-hidden="true" />
          </section>
          {!ready && (
            <div role="status" className={failed ? "loading failed" : "loading"}>
              {failed
                ? "Die interaktive Karte konnte nicht geladen werden."
                : "Karte wird geladen …"}
            </div>
          )}
          <FullscreenOverlay mode={fullscreen} exit={exitFullscreen} />
          {releaseChanged && !fullscreen && (
            <div className="release-notice" role="status">
              Eine neue Kartenversion ist verfügbar.
              <button type="button" onClick={() => window.location.reload()}>
                Karte neu laden
              </button>
            </div>
          )}
          <div className="compass" role="img" aria-label="Norden liegt links oben">
            <span>N</span>
            <i />
          </div>
          {editor && (
            <editor.EditorTools
              placing={placing}
              change={placeIdeas}
              following={!!route?.ready}
              preview={preview}
              togglePreview={() => {
                editor.route.setPreview(!preview);
                setPreview(!preview);
              }}
            />
          )}
          {editor && route && watchedActivity ? (
            <editor.RouteTimeline
              state={route}
              controls={editor.route}
              title={watchedActivity.title}
              preview={preview}
              dismiss={dismiss}
            />
          ) : visit && trailUI ? (
            <trailUI.TrailCard
              visit={visit}
              travel={travel}
              hint={playing ? watchedActivity?.tapHint : undefined}
              away={!!watchedActivity?.away}
              exit={dismiss}
              finish={() => {
                setBookmarks((marks) => ({ ...marks, [visit.trail.id]: 0 }));
                dismiss();
                showTrails();
              }}
            />
          ) : (
            <ActivityCaption
              enterFullscreen={editor ? undefined : enterFullscreen}
              openInterior={
                !editor && watchedActivity?.id === "hausparty-am-achweg"
                  ? () => setPartyOpen(true)
                  : undefined
              }
              detail={landmarkAt ? landmark : playing ? watchedActivity?.tapHint : undefined}
              activity={watchedActivity}
              tracking={tracking}
              switchCamera={(target) => {
                const next = api.current?.activities.find((entry) => entry.id === target);
                if (next) openActivity(next, { focusMap: false });
              }}
              dismiss={dismiss}
            />
          )}
          <div className="map-tools">
            <ViewOptions
              enterFullscreen={editor ? undefined : enterFullscreen}
              labels={labels}
              playing={route?.playing ?? playing}
              ready={ready}
              toggleLabels={() => setLabels(!labels)}
              togglePlaying={() => {
                if (route && editor) {
                  editor.route.toggle();
                  return;
                }
                api.current?.motion(!playing);
                setPlaying(!playing);
              }}
              location={location}
            />
            <div className="zoom-tools">
              <button
                type="button"
                aria-label="Vergrößern"
                disabled={!ready || !zoom[0]}
                onClick={() => api.current?.zoom(true)}
              >
                <Plus />
              </button>
              <button
                type="button"
                aria-label="Verkleinern"
                disabled={!ready || !zoom[1]}
                onClick={() => api.current?.zoom(false)}
              >
                <Minus />
              </button>
            </div>
          </div>
          <div className="scene-errors" aria-live="polite" aria-atomic="true">
            {sceneErrors.map((message) => (
              <div key={message}>{message}</div>
            ))}
          </div>
          <div className="map-footer">
            {fullscreen ? (
              <small>© OpenStreetMap-Mitwirkende · LGL-BW</small>
            ) : (
              <button type="button" onClick={() => showInfo(true)}>
                © OpenStreetMap-Mitwirkende · LGL-BW · Kartennachweise
              </button>
            )}
          </div>
          <button
            type="button"
            className="tool open-guide"
            ref={openButton}
            aria-controls="place-guide"
            aria-expanded={false}
            onClick={() => toggleGuide(true)}
          >
            <BookOpen size={17} />
            {editor ? "Ideen" : "Entdecken"}
          </button>
        </section>
        <aside
          id="place-guide"
          className={`guide ${drawer ? "open" : ""}`}
          aria-labelledby="discover-heading"
        >
          <div className="guide-top">
            <h2 id="discover-heading" ref={guideHeading} tabIndex={-1}>
              {editor ? "Szenenideen" : selected ? "Entdecken" : "Szenen"}
            </h2>
            <button
              type="button"
              className="close-guide"
              ref={closeButton}
              aria-controls="place-guide"
              aria-expanded={true}
              aria-label={editor ? "Szenenideen schließen" : "Entdecken schließen"}
              onClick={() => toggleGuide(false)}
            >
              <X size={20} />
            </button>
            {!editor && !selected && (
              <button
                type="button"
                className="open-trails"
                disabled={!ready}
                aria-haspopup="dialog"
                onClick={showTrails}
              >
                <Footprints size={15} aria-hidden="true" /> Streifzüge
              </button>
            )}
          </div>
          {editor ? (
            <editor.SceneEditor
              editor={editor}
              placing={placing}
              version={version}
              open={openEditor}
              done={() => setDrawer(false)}
            />
          ) : (guideReady || drawer) && activities ? (
            <PlaceGuide
              selected={selected}
              activities={activities}
              waitingTrains={waitingTrains}
              tracking={tracking}
              watch={watchScene}
              watched={watchedActivity?.away ? null : watchedActivity}
              drawer={drawer}
              showScenes={showScenes}
            />
          ) : null}
        </aside>
      </div>
      <AtlasInfo dialogRef={info} version={version} />
      <dialog
        ref={trailPicker}
        className="info-dialog trails-dialog"
        aria-labelledby="trails-heading"
      >
        <div className="dialog-heading">
          <h2 id="trails-heading">Streifzüge</h2>
          <button
            type="button"
            aria-label="Streifzüge schließen"
            onClick={() => trailPicker.current?.close()}
          >
            <X size={20} aria-hidden="true" />
          </button>
        </div>
        {trailUI ? (
          <trailUI.TrailMenu bookmarks={bookmarks} travel={travel} />
        ) : (
          <p role="status">
            {trailError
              ? "Die Streifzüge konnten nicht geladen werden. Bitte versuch es noch einmal."
              : "Streifzüge werden geladen …"}
          </p>
        )}
      </dialog>
      {partyOpen && watchedActivity?.id === "hausparty-am-achweg" && (
        <Suspense
          fallback={
            <span className="hausparty-loading" role="status">
              Die Hausparty wird geladen …
            </span>
          }
        >
          <HauspartyDialog seconds={partySeconds} playing={playing} dismiss={closeParty} />
        </Suspense>
      )}
    </main>
  );
}

function FullscreenOverlay({ mode, exit }: { mode: Fullscreen; exit: () => void }) {
  const [hint, setHint] = useState(false);
  useEffect(() => {
    if (!mode) return;
    setHint(true);
    const timeout = window.setTimeout(() => setHint(false), mode.title ? 2400 : 3500);
    return () => window.clearTimeout(timeout);
  }, [mode]);
  const active = !!mode;
  useEffect(() => {
    if (!active) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") exit();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [active, exit]);
  return (
    <>
      <div aria-live="polite">
        {mode && (
          <div className="fullscreen-hint" aria-hidden={!hint}>
            {mode.title ?? "Zum Beenden auf eine freie Stelle tippen oder Esc drücken."}
          </div>
        )}
      </div>
      {active && (
        <button type="button" className="fullscreen-exit" onClick={exit}>
          Vollbild beenden
        </button>
      )}
    </>
  );
}
