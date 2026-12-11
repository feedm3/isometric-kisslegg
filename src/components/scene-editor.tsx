import { Download, MapPinPlus, MousePointer2, Pencil, Route, Trash2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { AtlasMap } from "../lib/map";
import { containsPoint } from "../lib/map-footprint";
import { exportIdeas, type IdeaInput, loadIdeas, updateIdea, watchIdeas } from "../lib/scene-ideas";

type Draft = IdeaInput & { index: number };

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
  const [collection, setCollection] = useState(loadIdeas);
  const { ideas, temporary } = collection;
  const [saving, setSaving] = useState(false);
  const [conflict, setConflict] = useState(false);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [outside, setOutside] = useState(false);
  const input = useRef<HTMLTextAreaElement>(null);
  const active = draft?.index;
  const point = draft?.view;
  useEffect(() => {
    if (temporary || active !== undefined) return;
    return watchIdeas(setCollection);
  }, [temporary, active]);

  useEffect(() => {
    if (!saving) return;
    function preventReload(event: BeforeUnloadEvent) {
      event.preventDefault();
    }
    window.addEventListener("beforeunload", preventReload);
    return () => window.removeEventListener("beforeunload", preventReload);
  }, [saving]);

  const editSavedIdea = useCallback(
    (index: number) => {
      const idea = ideas[index];
      open();
      setOutside(false);
      editor.focus(idea.view);
      setDraft({ ...idea, index });
    },
    [editor, ideas, open],
  );
  useEffect(() => {
    const views = ideas.map((idea) => idea.view);
    if (active !== undefined && point) views[active] = point;
    return editor.display(views, active, (view, index) => {
      if (saving) return;
      if (index !== undefined) return editSavedIdea(index);
      open();
      const valid = containsPoint(view.x, view.y);
      setOutside(!valid);
      if (!valid) return;
      if (window.matchMedia("(max-width:760px)").matches) editor.focus(view);
      setDraft((current) => ({
        index: ideas.length,
        description: "",
        showInSidebar: true,
        ...current,
        view,
      }));
    });
  }, [editor, ideas, active, point, open, editSavedIdea, saving]);

  useEffect(() => {
    if (point) {
      input.current?.closest(".guide")?.scrollTo(0, 0);
      input.current?.focus({ preventScroll: true });
    }
  }, [point]);

  function finish(keepOpen = false) {
    setDraft(null);
    setOutside(false);
    setConflict(false);
    if (!keepOpen) done();
  }

  async function update(input: IdeaInput | null) {
    if (!draft || saving) return;
    setSaving(true);
    try {
      const result = await updateIdea(collection, ideas[draft.index], input);
      setCollection(result);
      if (result.conflict) {
        // Keep the text and location, but require an explicit save as a new idea.
        setConflict(true);
        setDraft({ ...draft, index: result.ideas.length });
        return;
      }
      finish(result.temporary);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="scene-editor">
      {temporary && (
        <p role="alert">
          Browserspeicher nicht verfügbar. Deine Änderungen gehen beim Neuladen verloren. Exportiere
          die Ideen vor dem Verlassen.
        </p>
      )}
      {conflict && (
        <p role="alert">
          Diese Idee wurde in einem anderen Tab geändert oder gelöscht. Du kannst deinen Entwurf als
          neue Idee speichern.
        </p>
      )}
      {outside && <p role="alert">Wähle einen Ort innerhalb der Karte.</p>}
      {draft ? (
        <form
          aria-busy={saving}
          onSubmit={(event) => {
            event.preventDefault();
            const description = draft.description.trim();
            if (!description) return;
            void update({ description, view: draft.view, showInSidebar: draft.showInSidebar });
          }}
        >
          <label htmlFor="idea-description">Was passiert hier?</label>
          <textarea
            id="idea-description"
            ref={input}
            rows={4}
            placeholder="Zum Beispiel: Zwei Kinder lassen am See Steine übers Wasser hüpfen."
            required
            readOnly={saving}
            value={draft.description}
            onChange={(event) => setDraft({ ...draft, description: event.target.value })}
          />
          <label className="idea-visibility">
            <input
              type="checkbox"
              disabled={saving}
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
            <button
              type="submit"
              className="idea-primary"
              disabled={saving || !draft.description.trim()}
            >
              {saving ? "Speichert …" : conflict ? "Als neue Idee speichern" : "Speichern"}
            </button>
            <button type="button" disabled={saving} onClick={() => finish()}>
              Abbrechen
            </button>
            {draft.index < ideas.length && (
              <button
                type="button"
                disabled={saving}
                aria-label="Idee löschen"
                title="Idee löschen"
                onClick={() => {
                  if (window.confirm("Diese Idee löschen?")) void update(null);
                }}
              >
                <Trash2 size={17} />
              </button>
            )}
          </div>
        </form>
      ) : (
        <SavedIdeas
          collection={collection}
          placing={placing}
          version={version}
          editSavedIdea={editSavedIdea}
        />
      )}
    </div>
  );
}

function SavedIdeas({
  collection: { ideas, temporary },
  placing,
  version,
  editSavedIdea,
}: {
  collection: ReturnType<typeof loadIdeas>;
  placing: boolean;
  version: string;
  editSavedIdea: (index: number) => void;
}) {
  return (
    <>
      <p className="idea-hint">
        {placing ? <MapPinPlus size={21} /> : <MousePointer2 size={21} />}
        {placing
          ? "Klicke auf die Karte, um eine Szene zu beschreiben. Der ungefähre Ort genügt."
          : "Wähle eine Figur oder ein Fahrzeug auf der Karte. Auf der Zeitleiste kannst du die ganzen zwölf Minuten durchgehen. „Route“ blendet den Weg ein oder aus."}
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
            <button type="button" onClick={() => editSavedIdea(index)}>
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
  );
}
