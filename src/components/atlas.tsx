"use client";
import { BookOpen, Info, Map as MapIcon, Minus, Plus, Scan, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import type { AtlasMap } from "../lib/map";
import type { MapActivity, SceneBounds } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import type { Tracking } from "../lib/map-follow";
import { checkMapRelease, onMapUpdate } from "../lib/map-release";
import { readMapLink, replaceMapTarget } from "../lib/map-url";
import { type PlaceId, places, type Section } from "../lib/places";
import { AtlasInfo } from "./atlas-info";
import { LocationControl } from "./location-control";
import { PlaceGuide } from "./place-guide";
import { ViewOptions } from "./view-options";

export default function Atlas({ sceneBounds }: { sceneBounds: SceneBounds }) {
  const host = useRef<HTMLElement>(null);
  const api = useRef<AtlasMap | null>(null);
  const info = useRef<HTMLDialogElement>(null);
  const [selected, select] = useState<PlaceId | null>(null);
  const [drawer, setDrawer] = useState(false);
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
  const [playing, setPlaying] = useState(false);
  const [sceneErrors, setSceneErrors] = useState<string[]>([]);
  const [activities, setActivities] = useState<MapActivity[] | null>(null);
  const [tracking, setTracking] = useState<Tracking>(false);
  const [watched, setWatched] = useState<string | null>(null);
  const watchedActivity = activities?.find((activity) => activity.id === watched);
  const ready = activities !== null;
  const [failed, setFailed] = useState(false);
  const [releaseChanged, setReleaseChanged] = useState(false);
  useEffect(() => onMapUpdate(() => setReleaseChanged(true)), []);
  const [zoom, setZoom] = useState([true, true]);
  const [section, setSection] = useState<Section>("scenes");
  const openPlace = useCallback((id: PlaceId) => {
    replaceMapTarget(id);
    select(id);
    setWatched(null);
    setSection("landmark");
    setSidebarHidden(false);
    setDrawer(true);
    api.current?.focus(id);
  }, []);
  const openActivity = useCallback((activity: MapActivity, moveCamera = true) => {
    replaceMapTarget(activity.id);
    select(null);
    setWatched(activity.id);
    setSection("scenes");
    setDrawer(false);
    if (moveCamera) api.current?.watch(activity);
    if (window.matchMedia("(max-width:760px)").matches) {
      host.current?.focus({ preventScroll: true });
    }
  }, []);
  const openRegion = useCallback(() => {
    replaceMapTarget("region");
    select(null);
    setWatched(null);
    setDrawer(false);
    api.current?.showRegion();
  }, []);
  useEffect(() => {
    const node = host.current;
    if (!node) return;
    let active = true;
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
        setWatched(null);
        setDrawer(false);
        if (view) api.current?.restore(view);
        else api.current?.home();
      }
    }
    import("../lib/map")
      .then(({ createMap }) => {
        if (!active) return;
        const { target, view } = readMapLink(new URL(window.location.href));
        const map = createMap(node, {
          sceneBounds,
          initial: target,
          initialView: view,
          pick: openPlace,
          village: () => {
            replaceMapTarget("");
            select(null);
            setWatched(null);
            setDrawer(false);
          },
          sceneError: (message, failed) =>
            setSceneErrors((previous) => {
              if (previous.includes(message) === failed) return previous;
              return failed
                ? [...previous, message]
                : previous.filter((entry) => entry !== message);
            }),
          trackingChanged: setTracking,
          zoomChanged: (a, b) => setZoom([a, b]),
        });
        api.current = map;
        syncMotion();
        setActivities(map.activities.filter((activity) => !activity.ambient));
        // createMap has already framed and started following the linked activity.
        if (target) syncLocation(false);
      })
      .catch(() => {
        if (active) {
          checkMapRelease();
          setFailed(true);
        }
      });
    motion.addEventListener("change", syncMotion);
    const onPopState = () => syncLocation(true);
    window.addEventListener("popstate", onPopState);
    return () => {
      active = false;
      motion.removeEventListener("change", syncMotion);
      window.removeEventListener("popstate", onPopState);
      api.current?.destroy();
      api.current = null;
    };
  }, [openActivity, openPlace, openRegion, sceneBounds]);
  useEffect(() => {
    if (ready) api.current?.showPlaces(selected, labels, poi && !watched);
  }, [ready, watched, selected, labels, poi]);
  function overview() {
    replaceMapTarget("");
    select(null);
    setWatched(null);
    setDrawer(false);
    setSection("scenes");
    api.current?.showTownOverview();
  }
  function list() {
    api.current?.saveView();
    select(null);
    setWatched(null);
    setDrawer(true);
  }
  return (
    <main className="atlas">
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
        <span className="atlas-title">Isometrischer Ortsatlas</span>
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
          />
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
          <div className="map-tools">
            <button
              type="button"
              className="tool region-tool"
              aria-label="Ganze Region zeigen"
              title="Ganze Region zeigen"
              disabled={!ready}
              onClick={openRegion}
            >
              <Scan size={18} />
              <span>Region</span>
            </button>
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
                  setWatched(null);
                  setDrawer(false);
                }
                api.current?.locate(point);
              }}
            />
          </div>
          {watchedActivity?.pointAt && (
            <div className="follow-control">
              <button
                className="follow-action"
                type="button"
                aria-pressed={!!tracking}
                onClick={() => api.current?.toggleFollow(watchedActivity)}
              >
                {watchedActivity.title} folgen
                {tracking === "waiting" ? " · wartet auf Einfahrt" : ""}
              </button>
              <button
                className="follow-action"
                type="button"
                aria-label="Verfolgung schließen"
                onClick={() => {
                  api.current?.saveView();
                  setWatched(null);
                  host.current?.focus({ preventScroll: true });
                }}
              >
                <X size={16} aria-hidden="true" />
              </button>
            </div>
          )}
          <div className="map-footer">
            <button type="button" onClick={() => info.current?.showModal()}>
              © OpenStreetMap-Mitwirkende · LGL-BW · Kartennachweise
            </button>
          </div>
          <button
            type="button"
            className="open-guide"
            ref={openButton}
            aria-controls="place-guide"
            aria-expanded={false}
            onClick={() => toggleGuide(true)}
          >
            <BookOpen size={17} />
            Orte entdecken
          </button>
        </section>
        <aside
          id="place-guide"
          className={`guide ${drawer ? "open" : ""}`}
          aria-label="Ortsverzeichnis"
        >
          <div className="guide-top">
            <span>
              <BookOpen size={16} /> Ortsverzeichnis
            </span>
            <button
              type="button"
              className="close-guide"
              ref={closeButton}
              aria-controls="place-guide"
              aria-expanded={true}
              aria-label="Ortsverzeichnis schließen"
              onClick={() => toggleGuide(false)}
            >
              <X size={20} />
            </button>
          </div>
          <PlaceGuide
            section={section}
            selected={selected}
            pick={openPlace}
            activities={activities ?? []}
            watch={openActivity}
            watched={watched}
            browse={(value) => {
              setSection(value);
              list();
            }}
          />
          <ViewOptions
            labels={labels}
            poi={poi}
            playing={playing}
            ready={ready}
            errors={sceneErrors}
            toggleLabels={() => setLabels(!labels)}
            togglePoi={() => setPoi(!poi)}
            togglePlaying={() => {
              api.current?.motion(!playing);
              setPlaying(!playing);
            }}
          />
        </aside>
      </div>
      <AtlasInfo dialogRef={info} />
    </main>
  );
}
