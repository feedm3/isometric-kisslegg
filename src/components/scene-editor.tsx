import { Download, MapPinPlus, MousePointer2, Pencil, Route, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { AtlasMap } from "../lib/map";
import { containsPoint } from "../lib/map-footprint";
import { exportIdeas, loadIdeas, type SceneIdea, storeIdeas } from "../lib/scene-ideas";

type Draft = SceneIdea & { index: number };

export function EditorTools({
  placing,
  change,
  following,
  preview,
  togglePreview,
}: {
  placing: boolean;
  change: (placing: boolean) => void;
  following: boolean;
  preview: boolean;
  togglePreview: () => void;
}) {
  return (
    <div className="editor-tools">
      <fieldset className="tool mode-picker" aria-label="Kartenwerkzeug">
        <button type="button" aria-pressed={!placing} onClick={() => change(false)}>
          <MousePointer2 size={17} /> Erkunden
        </button>
        <button type="button" aria-pressed={placing} onClick={() => change(true)}>
          <MapPinPlus size={17} /> Ort setzen
        </button>
      </fieldset>
      {!placing && following && (
        <button
          type="button"
          className="tool route-toggle"
          aria-pressed={preview}
          onClick={togglePreview}
          aria-label="Route anzeigen"
          title="Route anzeigen"
        >
          <Route size={18} />
          <span>Route</span>
        </button>
      )}
    </div>
  );
}

export function SceneEditor({
  editor,
  placing,
  version,
  open,
  done,
}: {
  editor: NonNullable<AtlasMap["editor"]>;
  placing: boolean;
  version: string;
  open: () => void;
  done: () => void;
}) {
  const [{ ideas, temporary }, setCollection] = useState(loadIdeas);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [outside, setOutside] = useState(false);
  const input = useRef<HTMLTextAreaElement>(null);
  const active = draft?.index;
  const point = draft?.view;
  useEffect(() => {
    const views = ideas.map((idea) => idea.view);
    if (active !== undefined && point) views[active] = point;
    return editor.display(views, active, (view, index) => {
      open();
      const valid = containsPoint(view.x, view.y);
      setOutside(!valid);
      if (!valid) return;
      if (index !== undefined || window.matchMedia("(max-width:760px)").matches) editor.focus(view);
      if (index !== undefined) setDraft({ ...ideas[index], index });
      else
        setDraft((current) => ({
          id: (ideas.at(-1)?.id ?? 0) + 1,
          index: ideas.length,
          description: "",
          showInSidebar: true,
          ...current,
          view,
        }));
    });
  }, [editor, ideas, active, point, open]);

  useEffect(() => {
    if (point) {
      input.current?.closest(".guide")?.scrollTo(0, 0);
      input.current?.focus({ preventScroll: true });
    }
  }, [point]);

  function finish() {
    setDraft(null);
    setOutside(false);
    done();
  }
  function update(next: SceneIdea[]) {
    let failed = temporary;
    if (!temporary) {
      try {
        storeIdeas(next);
      } catch {
        failed = true;
      }
    }
    setCollection({ ideas: next, temporary: failed });
    finish();
  }

  return (
    <div className="scene-editor">
      {temporary && (
        <p role="alert">
          Browserspeicher nicht verfügbar. Deine Änderungen gehen beim Neuladen verloren. Exportiere
          die Ideen vor dem Verlassen.
        </p>
      )}
      {outside && <p role="alert">Wähle einen Ort innerhalb der Karte.</p>}
      {draft ? (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            const description = draft.description.trim();
            if (!description) return;
            const next = [...ideas];
            next[draft.index] = {
              id: draft.id,
              description,
              view: draft.view,
              showInSidebar: draft.showInSidebar,
            };
            update(next);
          }}
        >
          <label htmlFor="idea-description">Was passiert hier?</label>
          <textarea
            id="idea-description"
            ref={input}
            rows={4}
            placeholder="Zum Beispiel: Zwei Kinder lassen am See Steine übers Wasser hüpfen."
            required
            value={draft.description}
            onChange={(event) => setDraft({ ...draft, description: event.target.value })}
          />
          <label className="idea-visibility">
            <input
              type="checkbox"
              checked={draft.showInSidebar}
              onChange={(event) => setDraft({ ...draft, showInSidebar: event.target.checked })}
            />
            In der Seitenleiste zeigen
          </label>
          <small>Ohne Häkchen ist die Szene nur auf der Karte zu entdecken.</small>
          <p>
            {placing
              ? `Ein weiterer Klick auf die Karte verschiebt Markierung ${draft.index + 1}.`
              : "Dein Entwurf bleibt beim Erkunden erhalten. Mit „Ort setzen“ kannst du die Markierung verschieben."}
          </p>
          <div className="idea-actions">
            <button type="submit" className="idea-primary" disabled={!draft.description.trim()}>
              Speichern
            </button>
            <button type="button" onClick={finish}>
              Abbrechen
            </button>
            {draft.index < ideas.length && (
              <button
                type="button"
                aria-label="Idee löschen"
                title="Idee löschen"
                onClick={() => {
                  if (window.confirm("Diese Idee löschen?"))
                    update(ideas.filter((_, index) => index !== draft.index));
                }}
              >
                <Trash2 size={17} />
              </button>
            )}
          </div>
        </form>
      ) : (
        <>
          <p className="idea-hint">
            {placing ? <MapPinPlus size={21} /> : <MousePointer2 size={21} />}
            {placing
              ? "Klicke auf die Karte, um eine Szene zu beschreiben. Der ungefähre Ort genügt."
              : "Wähle eine Figur oder ein Fahrzeug auf der Karte. Mit „Route“ siehst du die letzten und die nächsten 30 Sekunden."}
          </p>
          <button
            type="button"
            className="idea-primary"
            disabled={!ideas.length}
            onClick={() => exportIdeas(ideas, version)}
          >
            <Download size={17} /> Alle exportieren ({ideas.length})
          </button>
          {!temporary && (
            <small>
              Nur in diesem Browser gespeichert. Gib die JSON-Datei an den nächsten Agenten weiter.
            </small>
          )}
          <ol aria-label="Gespeicherte Ideen">
            {ideas.map((idea, index) => (
              <li key={idea.id}>
                <button
                  type="button"
                  onClick={() => {
                    open();
                    setOutside(false);
                    editor.focus(idea.view);
                    setDraft({ ...idea, index });
                  }}
                >
                  <span className="idea-number">{index + 1}</span>
                  <span>
                    {idea.description}
                    <small>{idea.showInSidebar ? "Seitenleiste" : "Versteckt"}</small>
                  </span>
                  <Pencil size={15} />
                </button>
              </li>
            ))}
          </ol>
        </>
      )}
    </div>
  );
}
