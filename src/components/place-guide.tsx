import {
  ArrowLeft,
  ArrowUpRight,
  ChevronDown,
  ChevronRight,
  Clock3,
  House,
  LayoutGrid,
  Leaf,
  LocateFixed,
  Pause,
  Plane,
  TrainFront,
} from "lucide-react";
import { memo, useEffect, useEffectEvent, useLayoutEffect, useMemo, useRef, useState } from "react";
import { flushSync } from "react-dom";
import type { MapActivity } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import type { Tracking } from "../lib/map-follow";
import { type PlaceId, places } from "../lib/places";
import { publicScenes, sceneThemes, tipGroups } from "../lib/scene-guide";

type GuideProps = {
  activities: MapActivity[];
  waitingTrains: ReadonlySet<string>;
  watched: MapActivity | null;
  drawer: boolean;
  tracking: Tracking;
  watch: (activity: MapActivity) => void;
  selected: PlaceId | null;
  showScenes: () => void;
};

// Native lazy loading can fetch the entire guide on a fast connection.
// Share one observer per drawer and warm about two rows past either edge.
const previewObservers = new WeakMap<Element, IntersectionObserver>();

function loadPreview(img: HTMLImageElement) {
  const id = img.dataset.preview;
  img.srcset = [1, 2, 3].map((d) => `${mapAsset(`guide/${id}-${d}.webp`)} ${d}x`).join(", ");
}

function watchPreview(img: HTMLImageElement) {
  const root = img.closest("aside");
  if (!root || typeof IntersectionObserver === "undefined") {
    loadPreview(img);
    return;
  }
  let observer = previewObservers.get(root);
  if (!observer) {
    observer = new IntersectionObserver(
      (entries, current) => {
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting || !(target instanceof HTMLImageElement)) continue;
          current.unobserve(target);
          loadPreview(target);
        }
      },
      { root, rootMargin: "144px 0px" },
    );
    previewObservers.set(root, observer);
  }
  observer.observe(img);
  return () => observer.unobserve(img);
}

type SceneProps = Pick<GuideProps, "watched" | "watch" | "tracking">;

function SceneRow({
  activity,
  watched,
  tracking,
  watch,
  compact,
  away,
}: SceneProps & {
  activity: MapActivity;
  compact?: boolean;
  away?: boolean;
}) {
  const following = !!activity.pointAt && watched?.id === activity.id && !!tracking;
  const active = activity.pointAt ? following : watched?.id === activity.id;
  const waiting = activity.group === "rail" && (following ? tracking === "waiting" : away);
  const ActionIcon = waiting ? Clock3 : following ? Pause : LocateFixed;
  const waitHint = waiting ? "Der Zug wendet gerade am Kartenrand." : undefined;
  const description = waitHint ? `${activity.location}. ${waitHint}` : activity.location;
  const action = activity.pointAt ? "Folgen" : "Zum Ort";
  return (
    <li>
      <button
        type="button"
        className="place-row scene-row"
        aria-current={active ? "location" : undefined}
        aria-pressed={activity.pointAt ? following : undefined}
        aria-description={activity.pointAt ? description : undefined}
        title={following ? "Verfolgung beenden" : waitHint}
        onClick={() => watch(activity)}
      >
        {/* biome-ignore lint/performance/noImgElement: Load the precomputed thumbnail as its row approaches the viewport. */}
        <img
          ref={watchPreview}
          decoding="async"
          data-preview={activity.id}
          alt=""
          width={68}
          height={48}
        />
        <span>
          <strong>{activity.title}</strong>
          {!compact && activity.location !== activity.title && <small>{activity.location}</small>}
        </span>
        <span className="scene-action">
          {activity.pointAt && <ActionIcon size={15} aria-hidden="true" />}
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

const themeIcons = {
  all: LayoutGrid,
  village: House,
  nature: Leaf,
  travel: TrainFront,
};

const all = { id: "all", name: "Alle", ids: null } as const;
const themes = [all, ...sceneThemes];
type Theme = (typeof themes)[number];

function SceneGuide({
  activities,
  expanded,
  onExpand,
  theme,
  onTheme,
  waitingTrains,
  ...actions
}: SceneProps &
  Pick<GuideProps, "activities" | "waitingTrains"> & {
    expanded: boolean;
    onExpand: (value: boolean) => void;
    theme: Theme;
    onTheme: (theme: Theme) => void;
  }) {
  const { listed, tips } = useMemo(() => {
    const ids = theme.ids && new Set<string>(theme.ids);
    const choices = ids ? activities.filter(({ id }) => ids.has(id)) : activities;
    return {
      listed: publicScenes(choices),
      tips: expanded ? tipGroups(choices) : [],
    };
  }, [activities, expanded, theme]);

  function row(activity: MapActivity) {
    return <SceneRow key={activity.id} activity={activity} {...actions} />;
  }
  return (
    <>
      <div className="scene-filters">
        <fieldset className="scene-themes" aria-label="Thema">
          {themes.map((topic) => {
            const Icon = themeIcons[topic.id];
            return (
              <button
                type="button"
                key={topic.id}
                aria-pressed={theme === topic}
                onClick={() => onTheme(theme === topic ? all : topic)}
              >
                <Icon size={18} aria-hidden="true" />
                {topic.name}
              </button>
            );
          })}
        </fieldset>
      </div>
      <ul className="scene-list" aria-label="Szenen">
        {listed.filter(({ group }) => !group).map(row)}
        {groups.map(({ id, name, Icon }) => {
          const members = listed.filter((activity) => activity.group === id);
          if (!members.length) return null;
          return (
            <li key={id} className={`scene-group group-${id}`}>
              <h3 className="group-heading">
                <Icon size={16} aria-hidden="true" />
                {name}
              </h3>
              <ul aria-label={name}>
                {members.map((activity) => (
                  <SceneRow
                    key={activity.id}
                    activity={activity}
                    compact
                    away={waitingTrains.has(activity.id)}
                    {...actions}
                  />
                ))}
              </ul>
            </li>
          );
        })}
        {activities.length > 0 && (
          <li className="scene-tips">
            <button
              type="button"
              aria-expanded={expanded}
              onClick={(event) => {
                flushSync(() => onExpand(!expanded));
                event.currentTarget.scrollIntoView({ block: "start" });
              }}
            >
              Geheimtipps
              <ChevronDown size={16} aria-hidden="true" />
            </button>
            {tips.map(({ id, name, scenes }) =>
              scenes.length ? (
                <section key={id}>
                  {theme === all && <h3>{name}</h3>}
                  <ul aria-label={name}>{scenes.map(row)}</ul>
                </section>
              ) : null,
            )}
          </li>
        )}
      </ul>
    </>
  );
}

const visibilityKey = "isometric-kisslegg.all-scenes";

export const PlaceGuide = memo(function PlaceGuide({
  selected,
  showScenes,
  activities,
  waitingTrains,
  watched,
  drawer,
  tracking,
  watch,
}: GuideProps) {
  const [theme, setTheme] = useState<Theme>(all);
  const [expanded, setExpanded] = useState(false);
  const index = useRef<HTMLElement>(null);
  const pending = useRef<MapActivity | null>(null);

  function filter(topic: Theme) {
    pending.current = null;
    setTheme(topic);
    index.current?.closest("aside")?.scrollTo(0, 0);
  }

  // Only an explicit pick outside the filter can reset it. A fresh pick of
  // the same actor has a new object but keeps its ID. Never unfold tips here.
  const showPick = useEffectEvent((pick: MapActivity | null) => {
    pending.current = null;
    if (!pick || !theme.ids || theme.ids.some((id) => id === pick.id)) return;
    if (activities.some((s) => s.id === pick.id && !s.minor && (!s.ambient || expanded))) {
      pending.current = pick;
      setTheme(all);
    }
  });
  useEffect(() => {
    showPick(watched);
  }, [watched]);

  // Moving rows become current on the next camera frame. A phone may
  // also need to reopen the sheet. Reveal the row without moving focus.
  useLayoutEffect(() => {
    if (!watched || pending.current !== watched || theme !== all) return;
    if (watched.pointAt && !tracking) return;
    const row = index.current?.querySelector('[aria-current="location"]');
    if (!row || (!drawer && !row.getClientRects().length)) return;
    pending.current = null;
    row.scrollIntoView({ block: "center" });
  }, [theme, watched, drawer, tracking]);

  useEffect(() => {
    try {
      setExpanded(localStorage.getItem(visibilityKey) === "1");
    } catch {
      // Storage is optional. Keep the preference for this visit.
    }
  }, []);

  function changeVisibility(value: boolean) {
    setExpanded(value);
    try {
      if (value) localStorage.setItem(visibilityKey, "1");
      else localStorage.removeItem(visibilityKey);
    } catch {
      // The guide also works with blocked or full storage.
    }
  }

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
    <section className="place-index" ref={index}>
      <SceneGuide
        theme={theme}
        onTheme={filter}
        expanded={expanded}
        onExpand={changeVisibility}
        activities={activities}
        waitingTrains={waitingTrains}
        watched={watched}
        tracking={tracking}
        watch={watch}
      />
    </section>
  );
});
