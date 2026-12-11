"use client";
import { BookOpen, Dices, Info, Map as MapIcon, Minus, Plus, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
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
import { LocationControl } from "./location-control";
import { PlaceGuide } from "./place-guide";
import { RouteTimeline } from "./route-timeline";
import { EditorTools, SceneEditor } from "./scene-editor";
import { SceneCelebration, useSceneUnlock } from "./scene-unlock";
import { ViewOptions } from "./view-options";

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
  const [editor, setEditor] = useState<AtlasMap["editor"]>(null);
  const [placing, setPlacing] = useState(true);
  const [route, setRoute] = useState<RouteState | null>(null);
  const [preview, setPreview] = useState(true);
  const [sidebarHidden, setSidebarHidden] = useState(false);
  const openButton = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  function toggleGuide(open: boolean) {
    flushSync(() => {
      setSidebarHidden(!open);
      setDrawer(open);
    });
    (open ? closeButton : openButton).current?.focus({ preventScroll: true });
  }
  const [labels, setLabels] = useState(true);
  const [poi, setPoi] = useState(true);
  const [scenePins, setScenePins] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [sceneErrors, setSceneErrors] = useState<string[]>([]);
  const [activities, setActivities] = useState<MapActivity[] | null>(null);
  const { unlocked, celebrating, tryUnlock } = useSceneUnlock();
  const [tracking, setTracking] = useState<Tracking>(false);
  const [driveStatus, setDriveStatus] = useState<string | null>(null);
  const [watchedActivity, setWatchedActivity] = useState<MapActivity | null>(null);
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
  const watched = watchedActivity?.id ?? null;
  const visiblePins = poi && (!watchedActivity || scenePins);
  const ready = activities !== null;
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
  const openActivity = useCallback((activity: MapActivity, moveCamera = true) => {
    if (api.current?.editor) {
      api.current.editor.setPlacing(false);
      setPlacing(false);
    }
    replaceMapTarget(activity.id);
    select(null);
    setScenePins(false);
    setWatchedActivity(activity);
    setDrawer(false);
    if (moveCamera) api.current?.watch(activity);
    if (window.matchMedia("(max-width:760px)").matches) {
      host.current?.focus({ preventScroll: true });
    }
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
      const { target, view } = readMapLink(new URL(window.location.href));
      const activity = api.current?.activities.find((entry) => entry.id === target);
      const id = places.find((p) => p.id === target)?.id;
      if (activity) openActivity(activity, moveCamera);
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
    try {
      const { createMap } = require("../lib/map") as typeof import("../lib/map");
      const url = new URL(window.location.href);
      const { target, view } = readMapLink(url);
      const map = createMap(node, {
        editMode: url.searchParams.get("editMode") === "true",
        sceneBounds,
        initial: target,
        initialView: view,
        pick: openPlace,
        pickActivity: openActivity,
        routeChanged: setRoute,
        driveChanged: setDriveStatus,
        village: () => {
          replaceMapTarget("");
          select(null);
          setWatchedActivity(null);
          setDrawer(false);
        },
        manualPan: () => {
          select(null);
          setWatchedActivity(null);
        },
        sceneError: (message, failed) =>
          setSceneErrors((previous) => {
            if (previous.includes(message) === failed) return previous;
            return failed ? [...previous, message] : previous.filter((entry) => entry !== message);
          }),
        trackingChanged: (state) => {
          setTracking(state);
          if (!state) setDriveStatus(null);
        },
        zoomChanged: (a, b) => setZoom([a, b]),
      });
      api.current = map;
      setEditor(map.editor);
      syncMotion();
      setActivities(map.activities);
      // createMap has already framed and started following the linked activity.
      if (target) syncLocation(false);
    } catch {
      checkMapRelease();
      setFailed(true);
    }
    motion.addEventListener("change", syncMotion);
    const onPopState = () => syncLocation(true);
    window.addEventListener("popstate", onPopState);
    return () => {
      motion.removeEventListener("change", syncMotion);
      window.removeEventListener("popstate", onPopState);
      api.current?.destroy();
      api.current = null;
    };
  }, [openActivity, openPlace, openRegion, sceneBounds]);
  useEffect(() => {
    if (ready) api.current?.showPlaces(selected, labels, visiblePins);
  }, [ready, selected, labels, visiblePins]);
  function dismiss() {
    api.current?.saveView();
    setWatchedActivity(null);
    host.current?.focus({ preventScroll: true });
  }
  function overview() {
    if (!editor && tryUnlock()) {
      select(null);
      toggleGuide(true);
      guideHeading.current?.closest("aside")?.scrollTo(0, 0);
      return;
    }
    replaceMapTarget("");
    select(null);
    setWatchedActivity(null);
    setDrawer(false);
    api.current?.showTownOverview();
  }
  return (
    <main className={editor ? (placing ? "atlas editing placing" : "atlas editing") : "atlas"}>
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
        <span className="atlas-title">
          <span>Isometrischer Ortsatlas</span>{" "}
          <small className="atlas-version">Version {version}</small>
        </span>
        {!editor && (
          <button
            type="button"
            className="surprise-button"
            disabled={!ready}
            aria-label="Überrasch mich"
            title="Überrasch mich – auch mit versteckten Szenen"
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
          className="info-button"
          aria-label="Über die Karte"
          onClick={() => info.current?.showModal()}
        >
          <Info size={17} />
          <span>Über die Karte</span>
        </button>
      </header>
      {celebrating && activities && <SceneCelebration count={activities.length} />}
      <div className={`workspace${sidebarHidden ? " sidebar-hidden" : ""}`}>
        <section
          className="map-frame"
          style={failed ? { backgroundImage: `url(${mapAsset("overview.webp")})` } : undefined}
          aria-label="Isometrische Karte von Kißlegg"
        >
          <section
            ref={host}
            className="map-canvas"
            aria-label="Ortskarte, mit Pfeiltasten verschieben"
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
          {releaseChanged && (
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
            <EditorTools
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
            <RouteTimeline
              state={route}
              controls={editor.route}
              title={watchedActivity.title}
              preview={preview}
              dismiss={dismiss}
            />
          ) : (
            <ActivityCaption
              activity={watchedActivity}
              tracking={tracking}
              driveStatus={tracking ? driveStatus : null}
              dismiss={dismiss}
            />
          )}
          <div className="map-tools">
            <ViewOptions
              labels={labels}
              poi={visiblePins}
              playing={route?.playing ?? playing}
              ready={ready}
              toggleLabels={() => setLabels(!labels)}
              togglePoi={() => {
                if (watchedActivity) setScenePins(true);
                setPoi(!visiblePins);
              }}
              togglePlaying={() => {
                if (route && editor) {
                  editor.route.toggle();
                  return;
                }
                api.current?.motion(!playing);
                setPlaying(!playing);
              }}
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
            <LocationControl
              ready={ready}
              show={(point) => {
                if (point) {
                  replaceMapTarget("");
                  select(null);
                  setWatchedActivity(null);
                  setDrawer(false);
                }
                api.current?.locate(point);
              }}
            />
          </div>
          <div className="scene-errors" aria-live="polite" aria-atomic="true">
            {sceneErrors.map((message) => (
              <div key={message}>{message}</div>
            ))}
          </div>
          <div className="map-footer">
            <button type="button" onClick={() => info.current?.showModal()}>
              © OpenStreetMap-Mitwirkende · LGL-BW · Kartennachweise
            </button>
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
            <h1 id="discover-heading" ref={guideHeading} tabIndex={-1}>
              {editor ? "Szenenideen" : selected ? "Entdecken" : "Szenen"}
            </h1>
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
          </div>
          {editor ? (
            <SceneEditor
              editor={editor}
              placing={placing}
              version={version}
              open={openEditor}
              done={() => setDrawer(false)}
            />
          ) : (
            <PlaceGuide
              selected={selected}
              activities={activities ?? []}
              unlocked={unlocked}
              tracking={tracking}
              watch={(activity) => {
                if (tracking && watched === activity.id && activity.pointAt) {
                  api.current?.saveView();
                  setWatchedActivity(null);
                } else openActivity(activity);
              }}
              watched={watched}
              showScenes={() => {
                api.current?.saveView();
                flushSync(() => select(null));
                guideHeading.current?.focus({ preventScroll: true });
              }}
            />
          )}
        </aside>
      </div>
      <AtlasInfo dialogRef={info} />
    </main>
  );
}
