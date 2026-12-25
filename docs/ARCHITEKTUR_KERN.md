# kursplaner – Architektur-Kernregeln

## Ziel
Dieses Dokument definiert den **dauerhaft gültigen Architektur-Kern** des kursplaners.

Es gilt als verbindliche Leitlinie für jede Änderung am Code.

---

## 1) Programmkern

Der Programmkern beantwortet ausschließlich: **„Was ist fachlich richtig?“**

Zum Kern gehören:

- Kursplan-Tabelle (`Datum`, `Inhalt`, `Thema/Ausfall`)
- `Rhythmus`: kursweites YAML-Feld (Wochentag + Startzeit + Stundenzahl, optional `gKW`/`uKW` für gerade/ungerade ISO-KW, optional segmentiert per `ab <Datum>`; ein Segment beschreibt den vollständigen Rhythmus ab seinem Datum, ein Basis-Segment ohne `ab` ist Pflicht), einzige Quelle für die Stundenzahl/Startzeit eines Kalendertags — siehe `core/domain/course_rhythm.py`
- Verlinkte Einheiten-Dateien (YAML + optionale Inhalte)
- Termin-/Ferienlogik; Ferien sind am Marker `X <Grund> X` erkennbar (Schluss-X), ein normaler Ausfall bleibt `X <Grund>` — siehe `core/domain/content_markers.py`
- Fachliche Planoperationen (Ausfall, LZK, Verschieben, Zuordnen)
- Kurs-Lebenszyklus: `core/domain/course_lifecycle.py::is_former_course` ist die einzige Definition von "ehemaliger Kurs" (spätestes Plandatum in der Vergangenheit); steuert die automatische Archivierung nach `unterricht_dir/-ALT`
- Delta-basierte Änderungs- und Undo/Redo-Logik
- Daily-Reporting als fachlicher Snapshot-Use-Case (z. B. Tages-JSON über aktuelle/future Einheiten)

Verbindliche Kernregel Datenvalidierung:

- Zentrale Daten werden strikt validiert, nicht heuristisch "gerettet".
- Pflichtfelder mit festen Standards sind harte Invarianten (z. B. `Kursfach`, `Stufe`, `Stundentyp`, `Dauer`).
- Bei Verstoß wird der Ablauf mit klarer Fehlermeldung abgebrochen; es gibt keine stillen Alias-/Fallback-Umdeutungen.
- Optionale Felder sind wirklich optional: ``Stundenthema`` ist kein Pflichtfeld (`yaml_registry.LESSON_SCHEMA`) und wird nie
  durch Platzhalter oder den Dateinamen ersetzt – weder beim Laden, Speichern, Anlegen, Reparieren noch Einfügen.
- Validierung sitzt im Kern (Domain/Application/Infrastructure), nicht nur in der GUI.

Nicht zum Kern gehören:

- GUI/CLI-Widgets und Event-Handling
- Dialoge/Messageboxen/Dateiauswahl
- konkrete I/O-Details (Dateisystem, YAML-Parser, Markdown-Parsing, ICS-Dateien)

---

## 2) Schichtenmodell (verbindlich)

### Domain
Verantwortlich für:

- Invarianten und Fachregeln
- fachliche Zustandsänderungen
- fachliche Datentypen

Nicht verantwortlich für:

- I/O
- GUI/CLI

### Use Cases (Application Layer)
Verantwortlich für:

- Orchestrierung einer Nutzerabsicht
- Transaktionsgrenze (`laden -> ändern -> speichern`)
- Konfliktauflösung als fachliche Strategie
- Erzeugung von Delta-Änderungen
- fachliche Snapshot-/Export-Orchestrierung (inkl. Datumsfilter und Datenzuschnitt)

Nicht verantwortlich für:

- GUI-Details
- Dateiformat-Parsing-Details

### Ports
Verantwortlich für:

- abstrakte Verträge für Plan-, Stunden- und Kalenderzugriffe

### Infrastructure
Verantwortlich für:

- konkrete Repository-Implementierungen
- Dateisystem-/Markdown-/YAML-/ICS-Implementierungen

### Adapter (GUI/CLI)
Verantwortlich für:

- Input sammeln
- Bestätigungen einholen
- Use Cases aufrufen
- Ergebnisse anzeigen
- Kontext-Hilfen für komplexe UI-Elemente bereitstellen (z. B. prägnante Hover-Erklärungen), damit Bedienung ohne Interna-Wissen möglich ist

Verbindliche UX-Regel für Adapter:

- Bei jedem neuen oder geänderten, nicht-trivialen GUI-Element wird geprüft, ob eine kurze Hover-Erklärung nötig ist.
- Priorität dieser Prüfung ist gleichrangig zu Methoden-Docstrings: **immer mitdenken**.
- Formulierung: Laiensprache mit leichtem Programmkontext, keine internen Begriffe ohne Nutzen.
- Umfang: so kurz wie möglich, nur dort länger, wo die Funktion ohne Erklärung nicht intuitiv ist.

Verbindliche Ausführbarkeitsregel für Toolbar-Aktionen:

- Tastenkürzel für Toolbar-Aktionen dürfen nur dann ausführen, wenn die zugehörige Aktion im aktuellen Kontext `enabled` ist.
- Button-Status und Shortcut-Ausführbarkeit müssen aus derselben Aktivierbarkeitsquelle abgeleitet sein; divergierende Nebenpfade sind ein Architektur-Verstoß.

Verbindliche Shortcut-Regel für Toolbar-Buttons:

- Jeder Toolbar-Button besitzt mindestens ein Strg-basiertes Shortcut (`Strg+...`) und darf nicht ohne Shortcut eingeführt werden.
- Die Zuordnung wird zentral in `kursplaner/resources/shortcuts/shortcut_guide.json` gepflegt (Single Source of Truth).
- Wenn zwei Toolbar-Aktionen kontextuell strikt disjunkt aber intentional gleich sind, dürfen sie dasselbe Strg-Shortcut teilen.

Verbindliche Zentralisierungsregel fuer UI-Steuerung:

- KeyBindings laufen über den bw-gui-Keyboard-Contract (`bw_gui.contracts.keybinding`); die Zuordnung steht zentral in `kursplaner/resources/shortcuts/shortcut_guide.json`.
- Tk-Modifier-Semantik (`event.state`) wird nie app-lokal gedeutet, sondern ausschließlich über den bw-gui-Keybinding-Contract (`bw_gui.contracts.modifiers_from_event`; Windows: `0x0008` = NumLock, nicht Alt). Der AST-Guard `tests/test_no_raw_tk_state_bitmasks.py` erzwingt das.
- Pop-up-Regeln kommen aus bw-gui (`bw_gui.contracts.popup`, Overlay-Stack).
- HSM-Vertragslogik fuer Intent-Katalog, Escape-Prioritaet und Transition-Validierung liegt zentral in bw-gui (`bw_gui.contracts.hsm`); Kursplaner verdrahtet sie in `adapters/gui/ui_intent_controller.py`.
- Neue Shortcut-/Popup-Interaktionen werden zuerst an diesen zentralen Stellen registriert und danach in konkrete Views verdrahtet.

Verbindliche Sprachregel für sichtbare UI-Texte:

- Sichtbare deutschsprachige GUI-/CLI-Texte verwenden echte Umlaute (`ä`, `ö`, `ü`, `ß`) und keine Ersatzschreibweisen (`ae`, `oe`, `ue`, `ss`), sofern technisch möglich.
- Gilt für Labels, Buttons, Menüs, Messageboxen, Tooltips und andere Nutzerausgaben.
- Technische Schlüssel, IDs, Dateiformate und Persistenzwerte bleiben davon unberührt.

Zusatzregel Datenquellen:

- Fachliche Katalogdaten (z. B. Kompetenzlisten) liegen in externen, versionierbaren Datenquellen (JSON), nicht als versteckte Python-Konstanten.
- Existenzpruefung und Laden solcher Dateien erfolgt ueber Ports/Infrastructure; die GUI startet keine direkte Dateisystem-Logik.
- Bei fehlenden/ungueltigen Ressourcen liefert der Application-Layer den Konflikt und der Adapter holt nur die Nutzerentscheidung (Ersatzpfad oder Fortfahren ohne Datei).

Zusatzregel GUI-Hilfsdaten:

- Reine GUI-Hilfsmetadaten ohne Fachentscheidung (z. B. Shortcut-Merkregeln fuer die Bedienhilfe) duerfen als versionierte JSON-Ressource unter `kursplaner/resources/` gepflegt werden.
- Solche Daten sind Single Source of Truth fuer Anzeige und GUI-Shortcut-Wiring, enthalten aber keine Domain-Regeln.

---

## 3) Abhängigkeitsregeln

Erlaubt:

- `Adapter -> UseCases -> Domain`
- `UseCases -> Ports`
- `Infrastructure -> Ports`

Verboten:

- `Adapter -> Domain` direkt
- `Adapter -> konkrete I/O-Services` direkt
- `UseCases -> konkrete I/O-Implementierungen` direkt
- `Domain -> I/O oder GUI`

Öffentlicher Eingang für andere Programme (Schulpilot, Hub-Modell, seit 2026-12-25):

- Schulpilot importiert aus Kursplaner nur `kursplaner.api` (ohne Tk, nur Fachdaten) und `kursplaner.gui_module`; alles andere im Paket ist intern.
- `gui_module.build_window(program_root, dependencies=None)` ist die eine Kompositionswurzel des Hauptfensters ohne Ereignisschleife (Dateischicht, Verdrahtung, Pfadprüfung, Startaufgaben an den Plänen, Fenster, verzögerte erste Schritte), genutzt von `app.py` und vom Schulpilot-Fenster (bw-gui `ModuleHost`). Prozessweites bleibt in `app.py`: Prozessidentität, die interaktive Pfadprüfung (eigene Tk-Root, vor dem Fenster) und das Holen nach vorn. Fehlt eingebettet ein Pfad, meldet `PathSetupRequired` das im Modul, statt einen Dialog mit zweiter Tk-Root zu öffnen (deren Ereignisschleife hätte im selben Thread Host-Ereignisse mitten im Aufbau verarbeitet). GRENZE: Pfade richtet man im allein gestarteten Kursplaner ein.
- Eingebettet (`BwBaseWindow.is_embedded`) gehören Fenster-Icon, Theme und Textfeld-Schrift dem Fenster (bw-gui-Vertrag Invariante 5): Das Theme wird nicht als Kursplaner-Theme gespeichert, die Schrift nicht angewendet (`BwBaseWindow.apply_text_font_settings`), der Einstellungsdialog zeigt keine Sektion „Anzeige“; ein Commit ohne Schriftfelder lässt die gespeicherte Schrift stehen.
- Kursplaner importiert nie `schulpilot` und bleibt allein lauffähig. Neue Namen in `api` kommen nur, wenn eine Schulpilot-Brücke sie braucht, und laufen wie jeder Aufrufer über die Use Cases.
- Durchgesetzt von `tests/test_public_api.py` (Prüfungen aus `bw_gui.testing.hub_guards`).
- Alle bw-gui-Stile (Grundstile, Flächen, `Action.Primary/Success/Warn` …) und das ttk-Theme setzt nur bw-gui, auch allein gestartet (bw-gui THEME_CONTRACT „Style ownership“). `adapters/gui/ui_theme.py` registriert nur die Kursplaner-Themes und ruft `lesson_kind_tints.configure_lesson_kind_buttons` auf: Kursplaners einzige eigene Stile sind `Action.Hospitation.TButton` und die vier `Action.View.*.TButton` (`OWN_BUTTON_STYLES`), aus der Tabelle `LESSON_KIND_BUTTONS` über bw-guis `configure_tinted_button_style`. Unterricht/LZK/Ausfall nutzen bw-guis `Action.Primary/Success/Warn`; `toolbar_icon_styler` färbt Icons aus derselben Tabelle. Wächter für den Alleinbetrieb: `tests/test_ui_theme_style_ownership.py` (`bw_gui_style_overrides`). Im Schulpilot-Fenster teilen sich alle Module einen Tk-Interpreter. `tests/test_gui_module.py` baut das Fenster mit dem synthetischen Testkurs aus `tools/gui_e2e/build_env.py` und prüft mit `bw_gui.testing.window_state`, dass der Aufbau nichts Fensterweites ändert (bw-gui-Vertrag, Invariante 11).

---

## 4) Write-Flow-Standard

Jede schreibende Aktion folgt exakt diesem Ablauf:

1. Adapter validiert UI-Kontext.
2. Adapter holt notwendige Bestätigungen.
3. Adapter ruft einen Use Case auf.
4. Use Case führt fachliche Änderung aus.
5. Repositories speichern die betroffenen Daten.
6. Command-Delta wird für Undo/Redo erfasst.
7. Adapter aktualisiert die Anzeige.
8. Betroffene Repository-Caches/Indizes werden zentral invalidiert.

**Keine** verteilten ad-hoc Schreibpfade je Handler.

---

## 5) Undo/Redo-Standard

Undo/Redo ist **delta-basiert**.

Pflicht:

- Jede Aktion erzeugt ein `CommandEntry` mit expliziten `FileDelta`-Einträgen.
- Deltas enthalten immer `before` und `after`.
- Neu erzeugte Dateien müssen im `before` als `None` repräsentiert sein.
- Binärdateien (z. B. PDF-Exporte) gelten als generierbare Artefakte: sie werden nicht textbasiert delta-erfasst und sind damit nicht Teil der vollständigen Undo-Wiederherstellung.
- Beim Erwartungshorizont-Markdown gilt overwrite-sicheres Zusammenführen: bereits eingetragene Bewertungswerte (`AFB | Aufg | Pkte`) dürfen durch erneuten Export nicht verloren gehen.
- Entfallene, zuvor bewertete Ziele werden nicht still gelöscht, sondern als entfernt markiert (z. B. `~~...~~`) sichtbar gehalten.

Verboten:

- Vollständige Snapshot-Backups als Standardmechanismus.

---

## 6) Konfliktauflösungsstandard

Konflikte (z. B. Überschreiben/Verschieben/Löschen/Schatten) werden im Use Case entschieden.

Use Cases geben strukturierte Ergebnisse zurück, z. B.:

- `proceed`
- `error_message`
- `shadow_link`
- `delete_link`

Der Adapter führt nur die daraus resultierenden UI-Schritte aus.

---

## 7) No-Brute-Force-Regeln

Verboten:

- Vollscan pro Nutzeraktion
- Wiederholtes Laden derselben Stunde im selben Ablauf
- GUI-Klebercode zum Reparieren inkonsistenter Zustände

Pflicht:

- gezielte Queries
- betroffene Dateien explizit tracken
- frühzeitige Invariantenprüfung

Ausnahme nur als expliziter Maintenance-Entry:

- Vollscan/Rebuild ist ausschließlich über dedizierte Use Cases erlaubt (z. B. `RebuildPlanIndexUseCase`, `RebuildSubjectSourceIndexUseCase`).
- Diese Entries dürfen nicht implizit in normalen interaktiven Read-/Write-Pfaden ausgeführt werden.

---

## 7.1) Präzisierte, prüfbare Regeln zur Vermeidung von Brute-Force

Die folgenden Regeln konkretisieren Abschnitt 7 und sind automatisierbar/prüfbar in Code-Reviews:

- **Nur Infrastructure darf Dateisystem-Scans durchführen.** Adapter und Use Cases fordern gezielte Abfragen über Ports an; sie verwenden niemals `Path.iterdir()` oder `open()` direkt.
- **Repositories bieten gezielte, batch-fähige APIs.** Erforderlich sind mindestens:
	- `load_lessons_for_rows(table, row_indices)` (batch, darf intern cache verwenden)
	- `load_plan_tables(base_dir)` und `list_plan_markdown_files(base_dir)` (mit optionaler Cache-Invalidierung)
	- `load_calendar_data(calendar_dir, years)` (liefert bereits aggregierte Tages-Events)
- **Caches sind Repository-Verantwortung.** Caches müssen mtime-/size-Signaturen liefern oder invalidierbar sein; Use Cases und Adapter rufen `invalidate_cache()` über Ports, sie manipulieren keinen Cache direkt.
- **Index- oder Metadaten-Repositories sind Pflicht für häufige Queries.** Wenn ein Use Case regelmäßig viele Stunden-Metadaten benötigt (z. B. Übersicht/Reporting), muss ein `LessonIndexRepository` (Port) existieren, das nur metadata (z. B. `Stundenthema`, `mtime`) liefert, damit UI/UseCase keine Voll-Loads durchführen.
- **Keine wiederholten I/O-Zugriffe im selben Request.** Use Cases müssen Batch-Aufrufe an Repositories planen; Adapter dürfen nicht in Schleifen über Zeilen einzelne Repository-Aufrufe initiieren.
- **Dedizierte Rebuild-UseCases für Vollscan.** Vollständige Index-/Rebuild-Operationen sind ausdrücklich eigene Use Cases, mit klarer Kostenkennzeichnung und UI-Trigger (kein stiller Nebeneffekt).
- **Zentralisierte Datei-I/O-Helfer statt lokaler try/except-Duplikate.** Alle Dateizugriffe der Infrastruktur laufen über `kursplaner/infrastructure/storage.py` (auf `bw_gui.files`: `atomic_write_text`/`atomic_write_json`, tolerante Lesezugriffe mit ausdrücklichem `tolerate=` über `read_text_or_default`/`read_json_or_default`; bis 2026-12-24 `bw_libs/app_paths.py` und `bw_libs/safe_read.py`). Repositories implementieren kein eigenes `except Exception:` um Datei-Reads; Schreibfehler propagieren immer, als Port-Fehler (§43).

Diese konkreten Regeln machen Abschnitt 7 prüfbar: Code, der `iterdir()` oder `open()` außerhalb von Infrastructure-Dateien verwendet, ist ein Architektur-Verstoß.

## 8) Pflichtbausteine je neue Schreibaktion

Jede neue Schreibaktion braucht:

1. eigenen oder klar erweiterten Use Case
2. Port-basierte Datenzugriffe
3. Delta-fähigen Undo/Redo-Eintrag
4. dokumentierte Konfliktstrategie (falls relevant)
5. UI-unabhängig testbaren Kernablauf

Wenn ein Baustein fehlt, ist die Änderung nicht architekturstabil.

---

## 9) Anti-Pattern (Stop-Signale)

Sofort stoppen und neu schneiden, wenn:

- „Nur kurz im GUI-Handler entschieden…“
- „Wir lesen einfach alles, dann finden wir es schon…“
- „Undo macht sicherheitshalber Voll-Snapshot…“
- „Dieses Modul kennt jetzt mehrere Schichten direkt…“
- „Wir brauchen einen kleinen Kleber-Hack…“

---

## 10) Definition of Done (Architektur)

Eine Änderung ist nur dann done, wenn:

- keine neue Fachentscheidung in GUI/CLI liegt,
- keine neue Brute-Force-Suche eingeführt wurde,
- ein klarer Use Case entstanden/erweitert wurde,
- Abhängigkeiten nach innen zeigen,
- Delta-basiertes Undo/Redo für die Änderung abgedeckt ist,
- der Kernablauf ohne GUI testbar ist.

---

## Kurzregel

> **Kern stabil, Adapter dünn, I/O gekapselt, Änderungen als Commands mit Deltas, kein Klebercode.**

---

## 11) Präzisierung: Was ist der Programmkern?

Der Programmkern besteht aus **allen fachlichen Entscheidungen**, die ohne GUI und ohne Dateisystem testbar sein müssen.

Verbindlich zum Kern gehören:

- Fachobjekte (`Plan`, `PlanRow`, `LessonRef`, `ConflictResolution`, `CommandEntry`, `FileDelta` als Fachstruktur)
- Fachregeln für Tabellenzustand und Stundenbezüge
- Konfliktentscheidungen (`move`, `shadow`, `delete`, `cancel`) als fachliche Strategie
- Fachliche Planoperationen (Ausfall/LZK/Verschieben/Zuordnen)
- Undo/Redo-Logik als **fachlicher Command-Flow** (nicht als GUI-Helfer)

Nicht zum Kern gehören:

- Markdown/YAML/ICS parsing/rendering
- `Path`, `read/write/unlink/rename/move`
- GUI-Zustände (Selektion, Widgets, Button-Status)

---

## 12) Verbindliche Verantwortungsmatrix je Ebene

### Domain

- Enthält nur fachliche Typen, Invarianten, Entscheidungslogik.
- Kennt keine Repositories, keine Dateiformate, keine GUI-Events.

### Use Cases

- Enthalten den vollständigen Ablauf einer Nutzerabsicht.
- Definieren Transaktionsgrenze und erzeugen `CommandEntry`.
- Verwenden ausschließlich Ports (kein direkter Zugriff auf konkrete Dateien/Parser).
- Geben strukturierte Resultate zurück; keine Messagebox-Texte und keine UI-Dialoglogik.

### Ports

- Trennen fachliche Absicht von technischen Zugriffen.
- Jeder Use Case nutzt nur Ports; direkte Service-/Dateifunktionen sind verboten.

### Infrastructure

- Implementiert Ports für Dateisystem/Markdown/YAML/ICS.
- Kapselt alle konkreten I/O-Details.

### Adapter (GUI/CLI)

- Sammeln Input, holen Bestätigungen, rufen genau einen Use Case-Entry auf.
- Zeigen Resultate/Fehler an, aber treffen keine Fachentscheidungen.
- Kein eigener Write-Flow, kein eigener Undo/Redo-Stack als Geschäftslogik.

---

## 13) Pfad-Contract (verbindlich)

Persistierte Pfadwerte werden **immer relativ zum konfigurierten Workspace-Stamm** gespeichert.

Verbindliche Regeln:

- Nur `core/config/workspace_paths.py` (`WorkspacePaths`: `resolve`/`normalize`/`serialize`) übersetzt zwischen gespeicherten und aufgelösten Pfaden; `core/config/path_store.py` lädt, speichert und prüft darüber (`PathValuesStore.workspace`, Datei-IO in `infrastructure/config`, gebaut von `build_settings_stores`).
- **Der Arbeitsbereich kommt vom Startskript** (seit 2026-12-24): `app.py`, `planer_cli.py` und `tools/program_root.py` bestimmen den Programmordner (Bootstrap, Ausnahmeklasse 2 von Prinzip F) und übergeben ihn an `build_gui_dependencies(program_root)`/`build_cli_dependencies(program_root)`/`build_settings_stores(program_root)`. Arbeitsbereich = zwei Ebenen darüber (`WorkspacePaths.for_program_root`), Einstellungsdateien unter `<Programmordner>/config` (auch Registry und Kompetenzgraph-Cache, Dateinamen nur in `build_settings_stores`). Der Kern ermittelt seinen Ort nie selbst; Tests übergeben `tmp_path`-Ordner und erreichen so nie den echten `config/`-Ordner.
- **Keine Standardpfade:** `DEFAULT_PATH_VALUES` ist für jedes Feld leer; die Pfadprüfung beim Start (`ensure_paths_interactive`) fragt nach jedem leeren Pflichtfeld. Optional (`PathFieldDefinition.optional`) sind das Kompetenz-Manifest (leer = das mitgelieferte, `ManagedPaths.kompetenz_manifest_path is None`, Repository über `resource_path`) und der **UB-Ordner** (`UB_DIR_KEY`, leer = nicht eingestellt). Kein persönlicher Vault-Aufbau im Code: keine Suche nach Ordnernamen (früher `infer_workspace_root_from_path` mit „7thVault“-Suche, `UB_ROOT_RELATIVE_PARTS`, Rückfalle „30 Baukasten“/„34 Fachinhalte“), jeder Ort ist ein Pfadfeld.
- Persistenz (`config/paths.json`) enthält ausschließlich relative Werte (z. B. `Vault/Kurse`) oder `__abs__/<laufwerk>/…` für andere Laufwerke.
- Alle Adapter/Use-Cases lösen gespeicherte Werte über den Arbeitsbereich auf (`PathSettingsUseCase.resolve_value`, `PathValuesStore.workspace.to_path`), Use Cases und Repositories mit eigener Serialisierung bekommen `WorkspacePaths` aus der Verdrahtung (`DailyCourseLogUseCase`, `NewLessonFormUseCase`, `FileSystemLessonIndexRepository`).
- Direkte `Path(path_value).expanduser().resolve()`-Auflösung von gespeicherten Config-Werten außerhalb des zentralen Pfadmoduls ist verboten.
- **UB-Ordner** (seit 2026-12-24): `FileSystemUbRepository(path_values)` liest das Feld bei jedem Zugriff frisch; der Port `UbRepository` hat keinen `workspace_root` mehr. Ohne Ordner: `has_ub_folder()` ist `False`, jeder Ordnerzugriff wirft `UbFolderMissingError` (`StorageError`, Text `UB_FOLDER_MISSING_MESSAGE` mit Weg zur Einstellung). Schreibende UB-Aktionen prüfen **vor** dem ersten Schreiben (Markieren, Einfügen mit UB, Umbenennen, Löschen, Verschieben über den Undo-Vorher-Stand); lesende Ansichten zeigen keine UB-Daten (Plan-Detail, Übersicht, UB-Ansicht, Impulse, Registry), der Abgleich meldet keine Konflikte (sonst gälte jede UB als fehlend). Dateioperationen ohne Ordnerwissen (Format, Lesen/Schreiben einer gegebenen Datei) liegen in `UbFileAccess`, der Basisklasse.

---

## 14) Export-Orchestrierungsstandard

Für Export-Aktionen (z. B. Sequenzplan/Erwartungshorizont, PDF/Markdown) gilt verbindlich:

- **Adapter** sammelt ausschließlich die Nutzerentscheidung (`Was`, `Wie`, `Als was`, Zielpfad) und zeigt Erfolg/Fehler an.
- **Use Cases** treffen die fachliche Auswahl (z. B. Sequenz über Oberthema, erlaubte Einheitstypen, Datenzuschnitt je Exportart).
- **Infrastructure-Renderer** sind format- und layoutspezifisch (PDF, Markdown) und enthalten keine Fachregeln.
- Ein gemeinsames GUI-Intent darf mehrere Exportvarianten auslösen; der Adapter bleibt dünn und delegiert die Fachvarianten an dedizierte Use Cases/Renderer. „Exportieren als…“ verzweigt in `action_controller` nur nach Layout: Sequenzplan und Lernstrecke laufen über `sequence_plan_export_flow.SequencePlanExportFlow`, der Kompetenzhorizont über `expected_horizon_export_flow.ExpectedHorizonExportFlow`. Layout- und Formatschlüssel stehen allein in `export_selection_dialog` (`LAYOUT_*`, `FORMAT_*`, `PDF_ONLY_LAYOUTS`).
- Bei Exporten mit Binärziel (PDF) ist Undo/Redo auf fachliche Quellen und textbasierte Artefakte begrenzt; PDFs werden bei Bedarf neu erzeugt statt aus Delta-Historie rekonstruiert.

Diese Regel sichert klare Modulgrenzen bei wachsender Exportfunktionalität.

DoD-Ergänzung:

- Eine Pfadänderung ist nur dann done, wenn kein Consumer mehr relative Konfigurationswerte über CWD auflöst.

---

## 13) Modulzuschnitt ohne Klebercode (Soll-Zustand)

Verbindlicher Zuschnitt mit eindeutiger Zuständigkeit (eine Hauptverantwortung je Modul):

1. **`core/domain/`**
	- nur fachliche Typen, Invarianten, Entscheidungslogik.
	- keine Dateipfade, keine Parser, keine GUI-Zustände.
2. **`core/usecases/`**
	- pro Nutzerabsicht genau ein Entry-Point (`execute(...)`).
	- orchestriert ausschließlich über Ports.
	- keine GUI-Dialoglogik und keine direkten Dateioperationen.
3. **`core/ports/`**
	- nur Verträge; keine Implementierungslogik.
	- Pflicht-Ports: `PlanRepository`, `LessonRepository`, `CalendarRepository`, `CommandRepository`, `SubjectSourceRepository`.
	- optional: `LessonFileRepository` für technische Dateioperationen.
4. **`infrastructure/repositories/`**
	- implementiert alle Ports.
	- kapselt vollständig `Path/open/read/write/unlink/rename/move/shutil`.
	- enthält auch technische Query-/Table-Implementierungen (z. B. `plan_table_file_repository.py`).
5. **`adapters/gui|cli/`**
	- nur Input sammeln, Bestätigungen holen, Use Case aufrufen, Ergebnis darstellen.
	- keine verteilte Persistenz-Orchestrierung.
6. **`adapters/bootstrap/` (Composition Root)**
	- einzige Stelle für Verdrahtung konkreter Repositories + Use Cases.
	- GUI/CLI-Module erhalten fertig konfigurierte Use Cases injiziert.
	- liefert fuer die GUI einen einheitlichen `AppDependencies`-Container (inkl. `shell_config`) aus `build_gui_dependencies()`.
	- nutzt `kursplaner/app_info.py` als zentrale Identitaetsquelle fuer Startup-Metadaten (`name`, `version`, `appdata_folder`); `window_title` ist eine aus `name` abgeleitete Property, kein eigenes Datenfeld (SSOT).

Hinweis zum aktuellen Zuschnitt:

- `core/services/` ist kein I/O-Träger mehr; neue technische Logik wird direkt in `infrastructure/repositories/` implementiert.

Import-Regel (verbindlich):

- erlaubt: `adapter -> usecases`, `usecases -> ports|domain`, `infrastructure -> ports|domain`.
- verboten: `adapter -> infrastructure` direkt, `adapter -> core/services` direkt, `usecases -> core/services` mit I/O.

Schnitt-Regel:

- Wenn ein Modul sowohl Fachentscheidung als auch konkrete Datei-/Parser-Details enthält, ist der Schnitt falsch und muss neu geschnitten werden.

---

## 14) No-Brute-Force konkret (verbindlich)

Verboten im interaktiven Standardpfad:

- Vollscan aller Unterrichtsordner bei jeder UI-Aktualisierung.
- rekursiver Vollscan (`rglob`) bei jeder Dialogöffnung.
- wiederholtes Laden derselben Stunden-Datei innerhalb derselben Nutzeraktion.

Pflicht:

- Query-Ports mit Zielabfragen statt Dateibaum-Vollscan.
- Index/Caches für häufige Listen (Pläne, Baukasten-Quellen, ggf. Lesson-Metadaten).
- pro Use Case eine **Load-Phase** (betroffene Daten genau einmal laden), danach In-Memory-Entscheidungen.
- explizite Index-Invalidierung bei strukturändernden Aktionen (Anlegen/Löschen/Verschieben/Umbenennen).

Port-Anforderungen für Brute-Force-freie Abläufe:

- `PlanRepository` bietet indexbasierte Listen- und Metadatenabfragen sowie Batch-Queries (`load_plan_tables`).
- `LessonRepository` bietet gezielte Auflösung/Ladevorgänge für genau die betroffenen Zeilen/Dateien sowie Batch-Queries (`load_lessons_for_rows`).
- `SubjectSourceRepository` bietet Cache + explizite Invalidation/Rebuild-Operation.

Index-Regel:

- Index-Rebuild nur über expliziten Use Case (`rebuild_*`, `validate_*`).
- Adapter delegieren Invalidierung über Use Cases, implementieren aber keinen Vollscan.
- ein normaler `refresh` darf niemals implizit einen vollständigen Rebuild auslösen.

Fallback-Regel:

- Vollscan ist nur als bewusster Repair-Pfad erlaubt, nie als Standard-Reaktion auf Klickaktionen.

---

## 15) Write-Flow 2.1 (verbindlicher Ablauf)

Jede schreibende Aktion läuft über **eine** Use-Case-Transaktion:

1. Adapter sammelt Input + Bestätigung.
2. Adapter ruft genau **einen** Use-Case-Entry auf (`execute(command)`).
3. Use Case lädt alle betroffenen Daten über Ports (einmalig).
4. Use Case entscheidet Konflikte fachlich.
5. Use Case bildet Deltas (`before/after`) und erzeugt `CommandEntry`.
6. Use Case persistiert über Repositories.
7. Use Case liefert strukturiertes Ergebnis (`result`, `command_entry`, `invalidations`).
8. Adapter aktualisiert nur UI + triggert deklarierte Invalidierungen.

Verboten:

- verteilte `save_*`-Aufrufe in Adapter-Handlern.
- Undo/Redo-Orchestrierung im Adapter.
- Teil-Use-Case plus direkter Repository-/Dateizugriff im selben Handler.
- Mehrfach-Bestätigungs-/Mehrfach-Speicherketten im Adapter für eine einzelne Fachaktion.

Regel für zusammengesetzte Aktionen:

- Wenn eine Nutzeraktion mehrere Dateien betrifft (Plan + Stunden + Rename/Delete), bleibt sie trotzdem **ein** Use Case mit einem `CommandEntry`.

---

## 16) Dokumentationsstandard für Kernlogik

Pflicht für alle Kernmethoden (Domain + Use Cases):

- klare fachliche Absicht in einem Satz.
- Invarianten (`muss gelten vor/nachher`).
- Konfliktstrategie (falls vorhanden).
- welche Ports gelesen/geschrieben werden.
- welche Deltas entstehen.
- welche Index-Invalidierung ausgelöst wird (falls strukturändernd).

Mindestqualität:

- keine Platzhaltertexte wie „Unterstützt interne Verarbeitungsschritte …“.
- Methode muss anhand der Docstring ohne GUI-Kontext verständlich sein.

Pflicht zusätzlich je Write-Use-Case (Klassenebene):

- fachlicher Trigger (Nutzerabsicht).
- Transaktionsgrenze.
- Rückgabeformat inkl. `CommandEntry`.

Unzureichend und zu vermeiden:

- generische Platzhaltertexte ohne fachlichen Inhalt.
- rein technische Beschreibung ohne Fachwirkung.

---

## 17) Architektur-Checks (Definition von „Ja“)

Alle Antworten auf folgende Prüffragen müssen „Ja“ sein:

1. GUI macht nur Input/Output und ruft Use Cases auf.
2. Jede Schreibaktion läuft über genau einen Use Case mit einer Transaktion.
3. Jeder technische Zugriff läuft über Ports/Infrastructure.
4. Kein Use Case kennt konkrete I/O-Implementierung.
5. Kein Domain-Modul kennt I/O oder GUI.
6. Undo/Redo ist delta-basiert (`CommandEntry` mit `FileDelta before/after`).
	Binärartefakte (z. B. PDF) sind davon bewusst ausgenommen und werden als regenerierbar behandelt.
7. Kein Vollscan im normalen Nutzerklick-Pfad.
8. Jede Kernmethode ist fachlich klar dokumentiert.
9. Es gibt keinen verteilten Klebercode im Adapter (keine Mischkette aus Use Cases + direkten Saves).
10. Jedes Modul hat eine eindeutige Hauptverantwortung; bei zwei Verantwortungen wird geschnitten.

Prüfbare Stop-Kriterien (harte Verstöße):

- Adapter importiert konkrete Infrastructure-Repositories oder I/O-nahe Service-Module.
- Use Cases importieren Module mit konkreten Dateioperationen.
- Eine einzelne Nutzeraktion erzeugt mehrere unkoordinierte Save-Pfade außerhalb eines Use Cases.
- ein Adapter ruft Repository-Invalidierung direkt auf statt über expliziten Invalidierungs-UseCase.

Wenn eine Antwort „Nein“ ist oder ein Stop-Kriterium zutrifft, gilt die Änderung als **nicht done**.

---

## 18) Entscheidungslandkarte (verbindlich, konkret)

Zur Beantwortung von „Wer entscheidet was?“ gilt verbindlich:

### Domain entscheidet nur fachlich

- Invarianten der Planungstabelle (gültige Zeilenstruktur, Stunden-/Inhaltsregeln)
- fachliche Konfliktregeln als Strategieobjekte/Enums (`cancel|move|shadow|delete`)
- fachliche Transformationslogik (Ausfall/LZK/Restore)

### Use Cases entscheiden Ablauf + Transaktion

- komplette Nutzerabsicht von Load bis Persist in **einem** `execute(...)`
- Konfliktauflösung anwenden (nicht nur weiterreichen)
- `CommandEntry` + `FileDelta before/after` erzeugen und zurückgeben
- deklarieren, welche Caches/Indizes invalidiert werden

### Adapter entscheidet nur Interaktion

- Input sammeln/validieren, Bestätigungen einholen, Use Case aufrufen
- strukturiertes Ergebnis darstellen
- **keine** fachlichen If/Else-Ketten über Konfliktlogik
- **keine** Persistenz-Orchestrierung, **kein** eigenes Dateistate-Capturing für Business-Undo

Prüfregel:

- Wenn ein Adapter mehr als „Input -> UseCase -> Output“ macht, ist der Schnitt falsch.

---

## 19) Use-Case-Schnittregel gegen „hübsch verpackte Abkürzungen"

Ein Use Case ist nur gültig, wenn er eine **vollständige Nutzerabsicht** kapselt.

Ungültig (Abkürzung):

- Utility-Methoden mit nur Teilwirkung ohne Transaktionsgrenze
- mehrere Use Cases + direkte Saves im Adapter für eine einzige Aktion
- Use Case, der konkrete Repositories selbst instanziiert

Gültig:

- ein Entry-Point pro Nutzeraktion
- alle benötigten Ports im Konstruktor injiziert
- Rückgabe ist strukturiert (`result`, `command_entry`, `invalidations`)

Pflichtregel:

- „Anlegen/Planen/Einfügen/Verschieben/Löschen/Umbenennen“ sind jeweils End-to-End-Use-Cases,
  keine zusammengesetzte Adapter-Choreografie.

---

## 20) No-Brute-Force 2.0 (operativ)

### Interaktiver Standardpfad

Verboten:

- Vollscan bei `refresh`, Tabellen-Laden, Dialog-Öffnen, Zell-Klick
- rekursives Dateisystem-Scannen zur Laufzeitentscheidung ohne Index

Pflicht:

- Plan-Übersicht aus Plan-Index (Metadaten + Next-Infos) statt vollständigem Tabellen-Reload
- Lesson-Infos über Batch-Queries (`load_lessons_for_rows`) statt Einzeldatei-Schleifen
- Subject-Quellen über persistenten Index/Manifest statt `rglob` im Interaktionspfad

### Expliziter Repair-/Rebuild-Pfad

- Vollscan nur in dediziertem Use Case (`rebuild_*`)
- UI darf Rebuild nur explizit triggern (nie implizit durch normalen Refresh)

---

## 20a) Governance fuer Einheiten-Schema/Naming

Fuer YAML-Schema und Dateinamensregeln von Einheitendateien gilt zusaetzlich verbindlich:

- Die fachliche Referenz liegt in `docs/EINHEITENDATEIEN_SCHEMA_GOVERNANCE.md`.
- Eine Aenderung ist nur done, wenn Rule-Code, Enforcement, Tests und Doku synchronisiert sind.
- Pull-Requests/Selbstreviews muessen die dortige Checkliste explizit abhaken.
- Rebuild-Ergebnis muss als strukturiertes Resultat zurückkommen

Unterrichts-YAML fuehrt `Teilziele` als Listenfeld direkt nach `Stundenziel`.
Die didaktischen Halbsatz-Rahmen fuer `Stundenziel` ("... insbesondere ...") und `Teilziele` ("... auch ...")
werden in der GUI als Hover-Hinweise angezeigt und nicht als persistierter Feldtext gespeichert.

### Technische Mindestbausteine

Pflichtports:

- `PlanIndexRepository` (listen, metadata, invalidate, rebuild)
- `LessonQueryRepository` (batch-read für betroffene Zeilen)
- `SubjectSourceIndexRepository` (resolve + invalidate + rebuild)

Hinweis:

- Dateibasierte Repositories bleiben erlaubt, aber nur hinter diesen Query-/Index-Ports.

---

## 21) Anti-Klebercode-Regeln (hart)

Klebercode liegt vor, wenn ein Modul gleichzeitig fachliche Entscheidung **und** technische Orchestrierung über mehrere Schichten macht.

Harte Verbote:

1. Adapter hält konkrete Repositories als Arbeitsobjekte für Fachabläufe.
2. Adapter baut Undo/Redo-Deltas über Dateicaptures für Business-Aktionen selbst.
3. Use Case importiert Infrastructure-Implementierungen direkt.
4. Core-Module (`core/storage`, `core/services`) enthalten konkrete Dateioperationen.

Zwingende Konsequenz bei Verstoß:

- Modul wird entlang Verantwortungen geschnitten, nicht „geflickt“.
- fehlende Portgrenze wird eingeführt, danach Use Case neu zuschneiden.

---

## 22) Verbindliche Zielantworten auf die Leitfragen

Die Architektur gilt nur dann als korrekt, wenn alle Antworten „Ja“ sind:

1. **Programmkern klar:** Fachregeln + fachliche Commands sind ohne GUI/Dateisystem testbar.
2. **Verantwortlichkeiten klar:** Adapter=I/O, UseCase=Ablauf, Domain=Regel, Infrastructure=Technik.
3. **GUI macht nur I/O:** keine fachliche Konfliktentscheidung, kein Save-/Undo-Glue.
4. **Speichermodule konsistent:** jede Dateioperation läuft ausschließlich über Ports/Repositories.
5. **Wissensminimierung:** jedes Modul kennt nur die eigene Ebene.
6. **Use Cases echt modularisiert:** pro Nutzerabsicht ein End-to-End-Use-Case.
7. **Kein Brute Force im Normalpfad:** nur index-/query-basiert; Vollscan nur via explizitem Rebuild.

---

## 23) Sanierungsreihenfolge ohne Architekturbruch

Die Umstellung erfolgt in dieser Reihenfolge:

1. **Use Cases entkoppeln:** direkte Infrastructure-Imports aus `core/usecases/` entfernen; nur Ports injizieren.
2. **Core-I/O bereinigen:** konkrete Dateifunktionen aus `core/storage` nach `infrastructure/repositories` verschieben.
3. **Adapter ausdünnen:** GUI hält nur Use Cases (keine Repositories für Fachpfade).
4. **Write-Use-Cases vervollständigen:** jeder Schreibpfad liefert `CommandEntry` und Invalidierungen.
5. **Index-Ports einziehen:** Plan-/Subject-/Lesson-Queries auf index-/batch-basierte Ports umstellen.
6. **Refresh entkoppeln:** Standard-Refresh rein query-basiert; Rebuild bleibt explizit.

Done-Kriterium pro Schritt:

- keine neuen Verstöße gegen Abschnitt 18–22,
- bestehende Verstöße werden reduziert, nicht nur verschoben.

---

## 24) Externe Änderungen außerhalb des Programms (verbindlich)

Da Markdown-/YAML-Dateien auch außerhalb der Anwendung geändert werden können, gilt:

1. Repository-Caches müssen **Staleness prüfen** (Datei-/Ordner-Signaturen wie `mtime`/`size` oder gleichwertig).
2. Ein Cache-Treffer ohne Frischeprüfung ist unzulässig.
3. Normale Lese-Use-Cases müssen externe Änderungen automatisch erkennen und aktuelle Daten liefern.
4. Explizite Rebuild-Use-Cases bleiben vorhanden, sind aber **Fallback/Repair**, nicht Normalbetrieb.
5. Bei erkannten externen Strukturänderungen (`create/delete/rename`) müssen betroffene Indizes gezielt invalidiert oder neu aufgebaut werden.

Verboten:

- blindes Vertrauen in langlebige In-Memory-Caches ohne Dateisystem-Validierung,
- implizite Annahme „nur das Programm schreibt Dateien".

Done-Kriterium:

- Änderungen an relevanten Dateien/Ordnern werden ohne Neustart sichtbar,
- ohne rekursiven Vollscan bei jedem UI-Klick.

---

## 25) REINE-GUI-Hard-Rule (bindend)

Für `adapters/gui/**` gilt strikt:

- erlaubt: Widget-Aufbau, Event-Binding, Selektion/Focus, Dialoganzeige, Formatierung für Anzeige.
- erlaubt: UseCase-Aufrufe + Anzeige strukturierter UseCase-Ergebnisse.
- verboten: fachliche If/Else-Entscheidungen über Konfliktstrategien (`move|shadow|delete|cancel`).
- verboten: fachliche Ableitungen aus Fachdaten (`row_index`, `default_hours`, `rename_target`, `target_path`), sofern diese nicht reine Anzeige sind.
- verboten: direkte Pfad-/Settings-Validierung oder Persistenzlogik außerhalb von UseCases.

### Verbotene Import-/Nutzungsmuster in GUI

In `adapters/gui/**` sind direkt verboten:

- `from ...core.config.path_store import PathValuesStore|validate_paths|get_managed_paths` (Pfade nur über den injizierten `PathSettingsUseCase`)
- Einstellungen nur über `app.gui_dependencies.ui_preferences`, nie über eigene Store-Instanzen
- direkte Nutzung konkreter Repositories oder Infrastructure-Module
- direkte Dateioperationen (`Path.write_text`, `open`, `unlink`, `rename`, `shutil.*`)

Zulässig ist ausschließlich:

- `adapter -> injected usecase -> ports/infrastructure`

### Prüfbarkeit (CI-/Review-Check)

Jede PR muss die folgenden Aussagen mit „0 Treffer“ erfüllen:

1. GUI enthält keine direkten Path-Store-Operationen (`PathValuesStore|validate_paths|get_managed_paths`).
2. GUI enthält keine direkten Datei-Operationen (`open\(|write_text\(|unlink\(|rename\(|shutil\.`).
3. GUI importiert keine Infrastructure-Repositories.

Wenn ein Check fehlschlägt, ist die Änderung **nicht done**.

### 25a) Verbindliche Verantwortungsmatrix (GUI-Schnitt)

Damit die Leitfragen aus Abschnitt 22 eindeutig mit "Ja" beantwortbar sind,
gilt fuer die GUI-Schicht folgende feste Matrix:

1. View (`screen_builder`, Widgets, Menues, Dialograhmen)
	- darf: Input erfassen, Output anzeigen, visuelle Zustandsdarstellung.
	- darf nicht: Fachentscheidungen, Persistenz, Konfliktregeln, Dateipfade ableiten.

2. UI-Orchestrierung (MainWindow-Adapter + dedizierte Controller)
	- darf: Intents entgegennehmen, UseCases aufrufen, View-State aktualisieren.
	- darf nicht: fachliche If/Else-Strategien oder Dateisystementscheidungen.

3. UseCases/Flows (`core/usecases`, `core/flows`)
	- darf: komplette fachliche Ablaufentscheidung inkl. Konfliktstrategie.
	- darf nicht: GUI-Widgets kennen oder auf Tk-Ereignisse reagieren.

4. Domain (`core/domain`)
	- darf: Regeln, Normalisierung, fachliche Ableitungen.
	- darf nicht: I/O, GUI, konkrete Repositories.

5. Infrastructure (`infrastructure/repositories`)
	- darf: konkrete Dateisystem-/JSON-/Indexzugriffe.
	- darf nicht: GUI- oder fachliche Entscheidungslogik.

Pruefregel:
- Wenn ein Modul zwei Ebenen der Matrix aktiv mischt, ist es Klebercode.

### 25b) Verbotene Wissensausweitung (Need-to-know)

Jedes Modul darf nur Daten kennen, die fuer seinen direkten Auftrag noetig sind.

Verboten:
- View kennt `row_index`, `target_path`, `decision`, `command_entry`.
- Controller kennt konkrete Repository-Typen oder Dateiablagen.
- UseCase kennt Widget-/Eventtypen.

Pflicht:
- Datenuebergabe nur ueber kleine Request/Result-Objekte (DTOs).
- Keine Weitergabe des gesamten App-Objekts als "Service-Bag".

### 25c) No-Brute-Force in der GUI (bindend)

Neben Abschnitt 20 gilt fuer Render-/Eventpfade zusaetzlich:

1. Vollstaendiges Grid-Rebuild ist nur zulaessig bei Strukturwechsel
	(z. B. Spaltenanzahl/Zeilenmodell geaendert).
2. Bei Zellwert-/Selektions-/Style-Aenderung muessen partielle Updates verwendet werden
	(`update_cell`, `update_header`, `update_row`).
3. Globale Event-Hooks (bw-gui `ApplicationShortcutBinder`, `on_global_click`; kein `bind_all` in App-Code) duerfen keine linearen Vollsuchen ueber Widget-Sammlungen ausfuehren. Gesten vieler Grid-Zellen laufen ueber `grid_pointer_groups.py` (bw-gui `PointerGroup`: ein Binding je Geste, Zellzuordnung per Widget-Pfad).
4. Fokus-/Edit-Zustand ist explizit als UI-State zu modellieren (kein implizites Durchsuchen).

Done-Kriterium:
- Interaktionspfade sind O(1) oder lokal begrenzt; kein O(n)-Scan ueber alle Grid-Zellen pro Klick.

### 25d) Ablaufstandard ohne Klebercode (verbindlich)

Jeder GUI-Ablauf folgt zwingend diesem Muster:

1. View-Ereignis erzeugt Intent (ohne Fachentscheidung).
2. Orchestrierung ruft genau einen fachlich passenden UseCase/Flow auf.
3. UseCase liefert Result mit fachlicher Entscheidung und UI-relevanten Auswirkungen.
4. Orchestrierung ueberfuehrt Result in View-State.
5. View rendert den geaenderten State (moeglichst partiell).

Verboten:
- View -> UseCase -> View -> UseCase Ping-Pong fuer einen einzelnen Nutzerintent.
- verstreute Seiteneffekte in mehreren Modulen ohne klaren Ablaufbesitz.

### 25e) KI-Umsetzungsprotokoll fuer Architektursanierungen (bindend)

Wenn Architekturarbeit mit KI umgesetzt wird, gilt:

1. Vor jedem Coding-Zyklus muss ein Mini-ADR vorliegen:
	- betroffenes Modul,
	- Regelbezug aus diesem Dokument,
	- geplanter Schnitt (vorher/nachher),
	- explizites Nicht-Ziel.

2. Ein Zyklus ist maximal ein Architekturschritt:
	- z. B. "Selection-Flow entkoppeln" oder "Grid-Patch-Update einfuehren".

3. Nach jedem Zyklus sind Pflichtartefakte:
	- Code,
	- Tests/Checks,
	- Doku-Delta in `ARCHITEKTUR_UMSETZUNGSPLAN.md`.

4. KI darf keine verdeckten Sammelrefactorings machen.
	- Jede zusaetzliche Strukturveraenderung muss vorab benannt werden.

5. Review-Checkliste pro KI-PR:
	- Hat sich Wissen pro Modul verringert?
	- Wurde Brute-Force reduziert statt verlagert?
	- Ist der Ablaufbesitz eindeutig?
	- Sind Importgrenzen weiterhin sauber?

Wenn eine Antwort "Nein" ist, wird der Zyklus nicht gemerged.

### 25f) GUI-Infrastruktur-Orientierung (dauerhaft)

Diese Orientierung dient dem Wiedereinstieg in die GUI-Architektur und beschreibt nur stabile Leitplanken.

bw-gui: als bearbeitbares Paket aus dem Nachbar-Checkout installiert (`-e ../bw-gui` in `requirements.txt`, seit 2026-12-25; vorher Pfad-Bootstrap über die lokale Kopie `bw_libs`). Alle Module importieren `bw_gui` ganz normal, nur der Kern nie. Die gemeinsamen Verträge (HSM, Keybinding, LaufKern, Shell-Konfiguration) kommen nur aus bw-gui; Guardrail `_check_shared_contracts_come_from_bw_gui` verbietet `bw_libs` und den alten Bootstrap. `tests/test_bw_gui_import_source.py` sichert, dass die Installation auf den Nachbar-Checkout zeigt. Kursplaner selbst ist ebenfalls bearbeitbar installiert (`-e .`); `pyproject.toml` ist die einzige Quelle für Paketdaten und Laufzeit-Abhängigkeiten, `requirements.txt` enthält nur die beiden Editable-Zeilen.

Modulzuschnitt (wer ist wofuer zustaendig):

1. `adapters/gui/screen_builder.py`
	- baut Widgets, Menues, Bindings.
	- (seit 2026-10-01 per Mixins aufgeteilt, Dateigrößen-Regel: `_screen_toolbar.py` Toolbar/Views/Theme,
	  `_screen_menus.py` Menüs/Intents/Hover-Hilfe, `_screen_shortcuts.py` Shortcut-Runtime/Popup-Tracking,
	  `_screen_shortcut_debug.py` Runtime-Debug-Dialog, `_screen_key_handlers.py` Tasten-/Maus-Handler;
	  `screen_builder.py` selbst behält `__init__` und `build_ui`.)
	- meldet UI-Ereignisse als Intents.
	- trifft keine fachlichen Ablaufentscheidungen.

2. `adapters/gui/grid_renderer.py`
	- rendert Grid-Struktur und Grid-Widgets.
	- meldet Grid-Interaktionen als Intents.
	- stellt Patch-Rendering bereit (`update_cell`, `update_header`, `update_row_style`, `update_column`, `refresh_grid_content`).
	- fuehrt Full-Rebuild nur bei Strukturwechseln aus (z. B. Zeilenmodell/Expand-Layout, Detailansicht-Neuaufbau, Spaltenbreite).
	- enthaelt keine fachliche Entscheidungslogik.

3. `adapters/gui/main_window.py`
	- ist zentraler UI-Orchestrator.
	- nimmt Intents an und delegiert an spezialisierte Controller/UseCases.
	- haelt den UI-Zustand zusammen, aber ohne fachliche Regeln auszuweiten.
	- enthaelt keine redundanten Alt-Forwarder fuer Aktionen, die bereits direkt ueber Intents delegiert werden.
	- initialisiert das Fensterlayout ueber die zentrale Shell-Konfiguration aus `AppDependencies` (`bw_gui.runtime.app_shell.AppShellConfig`).

4. `adapters/gui/action_controller.py`
	- kapselt allgemeine GUI-Aktionen (Toolbar-/Dialog-Aktionen ohne Fachumwandlung).
	- enthaelt keine Umwandlungslogik fuer Unterrichtstypen und keine Spalten-Reorder-Strategie.

5. `adapters/gui/lesson_conversion_controller.py`
	- kapselt Umwandlungen zwischen Unterricht/Ausfall/Hospitation/LZK.
	- delegiert fachliche Entscheidungen an UseCases/Flows.

6. `adapters/gui/column_reorder_controller.py`
	- kapselt Spaltenverschiebung inkl. Write-Tracking/Refresh-Pfad.
	- delegiert die Partnerwahl an `MoveSelectedColumnsUseCase.build_move_plan(...)`.
	- enthaelt keine fachliche Umwandlungslogik und keinen direkten Zeilentausch mehr.

10. `core/usecases/move_selected_columns_usecase.py`
	- ist die fachliche Orchestrierung fuer Einheiten-Verschiebung.
	- Invariante: nur `Inhalt` wird zwischen zwei Zeilen getauscht; `Datum` und `Stunden` bleiben zeilengebunden.
	- Ausfall-/Ferien-/Feiertags-Zeilen werden bei der Partnerwahl uebersprungen.
	- benennt verlinkte Markdown-Dateien beim Verschieben nicht um; Dateinamen behalten den bei Anlage vergebenen Zufallscode (Namensschema siehe `docs/EINHEITENDATEIEN_SCHEMA_GOVERNANCE.md`), nur die Zeilenverlinkung tauscht.

7. `adapters/gui/ui_intents.py`
	- definiert den stabilen Intent-Vertrag zwischen View und Orchestrierung.

8. `adapters/gui/ui_state.py`
	- haelt den expliziten UI-Zustand (`selected_day_indices`, `is_detail_view`, `active_editor`, `visible_toolbar_actions`).
	- enthaelt nur UI-Zustand, keine fachlichen Regeln.

9. `adapters/gui/toolbar_viewmodel.py`
	- definiert die deklarative Toolbar-Struktur (feste Slot-Reihenfolge, Separator-Slots, Action-Definitionen).
	- kapselt die regelbasierte Ableitung von Sichtbarkeit/Aktivierung (`build_toolbar_view_model`).
	- enthaelt keine Tk-Widget-Manipulation und keine Fachentscheidungen.
	- bei schmalen Fensterbreiten werden Toolbar-Slots responsiv auf 2/3+ Reihen umgebrochen (normal: 1 Reihe), mit semantischer Gruppierung statt zufaelliger Reihenfolge.

Zentraler Eventfluss:

- `View-Event -> UiIntent -> MainWindow-Orchestrierung -> Controller/UseCase -> UI-Update`
- Editor-Fokusfluss: `FocusIn -> GRID_EDITOR_FOCUS_IN -> ui_state.active_editor`.
- Commit bei globalem Klick: `GLOBAL_CLICK_COMMIT_CELL` nutzt `ui_state.active_editor` direkt (kein Widget-Scan ueber alle Zellen).
- Renderfluss nach Interaktionen: `Controller-Write -> day_columns refresh -> grid_renderer.patch_update` (kein Full-Rebuild im Normalpfad).

Einstiegspunkte fuer typische Aenderungen:

1. Neuer Button/Shortcut/Menu-Aktion:
	- Intent in `ui_intents.py` ergaenzen,
	- Toolbar-Action und Slot in `toolbar_viewmodel.py` ergaenzen,
	- Event im `screen_builder.py` (oder `grid_renderer.py`) auf Intent binden,
	- Intent-Handling in `main_window.py` orchestrieren.

2. Neue Grid-Interaktion:
	- Binding im `grid_renderer.py`,
	- Intent-Verarbeitung in `main_window.py`,
	- fachliche Wirkung im passenden Controller/UseCase.

3. Fachliche Regelanpassung:
	- nicht im View/Renderer,
	- sondern in UseCase/Domain und dann nur orchestral anbinden.

Harte No-Gos fuer GUI-Infrastruktur:

- keine Fachentscheidungen in `screen_builder.py`/`grid_renderer.py`.
- keine direkten Datei- oder Infrastructure-Zugriffe in GUI-Adaptern.
- kein Bypass am Intent-Vertrag fuer neue Interaktionspfade.
- keine dynamische Pack-Reihenfolge-Rekonstruktion (`before`/Order-Hacks) im Toolbar-Normalpfad.
- kein Mischen von Tk-Geometry-Managern im selben Toolbar-Container (`toolbar_frame`): Toolbar-Slots sind strikt `grid`-basiert.
- kein Sammelmodul fuer fachfremde GUI-Restlogik (kein dauerhafter "legacy"-Controller-Eimer).

Verbindliche lokale Gates bei GUI-Aenderungen:

- `pre-commit` ist fuer lokale GUI-Entwicklung verpflichtend (`ruff`, `ruff-format`, `mypy`; `pytest` als `pre-push`).

---

## 26) Doku-Pflicht bei Architekturänderungen (bindend)

Für jede Architektur-relevante Änderung gilt:

1. Codeänderung und Dokuänderung sind ein gemeinsames Deliverable.
2. Bei Änderungen am Zuschnitt/Flow/Schichtverhalten muss im selben Arbeitszyklus mindestens aktualisiert werden:
	- `docs/DEVELOPMENT_LOG.md` (durchgeführte Änderung, Datum, Scope),
	- `docs/ARCHITEKTUR_KERN.md` (nur wenn Regeln/Leitplanken geändert oder präzisiert wurden).
3. Ein PR/Arbeitsstand ohne passenden Doku-Stand gilt architektonisch als nicht done.
4. Doku-Änderungen müssen den Zustand prüfbar machen (Datum, betroffener Baustein, kurzer Status).
5. **Immer-Update-Regel:** Änderungen am Architekturzuschnitt werden nie gesammelt „später" dokumentiert, sondern sofort im gleichen Arbeitszyklus.

Dokumentrollen (verbindlich):

- `docs/ARCHITEKTUR_KERN.md`: stabiler Ist-Zustand und dauerhafte Architekturregeln.
- `docs/ARCHITEKTUR_UMSETZUNGSPLAN.md`: nur offene Arbeit, keine Historie.
- `docs/DEVELOPMENT_LOG.md`: Verlauf und abgeschlossene Feature-/Architektur-Aenderungen.

## 27) Standard für Format-/Serialisierungslogik (bindend)

Wiederverwendete Formatierungen mit Fachbedeutung (z. B. Wiki-Link-Syntax `[[...]]`) werden nicht ad hoc in mehreren UseCases/Adaptern als String-Verkettung umgesetzt.

Pflicht:

1. Ein zentraler Domain-Baustein kapselt die Erzeugung/Normalisierung (z. B. `build_*`, `strip_*`).
2. Schreibpfade in UseCases/Infrastructure verwenden diesen Baustein, statt eigene f-Strings für dasselbe Format zu bauen.
3. Für den zentralen Baustein existieren gezielte Regressionstests für fehleranfällige Randfälle (z. B. unbalancierte Klammern, Alias-Varianten).

Verboten:

- Gleichartige Format-Logik in mehreren Dateien duplizieren.
- Format-Parsing/-Reparatur als GUI-Helfer zu implementieren, wenn es fachlich wiederverwendbar ist.

---

## 28) Dateigrößen-Limit und Ausnahmen (verbindlich)

Neue und geänderte Module dürfen **300 ausführbare Codezeilen** nicht überschreiten
(ausführbar = nicht Leerzeilen, Kommentarzeilen, Import-Zeilen, Docstring-Inhalt).

Gültige Ausnahmen:

- **Rein datenhaltige Dateien** (große Dicts/Konstanten ohne echte Logik) sind vollständig ausgenommen.
- **Unvermeidbar lange Methoden** werden mit `# GRENZE(dateigroesse): long by necessity — <Grund>` markiert
  (einheitlicher Marker für akzeptierte Grenzen, global per `rg "\bGRENZE\b"` auffindbar);
  die Datei zählt dennoch zum Limit.
- **Strukturell unvermeidlich große Dateien** (z. B. weil sie eine kohärente Verantwortungsgruppe
  bündeln, die sinnvoll nicht weiter zerlegbar ist) werden hier als benannte Ausnahmen geführt.

### GRENZE(dateigroesse): Benannte Ausnahmen (Stand 2026-08-04)

| Datei | Executable Lines | Begründung |
|---|---|---|
| `kursplaner/adapters/gui/action_controller.py` | 1556 (2026-12-25, Abfragen über `bw_gui.files.query`, Zahl unverändert; 1556 am 2026-12-24, UB-Ordner aus der Einstellung: Workspace-Ableitung und `workspace_root`-Durchreichen entfallen, `_ensure_ub_folder` meldet den fehlenden Ordner; 1588 am selben Tag, Achievement-Report-Meldung über `show_export_success`; 1587 am selben Tag, `kc_defaults` aus `ui_preferences` an `NewCourseWindow`; 1586 am 2026-12-06, +Rückfrage „Nachrücken“ beim Löschen und bei der Ausfall-Rücknahme (`_ask_pull_following`), §40; 1561 am 2026-11-30, Sequenzplan-/Lernstrecken-Export in `sequence_plan_export_flow.py` ausgelagert; 1612 davor, die −10 seit 2026-11-10 waren nicht nachgetragen; 1622 am 2026-11-10, Undo/Redo reichen den Verlaufseintrag an `refresh_after_history_step` durch, §39; 1620 davor am selben Tag: Tracked-Write- und Refresh-Kopie an `plan_tracked_write`/`plan_partial_refresh` delegiert; 1634 am 2026-11-04, +Übernahme-Ziel in `show_kompetenzgraph`; 1631 am 2026-11-01, bw-gui-Zaehler `bw_gui.testing.line_limits`; 1617 am 2026-10-17; 1618 am 2026-10-15; vorher ~1532, 2026-09-29: KH-Exporte in `expected_horizon_export_flow.py` ausgelagert, ~70 Zeilen weniger) | Kapselt alle Toolbar-/Dialog-Aktionen des Hauptfensters (Save, Export, Undo/Redo, UB, Spaltenoperationen usw.) als kohärente Aktionsschicht. Aufspaltung würde enge Kopplung durch viele kleine Controller erzeugen, die alle denselben App-Kontext benötigen. Refaktorierung wenn sinnvoller Schnitt entsteht. |
| `kursplaner/adapters/gui/grid_renderer.py` | 692 (2026-12-07, Zellschrift aus bw-guis Textfeld-Schrift (`_cell_font` → `TEXT_FONT_NAME`/`TEXT_FONT_ITALIC_NAME`), Zellbreite aus `text_font_char_width` statt `// 9`, `_CELL_PADX`/`_CELL_CHROME_PX`; 689 am 2026-12-06, Zellfarbe nach `grid_cell_visual.py` (vorher zwei Ketten), Zustands-Tooltips, §42; 760 am 2026-11-10, +`update_column_cells`/`row_layout_snapshot`/`remount_sequence_fields`/`next_unit_index` für den Diff-Refresh §39, doppelte Kopf-Schleife in `refresh_grid_content` entfernt; 749 am 2026-11-07, Kopf-Stilweg `apply_header_style`, Typfarben über Schlüssel; 754 am 2026-11-04, bw-gui-Zaehler, Tageslabel und Typfarben ausgelagert; 776 am 2026-10-17, Zell-Fokus in `GridPointerGroups`; 803 am 2026-10-15, bw-gui-Zaehler `bw_gui.testing.line_limits`; Zell-Gesten nach `grid_pointer_groups.py`) / frueher ~688 effektiv / ~911 roh (2026-08-29 nachgetragen — deutlich mehr Zuwachs seit 2026-08-06 als bisher dokumentiert, hier nur der eigene Beitrag protokolliert, keine vollständige Nachaudit der Zwischenschritte) | Bündelt die weiterhin eng gekoppelte Grid-Render-Logik: Vollaufbau (`_rebuild_grid`, geteilter mutabler Widget-/Layout-Zustand), Patch-Updates (`update_cell`/`update_header`/`update_row_style`/`update_column`/`refresh_grid_content`), Zell-Styling, Marker, Scroll-/Zoom-Handling. Konsequenz aus Architektur-Abschnitt 25f: Grid-Renderer ist eine dedizierte, in sich geschlossene Render-Komponente; eine weitere Aufteilung würde nur denselben mutablen Zustand über Modulgrenzen verteilen. 2026-08-29 um `_grow_row_minsize_for_cell()` gewachsen (Performance-Fix, s. DEVELOPMENT_LOG — `update_column()` patcht jetzt nur noch eine Spalte statt alle Tage über `update_row_style()` zu sweepen). |
| `kursplaner/adapters/gui/overview_controller.py` | 432 (2026-12-25, Abfragen über `bw_gui.files.query`, zwei Zeilen umbrochen; 430 am 2026-12-24, Cutoff-Einstellungen über `gui_dependencies.ui_preferences`; 429 am 2026-12-07, exakte Formate aus `date_parsing`; 431 am 2026-12-06, Reparaturdialog beim Laden entfernt (jetzt Aktion in `unit_status_controller.py`), +`fehler`-Abgleich beim Kursladen, §42; 496 am 2026-11-25, +Abgleich der Sequenz-Links beim Kursladen, §41; 491 am 2026-11-10, bw-gui-Zaehler; hier nur Docstring von `collect_day_columns` angepasst, die +3 lagen schon vorher an; 488 am 2026-11-04, +`_publish_sequence_plans`; 481 am 2026-11-01, bw-gui-Zaehler, +`reload_keeping_view`, Zustand selbst in `plan_view_state.py`; 2026-10-15: 470; 2026-10-06: ~468, +Fehlerdialog im Sequenz-Sync; 2026-08-29: ~446) | Verwaltet Kursübersicht, Detailview-Wechsel, Tageslog und Reload-Flows. Zusammenhängende Zustandsmaschine; Aufspaltung würde zyklische Abhängigkeiten erzeugen. Wuchs 2026-08-09 um den Archivierungs-Trigger in `refresh_overview()`, 2026-08-15 (Architektur-Review, J6) um die Extraktion in eine eigene, benannte `sync_course_storage_lifecycle()`-Methode (reine Verantwortungstrennung, kein Verhaltensunterschied), 2026-08-29 um den optionalen `changed_row_indices`-Parameter auf `collect_day_columns()` (Performance-Fix, s. DEVELOPMENT_LOG — leitet an `build_day_columns_incremental()` weiter statt an einen vollständigen Rebuild), 2026-09-29 um den Aufruf der Oberthema-Migration beim Kursladen samt Ladehinweis `_show_oberthema_problems()` (~20 Zeilen). |
| `kursplaner/adapters/bootstrap/wiring.py` | 537 (2026-12-24, UB-Repository bekommt den Pfad-Store, Registry-Rebuild das UB-Repository; 536 am selben Tag, Programmordner als Parameter, `workspace` an Index, Tageslog und Neuer-Kurs-Formular, Registry-/Cache-Pfade aus `build_settings_stores`; 533 am selben Tag, `ServiceExportPublisher` für alle Export-Use-Cases, `configure_file_layer`-Re-Export; 521 am selben Tag, Tageslog-Archiv aus `build_settings_stores`; 520 am selben Tag, Einstellungs-Stores aus `build_settings_stores`, `config_dir`-Parameter; 509 am 2026-12-07, Ordner-Abgleich bekommt `lesson_file_repo`; 507 am 2026-12-06, +`SyncUnitErrorsUseCase`, +`UnitWarningsUseCase`, Repos für die UB-Umdatierung im Spaltentausch und im Ausfall; davor 496, die −3 seit 2026-11-30 waren nicht nachgetragen; 499 am 2026-11-30, +`ExportLearningPathUseCase` mit reportlab-Guard; 490 am 2026-11-25, +`ReconcilePlanTopicLinksUseCase`, §41; 487 am 2026-11-21, +`plan_commands` für das Zuordnen mit Verschieben; die übrigen +5 seit 2026-11-10 waren nicht nachgetragen; 481 am 2026-11-10, bw-gui-Zaehler; −1 durch Wegfall von `lesson_index_repo` in `PlanOverviewQueryUseCase`, der Zuwachs davor seit 2026-11-04 war nicht nachgetragen; 464 am 2026-11-04, +Leiter-Lesequelle und Einheiten-Schreibwege fuer die Sequenzleiter; davor 460, bw-gui-Zaehler, +Sequenzleiter-Use-Cases; ~451 am 2026-08-04 nachgetragen, bestand schon vorher) | Composition Root (siehe `docs/ARCHITEKTUR_EINFACH.md` Abschnitt 3): verkabelt bewusst an genau einer Stelle alle konkreten Repositories mit allen Use Cases. Die Zeilenzahl wächst linear mit der Anzahl der Use Cases, nicht mit Komplexität pro Zeile; eine Aufteilung würde die zentrale Verdrahtung gerade auflösen, die dieses Modul laut Architektur bewusst leisten soll. |
| `kursplaner/adapters/gui/ui_intent_controller.py` | 787 (2026-12-06, +Intents `UNIT_REPAIR_YAML`, `WARNING_ADD/EDIT/DELETE`; die +2 davor seit 2026-11-08 waren nicht nachgetragen; 773 am 2026-11-08, Intent-Tor der Leiter-Ansicht + Umschalt-Intent; 768 am 2026-11-07, Spalten-Shortcut über `lesson_kind`; 772 am 2026-11-04, +Sequenzleiter-Intent; 769 am 2026-11-01, bw-gui-Zaehler; 775 am 2026-10-15, nach Entfernen von `should_handle_global_clipboard_shortcut`; vorher 794, ~836 am 2026-08-08) | Zentraler Dispatcher für alle UI-Intents des Hauptfensters (Grid-Navigation, Selektion, Escape-/Commit-Eskalation, Spalten-/Zeilenoperationen) — eine einzige Übersetzungsschicht von UI-Ereignissen auf `ui_state`-Übergänge. Aufspaltung nach Intent-Gruppe würde die gemeinsame State-Machine (`selection_level`-Übergänge) über mehrere Klassen verteilen, die alle denselben `ui_state` mutieren. |
| `kursplaner/adapters/gui/timetable_change_dialog.py` | 352 (2026-10-15, bw-gui-Zaehler; ~323 laut 2026-08-09 nachgetragen; vorher ~352, durch Rhythmus-Umstellung auf `WeekdayRhythmPicker`/`_infer_day_hours`-Entfernung leicht geschrumpft) | Split-View-Dialog mit eng gekoppeltem Entwurfs-Zustand (`_draft_slots`, Undo-Stack) und Tk-Widgets, die synchron zu diesem Zustand bleiben müssen. Kein Daten/Logik-Mix (keine auslagerbare Datentabelle wie bei `path_store.py`); eine echte Aufspaltung würde eine Presenter-/State-Abstraktion getrennt vom Tk-Widget-Code erfordern — ein größerer, hier nicht angegangener Refactor. Refaktorierungskandidat: Slot-Bearbeitungsoperationen (`_on_swap`/`_place_displaced_content`/`_on_remove`/Undo-Stack) in eine von Tk unabhängige `DraftSlotEditor`-Klasse auslagern, vom Dialog nur noch über deren Ergebnis-Zustand rendern lassen. |
| `kursplaner/adapters/gui/lesson_conversion_controller.py` | 466 (2026-12-25, tote `markdown_stems_from_folder`/`find_named_child` entfernt, Abfragen über `bw_gui.files.query`; 482 am 2026-12-24, Workspace-Ableitung für die UB-Impulse entfällt; 486 am 2026-12-06, Ausfall-Rückfrage `_ask_ausfall_unit` (verschieben/behalten/löschen), Löschen jetzt im Use Case, §40; 467 am 2026-11-10, Tracked-Write/Refresh delegiert, §39; 484 am 2026-11-07, Inhalte/Methodik-Lesen in `LessonCommandsUseCase` verlegt; ~523 am 2026-08-09 nachgetragen; lag schon vor dieser Session über dem Limit, bisher ohne Ausnahme-Eintrag) | Bündelt alle Umwandlungs-Flows einer Planzeile (Unterricht/Ausfall/Hospitation/LZK) inkl. Prefill-Ableitung, UB-Impuls-Ladung und Fachquellen-Auflösung — ein zusammenhängender Adapter-Ablauf pro Zielzustand. Refaktorierungskandidat (im Umsetzungsplan vermerkt): `_unterricht_prefill_values`/`_coerce_string_list`/`_extract_markdown_section_refs`/`_prefill_ausfall_reason_from_content` in ein eigenes `lesson_conversion_prefill.py` auslagern. |
| `kursplaner/adapters/gui/lesson_builder_dialog.py` | 562 (2026-10-15, bw-gui-Zaehler `bw_gui.testing.line_limits`; vorher ~785: die dreifach kopierte Tastatur-/Overlay-Verdrahtung liegt jetzt einmal in `lesson_dialog_keys.py`) | Bündelt den Unterrichtseinheitcreator (`LessonBuilderDialog`) sowie zwei kleinere Auswahl-Popups (`LessonKompetenzenSelectionDialog`, `LessonStundenzielSelectionDialog`); die gemeinsame Overlay-/Tab-Verdrahtung kommt aus `LessonDialogKeysMixin` (`lesson_dialog_keys.py`). Der Rest ist Feldaufbau, Overlay-Optionen und Ergebnisbildung je Dialog, die nur zusammen mit den Ergebnis-Dataclasses und `ask_*`-Funktionen dieser Datei Sinn ergeben. |

**Pflicht beim Anlegen einer neuen Ausnahme:** Tabelleneintrag hier ergänzen, Begründung ein Satz, Datum.

---

## 29) Mini-ADR: PyYAML für Kompetenzgraph-Parsing (bindend)

**Betroffenes Modul:** `kursplaner/infrastructure/repositories/kompetenzgraph_repository.py`
(neu, Kompetenznetz-Graph-Popup, siehe `docs/GEPLANTE_IMPLEMENTATIONEN_KURSPLANER.md`).

**Kontext:** Der projekteigene, hand-geschriebene Frontmatter-Parser
(`kursplaner/core/domain/yaml_registry.py::parse_yaml_frontmatter`) unterstützt
bewusst nur flache Felder (Skalare + Listen von Skalaren) — ausreichend für alle
bisherigen Kursplaner-eigenen Dateiformate (Plan/Stunden-/Sequenz-Dateien). Das extern
im Vault gepflegte Kompetenznetz-Schema (`<Fachinhalte>\<Fach>\*.md`) enthält mit
`kc_zuordnung` ein Feld aus verschachtelten Objekten (Liste von
Bundesland/Schulform/Niveau/Jahrgang/Anforderung/Zitat-Zuordnungen) sowie optional
mehrzeilige YAML-Blockskalare — beides würde der bestehende Parser stillschweigend
falsch/unvollständig lesen (Unterfelder gehen verloren), statt einen Fehler zu werfen.

**Entscheidung:** **PyYAML** wird als neue Abhängigkeit eingeführt, **ausschließlich**
in `kompetenzgraph_repository.py` importiert (`yaml.safe_load()` auf den bereits
extrahierten Frontmatter-Textblock). Kein anderes Modul importiert `yaml` direkt.
`core/domain/` bleibt PyYAML-frei — die Mapping-Funktionen
(`kompetenzgraph_mapping.py`/`kompetenzgraph_bereich_mapping.py`) nehmen bereits von
PyYAML erzeugte, reine `dict`/`list`/`str`/`int`-Primitive entgegen.

**Nicht-Ziel:** `yaml_registry.py` und dessen bestehende Konsumenten (Plan-/Stunden-/
Sequenz-Repositories) werden nicht angefasst und nicht auf PyYAML umgestellt — dies ist
eine punktuelle, auf das rein lesende Kompetenzgraph-Feature begrenzte Entscheidung,
keine Ablösung des projektweiten Frontmatter-Parsers.

**Konsequenz für Robustheit:** `pyproject.toml` (Laufzeit-Abhängigkeiten) führt PyYAML analog zu `reportlab`
als optional-mit-Warnung — fehlt die Bibliothek in einer konkreten Umgebung, startet die
App trotzdem, nur das Kompetenzgraph-Popup ist deaktiviert (`KOMPETENZGRAPH_YAML_AVAILABLE`-
Guard in `wiring.py`, analog `REPORTLAB_AVAILABLE`).

**Tool-Ausnahme (historisch, 2026-10-06):** Das einmalige Upgrade-Werkzeug
`tools/migrate_sequence_focus_competencies.py` nutzte PyYAML (eigener `SafeLoader`-Subtyp
mit Duplikat-Erkennung). Es wurde nach dem erfolgreichen Migrationslauf entfernt (Git-Historie,
Commit `8df8f2f`); die Ausnahme ist damit erloschen. Der Produkt-Parser war nie betroffen.

---

## 30) Datenmodell `Oberthema` (verbindlich)

**Kanonische Form (typabhängig):** Nur bei einer **LZK** ist `Oberthema` eine YAML-Liste aus Wiki-Links
`[[gruppe thema]]` (leer: `[]`, chronologisch). **Unterricht/Hospitation** tragen einen **Einzelwert**, gespeichert
wie eingegeben (Klartext oder Wiki-Link) — keine Listenform. Gelesen wird für alle Typen tolerant (Skalar oder Liste).

**Invarianten** (entschlüsselte Themenliste): keine Duplikate (erstes Vorkommen gewinnt), keine leeren
Einträge, Unterricht/Hospitation höchstens ein Element. Das **erste Element ist das Haupt-Oberthema**,
auf dem alle einwertigen Lesepfade arbeiten (Grid-Vergleich, Plantabelle `LZK [[gruppe A]]`, Tageslog,
Themenfolgen-Start).

**Einziger Lesepfad:** `core/domain/oberthema_values.py::read_oberthema_state` (bzw. `DayColumn.oberthema_state()`/
`oberthemen()`/`oberthema()`). Kein Modul liest `yaml["Oberthema"]` direkt per `str(...)`.

**Leer ≠ ungültig:** Nicht unterstützte Werte (`RawYamlBlock`, Flow-Mapping/-Liste, Nicht-String-Einträge)
landen in `OberthemaState.invalid_raw`. Sie werden nie umgedeutet: Das Grid zeigt einen Warnmarker, der
Sequenz-Sync pausiert, Kanonisierung reicht den Wert unverändert durch.

**Schreib-Invariante:** An der einzigen Schreibgrenze `LessonRepository.save_lesson_yaml` gilt
`ensure_oberthema_write_allowed`: Ein ungültiger Plattenwert darf nur unverändert durchgereicht oder mit
`repair_oberthema=True` ausdrücklich korrigiert werden (nur bewusstes Setzen des Oberthemas durch die
Nutzer:in). Der Parser erhält dafür opt-in (`YamlSchema.preserve_raw_block_keys`) ungültige Blöcke als
`RawYamlBlock`.

**Migration:** `MigrateOberthemaListUseCase` überführt beim Kursladen LZK-Legacy-Skalare in die kanonische Liste und
führt Unterricht/Hospitation-Listen mit genau einem Eintrag auf den Einzelwert zurück (Vergleich gegen den rohen
Plattenwert; Einzelwerte bleiben unangetastet). Nicht eindeutig migrierbare Dateien bleiben unverändert und werden
als Ladehinweis gemeldet — es gibt kein dauerhaftes Dualschema, nur Eingabetoleranz für noch nicht geöffnete Kurse.

**Themenfolgen:** Eine Mehrthemen-LZK setzt nur die *laufende* Kette fort, wenn deren Thema unter ihren
Themen ist; sonst startet sie eine Kette mit ihrem Haupt-Oberthema. Keine Einheit gehört zu mehreren Läufen –
wohl aber zu mehreren **Sequenzen**: Jede Sequenz, deren Thema die LZK nennt, führt sie in `shared_rows`
(Leiter-Termin, Export, Auswahl), ohne dass sich Grid-Blöcke überlappen.

**Sequenz = alle Läufe eines Oberthemas (2026-11-21):** Ein *Lauf* (`TopicSequenceRun`) ist ein zusammenhängender
Block benachbarter Einheiten mit gleichem Oberthema – das Grid spannt je Lauf eine Sequenzfeld-Zelle, Läufe
überlappen nie. Eine *Sequenz* (`TopicSequence`, `group_into_sequences`) sind **alle** Läufe mit demselben
Oberthema, auch wenn anderes dazwischen liegt, sobald sie zusammen `MIN_SEQUENCE_MEMBER_COUNT` (2) Einheiten haben;
dann zählt auch ein Lauf mit einer Einheit. Einstieg ist `compute_topic_sequences` (Läufe → Gruppen →
geteilte Mehrthemen-LZKs). Je Sequenz **genau eine** `TopicSequencePlanView(sequence, sequence_path, …)` und eine
Sequenzdatei mit der Export-Tabelle aller Mitglieder; das Grid spannt die Sequenzfelder über `view.blocks`
(`view_blocks` ist der einzige Weg über alle Blöcke), die Leiter bekommt `LadderContext = (TopicSequence,
Tagesspalten)` und bildet ihre Termine mit `sequence_term_days(days, sequence)` (Mitglieder inkl. geteilter
LZKs + Ausfälle in eigenen Blöcken). „Zeile → Sequenz“ entscheidet nur `find_sequence_for_row_index` (Block
zuerst, sonst teilende Sequenz).

---

## 31) Kompetenzhorizont: Stichtag und Themenauswahl (verbindlich)

- **Stichtag:** `core/domain/expected_horizon_cutoff.py::HorizonCutoff` — LZK-Anker: nur Stunden *vor* der LZK
  (`before`), Unterrichts-Anker: bis *einschließlich* (`up_to_and_including`). **Datumslose Stunden fließen nie ein.**
- **Kandidaten** (Application-Schicht, `ExpectedHorizonTopicQueryUseCase`): Oberthemen mit mindestens einer
  datierten, zugelassenen Unterrichtsstunde in `raw_day_columns`; **chronologisch** = nach
  `(frühestes zugelassenes Datum, row_index)`. Die Themenliste einer LZK wird in dieser Reihenfolge gespeichert,
  ihr erstes Element ist damit das Haupt-Oberthema.
- **Nicht verfügbare gespeicherte Themen** werden nicht vorselektiert, gewarnt und beim Export entfernt.
- **Dokumentmodell:** Die fachliche Zielstruktur (`GoalKind`, `ExpectedHorizonLine`, `ExpectedHorizonSection`) liegt in
  `core/domain/expected_horizon.py`; ein KH besteht aus einer Section je Oberthema. Überschriften sind Struktur,
  keine Pseudo-Zielzeilen. `ExpectedHorizonDocument` ist Render-DTO im Use-Case-Modul.
- **Reconciliation** (Übernahme von AFB/Aufg/Pkte) ist Domain-Logik (`expected_horizon_reconciliation.reconcile`),
  nicht Teil eines Renderers. Die Merge-Quelle liest der Use Case über den Port
  `core/ports/expected_horizon.py::ExistingExpectedHorizonReaderPort` (Implementierung:
  `infrastructure/export/expected_horizon_markdown_reader.py`). Merge-Schlüssel ist `(Datum, Ziel)`.
- **Identität vs. Ablage:** Ein KH ist *LZK + bereinigte Themenwahl*. Der Dateipfad ist frei wählbar und keine
  Identität; die in `Kompetenzhorizont` verlinkte Datei ist der kanonische aktuelle Speicherort. Gleiche Wahl +
  gleicher Pfad → Aktualisierung; gleiche Wahl + neuer Pfad → neuer kanonischer Ort (alte Datei bleibt);
  andere Wahl → neuer KH. Default-Namen und Link-Form: `core/domain/expected_horizon_files.py`; Vault-Wurzel =
  Ordner mit `.obsidian` (`path_store.infer_obsidian_vault_root`).
- **GUI-Schnitt:** `adapters/gui/expected_horizon_export_flow.py` orchestriert nur (Dialoge + Use-Case-Aufrufe);
  Stichtag, Reihenfolge, Identität, Default-Pfad, Link-Form und Merge-Quelle entscheiden die Use Cases.
- **Exportauswahl (Stand 2026-12-09, Wunsch der Nutzerin):** `core/domain/expected_horizon_export_choice.py` ist die
  einzige Stelle für **Zielarten** (`HorizonGoalSelection`: Stundenziele immer, Teil-/Sonderziele abwählbar; Feld je
  Zielart nur in `OPTIONAL_GOAL_FIELDS`, gelesen von `ExportExpectedHorizonUseCase._goals_for_day`) und **Dateien**
  eines LZK-KH (`HorizonExportFormat`: Markdown und PDF / nur Markdown / nur PDF). Die Zielarten gelten für jede
  geschriebene Datei gleich – auch fürs Markdown: bereits bewertete, jetzt abgewählte Ziele bleiben dort nach der
  Reconciliation-Regel durchgestrichen stehen. Der LZK-Export merkt sich die Auswahl in zwei LZK-Feldern
  (`Kompetenzhorizont ohne`: Liste abgewählter Zielarten, `Kompetenzhorizont als`: Format), die nur bei Abweichung vom
  Standard geschrieben werden (`with_choice_fields`); `choice_from_lzk_yaml` liest sie tolerant (Unbekanntes wird
  ignoriert). Ad-hoc-Export: Zielarten ja, Format steht über „Exportieren als…“ fest, kein Merken.
- **KH-Instanz = Dateistamm:** Weil auch nur ein PDF entstehen kann, existiert eine verlinkte Instanz, sobald
  `<stamm>.md` oder `<stamm>.pdf` daliegt – einzige Regel `expected_horizon_files.existing_horizon_file` (Markdown
  bevorzugt), genutzt von Export-Vorschlag (`LzkHorizonProposal.current_path`), Aufräumen
  (`CleanupLzkExpectedHorizonLinksUseCase`) und Statusanzeige (`LessonContextController`, vorher eigene Kopie der
  Link-Auflösung nur für Kursordner-Links). Der Link zeigt immer auf den Stamm; gemergt wird nur, wenn Markdown entsteht.

## 32) Stundendatei-Endungen (verbindlich)

- Stundendateien sind `.md` oder `.ebw` (Blattwerk-Kurzentwurf; Blattwerk erkennt den Typ nur an der Endung). Einzige Regel: `core/domain/lesson_files.py`; kein `glob("*.md")` und kein fest angehängtes `.md` für Stunden außerhalb davon.
- Linkauflösung ohne Endung: `.md` vor `.ebw`. Neue Stunden: `.md` (`DEFAULT_LESSON_SUFFIX`). Umbenennen/Verschieben/Einfügen erhalten die Endung der Quelle.
- Pfade neuer Einheiten (Zufallscode, eindeutig über `.md`/`.ebw` und `Einheiten`/`Alteinheiten`) vergibt nur
  `plan_table_file_repository.new_lesson_path` (Port `LessonRepository.new_lesson_path`) – für Anlegen und Einfügen.
  `unique_markdown_path` (Nummern-Suffix) dient nur noch „Einheit umbenennen“.
- **Datums-Parser, zwei Verträge:** Strikt für das Speicherformat der Datum-Spalte (`DD-MM-YY`) ist
  `plan_table.parse_plan_row_date`, genutzt für fachliche Auswertung und das `ab`-Datum im Rhythmus. Tolerant (ISO, Punkt- und
  Bindestrichformate) ist `date_parsing.parse_day_date` mit der einzigen Formatliste `DAY_DATE_FORMATS`, genutzt für Anzeige,
  Export, Dateinamen-/UB-Tokens und das Startdatum im Kursdialog. Keine eigenen `strptime`-Formatschleifen.
  Bewusst eigene Verträge haben nur die Dialogfelder für schulweite Ausfälle (Jahr optional) und den Stundenplanwechsel (strikt `DD.MM.YYYY`).
- **Belegte Stems, eine Quelle:** `plan_table_file_repository.managed_lesson_stems(plan_dir)` (Port
  `LessonRepository.taken_lesson_stems`) liefert die Stems beider Einheitenordner über beide Endungen. Es gilt: gleicher Stem = gleicher Link.
  Diese Menge nutzen `new_lesson_path` und das Umbenennen (`LessonTransferUseCase.stems_reserved_for_rename` →
  `unique_markdown_path(reserved_stems=…)` bzw. Abbruch in `RenameLinkedFileForRowUseCase` ohne Suffix-Erlaubnis).
  Verglichen wird ohne Groß/Klein (`casefold`).
- **Ordner folgt Datum:** Ob eine Einheit in `Einheiten/` oder `Alteinheiten/` liegt, entscheidet allein
  `lesson_directory.lesson_dir_name_for_date` (Datum vor heute → Archiv, sonst `Einheiten/`). Angewendet wird die Regel
  nur beim Programmstart von `SyncLessonFoldersByDateUseCase`, und zwar in beide Richtungen. Maßgeblich ist das späteste Datum aller Zeilen,
  die auf die Datei zeigen. Die Datei-I/O läuft über den Port `LessonFileRepository`. Verschiebe-Operationen (Ausfall, Nachrücken,
  Stundenplanwechsel, Undo) fassen Ordner nie an. Links bleiben gültig, weil beide Ordner Suchpfade sind.
  `GRENZE:` Links mit Ordnerpräfix (`[[Einheiten/x]]`) werden nicht verschoben.
- Frontmatter-Kanonisierung bleibt exakt je Stundentyp; einzige Ausnahme ist `document_type` (Blattwerk-Konsistenzmarker), der beim Speichern unverändert von der Platte durchgereicht wird.

## 33) Listenzellen-Vertrag (verbindlich)

- **Drei Ebenen:** In der Datei sind Listenfelder echte YAML-Listen (Obsidian-nativ). Im Grid werden sie mit `--`-Trennzeilen angezeigt; bei der Eingabe trennen eine Zeile aus ≥ 2 `-` sowie `;`. Ein einzelnes `-`, Leerzeilen und `|` trennen nicht (`|` gehört zu Alias-Links).
- **Einzige Quelle:** `core/domain/list_cell_text.py` (`format_list_cell`, `parse_list_cell`, `list_entry_violation`, `list_field_violations`, `raise_on_violation`). Gilt für alle Listenfelder und für mehrere Oberthemen einer LZK. Keine eigenen Trenner/Parser in GUI oder Use Cases. Liegt in `core/domain`, weil core-Use-Cases (Anzeige, Speichern) und Adapter denselben Textvertrag einhalten müssen.
- **Invariante eines Eintrags:** nicht leer, ohne Leerzeichen am Rand, einzeilig, nicht nur aus Strichen. Nur dafür ist `parse_list_cell(format_list_cell(e)) == e` garantiert; keine Nummerierungs-Heuristik.
- **Escape-Regel (einzige):** In der Grid-Zelle steht ein `;` des Eintrags als `\;` (`format_list_cell`), und `parse_list_cell` trennt nur an nicht maskierten `;` und löst `\;` danach auf. Jeder andere Backslash bleibt wörtlich (Netz-Titel wie „x^n; n∈ℤ\{0}“). In der Datei steht nie ein Escape.
- **Durchsetzung an der Ladegrenze:** `canonicalize_lesson_yaml` prüft jedes Listenfeld *roh* (kein Trimmen/Filtern/`str()` vorab) und wirft `ListFieldViolationError` mit Datei, Feld, Eintrag und Erklärtext — die Stunde ist dann nicht ladbar. Der YAML-Parser reicht leere Listeneinträge (`- ""`, `- `) deshalb durch, statt sie zu verwerfen.
- **Laufzeit vs. Prüftool:** Laufzeit bricht beim ersten Verstoß ab; `tools/check_list_field_entries.py` meldet alle Verstöße gesammelt. Beide nutzen ausschließlich `list_field_violations` (keine zweite Validierungslogik). Felder mit reinem Listenvertrag (z. B. `Leitkompetenzen`) prüfen mit `allow_scalar=False`.
- **UB-Felder ohne Ausnahme (seit 2026-11-28):** `Baustellen`/`Ressourcen` sind YAML-Listen im Frontmatter der UB-Datei und unterliegen derselben Invariante (`ub_development_lists` prüft beim Lesen mit `allow_scalar=False`, `with_ub_development_list` beim Schreiben). Stunden-YAMLs tragen nie Entwicklungsfelder.

## 36) Sequenzplan-Export (verbindlich)

- **Fachdaten vs. Darstellung:** `core/domain/topic_sequence_runs.py::TopicUnitExportRow` ist ein reines, typisiertes Export-DTO (`datum: date | None`, `datum_raw`, `startzeit`, `stunden: int`, `stundenthema`, `stundenziel`, `kompetenzen`/`material: tuple[str, ...]`), erzeugt nur von `build_export_rows_for_run`. Listenfelder liest `_yaml_list_field` ohne `str()`-Umdeutung (`TypeError` bei Invariantenverletzung).
- **Darstellung in der Anwendungsschicht:** `core/usecases/sequence_export_table.py` (`EXPORT_TABLE_HEADERS` als einzige Header-Quelle, `export_row_cells`, `date_hour_cell`, `material_cell`, `text_cell`). Wochentag, `Std.`, Zeilenaufteilung und Material-Anzeigenamen (`wiki_links.wiki_link_display_text`) sind Darstellungsregeln dieses Exports, keine Fachregeln. Gemeinsame Nutzung durch Export- und Sync-Use-Case ist *kein* Grund für Domain-Zugehörigkeit. Statt `as_cells()` am DTO eine Modulfunktion, weil die Projektion Darstellungsregeln braucht.
- **Satzanfänge nur im Export-Dokument:** `ExportTopicUnitsPdfUseCase` gibt `export_row_cells` unverändert an den Sequenzdatei-Sync und baut das Dokument erst danach über `document_row_cells` (erste Stundenziel-Zeile mit `GOAL_SENTENCE_PREFIX` „Die SuS können “, Kompetenzbezug über `competency_sentences`) und `competency_sentences` (einzige Kompetenzregel: jeder nicht leere Eintrag mit `COMPETENCY_SENTENCE_PREFIX` „Die SuS “, auch für die Leitkompetenzen). Beide nutzen `with_sentence_prefix` (leer bleibt leer, ein bereits vorhandener Satzanfang wird ohne Rücksicht auf Groß-/Kleinschreibung nicht verdoppelt). `ExportTopicUnitsPdfResult.leitkompetenzen` bleibt roh.
- **Port-Vertrag:** `core/ports/sequence_export.py` (`ExportCell = tuple[str, ...]`, `ExportTableRow`). `SequencePlanRepository.render_markdown_table(headers, rows: Sequence[ExportTableRow])`. Ports importieren nicht aus `core/usecases`; der Zelltyp ist Vertrag, nicht Domain. Zellen sind Tupel, nie `str` (ein String würde zeichenweise als Zeilen gelesen; Renderer lehnen ihn ab).
- **Dokument-DTO:** `TopicUnitsPdfDocument` (`document_title`, `export_date_text`, `course_line`, `sequence_topic`, `leitkompetenzen`, `rows`, `sequenzziel`) — ohne `headers` (feste Formatbestandteile). Der Kopfblock kommt allein aus `meta_rows()` (Labels und Auswahl, Stand 2026-11-29): Thema und Leitkompetenzen immer (leer → medienspezifisch „nicht gesetzt“), das Sequenzziel nur, wenn gesetzt (mit „Die SuS können “ wie das Stundenziel); ein leeres Sequenzziel entfällt ohne Hinweis. Markdown- und PDF-Renderer setzen nur noch Label und Zeilen.
- **Markdown:** `infrastructure/export/markdown_text.py` für Markdown-Export **und** generierte Sequenzdatei-Tabelle. HTML-neutral (`&<>` als Entities), Inline-Markdown bewusst wirksam (Wiki-Links klickbar), Backslash verdoppelt, in Zellen danach `|` → `\|` (Wiki-Alias → `[[a\|b]]`), erst dann Zeilen mit `<br>` verbinden. Metawerte stehen hinter festen Labels und nutzen kein `\|`-Escape.
- **PDF:** `topic_units_pdf_renderer.py` nach Ref-Vorlage; Tabelle mit `minRowHeights` (68 pt), `splitInRow=1` (auch eine einzelne überlange Zeile wird geteilt), `repeatRows=1`; jeder Benutzerwert (Zellzeilen, Leitkompetenzen, Thema) läuft über `pdf_text` = `wiki_links.unwrap_wiki_links` (im PDF nicht klickbar, also nur der sichtbare Text), dann XML-escaped, dann `<br/>`. Spaltenanteile `(0.10, 0.27, 0.21, 0.25, 0.17)`, wobei die Datumsspalte auf die gemessene Breite von „Mo 00.00.0000“ wächst, falls 10 % nicht reichen (§35), und der Rest im festgelegten Verhältnis geteilt wird.
- **Gemeinsame Quelle aller Sequenzexporte (seit 2026-11-30):** `core/usecases/sequence_export_source.load_sequence_export` ist die einzige Stelle für Termin → Typprüfung (`EXPORTABLE_LESSON_TYPES`) → Sequenz (`min_members=1`) → `build_export_rows` → `export_row_cells` → Sequenzdatei-Sync. Ergebnis `SequenceExportSource` (`oberthema`, `rows`, `table_rows`, `sync_result`). Sequenzplan und Lernstrecke bauen ihr Dokument nur daraus.
- **Lernstrecke (seit 2026-11-30):**
  - Der Export ist ein Schülerblatt und nur als PDF verfügbar.
  - `core/usecases/export_learning_path_usecase.py`: `LearningPathDocument` (`sequence_topic`, `goal`, `goal_competencies`, `stations`), `LearningPathStation` (`date_text` `TT.MM.JJ` über `short_date_text`, `topic`, `goal`, `competencies`). Material gibt es bewusst nicht.
  - Satzformen über `learner_goal_cell`/`learner_competencies`, also `with_sentence_prefix(..., replaces=(GOAL_SENTENCE_PREFIX,))` bzw. `competency_sentences(..., LEARNER_COMPETENCY_PREFIX, replaces=(COMPETENCY_SENTENCE_PREFIX,))`. Aus „Die SuS können“ wird „Ihr könnt“, aus „Die SuS“ wird „Wir“. Die Kompetenzen stehen in 3. Person Plural, deshalb passt die Verbform.
  - Das Sequenzziel ist Pflicht. `prepare` löst sonst `MissingSequenceGoalError` (`RuntimeError`) aus. Weil `prepare` und `render` getrennt sind, meldet die GUI das vor dem Speichern-Dialog.
  - `infrastructure/export/learning_path_pdf_renderer.py`: A4 hoch, Canvas-Zeichnung, Benutzertext über `cell_markup`.
  - Kopf und Stationen sind derselbe Textblock (`_block_styles`, `_block_paragraphs`), der Zielkasten nur in `HEADER_SCALE`. Thema fett, Ziel mit `GOAL_SYMBOL` ◎, jede Kompetenz ein eigener Absatz mit `COMPETENCY_SYMBOL` ◆ in Grau, aber so groß wie das Ziel. Unterschieden wird über Schnitt und Symbol, nicht über abnehmende Größe (Entscheidung der Nutzerin 2026-11-30 nach Probebildern).
  - `station_tops` (rein) verteilt die Stationen gleichmäßig, solange jede in ihren Abschnitt passt, sonst nach Textmenge. Danach verkleinert `FONT_SCALES` die Schrift. **GRENZE:** Passt es auch mit der kleinsten Stufe nicht, kommt `RuntimeError` statt eines Seitenumbruchs.

## 35) PDF-Schrift (verbindlich)

- Alle reportlab-Renderer (`topic_units_pdf_renderer`, `expected_horizon_pdf_renderer`, `achievements_report_pdf_renderer`) verwenden ausschließlich die Schriftnamen aus `infrastructure/export/pdf_fonts.py::register_pdf_fonts()` (DejaVu Sans, vier Schnitte, als Familie registriert für `<b>`/`<i>`). Kein `"Helvetica…"`-Literal in Renderern; zusätzlich `initialFontName` am DocTemplate und `FONTNAME` in jeder `TableStyle`, sonst setzt reportlab Helvetica als Canvas-/Zellen-Standard.
- Schriftdateien liegen versioniert unter `kursplaner/resources/fonts/` (kein Bundler — die App läuft aus dem Checkout); Herkunft, Version 2.37, SHA-256 und Lizenz in `SOURCE.md`, geprüft von `tests/test_pdf_fonts.py`. Fehlt eine Datei: `RuntimeError`, kein stiller Rückfall auf Helvetica.
- Breitenabhängige Layoutregeln werden mit der echten Schrift gemessen (`pdfmetrics.stringWidth`), nicht über auf eine Schrift geeichte Faktoren (Beispiel: KH-Datumsspalte).
- Tests: Jeder Renderer hat Smoke-/Regressionstests über `tests/pdf_assertions.py::assert_valid_pdf` (pypdf, Dev-Abhängigkeit): gültiges PDF, Seitenzahl, extrahierbarer Text inkl. Unicode-Probe, Sentinel-Tokens (nichts abgeschnitten), DejaVu eingebettet, keine Helvetica. `Times-Roman` darf als bloße Ressource vorkommen (reportlab-`Drawing`s der Smiley-Symbole).

## 34) Datenmodell `Leitkompetenzen` (verbindlich, Hard Cut)

- **Einziger Vertrag:** Sequenzdateien tragen `Leitkompetenzen` als YAML-Liste (Pflichtfeld in `SEQUENCE_PLAN_SCHEMA`, darf leer sein; leer = Key ohne Wert, weil der Projektparser `[]` als Text liest). Im Code ausschließlich `leitkompetenzen: tuple[str, ...]` (Port `SequencePlanRepository.read/write_goal_and_focus_competencies`, `TopicSequencePlanView`, `SequenceExportSyncResult`, `UpdateSequenceGoalFieldResult`, Export-DTOs). Key-Konstante: `sequence_planning.SEQUENCE_YAML_FOCUS_COMPETENCIES_KEY`.
- **Kein Legacy-Pfad:** Der alte Einzelwert `Leitkompetenz` wird zur Laufzeit weder gelesen noch normalisiert; eine Datei ohne `Leitkompetenzen` scheitert an der regulären Schema-Prüfung, ein Skalar oder ungültiger Eintrag an `raise_on_violation(allow_scalar=False)` (§33). Die GUI zeigt den Fehler in `_sync_topic_sequence_plans` als Dialog (je Meldung einmal) und arbeitet ohne Sequenz-Views weiter — reine Fehlerdarstellung, kein Kompatibilitätsmodus.
- **Upgrade (abgeschlossen 2026-10-06):** Der Bestand wurde einmalig mit `tools/migrate_sequence_focus_competencies.py` migriert; Tool und Test sind danach entfernt (Git-Historie, Commit `8df8f2f`). Im aktiven Code kennt nichts mehr den alten Key.
- **Grid-Darstellung:** `TopicSequencePlanView.field_text(field_key)` ist die einzige Stelle, die beide Sequenz-Zielfelder als Zelltext liefert (Rendering, Mount-Reconciliation, Dirty-Check). `UpdateSequenceGoalFieldUseCase` erhält den rohen Zelltext und parst `Leitkompetenzen` mit `parse_list_cell`.
- **Abschluss-Check (alter Vertrag):** `rg "^\s*Leitkompetenz\s*:|[\"']Leitkompetenz[\"']"` und `rg -w "leitkompetenz|_FOCUS_COMPETENCY_KEY|read_goal_and_focus_competency|write_goal_and_focus_competency"` über `kursplaner/`, `tests/`, `tools/`, README und dieses Dokument. Erlaubte Treffer: `tests/test_sequence_focus_competencies.py` (beweist die Ablehnung des Altkeys), der Upgrade-Abschnitt in README/CHANGELOG und historische CHANGELOG-/DEVELOPMENT_LOG-Einträge.

## 37) Mini-ADR: Sequenzleiter (verbindlich)

**Betroffene Module:** `core/domain/sequence_ladder.py` (Modell + Regeln), `sequence_ladder_ops.py` (Operationen), `sequence_ladder_homes.py` (Speicherorte, Zusammensetzen/Zurückverteilen), `sequence_ladder_entries.py` (Eintrag ↔ Baustein), `sequence_ladder_codec.py` (Format der Ablage), `sequence_ladder_import.py` (Kompetenznetz → Bausteine); `core/domain/markdown_body_sections.py` (Body-Abschnitte mit byte-genauem Frontmatter) + `infrastructure/repositories/markdown_section_files.py` (Dateizugriff dazu); Ports `SequencePlanRepository` (`read/write_ladder_ablage`) und `LessonRepository` (`read/write_lesson_section`); Use Cases `sequence_ladder_source.py` (gemeinsame Lesequelle), `load_sequence_ladder_usecase.py`, `edit_sequence_ladder_usecase.py`, `LessonEditUseCase.set_lesson_fields`; `TrackedWriteUseCase.run_tracked_file_action` (mit Rollback); GUI `adapters/gui/sequence_ladder_*.py` auf dem bw-gui-Widget `CardBoard`.

**Regelbezug:** §4/§15 (jede Schreibaktion genau ein Use Case und genau ein Undo-Eintrag), §25 (GUI ohne Dateizugriff und Fachentscheidung), §27 (eine Format-/Parse-Stelle), §28 (300 Zeilen), §34 (Sequenzdatei-Vertrag).

**Schnitt (Stand 2026-11-04):** Die Leiter ist eine **Sicht auf die Einheiten** – jede Information hat genau einen Speicherort, es gibt keine Kopie, die synchron gehalten werden müsste. Grid-Edits, Undo und Leiter sehen dadurch immer dasselbe. Welche Sprosse wo lebt, legt allein `sequence_ladder_homes` fest (`ladder_homes` aus den Terminen der Sequenz):

| Sprosse | Zuhause | links | rechts | Material | Ideen |
|---|---|---|---|---|---|
| Termin mit Unterricht-Einheit | `UnitHome` | `Stundenziel` + `Teilziele` | `Kompetenzen` | `Material` | `## Ideen` im Body der Einheit (auch `.ebw`) |
| LZK / Hospitation / Ausfall / Termin ohne eigene Unterricht-Einheit | `MarkerHome` | gesperrt | gesperrt | gesperrt | gesperrt |
| jenseits der Termine („??“) | `AblageHome` | Sequenzdatei | Sequenzdatei | Sequenzdatei | Sequenzdatei |
| Kopfzeile (`HEAD_RUNG`, Stand 2026-12-01) | `SequenceHeadContent` | `Sequenzziel` (Frontmatter der Sequenzdatei) | `Leitkompetenzen` | gesperrt | gesperrt |

**Kopfzeile (Wunsch der Nutzerin 2026-11-29):** Über allen Sprossen zeigt und bearbeitet die Leiter Sequenzziel und Leitkompetenzen – dieselben Frontmatter-Felder wie die Grid-Spannzellen, keine Kopie. Sie ist eine feste Sprosse im selben Modell, damit alle Gesten, Undo und Board-Logik ohne zweiten Codepfad gelten: `HEAD_RUNG` (= −1, nie in `rungs`) + `SequenceLadder.head`; `rung()`/`with_rung()` lösen den Index auf, `indexed_rungs()` bezieht den Kopf in `conflict`/`duplicate_groups` ein. Regeln (nur in `sequence_ladder`/`sequence_ladder_ops`): eigener Eindeutigkeitsbereich je Seite (`uniqueness_scope`), links höchstens ein Baustein (`_require_single_goal`), Material/Ideen gesperrt (`side_locked` mit `HEAD_SIDES` – einzige Sperrregel je Zelle, auch für den Controller-Hinweis), kein Verschieben zwischen Kopf und Sprossen (`HEAD_MOVE_MESSAGE`; Strg+↑/↓ bleibt in der Zelle; kopieren geht), der Netz-Import erreicht den Kopf nie. Speicherort: `head_entries`/`head_with_entries` (einzige Feld-Zuordnung), `compose_ladder(…, head)` sperrt einen nicht lesbaren (`SequenceLadderSource.read_head` → `None`) oder mehrzeiligen Kopf mit Hinweis, `split_ladder(…, head)` liefert `LadderSplit.head` nur bei Änderung (unveränderte Einträge behalten ihren gespeicherten Text); `ladder_writes(new_head=…)` schreibt über `write_goal_and_focus_competencies` im selben Undo-Schritt. Board: Zeile `HEAD_ROW_KEY` zuoberst (`head_row`), Ideen-Spalte über bw-gui `BoardRow.locked_lanes` gesperrt, Sequenzziel `EMPHASIS`, Leitkompetenzen gleichrangig (`NORMAL`). `plan_partial_refresh.refresh_after_files_written` leitet bei jeder geschriebenen Sequenzdatei des Kurses mit leerer Zeilenmenge neu ab (Sequenz-Sync liest die Felder neu → Grid-Spannzellen stimmen; keine Einheit wird neu gelesen) – vorher blieb das Grid bei reinen Sequenzdatei-Schreibvorgängen bewusst unangetastet.

Die Terminart kommt aus der einen Regel `DayColumn.lesson_type()`/`lesson_kind()` (`rung_kind` übersetzt sie nur). Verweisen zwei Termine auf dieselbe Datei, ist nur der erste ihr Zuhause. **Positionsregeln** (nur `goals_from_left` und `focus_from_right`): der oberste linke Baustein einer Einheit ist ihr `Stundenziel`, die übrigen sind `Teilziele`; wird das Stundenziel gelöscht oder verschoben, rückt der nächste nach. Rechts gilt dasselbe innerhalb des einen Listenfelds `Kompetenzen` (Stand 2026-11-29, Wunsch der Nutzerin): der oberste Eintrag ist die **vorrangig geförderte Kompetenz**, die übrigen sind weitere geförderte Kompetenzen – kein eigenes YAML-Feld, die Reihenfolge trägt die Bedeutung. Welche Seiten einen solchen Kopfbaustein haben, steht allein in `SideRules.lead_noun` (`SIDE_RULES`; Material: keiner); das Board hebt ihn in Unterrichts-Sprossen leicht hervor (Ton `EMPHASIS`, `board_mapping._tone`). Der Sequenzplan exportiert je Einheit nur die Kopfbausteine: `Stundenziel` und `TopicUnitExportRow.vorrangige_kompetenz` (`build_export_rows` über `focus_from_right`). Inhalte der Ablage wandern nie automatisch in eine Einheit. Ob ein einzelner Termin Ziele aufnehmen kann, entscheidet nur `term_home(day)` (von `ladder_homes` und vom Zuordnen genutzt); den Sperrgrund nennt `locked_reason(kind)` für `locked_message`.

**Ablage-Sprosse zuordnen (ausdrücklicher Weg aus der Ablage):** Der Knopf „→ Einheit“ (bw-gui `BoardRow.action`, nur an gefüllten „??“-Sprossen) startet `adapters/gui/sequence_ladder_assign_flow.AssignRungFlow`: Zielzeile wählen – **chronologische** Liste vom ersten Termin bis `FOLLOWING_ROWS` nach dem letzten (`AssignAblageRungUseCase.targets`); aufeinanderfolgende eigene Termine als **eine** ausgegraute Zeile, LZK/Hospitation/Ausfall ausgegraut mit Grund, der Vorschlag (erste wählbare Zeile nach dem letzten Termin) an seiner Stelle hervorgehoben (bw-gui `ChoiceOption(enabled=, emphasized=)` über `ChoiceItem`/`TkLadderDialogs`); Beschriftung über `term_label`/`rung_info` – dann `check` → Fehler zeigen bzw. Verschieben/Überschreiben bestätigen lassen → `execute`. Die Zielart entscheidet nur `target_kind` (`core/domain/sequence_ladder_assign.py`): `MEMBER`/`BLOCKED` nicht wählbar; `FREE` (leere Nutzlast, §40) → Unterrichtsdatei anlegen; `OCCUPIED` (andere Sequenz, geplantes Thema, …) → einfügen, ab dort rückt alles einen Termin nach hinten (`PlanCommandsUseCase.plan_shift`/`shift_existing_lessons_forward`, LZKs bleiben), Rückfrage mit der Zahl verschobener Einheiten; `LOOSE_UNIT` (Unterricht ohne Oberthema) → Wahl „Einfügen“ oder „In diese Einheit übernehmen“. Die Einheit bekommt das Oberthema der Sequenz und gehört damit zu ihr, egal wo sie steht (§30 „Sequenz = alle Läufe eines Oberthemas“). Beim Übernehmen: eine Kompetenz-Seite (Ziele bzw. Kompetenzen) wird nur ersetzt, wenn die Sprosse dort Bausteine hat, Material (ohne Doppelte nach `collision_keys`) und Ideen werden angehängt, das Oberthema wird das der Sequenz; `overwrite_warnings` nennt genau das Überschriebene. Geschrieben wird in **einem** `run_tracked_file_action`: der Pfad einer neuen Einheit wird vorab über `LessonRepository.new_lesson_path` vergeben und mit erfasst (`create_linked_lesson_file(lesson_path=…)`), damit Undo und Rollback sie wieder entfernen; die Schreibschritte kommen aus `sequence_ladder_writes.ladder_writes` (dieselbe Funktion wie beim Bearbeiten), die Ablage verliert die Sprosse (`SequenceLadder.without_rung`). Steht die Plan-Datei unter den geschriebenen Dateien, leitet `plan_partial_refresh` alle Tagesspalten aus der Tabelle im Speicher neu ab (weiterhin ohne Kursliste, Ladedialog und Widget-Neuaufbau).

**Lesen und Schreiben:** `SequenceLadderSource` liest Einheiten (über das Lesson-Repository, dessen Cache die Datei-Signatur prüft) und Ablage frisch und setzt die Leiter mit `compose_ladder` zusammen – für Laden und Bearbeiten derselbe Weg. `EditSequenceLadderUseCase`: lesen → `apply_ladder_operation` → `split_ladder` → nur geänderte Teile schreiben (`LessonEditUseCase.set_lesson_fields` für die vier Felder `Stundenziel`/`Teilziele`/`Kompetenzen`/`Material`, `write_lesson_section` für `## Ideen`, `write_ladder_ablage`), alles in **einem** `run_tracked_file_action`: ein Undo-Eintrag setzt alle Dateien zurück; wirft ein Schreibvorgang, setzt `HistoryUseCase.run_tracked_action(rollback_on_error=True)` alle erfassten Dateien byte-genau zurück (nie ein Teilstand). `split_ladder` vergleicht je Einheit und Teil (links, rechts, Material, Ideen): unveränderte Teile bleiben wörtlich, wie gespeichert, und unveränderte Bausteine behalten ihren gespeicherten Eintragstext. Die Feldnamen stehen nur in `unit_content_from_yaml`/`unit_ladder_fields`; welches Feld zu welcher Seite gehört, nur in `unit_entries`/`unit_with_entries`. Nicht darstellbare Einheiten (nicht lesbar, mehrzeiliger Eintrag) sperren ihre Sprosse mit Hinweis und werden nie umgedeutet oder geschrieben. Nach jedem Schreibvorgang aktualisiert das Hauptfenster **gezielt** (`adapters/gui/plan_partial_refresh.refresh_after_files_written` mit `EditSequenceLadderResult.written`): nur die Zeilen der geschriebenen Einheiten (`LoadPlanDetailUseCase.rows_linking`, dieselbe Vergleichsregel wie der inkrementelle Neuaufbau) über `collect_day_columns(rows)`, dann `refresh_grid_content` ohne Widget-Neuaufbau; der Sequenz-Sync darin lädt die Leiter genau einmal. Kein Strg+R-Neuladen mehr pro Leiter-Aktion (früher: alle Kurspläne zweimal geparst, Ladedialog, `_rebuild_grid`). Undo/Redo bleiben beim vollständigen `refresh_after_file_write`.

**Eintrag ↔ Baustein:** `sequence_ladder_entries` ist die einzige Übersetzung, für Einheiten und Ablage gleich und seitenbewusst (`block_from_entry(entry, side)`): auf einer Netz-Seite (Inhalt/Prozess) ist genau ein Wiki-Link mit Alias `[[ID|Titel]]` ein Netz-Baustein (`wiki_links.whole_wiki_link`), alles andere ein eigener Baustein mit dem Eintrag als Text (auch `[[Notiz]]` bleibt so erhalten). Material ist immer ein eigener Baustein – `[[Material/AB.pdf|AB 1]]` wird nie zur Kompetenz; angezeigt wird es mit `block_display_text` (dieselbe Regel `wiki_link_display_text` wie die Material-Zelle im Grid).

**Ablage-Format:** Abschnitt `## Sequenzleiter` der Sequenzdatei (vor `## Export`), gelesen/geschrieben nur von `sequence_ladder_codec.py` über `markdown_section_files`; Ablage-Sprossen zählen ab der ersten Sprosse über dem letzten Termin:

```markdown
## Sequenzleiter

- Ablage 1
  - Inhalt: Eigener Baustein
  - Inhalt: [[Mat-RF-14|Titel der Kompetenz]]
  - Prozess: [[Mat-DA-2|Titel der Kompetenz]]
  - Material: [[Material/AB Brüche.pdf|AB 1]]
  - Idee: eine Zeile des Ideenfelds
- Ablage 2
```

Die Bausteinlabels sind die Werte von `LadderSide`.

Der Parser ist strikt (`LadderFormatError` mit Zeilennummer); bei Fehlern öffnet die Leiter schreibgeschützt, statt Handeingaben zu überschreiben. `is_trivial` prüft den rohen Abschnitt auf Inhalt (ohne zu parsen), damit eine Ablage die Sequenzdatei vor dem automatischen Aufräumen schützt und eine kaputte Ablage den Sync nicht lahmlegt.

**Regeln:** Baustein-Text ist Schlüssel innerhalb seines Eindeutigkeitsbereichs (Vergleich nach Trimmen, ohne Groß-/Kleinschreibung; einzeilig; Listenvertrag `list_entry_violation`; eigene Bausteine auf Netz-Seiten beginnen nicht mit `[[`). Der Bereich steht allein in `sequence_ladder.uniqueness_scope` (aus `SIDE_RULES`): links (Lernziele) die ganze Spalte – ein Lernziel wird einmal erreicht, es gibt es nur einmal (Nutzerentscheidung 2026-11-04, ohne Ausnahme) –, rechts (vorrangig geförderte Kompetenzen) und beim Material nur die Sprosse. Wann zwei Bausteine kollidieren (nur der Text, bei Netz-Bausteinen also der Alias – seit 2026-11-21 nicht mehr die Kompetenz-ID), steht allein in `collision_keys`; ihn nutzen `conflict`, `duplicate_groups` und das Zusammensetzen. Beim Verschieben wird nur bei Wechsel des Eindeutigkeitsbereichs geprüft, damit **Altbestand-Doppelungen** (`duplicate_groups`; Ton `WARNING` und Banner-Hinweis) verschieb-, umbenenn- und löschbar bleiben – neue entstehen nie, Einheiten werden nie automatisch geändert. **Gesperrte Sprossen** (`SequenceLadder.locked_rungs`, abgeleitet, nie gespeichert) nehmen keine Bausteine und keine Ideen auf; Strg+↑/↓ und der Netz-Import (erste offene Sprosse über der höchsten belegten) überspringen sie. Ein Baustein wird über `BlockRef` (Sprosse, Spalte, Text) angesprochen; Board-Kartenschlüssel kodieren ihn (`card_key`/`block_ref`). Netz-Bausteine (Text = bearbeitbarer Alias, Code = Kompetenz-ID) sind umbenennbar, siehe „Netz-Bausteine: Alias und Original“. Kein Baustein wechselt die Spalte. Termin-Labels kommen aus allen Planzeilen zwischen erstem und letztem Mitglied jedes Laufs derselben Datei (inkl. Ausfall), jenseits davon `??`. Operationen referenzieren Bausteine per `BlockRef`, nie per Index, und melden den neuen Verweis eines angelegten/bewegten Bausteins als `focus`.

**Seiten und Material (Stand 2026-11-09):** Jede Sprosse hat drei Bausteinseiten (`LadderSide.INHALT`/`PROZESS`/`MATERIAL`); was eine Seite ausmacht, steht allein in der Regeltabelle `sequence_ladder.SIDE_RULES` (Feld der `LadderRung`, Eindeutigkeit je Spalte oder je Sprosse, Netz-Bausteine erlaubt, Nomen für Meldungen). `uniqueness_scope`, `conflict_message`, `block_text_error` (`[[`-Verbot nur auf Netz-Seiten), `view_hints` und die Eintrags-Übersetzung lesen nur sie; `COMPETENCE_SIDES` (Inhalt, Prozess) sind Ziel von Netz-Import, `has_both_sides` und der Spaltenwahl. Material ist je Sprosse eindeutig und nimmt an allen Operationen teil (Verschieben, Strg+↑/↓ über Sprossengrenzen – unterstes Material ↓ wird oberstes der Sprosse darunter –, Drag & Drop, Kopieren, Umbenennen, Löschen); im Board liegt es als Karten über dem Ideenfeld (bw-gui `LaneKind.CARDS_TEXT`, Spalte `LANE_IDEEN` ↔ `MATERIAL`). **„+ “-Zeilen:** `SetIdeas` trennt mit `sequence_ladder_ops.split_material_lines` (einzige Stelle der Regel) die führenden Zeilen ab, die – nach optionalem Leerraum – mit `+ ` beginnen; jede wird ein Material-Baustein unten im Stapel (direkt über den Ideen). Eine Zeile, die `block_text_error` verletzt (z. B. schon vorhanden), bleibt wörtlich im Ideenfeld und erzeugt einen Hinweis. Ein Undo-Schritt („Ideen/Material bearbeiten“).

**Netz-Bausteine: Alias und Original (Stand 2026-11-21, Wunsch der Nutzerin):** Gespeichert wird weiter `[[ID|Alias]]` (keine Migration). Der Alias ist frei bearbeitbar (`RenameBlock` behält die ID; `AddBlock(kompetenz_id=…)` für eingefügte Kopien, auf Material nur der Text); beide normalisieren über `_new_block` → `network_block_text` wie der Import. Die Bearbeitungsregeln stehen allein in `sequence_ladder_alias`: `resolve_alias` (leere Eingabe = Original), `alias_problem` (Prüfung über `block_text_error`; nur bei leerer Eingabe und schon vorhandenem Original ein freier Vorschlag „Originaltitel (Kopie)“/„(Kopie 2)“ …, Konstante `COPY_SUFFIX`), `shows_original` (Alias ≠ Original, exakter Vergleich). Der Controller übersetzt `AliasProblem` in bw-gui `TextRejection` (Vorschlag ersetzt den Feldtext). **Original = SSOT Netz:** keine eigene Titel-Tabelle; `LoadKompetenzGraphUseCase.last_snapshot` ist der Puffer, `CompetenceOriginalsBuffer` (Port `CompetenceOriginals` im Lade-Use-Case) schlägt dort normalisiert nach, `SequenceLadderView.originals` trägt die Originale der IDs der Leiter, `board_rows` setzt `BoardCard.note` (bw-gui: gedämpfter Text unter gestricheltem Trenner). Geladen wird nur beim ersten Einblenden der Leiter einer Sitzung (`SequenceLadderHost.on_shown` → `ensure_loaded`) und – ohnehin – bei jedem Öffnen/Neuaufbau des Kompetenznetzes (frischt den Puffer auf); gemessen ~0,4 s (warm) bzw. ~0,7 s (erster Ladevorgang im Prozess) für ≈1200 Kompetenzen, Nachschlagen im µs-Bereich – Neuladen nach Bearbeitungen kostet daher nichts. **Zwischenablage:** `LadderClipboard` (ein `CopiedBlock`, siehe „Formulierung je Seite“) gehört dem `SequenceLadderHost` und wird jedem Controller mitgegeben, damit Strg+C/Strg+V über einen Sequenzwechsel hinweg funktioniert (Altfund, behoben mit Freigabe 2026-11-21).

**Formulierung je Seite (Stand 2026-11-25, Wunsch der Nutzerin):**
- **Zwei Formen:** Jede Netz-Kompetenz hat zwei sprachliche Formen (Schema-Invariante 18 im Vault): den Titel in Satzform („stellen Brüche dar“, passt hinter „Die SuS …“) und `titel_infinitiv` („Brüche darstellen“, passt hinter „Die SuS können …“/„Ich kann …“). `KompetenzNode.title_infinitive` liest das Feld; der Rückfall auf den Titel steht allein in `KompetenzNode.infinitive_title`.
- **Seitenregel:** Welche Form eine Seite trägt, steht allein in `SIDE_RULES` (`SideRules.wording`: INHALT → Infinitiv, PROZESS → Titel, MATERIAL → keine; `network` ist daraus abgeleitet).
- **Einzige Stelle der Regel** ist `core/domain/competence_wording.py`. `CompetenceWording.for_side` liefert das Original einer Seite. `alias_on` legt fest: **Alias = Abweichung vom Original der eigenen Seite**, exakter Vergleich. Auch die Form der anderen Seite ist ein Alias; die Notiz zeigt dann die richtige Form darunter, nichts wird still umgeschrieben. `text_on` liefert den Text auf einer Seite.
- **Nutzer der Regel:**
  - Import (`competence_import_items`)
  - Puffer (`CompetenceOriginalsBuffer.original` liefert die `CompetenceWording`, `SequenceLadderView.originals` ist eine Zuordnung ID → Formulierung)
  - Notiz (`_note` mit Seite, `shows_original(block, wording, side)`)
  - Alias-Reset (`resolve_alias`/`alias_problem` mit `wording` und Seite)
- **Kopieren:** `sequence_ladder_alias.CopiedBlock` überträgt den **Alias-Zustand**, nicht den Seitentext. Ohne Alias erscheint auf der Zielseite deren Form: Lernziel ↔ Kompetenz, auch zwischen Leitern. Ein Alias bleibt wörtlich, auf Material nur der sichtbare Text. `LadderClipboard` hält nur noch einen `CopiedBlock`.
- **Eindeutigkeit:** `kompetenzgraph_title_check` prüft beide Formen pro Fach. Die Diagnose nennt die Form (`DuplicateTitleDiagnostic.form`) und hat dieselbe Ausnahme für Haupt- und Einzelkompetenz. Eine Gruppe ohne eigenes `titel_infinitiv` meldet nur die Titelprüfung.
- **Kein Umbau des Speichermodells:** Es bleibt bei `[[ID|Text]]` als Kopie beim Einfügen (Nutzerentscheidung 2026-11-25). Die verworfene SSOT-Variante „ohne Alias `[[ID]]`“ hätte alle Leser von Einheitsfeldern vom geladenen Netz abhängig gemacht.

**Nicht-Ziele:** keine Übernahme der Leiter bei Umbenennung des Oberthemas; der Alias eines Netz-Bausteins wird nie automatisch an einen geänderten Netztitel angepasst (das Original darunter zeigt den aktuellen Titel, sobald der Puffer neu geladen ist); `Leitkompetenzen` der Sequenzdatei bleiben unabhängig.

**GUI (Stand 2026-11-08):** Die Leiter ist eine **Oberfläche der Detailansicht** neben dem Grid (wie Tisch-/Dokuansicht im Kartograph): `MainWindowUiState.detail_surface` (`detail_surface.DetailSurface`, gemerkt über Kurswechsel/Neuladen) ist die eine Quelle, `main_view_switcher.MainViewSwitcher` der eine Umschaltweg für Kursliste, Grid und Leiter (zwei Plätze über/unter der gemeinsamen Kopfzeile, Pack-Optionen nur in `_SLOT_PACK`). Strg+Shift+L/Menüschalter schalten um, Esc führt über die Leiter-Ebene des `SelectionLayerStack` zurück. Das Intent-Tor `detail_surface.LADDER_SURFACE_INTENTS` (Positivliste, geprüft zuerst in `handle_intent`) macht alle Grid-Aktionen in der Leiter wirkungslos. `SequenceLadderPanel` (eigene Toolbar mit Sequenz-Auswahl aus `sequence_choices`, Kompetenznetz-Import; `WarningBanner`; bw-gui-`CardBoard`, `docs/CARD_BOARD_CONTRACT.md` in bw-gui; `BoardRow.locked`, `BoardCard.tone`) wird einmal von `ScreenBuilder` gebaut; `SequenceLadderHost` bindet die gezeigte Sequenz (`resolve_sequence`: explizit → markierte Spalte → zuletzt gezeigt → erste). Auswahl: die Grid-Spaltenauswahl ist die eine Quelle; beim Einblenden steht der Cursor auf der Sprosse der markierten Spalte (Position aus `sequence_term_days`), jede Cursorbewegung auf eine Termin-Sprosse markiert deren Spalte (`RungInfo.row_index` → `select_row`). `sequence_ladder_board_mapping.py` ist die einzige Übersetzung Leiter ↔ Board (gesperrte Zeilen, Töne, Banner-Texte `view_hints`, Sprossen-Beschriftung `_row_label`: Nummer, `term_label`, darunter `RungInfo.lesson_code` – der Dateistamm der Einheit, nur wenn `lesson_naming.is_random_lesson_stem` ihn als 6-stelligen Code erkennt, `GRENZE:` Altnamen zeigen keinen Code); `drop_move` ist die einzige Übersetzung Einfügelinie → `MoveBlock` (das Board zählt die gezogene Karte in ihrer Zelle mit, `MoveBlock` nicht – Linie unterhalb in derselben Zelle ⇒ Index − 1); `can_drop` und `controller.drop` nutzen sie, `can_drop` fragt die Domain, ob die Operation gelänge, statt Regeln zu wiederholen. `sequence_ladder_controller.py` macht aus jeder Geste genau eine Operation (Hinweise/Rückfragen über das Protocol `LadderDialogs`; Baustein-Namen **ohne Popup** über das Protocol `BlockTextInput.request(target, initial=, validate=, done=)`, umgesetzt von `SequenceLadderPanel` mit bw-gui `CardBoard.edit_card` (umbenennen über der Karte) bzw. `draft_card` (neuer Baustein an `board_slot(slot)`); geprüft wird mit `block_text_error` bzw. bei Netz-Bausteinen mit `alias_problem`, Fehler stehen unter dem Feld), `sequence_ladder_keys.py` ist die einzige Tastentabelle (Board-Scope über `WidgetShortcutBinder`, jeder Handler `HANDLED`; Undo/Redo/Esc über die Hauptfenster-Bindungen). `overview_controller._publish_sequence_plans` ist die einzige Stelle, die `app.topic_sequence_plans` setzt, und damit der eine Aktualisierungskanal der Leiter. Eine offene Grid-Zellbearbeitung ist vor jeder Leiter-Aktion schon gespeichert (Grid-Zellen schreiben bei Fokusverlust fest). Das Kompetenznetz kennt nur das Protocol `CompetenceImportTarget` (`kompetenzgraph_import_bar.py`); die konkreten Ziele liegen im `SequenceLadderHost` und liefern auch den KC-Kontext des Kurses (`kc_context`). Was übernehmbar ist, entscheidet allein `sequence_ladder_import.ladder_import_problem`: inhaltsbezogene Hauptkompetenzen (`kompetenzgraph_ebene.is_hauptkompetenz`) sind gesperrt, prozessbezogene nicht. Die Spalte folgt dem Primärbereich; nur für Kompetenzen mit Inhalts- **und** Prozessbereich (`has_both_sides`, einzige Stelle der Regel) fragt die Übernahme-Leiste einmal nach der Spalte (`mixed_side_ids` → `ask_mixed_side`, Titel aus `board_mapping.side_title`) und reicht sie als `mixed_side` über Ziel → Host → Controller → Use Case an `competence_import_items` durch. Hauptfenster-Kürzel gelten nur für Ereignisse aus dem Hauptfenster (`applies_when` mit bw-gui `event_in_toplevel`); nur blockierende Overlays sperren sie.

**Terminart und Spaltenkopf (Stand 2026-11-07):** Die Rangfolge Ausfall > Hospitation > LZK > YAML-Typ steht allein in `DayColumn.lesson_type()`; `lesson_kind()` liefert den Schlüssel aus `core/domain/lesson_kinds.py` (kleingeschriebener Stundentyp). Zeilenmodus (`infer_day_mode`), Tageslog-Status, Spalten-Shortcut, Spaltenausblendung, Sequenzläufe/-export, PDF-Export, Sequenzleiter (`RungKind`) und Spaltenkopf lesen nur darüber; `MODE_*`, `ColumnVisibilityProjectionUseCase.KIND_*` und `lesson_kind_tints.KIND_*` verweisen auf dieselben Konstanten. Einen Spaltenkopf stylt allein `GridRenderer.apply_header_style` (Auswahl, sonst Terminart-/`next_unit`-Farbe plus UB-/Datumslos-Rahmen); `SelectionController` delegiert dorthin. Zellfarben bleiben eigene Flags, weil „Ausfall“ dort feldabhängig ist (`Vertretungsmaterial`/`Ausfallgrund` ausgenommen).

**Body-Abschnitte und Tabellen (Stand 2026-11-07):** Jeder Body-Abschnitt läuft über `markdown_body_sections` + `markdown_section_files` (Frontmatter byte-genau): `## Ideen`, `## Inhalte`/`## Methodik` (`LessonCommandsUseCase.update/read_lesson_sections`, ersetzen statt anhängen), `## Brainstorming` (Überschrift bleibt bei leerem Inhalt, `remove_when_empty=False`) und die Leiter-Ablage. Gelesen wird zeilenweise mit erhaltenen Einrückungen (`markdown_sections.extract_section_lines`). UB-Dateien: `UbRepository.save_ub_markdown` schreibt Frontmatter plus Body wörtlich; die Body-Struktur (nur `# Reflexion`) steht allein in `ub_markdown_sections` (`new_ub_body`, `parse_reflection`), die Entwicklungslisten `Baustellen`/`Ressourcen` stehen im Frontmatter (`unterrichtsbesuch_policy.ub_development_lists`/`with_ub_development_list`), UB-Stamm und -Pfad in `unterrichtsbesuch_policy.ub_link_stem`/`UbRepository.ub_markdown_path`/`ub_files`. Markdown-Tabellen (Kurstabelle, Sequenzdatei, Sequenz-Export, Kompetenzhorizont) zerlegt und maskiert allein `core/domain/markdown_tables.py` (``|`` ↔ ``\|`` invers, andere Backslashes unverändert). Wiki-Links erkennt allein `core/domain/wiki_links.py` (eine private Regex; öffentlich `first_wiki_link`, `whole_wiki_link`, `first_wiki_link_label`, `unwrap_wiki_links`, `remove_wiki_links`, `replace_first_wiki_link`, `extract_wiki_link_target`, `wiki_link_display_text`); `tests/test_wiki_link_callers.py` meldet jede eigene ``\[\[``-Regex im Paket.

---

## 38) Mini-ADR: Einheitsvorschau und python-markdown (verbindlich)

**Betroffene Module:** `core/usecases/unit_preview_usecase.py` (`LoadUnitPreviewUseCase`, `UnitPreview`), `core/ports/markdown_html.py` (`MarkdownHtmlRendererPort`), `infrastructure/rendering/markdown_html_renderer.py` (`PythonMarkdownHtmlRenderer`, `MARKDOWN_AVAILABLE`).

**Kontext:** Die Einheitsvorschau im Kursgitter (Strg+D) zeigt das Einheitsdokument formatiert. Ein eigener Markdown-Parser wäre eine zweite, schwächere Implementierung (Tabellen, verschachtelte Hervorhebung, Codeblöcke); Blattwerk nutzt bereits python-markdown, bw-gui rendert dessen HTML über `html_to_events`/`render_events_into_text` in einen `Text`.

**Entscheidung:** **python-markdown** (`markdown==3.10.2`, wie Blattwerk) ist optionale Abhängigkeit, importiert **ausschließlich** in `markdown_html_renderer.py` (Guardrail `tests/test_markdown_library_import_guardrail.py`). Use Cases kennen nur den Port; fehlt die Bibliothek, liefert der Port ``None`` und die Vorschau zeigt den Rohtext (kein Deaktivieren, kein Absturz). Erweiterungen wie Blattwerks Hilfe-Doku: `fenced_code`, `tables`, `sane_lists`.

**Lesen ohne neuen Parser:** Frontmatter über `LessonRepository.load_raw_lesson_frontmatter` (Plattenwert, Dateireihenfolge; ein Formfehler zeigt einfach keine Felder), Datei über `LessonFileRepository.read_file_content`, Body über `yaml_registry.body_after_frontmatter`, Wiki-Links als sichtbarer Text über `wiki_links.unwrap_wiki_links` (Feldwerte und Body, vor der HTML-Umwandlung – so bricht ein Alias-``|`` keine Tabelle). `.md` und `.ebw` laufen gleich. Lesefehler landen in `UnitPreview.error`.

**GUI:** `adapters/gui/unit_preview_controller.py` besitzt das Panel (bw-gui `ResizableSideOverlay` + `ZoomableDocText`, Theme-Abbildung `configure_doc_text_theme`) und liegt per `place()` in Spalte `PREVIEW_COLUMN` des Editor-Rahmens, deren `minsize` der Panelbreite folgt: Das Grid wird schmaler statt verdeckt, Scroll- und Sichtbarkeitslogik bleiben unberührt. Auslöser: `MainWindowUiState.add_selection_listener` (jeder Auswahlwechsel, auch an `SelectionController` vorbei) und `overview_controller._publish_sequence_plans` (jede Neuberechnung der Plan-Spalten) – keine weiteren Aufrufstellen. Layout und Platzhaltertexte allein in `unit_preview_events.py`. Strg+D steht in `shortcut_guide.json` mit `allow_when_text_input: true`.

**Nicht-Ziel:** Keine klickbaren Links, keine eingebetteten Bilder, kein Bearbeiten in der Vorschau.

---

## 39) Schreib- und Refresh-Weg des Hauptfensters (verbindlich)

**Betroffene Module:** `adapters/gui/plan_tracked_write.py` (`run_plan_tracked_write`), `adapters/gui/plan_partial_refresh.py` (`refresh_after_write`, `refresh_after_files_written`), `adapters/gui/grid_change_refresh.py` (`GridSnapshot`, `capture_grid_snapshot`, `refresh_grid_changes`), `GridRenderer.update_column_cells`/`row_layout_snapshot`/`remount_sequence_fields`/`next_unit_index`, `SequenceFieldGridRenderer.rerender_cells`.

**Kontext:** Vier Controller trugen je eine Kopie der Tracked-Write-Brücke, drei je eine Kopie von `_refresh_after_write` (voller `build_day_columns`, `refresh_grid_content` über alle Zellen, doppelt gestylte Köpfe, doppeltes `update_action_controls`); die Sequenzleiter hatte einen zweiten, gezielten Refresh-Weg. Strg+←/→ kostete so ~1–4 s.

**Entscheidung:**

- **Tracked Write:** einziger Weg `run_plan_tracked_write(app, uc, …, include_day_index=)`; Controller delegieren einzeilig, eigene Nacharbeit (Registry-Neuaufbau im Aktions-Controller) bleibt beim Aufrufer.
- **Refresh nach Schreibvorgängen:** einziger Kern `_rederive_and_patch` (Snapshot → `_collect_day_columns(changed_rows)` → Auswahl → Diff-Refresh). `changed_rows` übergibt nur, wer die geänderten Tabellenzeilen beweisbar kennt (Spaltentausch: die zwei getauschten Planzeilen, keine Datei geschrieben; Leiter: `rows_linking` der geschriebenen Dateien); sonst `None` = voll einlesen.
- **Diff-Refresh statt Voll-Patch:** Das Grid ist eine reine Funktion aus `day_columns`, Feld-Layouts, Auswahl, `next_unit`-Index und Sequenz-Spannen. `refresh_grid_changes` vergleicht Vorher/Nachher und patcht nur Spalten mit ungleicher `DayColumn` (frozen, vergleichbar) oder geänderter Spalten-/Zellauswahl, Felder mit geändertem `_row_layout` (`update_row_style`), Köpfe der geänderten Spalten plus alte/neue `next_unit`-Spalte. Exakt per Konstruktion, nicht per Aufrufer-Behauptung; geprüft gegen einen vollen Neuaufbau (identische Zellen, Spannen, Köpfe, Zeilenhöhen).
- **Fallbacks:** anderes Spalten-Tupel oder `_grid_structure_matches_state()` falsch → `refresh_grid_content()` (fällt selbst auf Neuaufbau zurück). Sequenz-Spannen geändert → nur `remount_sequence_fields()` (Spann- und Leerzellen über denselben Zellbaustein wie `render()`, Spannen nur im Mount-Fenster); nur wenn die Sequenzfeld-Zeilen ganz entstehen/verschwinden → `_rebuild_grid()`.
- **Kurskennzahlen:** `PlanOverviewQueryUseCase.summarize_plan(lessons_by_row=)` nimmt die kanonisierten Einheitsdaten des offenen Kurses (`DayColumn.yaml`) – nach einem Schreibvorgang kein erneutes Lesen. Ohne sie (Kursliste) genau ein Ladeweg über `lesson_repo` (kanonisiert, wie das Grid); der Lesson-Index ist hier keine Quelle mehr.
- **Undo/Redo:** `refresh_after_history_step(app, entry)` nutzt die Deltas des angewendeten `CommandEntry`. Liegen alle im geöffneten Kurs (Plandatei, verlinkte Einheiten bzw. deren Ordner, Sequenzordner), wird nur die Plandatei neu gelesen (`LoadPlanDetailUseCase.load_table`), geänderte Zeilen = Plan-Zeilen-Diff ∪ `rows_linking(Deltas)`; sonst (Datei außerhalb, geänderte Zeilenzahl/Metadaten, mehrere Schritte ohne bekannte Deltas) `reload_keeping_view`.

**Verboten:** neue Kopien von Collect+Refresh in Controllern; `refresh_grid_content()` als Standard nach Datenänderungen (bleibt für Theme/Modus/Selektions-Restyling).

## 40) Einheiten-Nutzlast: einziger Weg, eine Einheit in eine andere Zeile zu bewegen (verbindlich)

**Betroffene Module:** `core/domain/plan_row_payload.py` (`RowPayload`, `PayloadColumns`, `swap_payloads`, `shift_moves`, `apply_moves`, `pull_moves`, `apply_pull`), `PlanCommandsUseCase.shift_existing_lessons_forward`/`plan_shift`/`pull_following_lessons`/`plan_pull`/`is_pinned_row`/`swap_contents`, `lesson_yaml_policy.is_pinned_lesson`, Schulausfall Anwenden/Rücknahme.

**Kontext:** Verschieben und Spaltentausch bewegten nur `Inhalt`; die Zelle `Thema/Ausfall` (`[[Gruppe Oberthema]]`, `LZK [[…]]`, `HO …`, Oberthema einer noch nicht angelegten Einheit) blieb stehen und gehörte danach zur Nachbarzeile. LZKs wurden mitgeschoben.

**Entscheidung:**

- Eine Planzeile = **Termin** (Datum, Ausfall-/Ferien-Marker – bleibt) + **Nutzlast** (Link + Thema-Zelle, sofern dort kein Termin-Marker steht – wandert).
- Wer eine Einheit bewegt, liest/schreibt nur `RowPayload` über `PayloadColumns`. Invarianten: Link und Thema wandern gemeinsam; `write` überschreibt nie einen Termin-Marker, `read` nimmt ihn nie mit; einen Marker entfernt nur `clear_slot_marker` (bewusst, z. B. Rücknahme eines Ausfalls).
- Verschieben „ab Zeile X um einen Termin nach hinten“ plant ausschließlich `shift_moves` (Ausfall/Ferien und feste Zeilen übersprungen, Ziel = erster Termin mit leerer Nutzlast). Gibt es bis zum Tabellenende keinen, ist das Ziel ein neuer datumsloser Termin (Index `len(rows)`), den `apply_moves` anhängt (Entscheidung der Nutzerin 2026-12-06, gilt für alle Verschiebewege). `None` nur noch, wenn die Startzeile ein Ausfall ist (`SHIFT_FROM_CANCEL_ERROR`). Vorschau-Texte und Ausführung nutzen dieselbe Planung (`PlanCommandsUseCase.plan_shift`).
- Nachrücken „die Einheiten nach Zeile X rücken einen Termin vor“ plant ausschließlich `pull_moves` (gleiche Slot-Regel `_movable_slots`, endet an der nächsten Lücke); `PlanCommandsUseCase.pull_following_lessons` führt aus und entfernt leer gewordene datumslose Zeilen.
- **Feste Termine bei jeder automatischen Verschiebung: terminfeste Einheiten** (`lesson_yaml_policy.is_pinned_lesson`: LZK, Ausfall, Einheiten mit Unterrichtsbesuch; Hospitationen sind beweglich). `PlanCommandsUseCase.is_pinned_row` wendet sie an; Fehler-Einheiten gelten als fest (nicht ladbare Datei und Link ohne Datei, `wiki_links.has_wiki_link_syntax`). Die ausdrücklich gewählte Startzeile rückt auch als feste Einheit. Dialoge nennen die Regel nur über `PINNED_UNITS_HINT`.
- Wandert eine Einheit mit Unterrichtsbesuch auf einen anderen Termin (Spaltentausch, Ausfall-Verschiebung) oder bekommt einen neuen Dateinamen (Umbenennen), passt ausschließlich `core/usecases/ub_redating.redate_ub_of_unit` UB-Dateiname, beide Verweise und die UB-Übersicht an; `ub_files_of_unit` liefert den Vorher-Stand für Undo. Datumslose Zielzeilen behalten den UB-Dateinamen.
- **Ausfall** (`ConvertToAusfallUseCase`, `AusfallUnit`): `SHIFT` verschiebt ab dem Ausfalltermin über `plan_shift`/`apply_moves`; die Einheit des Termins wandert auch, wenn sie terminfest ist, und bekommt dann eine automatische Warnung (`shifted_warning_text`, `UnitWarningsUseCase.add`) plus UB-Umdatierung. `KEEP` lässt die Einheitsdatei unverändert (keine Umwandlung in `Stundentyp: Ausfall` mehr; Ausfall nur über den Marker), `DELETE` entfernt Link und Datei innerhalb der Schreibaktion. Undo: `paths_before` + `ConvertToAusfallResult.written`.
- Die Stundenplanänderung baut Zeilen aus `DraftSlot` neu und kopiert nicht von Zeile zu Zeile; sie ist kein Verschiebeweg im Sinne dieses Abschnitts.

**Verboten:** direkte Zellzuweisungen `rows[i][idx_inhalt] = rows[j][idx_inhalt]` (oder für `Thema/Ausfall`) zum Bewegen einer Einheit.

## 41) Sequenz-Link der Plantabelle: abgeleitet, eine Abgleichstelle beim Kursladen (verbindlich)

**Betroffene Module:** `core/usecases/reconcile_plan_topic_links_usecase.py` (`ReconcilePlanTopicLinksUseCase`), `overview_controller.load_selected_table`, `plan_table_file_repository.sync_thema_ausfall_to_plan_row`.

**Kontext:** Bei angelegten Einheiten spiegelt die Zelle `Thema/Ausfall` das YAML-`Oberthema` als `[[Gruppe Oberthema]]` bzw. `LZK [[…]]` (Rückverweis der Plandatei auf die Sequenznotiz in Obsidian). Geschrieben wurde der Spiegel nur von „Stunde planen“; Sequenzleiter (Sprosse zuordnen, `set_lesson_oberthemen`), Oberthema-Zelle einer angelegten Einheit und Bearbeitungen in Obsidian ließen ihn veralten. Die Anzeige stimmte trotzdem, weil der Kursplaner die Sequenzzugehörigkeit aus dem YAML liest.

**Entscheidung:**

- Die eine Quelle der Sequenzzugehörigkeit einer angelegten Einheit ist ihr YAML-`Oberthema`. Die Zelle ist bei solchen Zeilen ein **abgeleiteter Wert**; nur bei Zeilen ohne Einheitendatei ist sie selbst die Quelle (Oberthema-Fallback, `extract_plan_oberthema`).
- Abgeglichen wird an **genau einer Stelle**: beim Kursladen, nach der Oberthema-Migration (`ReconcilePlanTopicLinksUseCase.execute(table, day_columns)`; bei Änderungen lädt `load_selected_table` neu). Statt jeden Schreibweg zu verpflichten, deckt das auch Obsidian-Bearbeitungen und künftige Wege ab. `LoadPlanDetailUseCase` bleibt schreibfrei.
- Die Ableitungsregel ist ausschließlich `sync_thema_ausfall_to_plan_row` (Ausfall-Einheiten und ungültige Oberthemen bleiben unverändert).
- Überschrieben werden nur Zellen, die leer sind oder genau einen Sequenz-Link tragen (`is_derived_cell`). Ausfall-/Ferien-Marker, Alt-Marker `HO …` und freier Text bleiben stehen.
- Gespeichert wird nur bei mindestens einer Änderung; ein stimmiger Kurs bleibt byte-genau.

**Verboten:** eigene Kopien der Ableitung `Oberthema → [[Gruppe Oberthema]]`; Schreiben im Ladepfad `LoadPlanDetailUseCase`.

## 42) Fehler und Warnungen je Einheit (verbindlich)

**Betroffene Module:** `core/domain/unit_status.py`, `core/domain/frontmatter_entry.py`, `core/usecases/unit_load.py`, `core/usecases/sync_unit_errors_usecase.py`, `core/usecases/repair_lesson_yaml_frontmatter_usecase.py`, `infrastructure/repositories/lesson_repository.py` (`load_lesson_outcome`, `sync_unit_error`, `LOAD_ERRORS`), `adapters/gui/unit_status_controller.py`.

**Kontext (Wunsch der Nutzerin 2026-12-06):** Eine einzige nicht ladbare Einheit brach das Laden des ganzen Plans ab. Fehlerhafte Pläne sollen trotzdem angezeigt werden; die Einheit trägt ihre aktuelle Fehlerbeschreibung im YAML-Key `fehler`. Warnungen (`warnung`) sind die schwächere Stufe.

**Entscheidung:**

- **Tolerantes Laden:** `LessonRepository.load_lesson_outcome` ist die einzige Stelle, die entscheidet, welche Ausnahmen eine Einheit „nicht ladbar“ machen (`LOAD_ERRORS`). `unit_load.load_unit` macht daraus `UnitLoadIssue` (einzeilige Meldung über `single_line_error_text`, Rohtext, `repairable`). `LoadPlanDetailUseCase` legt sie in `DayColumn.load_issue` ab und bleibt **schreibfrei**. Batch-Lader (`load_lessons_for_rows`), UB-Abgleich und Oberthema-Migration überspringen Fehler-Einheiten.
- **Zustand:** `DayColumn.status` (`cached_property`) ist die einzige Ableitung von Fehler/Warnung (`derive_unit_status`, Fehler vor Warnung). Fehler = `load_issue` oder Link ohne Datei („Datei nicht gefunden“). Warnungen stehen nur im YAML (`lesson_list_entries(yaml, UNIT_WARNING_KEY)`), kein zweites Feld.
- **`fehler` in der Datei:** Abgleich als eigener Schritt beim Kursladen (`SyncUnitErrorsUseCase`, wie §41), danach lädt `load_selected_table` bei Änderungen neu. Geschrieben wird nur die eine Zeile (`frontmatter_entry.set_frontmatter_scalar`), nur bei Änderung, nie in einen nicht geschlossenen Kopf; höchstens zwei Runden je Datei (ein neuer Kopf nur mit `fehler` macht aus „Kopf fehlt“ „Pflichtfelder fehlen“). Ladbare Dateien verlieren einen veralteten `fehler`. Beim regulären Speichern fällt `fehler` weg (`canonicalize_lesson_yaml`).
- **Schema:** `warnung` ist typübergreifendes Listenfeld (`_COMMON_OPTIONAL_KEYS`), nur mit Inhalt geschrieben. `fehler` ist kein erlaubtes Feld der Policy, aber dem Schema-Check bekannt.
- **Parser-Ausnahmen typisiert:** `FrontmatterMissingError`, `FrontmatterUnclosedError`, `RequiredKeysError` (`RuntimeError`-Unterklassen). Kein Vergleich von Meldungstexten.
- **Reparatur:** „YAML-Kopf reparieren“ ist eine Aktion (`UNIT_REPAIR_YAML`), kein Dialog beim Laden. Sie gilt nur für `repairable` (`FrontmatterMissingError`, `RequiredKeysError`), behält vorhandene Keys (`load_partial_lesson_frontmatter` mit `LESSON_PARTIAL_SCHEMA`) und fragt die Art nur ohne gültigen `Stundentyp`. Sie ist undo-fähig.
- **Body beim Speichern:** `save_linked_lesson_yaml` nimmt den Body immer über `body_after_frontmatter`; vorher stapelte ein ungültiger Kopf einen zweiten davor.
- **Kopf-Sperre beim Speichern (Entscheidung 39, 2026-12-25):** `save_linked_lesson_yaml` ersetzt einen ungültigen Kopf auf der Platte nur mit `repair_head=True` (Port `LessonRepository.save_lesson_yaml`), sonst `LessonHeadRepairRequired` (`RuntimeError`, Datei unverändert, Meldung nennt die Reparatur-Aktion). Einziger Aufrufer mit `repair_head`: `RepairLessonYamlFrontmatterUseCase`. Normale Schreibpfade erreichen eine Fehler-Einheit nicht (sie laden vorher über `LESSON_SCHEMA`); die Sperre fängt den Rest ab (Datei zwischen Laden und Speichern von außen kaputt). Bei der Reparatur gelten die lesbaren Felder des alten Kopfs als Plattenwerte (`_partial_frontmatter`, eine Quelle mit `load_partial_lesson_frontmatter`), so bleibt `document_type` erhalten. Tests: `tests/test_lesson_head_write_lock.py`.

- **Darstellung:** `adapters/gui/grid_cell_visual.cell_visual` ist die einzige Farbentscheidung einer Zelle (vorher doppelt in `grid_renderer`); der Zustand (`UNIT_STATUS_TINTS`, `danger_soft`, Fehler kräftiger als Warnung) überdeckt den Ton der Terminart, die Sperre folgt weiter Terminart/Editierbarkeit. Kopfzustände `error`/`warning` mit `⚠` (ersetzen `unresolved`). Zellen und Köpfe tragen einen `HoverTooltip` mit `text_provider`, der Fehler/Warnungen live aus `day_columns` liest.
- **Warnungs-Aktionen:** `core/usecases/unit_warnings_usecase.py` (`add`/`replace`/`remove`, Schreibweg `LessonEditUseCase.set_lesson_fields`, Textregel `warning_text_violation` = Listen-Invariante, auch als `askstring(validate=…)`). GUI in `unit_status_controller` (Menü Aktion, Intents `WARNING_ADD/EDIT/DELETE`); nur ladbare Einheiten. Alle Schreibaktionen dort laufen über `_tracked_write` (Guardrail `UNIT_STATUS_WRITE_METHODS`).
- **Rohtext:** Grid-Zeile `RAW_TEXT_FIELD` (gemeinsame Zeilen, `row_display_mode_usecase`); nur Fehler-Spalten haben dort eine (nur lesbare) Zelle, dafür keine YAML-Felder. Ohne Fehler-Einheit blendet `_visible_row_defs` die Zeile aus. Bewusst keine Spannzelle über mehrere Zeilen: Die Viewport-Virtualisierung kennt nur Zellen je (Feld, Tag).

**GRENZE:** Plan-Fehler (Rhythmus, Tabelle) brechen weiterhin ab, weil es keine Einheit gibt, die sie tragen könnte. Exporte, Tageslog, LZK-Nummerierung und Sequenzleiter behandeln eine Fehler-Einheit wie eine Zeile ohne Einheit.

**Verboten:** Schreiben im Ladepfad `LoadPlanDetailUseCase`; eigene Fehlerlisten neben `LOAD_ERRORS`; Erkennen von Fehlerarten am Meldungstext.

## 43) Dateizugriff und Port-Fehler (verbindlich)

**Kontext (bw-gui-Plan 4.2, 2026-12-24):** Prinzip F: Kein App-Code greift selbst auf das Dateisystem zu, alles läuft über `bw_gui.files`. Der Kern darf `bw_gui` nie importieren. Fing er weiter `OSError`, würde er sich auf eine technische Ausnahme verlassen, die keine Port-Implementierung mehr wirft, und die Handler wären still tot.

**Entscheidung (Nutzerentscheidung „eigener Port-Fehler“):**

- **Fehlervertrag der Ports:** `core/ports/storage_errors.py`: `StorageError`, `StorageMissingError` (fehlt), `StorageExistsError` (Ziel belegt). Sie erben nicht von `OSError`; die Ursache steht in `__cause__`. Use-Cases, CLI und GUI fangen nur diese Klassen, nie `OSError`/`UnicodeDecodeError`/`FileNotFoundError`/`FileExistsError`.
- **Eine Übersetzung:** `kursplaner/infrastructure/storage.py` ist die einzige Stelle, die `bw_gui.files` an die Infrastruktur weiterreicht. Jede Funktion übersetzt `FileServiceError` per `port_errors()` (`FileMissingError` → `StorageMissingError`, `FileAlreadyExistsError` → `StorageExistsError`, Rest → `StorageError`). Programmierfehler (`TypeError` usw.) laufen unübersetzt durch. Infrastruktur-Module importieren `bw_gui.files` nie direkt.
- **Text ohne UTF-8** meldet die Fassade als `StorageError` (aus `FileParseError`), nicht als `ValueError`.
- **Kern ohne Dateizugriff:** Das Tageslog schreibt `DailyCourseLogUseCase` über den Port `DailyLogArchive` (`core/ports/daily_log_archive.py`, Datei-Implementierung `infrastructure/config/daily_log_archive.py`, gebaut in `build_settings_stores`); ein vorhandenes Tageslog wird nie ersetzt (`REFUSE`, überholt → `created=False`). `resolve_lesson_dir` ist reine Pfadarithmetik; den Einheitenordner legt nur die Infrastruktur an (`ensure_dir` beim Erzeugen einer Einheit).
- **Gebündelte Programmdateien** (Ausnahmeklasse 4 von Prinzip F, nur lesend): `kursplaner/resources` hat genau eine Ortsangabe, `AssetRoot` in der Fassade; die Infrastruktur liest über `read_resource_bytes`/`read_resource_text`/`resource_path` (Port-Fehler wie alle Lesezugriffe). Schriften gehen als Bytes (`io.BytesIO`) an reportlab, das Standard-Kompetenzmanifest als Pfad, weil seine Einträge relativ zu ihm aufgelöst werden. Die GUI importiert die Infrastruktur nicht und hat je Ordner einen eigenen `AssetRoot`-Besitzer: `assets/toolbar` (`toolbar_icon_styler`), `assets/achievements` (`action_controller`), `assets/app.ico` (`window_identity`, Pfad für Tk/WinAPI), `resources/shortcuts` (`shortcut_guide`). PNGs als `PhotoImage(format="png", data=base64)`, ohne Dateipfad. Test `tests/test_no_raw_file_io.py`: Außer `storage.py` importiert kein Infrastruktur-Modul `bw_gui.files`.
- **Exporte:** Renderer erzeugen nur Bytes (`export_kind`, `render(...) -> bytes`); geschrieben wird ausschließlich über den Kern-Port `ExportPublisher` (`core/ports/export_publisher.py`), implementiert von `ServiceExportPublisher` auf `bw_gui.files.ExportService` (Sperr-Vorprüfung nach „Gesperrte Zieldatei“, atomar, PDF danach öffnen). Ergebnisse tragen den tatsächlich geschriebenen Pfad (`PublishedExport.path`) und meldefertige `notices`; Fehler kommen als `ExportFailedError`. Die Dateischicht richtet nur `configure_file_layer()` ein (`APP_ID`, `EXPORT_KINDS`).
- **Verschieben/Umbenennen** (`FileSystemLessonFileRepository`) überschreibt nie ein belegtes Ziel (`move` mit `REFUSE`), sondern wirft `StorageExistsError`. Vorher ersetzte `shutil.move` es unter Windows still. Selbst erzeugte Belegt- oder Fehlt-Fälle (`lesson_setup_repository`, `move_directory`, Kalender, Kompetenzkatalog) werfen ebenfalls die Port-Fehler.

**GRENZE:** `move` arbeitet nur innerhalb eines Laufwerks; alle Kurs-, Einheiten- und Archivordner liegen unter dem einen Unterrichtsordner.

- **Abfragen in der Infrastruktur** (Etappe B, 2026-12-25) gehen ebenfalls über die Fassade: `file_entry`, `list_entries`, `find_files`, `real_path` (übersetzt) und die nie werfenden Ja/Nein-Fragen `path_exists`/`is_file`/`is_dir`. Änderungssignaturen kommen nur aus `infrastructure/file_signature.py` (`file_signature` = `(mtime_ns, size)`, `file_mtime_ns`, `file_change_signature` mit `ctime_ns` für den Stundenindex); die früheren `_mtime_ns`/`_file_signature`-Kopien in Planliste, Stundenindex, Fachquellen und Kompetenzgraph sind weg. „Nicht eingestellt“ ist `None`, nie `Path()` (das wäre der aktuelle Ordner).

- **Abfragen in GUI und CLI** (2026-12-25): Die Adapter importieren die Infrastruktur nicht und fragen deshalb direkt über `bw_gui.files.query` ab (`from bw_gui.files import query as file_query`), wie sie schon `AssetRoot` direkt nutzen.

- **Abfragen im Kern** (2026-12-25, Nutzerentscheidung „Port über Verdrahtung“): Port `core/ports/file_queries.py` `FileQueries` (`exists`/`is_file`/`is_dir` werfen nie; `real_path` = `Path.resolve`, `find_files`, `mtime_ns` werfen nur Port-Fehler), Implementierung `infrastructure/file_queries.py` (`STORAGE_FILE_QUERIES`, über die Fassade). Gebaut in `build_settings_stores` (`SettingsStores.file_queries`), von der Verdrahtung an alle Use-Cases gereicht, die abfragen (Feld `self.file_queries`, Pflicht-Schlüsselwort `file_queries`), und als `GuiDependencies.file_queries` an die wenigen GUI-Stellen, die Domänenfunktionen aufrufen. Domänenfunktionen nehmen ihn als letzten Parameter (`list_lesson_files`, `is_lesson_file`, `resolve_lesson_file`, `lesson_stems`, `list_sequence_document_paths`, `existing_horizon_file`, `is_archived_course_path`, `unique_sorted_paths`, `infer_obsidian_vault_root`, `validate_paths`, UB-Helfer in `ub_files`/`ub_redating`/`ub_course_lookup`). `WorkspacePaths(root, queries)` löst über den Port auf; die Methode heißt `to_path` (vorher `resolve`, gleichnamig mit `Path.resolve`). `DayColumn` fragt nie selbst: `LoadPlanDetailUseCase` setzt `link_is_file` beim Bau, `is_valid_unterricht_link(link, link_is_file=…)` ist rein. Im ganzen Paket gibt es kein `except OSError` mehr; `tests/test_no_raw_file_io.py` prüft Etappe A und B (`BINDING`).
- **Dateisignaturen** liegen in `infrastructure/file_signature.py` (vorher unter `repositories/`): Helfer der Dateischicht, die auch `file_queries.py` nutzt, ohne das Paket `repositories` zu laden (sonst Importzyklus).

**Verboten:** `except OSError` um Port-Aufrufe im Kern; `bw_gui.files` direkt in `infrastructure/`-Modulen außer `storage.py`; Rohzugriffe wie `Path.read_text`/`write_text`/`unlink`/`rename`/`open`/`shutil` in der Infrastruktur.
