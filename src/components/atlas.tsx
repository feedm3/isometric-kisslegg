"use client";
import {
  ArrowDownLeft,
  BookOpen,
  CarFront,
  House,
  Info,
  Map as MapIcon,
  MapPin,
  Minus,
  Plus,
  Scan,
  Signpost,
  X,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { AtlasMap } from "../lib/map";
import { type PlaceId, places, type Section } from "../lib/places";
import { AtlasInfo } from "./atlas-info";
import { LocationControl } from "./location-control";
import { PlaceGuide } from "./place-guide";

export default function Atlas() {
  const host = useRef<HTMLElement>(null);
  const api = useRef<AtlasMap | null>(null);
  const info = useRef<HTMLDialogElement>(null);
  const [selected, select] = useState<PlaceId | null>(null);
  const [drawer, setDrawer] = useState(false);
  const [labels, setLabels] = useState(true);
  const [playing, setPlaying] = useState(false);
  const [trafficAvailable, setTrafficAvailable] = useState(true);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  const [zoom, setZoom] = useState([true, true]);
  const [village, setVillage] = useState("Kißlegg");
  const [section, setSection] = useState<Section>("landmark");
  const openPlace = useCallback((id: PlaceId) => {
    const place = places.find((p) => p.id === id);
    if (!place) return;
    history.replaceState(null, "", `#${id}`);
    select(id);
    if (place.village) setVillage(place.village);
    setSection(place.group === "food" ? "food" : "landmark");
    setDrawer(true);
    api.current?.focus(id);
  }, []);
  const openRegion = useCallback(() => {
    history.replaceState(null, "", "#region");
    select(null);
    setDrawer(false);
    setLabels(true);
    api.current?.showRegion();
  }, []);
  useEffect(() => {
    const node = host.current;
    if (!node) return;
    let active = true;
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    function syncMotion() {
      setPlaying(!motion.matches);
      api.current?.traffic(!motion.matches);
    }
    function syncHash() {
      const id = places.find((p) => p.id === window.location.hash.slice(1))?.id;
      if (window.location.hash === "#region") openRegion();
      else if (id) openPlace(id);
      else {
        select(null);
        api.current?.home();
      }
    }
    import("../lib/map")
      .then(({ createMap }) => {
        if (!active) return;
        const map = createMap(node, {
          initial:
            window.location.hash === "#region"
              ? "region"
              : places.find((p) => p.id === window.location.hash.slice(1))?.id,
          pick: openPlace,
          village: (name) => {
            history.replaceState(null, "", window.location.pathname + window.location.search);
            select(null);
            setVillage(name);
            setSection("food");
            setDrawer(false);
          },
          trafficError: () => setTrafficAvailable(false),
          zoomChanged: (a, b) => setZoom([a, b]),
        });
        api.current = map;
        syncMotion();
        setReady(true);
        syncHash();
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    motion.addEventListener("change", syncMotion);
    window.addEventListener("hashchange", syncHash);
    return () => {
      active = false;
      motion.removeEventListener("change", syncMotion);
      window.removeEventListener("hashchange", syncHash);
      api.current?.destroy();
      api.current = null;
    };
  }, [openPlace, openRegion]);
  useEffect(() => {
    if (ready) api.current?.showPlaces(section, selected, labels);
  }, [ready, section, selected, labels]);
  function overview() {
    history.replaceState(null, "", window.location.pathname + window.location.search);
    select(null);
    setDrawer(false);
    setSection("landmark");
    setVillage("Kißlegg");
    api.current?.home();
  }
  function list() {
    history.replaceState(null, "", window.location.pathname + window.location.search);
    select(null);
    setDrawer(true);
  }
  return (
    <main className="atlas">
      <header className="masthead">
        <button
          type="button"
          className="brand"
          onClick={overview}
          aria-label="Kißlegg – zur Kartenübersicht"
        >
          <span className="emblem">
            <MapIcon size={28} strokeWidth={1.6} />
          </span>
          <span className="brand-name">Kißlegg</span>
        </button>
        <span className="mast-divider" />
        <span className="atlas-title">Isometrischer Ortsatlas</span>
        <button type="button" className="info-button" onClick={() => info.current?.showModal()}>
          <Info size={17} />
          <span>Über die Karte</span>
        </button>
      </header>
      <div className="workspace">
        <section className="map-frame" aria-label="Isometrische Karte von Kißlegg">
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
            <button
              type="button"
              className="tool"
              disabled={!ready}
              aria-label="Gesamten Ortskern zeigen"
              title="Gesamten Ortskern zeigen"
              onClick={overview}
            >
              <House size={18} />
            </button>
            <LocationControl
              ready={ready}
              show={(point) => {
                if (point) {
                  history.replaceState(null, "", window.location.pathname + window.location.search);
                  select(null);
                  setDrawer(false);
                }
                api.current?.locate(point);
              }}
            />
          </div>
          <div className="map-footer">
            <button type="button" onClick={() => info.current?.showModal()}>
              © OpenStreetMap-Mitwirkende · LGL-BW · Kartennachweise
            </button>
          </div>
          <button type="button" className="mobile-guide" onClick={list}>
            <BookOpen size={17} />
            Orte entdecken
          </button>
        </section>
        <aside className={`guide ${drawer ? "open" : ""}`} aria-label="Ortsverzeichnis">
          <div className="guide-top">
            <span>
              <BookOpen size={16} /> Ortsverzeichnis
            </span>
            <button
              type="button"
              className="close-guide"
              aria-label="Ortsverzeichnis schließen"
              onClick={() => setDrawer(false)}
            >
              <X size={20} />
            </button>
          </div>
          <PlaceGuide
            village={village}
            changeVillage={(name) => {
              setVillage(name);
              api.current?.focusVillage(name);
            }}
            section={section}
            selected={selected}
            pick={openPlace}
            browse={(value) => {
              setSection(value);
              list();
            }}
          />
          <section className="view-options" aria-label="Kartenansicht">
            <h2>Kartenansicht</h2>
            <button
              type="button"
              role="switch"
              aria-checked={labels}
              onClick={() => {
                setLabels(!labels);
              }}
            >
              <MapPin size={17} />
              Ortsnamen
              <span className="switch">
                <i />
              </span>
            </button>
            <button
              type="button"
              role="switch"
              aria-checked={playing && trafficAvailable}
              disabled={!ready || !trafficAvailable}
              onClick={() => {
                api.current?.traffic(!playing);
                setPlaying(!playing);
              }}
            >
              <CarFront size={17} />
              {trafficAvailable ? "Straßenverkehr" : "Verkehr nicht verfügbar"}
              <span className="switch">
                <i />
              </span>
            </button>
            <button
              type="button"
              className="junction"
              disabled={!ready}
              onClick={() => {
                api.current?.focus("junction");
                setDrawer(false);
              }}
            >
              <Signpost size={15} /> Zur Kreuzung Herrenstraße <ArrowDownLeft size={14} />
            </button>
          </section>
        </aside>
      </div>
      <AtlasInfo dialogRef={info} />
    </main>
  );
}
