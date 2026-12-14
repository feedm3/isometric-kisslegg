import {
  ArrowDown,
  ArrowLeft,
  ArrowUpRight,
  Car,
  ChevronDown,
  ChevronRight,
  House,
  LocateFixed,
  MapPin,
  PartyPopper,
  Pause,
  PawPrint,
  Plane,
  Search,
  Sparkles,
  TrainFront,
  WandSparkles,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import type { MapActivity } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import type { Tracking } from "../lib/map-follow";
import { type PlaceId, places } from "../lib/places";
import { hiddenChapters } from "../lib/scene-guide";

type GuideProps = {
  activities: MapActivity[];
  unlocked: boolean;
  watched: string | null;
  tracking: Tracking;
  watch: (activity: MapActivity) => void;
  selected: PlaceId | null;
  openPlace: (id: PlaceId) => void;
  showScenes: () => void;
};

// Native lazy loading can fetch the entire guide on a fast connection.
// Share one observer per drawer and warm about two rows past either edge.
const previewObservers = new WeakMap<Element, IntersectionObserver>();

function watchPreview(img: HTMLImageElement) {
  const root = img.closest("aside");
  if (!root || typeof IntersectionObserver === "undefined") {
    img.srcset = img.dataset.preview ?? "";
    return;
  }
  let observer = previewObservers.get(root);
  if (!observer) {
    observer = new IntersectionObserver(
      (entries, current) => {
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting || !(target instanceof HTMLImageElement)) continue;
          current.unobserve(target);
          target.srcset = target.dataset.preview ?? "";
        }
      },
      { root, rootMargin: "144px 0px" },
    );
    previewObservers.set(root, observer);
  }
  observer.observe(img);
  return () => observer.unobserve(img);
}

function GuideThumbnail({ id }: { id: string }) {
  const preview = (density: number) => mapAsset(`guide/${id}-${density}.webp`);
  return (
    <picture>
      <img
        key={id}
        ref={watchPreview}
        decoding="async"
        data-preview={[1, 2, 3].map((density) => `${preview(density)} ${density}x`).join(", ")}
        alt=""
        width={68}
        height={48}
      />
    </picture>
  );
}

type SceneProps = Pick<GuideProps, "watched" | "watch" | "tracking">;

function SceneRow({
  activity,
  watched,
  tracking,
  watch,
  compact,
}: SceneProps & {
  activity: MapActivity;
  compact?: boolean;
}) {
  const following = !!activity.pointAt && watched === activity.id && !!tracking;
  const active = activity.pointAt ? following : watched === activity.id;
  const ActionIcon = following ? Pause : activity.pointAt ? LocateFixed : MapPin;
  const action = activity.pointAt ? "Folgen" : "Zum Ort";
  return (
    <li>
      <button
        type="button"
        className="place-row scene-row"
        ref={active ? revealSelection : undefined}
        aria-current={active ? "location" : undefined}
        aria-pressed={activity.pointAt ? following : undefined}
        aria-description={activity.pointAt ? activity.location : undefined}
        title={following ? "Verfolgung beenden" : undefined}
        onClick={() => watch(activity)}
      >
        <GuideThumbnail id={activity.thumbnail ?? activity.id} />
        <span>
          <strong>{activity.title}</strong>
          {!compact && activity.location !== activity.title && <small>{activity.location}</small>}
        </span>
        <span className="scene-action">
          <ActionIcon size={15} aria-hidden="true" />
          {following ? (tracking === "waiting" ? "Wartet" : "Stopp") : action}
        </span>
      </button>
    </li>
  );
}

const groups = [
  { id: "rail", name: "Bahnhof Kißlegg", Icon: TrainFront },
  { id: "flight", name: "Segelflug Wallmusried", Icon: Plane },
] as const;

const chapterIcons = {
  picks: Sparkles,
  tales: WandSparkles,
  play: PartyPopper,
  wildlife: PawPrint,
  neighbours: House,
  traffic: Car,
};

// Native disclosures remember manual toggles. Only open ancestors when a
// selected target appears, for example after a dice pick or a shared link.
function revealSelection(button: HTMLButtonElement | null) {
  let group = button?.closest("details");
  while (group) {
    group.open = true;
    group = group.parentElement?.closest("details");
  }
}

function Motif({
  sites,
  searching,
  ...actions
}: SceneProps & { sites: MapActivity[]; searching: boolean }) {
  const first = sites[0];
  if (sites.length === 1) return <SceneRow activity={first} {...actions} />;
  return (
    <li>
      <details className="scene-motif" open={searching}>
        <summary className="place-row">
          <GuideThumbnail id={first.thumbnail ?? first.id} />
          <span>
            <strong>{first.title}</strong>
            <small>{sites.length} Fundstellen</small>
          </span>
          <ChevronDown className="chapter-chevron" size={16} aria-hidden="true" />
        </summary>
        <ul aria-label={first.title}>
          {sites.map((site, index) => {
            const start = sites.findIndex((other) => other.location === site.location);
            const numbered = start !== index || sites[index + 1]?.location === site.location;
            return (
              <li key={site.id}>
                <button
                  type="button"
                  className="place-row scene-row"
                  ref={actions.watched === site.id ? revealSelection : undefined}
                  aria-current={actions.watched === site.id ? "location" : undefined}
                  onClick={() => actions.watch(site)}
                >
                  <MapPin size={14} aria-hidden="true" />
                  {site.location}
                  {numbered && ` · ${index - start + 1}`}
                </button>
              </li>
            );
          })}
        </ul>
      </details>
    </li>
  );
}

function SceneGuide({
  activities,
  unlocked,
  openPlace,
  ...actions
}: SceneProps & Pick<GuideProps, "activities" | "unlocked" | "openPlace">) {
  const [query, setQuery] = useState("");
  const term = query.trim().toLowerCase().replaceAll("ß", "ss");
  const chapters = useMemo(
    () => (unlocked ? hiddenChapters(activities) : []),
    [activities, unlocked],
  );

  const picks = useRef<HTMLDetailsElement>(null);
  const includesTerm = (text: string) => text.toLowerCase().replaceAll("ß", "ss").includes(term);
  const destinations = places.filter(
    (place) => (place.group === "landmark" || place.listed !== false) && includesTerm(place.name),
  );
  const matches = (activity: MapActivity) =>
    includesTerm(`${activity.title} ${activity.location} ${activity.id.replaceAll("-", " ")}`);
  const listed = activities.filter((activity) => !activity.ambient && matches(activity));
  const results = chapters.map((chapter) => {
    const groups = chapter.groups
      .map((sites) => sites.filter(matches))
      .filter((sites) => sites.length);
    return { ...chapter, groups, count: groups.reduce((n, sites) => n + sites.length, 0) };
  });
  const count =
    destinations.length + listed.length + results.reduce((n, section) => n + section.count, 0);

  function jumpToPicks() {
    const section = picks.current;
    if (!section) return;
    section.open = true;
    section.querySelector("summary")?.focus({ preventScroll: true });
    section.scrollIntoView({ block: "start" });
  }
  function row(activity: MapActivity) {
    return <SceneRow key={activity.id} activity={activity} {...actions} />;
  }
  return (
    <>
      {unlocked && (
        <div className="scene-search">
          <Search size={16} aria-hidden="true" />
          <input
            type="search"
            aria-label="Szene oder Ort suchen"
            placeholder="Szene oder Ort"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              event.target.closest("aside")?.scrollTo(0, 0);
            }}
          />
          <output aria-label="Treffer">{count}</output>
        </div>
      )}
      {unlocked && !term && (
        <button type="button" className="jump-picks" onClick={jumpToPicks}>
          <Sparkles size={16} aria-hidden="true" /> Zu den Geheimtipps{" "}
          <ArrowDown size={15} aria-hidden="true" />
        </button>
      )}
      {unlocked && !count && <p>Keine Treffer. Versuch einen anderen Suchbegriff.</p>}
      {destinations.length > 0 && (
        <div className="scene-section">
          <details open={!!term}>
            <summary className="chapter-heading">
              <MapPin size={17} aria-hidden="true" />
              Orte
              <span className="chapter-count">{destinations.length}</span>
              <ChevronDown className="chapter-chevron" size={16} aria-hidden="true" />
            </summary>
            <ul aria-label="Orte">
              {destinations.map((place) => (
                <li key={place.id}>
                  <button
                    type="button"
                    className="place-row destination-row"
                    onClick={() => openPlace(place.id)}
                  >
                    <strong>{place.name}</strong>
                    <ChevronRight className="chapter-chevron" size={16} aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
          </details>
        </div>
      )}
      <ul className="scene-list" aria-label="Szenen">
        {groups.map(({ id, name, Icon }) => {
          const members = listed.filter((activity) => activity.group === id);
          if (!members.length) return null;
          return (
            <li key={id} className={`scene-group group-${id}`}>
              <h2 className="group-heading">
                <Icon size={16} aria-hidden="true" />
                {name}
              </h2>
              <ul aria-label={name}>
                {members.map((activity) => (
                  <SceneRow key={activity.id} activity={activity} compact {...actions} />
                ))}
              </ul>
            </li>
          );
        })}
        {listed.filter((activity) => !activity.group).map(row)}
        {results.map(({ id, title, count, groups }) => {
          if (!count) return null;
          const Icon = chapterIcons[id];
          return (
            <li className={`scene-section chapter-${id}`} key={`${id}-${!!term}`}>
              <details ref={id === "picks" ? picks : undefined} open={id === "picks" || !!term}>
                <summary className="chapter-heading">
                  <Icon size={17} aria-hidden="true" />
                  {title}
                  <span className="chapter-count">{count}</span>
                  <ChevronDown className="chapter-chevron" size={16} aria-hidden="true" />
                </summary>
                <ul aria-label={title}>
                  {groups.map((sites) => (
                    <Motif key={sites[0].id} searching={!!term} sites={sites} {...actions} />
                  ))}
                </ul>
              </details>
            </li>
          );
        })}
      </ul>
      {!unlocked && activities.length > 0 && (
        <p className="scene-hint">
          Schau beim Heranzoomen auch in die Gärten, auf die Wiesen und ans Wasser. Tippe auf
          Menschen, Tiere oder Fahrzeuge, um ihnen zu folgen. Der Würfel oben führt dich auch zu
          versteckten Szenen.
        </p>
      )}
    </>
  );
}

export function PlaceGuide({
  selected,
  openPlace,
  showScenes,
  activities,
  unlocked,
  watched,
  tracking,
  watch,
}: GuideProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (selected) heading.current?.focus({ preventScroll: true });
  }, [selected]);
  const place = places.find((p) => p.id === selected);
  const party = activities.find((activity) => activity.id === "parkfest");
  if (place)
    return (
      <section className="place-detail" key={place.id}>
        <button type="button" className="back" onClick={showScenes}>
          <ArrowLeft size={16} />
          Zu den Szenen
        </button>
        {/* biome-ignore lint/performance/noImgElement: This thumbnail is generated at its display size for the static export. */}
        <img
          decoding="async"
          src={mapAsset(`${place.id}.webp`)}
          width={340}
          height={240}
          alt={`Kartenausschnitt mit ${place.name}`}
        />
        <p className="category">{place.kind}</p>
        <h2 ref={heading} tabIndex={-1}>
          {place.name}
        </h2>
        <p>{place.note}</p>
        <a href={place.url} target="_blank" rel="noreferrer">
          {place.url.startsWith("https://www.kisslegg.de/")
            ? "Bei der Gemeinde weiterlesen"
            : "Zur Geschichte des Ortes"}
          <ArrowUpRight size={15} />
        </a>
        {party && (place.id === "palace" || place.id === "park") && (
          <button type="button" className="related-scene" onClick={() => watch(party)}>
            <span>Zum Parkfest</span>
            <ChevronRight size={16} />
          </button>
        )}
      </section>
    );
  return (
    <section className="place-index">
      <SceneGuide
        openPlace={openPlace}
        unlocked={unlocked}
        activities={activities}
        watched={watched}
        tracking={tracking}
        watch={watch}
      />
    </section>
  );
}
