# Development Log (kursplaner)

Dieses Dokument trackt technische Aenderungen fuer Feature- und Architekturarbeit.

Regel:
- Keine Feature- oder Architekturaenderung ohne Update in diesem Log.
- Bugfix-Only-Changes koennen ohne Eintrag erfolgen.

## [Unreleased]
- **Kursanzahl im Singular (2026-12-25, Altfund, Nutzerwunsch „Altfunde mitfixen“).** `overview_controller._formatted_count` schreibt „1 Kursplan“ statt „1 Kurspläne“; Form „x von y Kursplänen“ unverändert. Neuer Test `tests/test_overview_course_count.py`. Commit `458caa5` lief ohne diesen Eintrag durch (Guardrail-Exit-Code durch eine Pipe verdeckt), hier nachgereicht.
- **Knopfstile nur aus bw-gui, Einheitstyp-Knöpfe aus einer Tabelle (2026-12-25, Teilplan „Knopfstile nur aus bw-gui“, Nutzerentscheidungen „Fachfarben behalten als Tabelle“, „Tönung nur als Option“).** `ui_theme.configure_ttk_theme` hatte 14 kopierte Knopfblöcke und überschrieb bw-guis `Action.Primary/Secondary/Warn/Danger/Success`; `Toolbar.TLabel`/`Toolbar.TLabelframe` doppelten bw-guis Flächenableitung (Kasten um „1 Kurspläne“). Der Wächter von `8afb618` sah das nicht, weil bw-guis Namensliste nur Grundstile hatte (jetzt aus bw-guis Code aufgezeichnet). Neu: `lesson_kind_tints.LESSON_KIND_BUTTONS` (Stil + Tönung je Einheitstyp, Aktions- und Ansichtsknopf), `OWN_BUTTON_STYLES`, `configure_lesson_kind_buttons`; `HOSPITATION_SEED` wohnt jetzt dort (Zirkelimport vermieden). `toolbar_viewmodel`, `screen_builder` und `toolbar_icon_styler` (`_STYLE_TINT` aus der Tabelle, Icons mit Stärke/Basis des Knopfs) lesen dieselbe Tabelle; `Action.Utility` → `TButton`, „Zur Kursliste“ → `Action.Tinted`. `ui_theme.py` 400 → ~70 Codezeilen, Datei-Grenze entfällt. Wächter `tests/test_ui_theme_style_ownership.py` (rot gegen den alten Stand geprüft). Vorher/nachher-Momentaufnahme aller Stile: Ansichtsknöpfe in Ruhe fast gleich, Hover jetzt sichtbar; Hospitation-Ansicht zarter (einheitlich); Schrift auf getönten Flächen nach bw-guis Kontrastformel.
- **Grundstile nur von bw-gui, Wächter Invariante 11 (2026-12-25, Schulpilot-Plan Stufe 1, Nutzerentscheidungen „Kompakt für alle“, Tönung ebenso).** Befund des neuen Wächters (`tests/test_gui_module.py` mit bw-gui `testing.window_state`): `ui_theme.configure_ttk_theme` stellte den gemeinsamen `TButton` um (Padding 4×2, `accent_soft`-Tönung, eigene Rand-/Kantenfarben, Hover-Map) und gab `TLabelframe` eine Randfarbe; im Schulpilot-Fenster änderte das die Knöpfe aller Module, sobald Kursplaner gebaut war. Vergleichsbilder (synthetisch) zeigten: sichtbar ist fast nur die Dichte. Entscheidung: Kursplaners kompakte, getönte Knöpfe werden bw-gui-Standard für alle (bw-gui `a42bf3f`: `TButton` padding 4×2, `accent_soft`, Hover Randfarbe), Kursplaner setzt keine Grundstile mehr: `TButton`-Umbau, `TLabelframe`/`TLabelframe.Label`, die doppelten bw-gui-Werte `Panel.TFrame`/`Toolbar.TFrame` und `theme_use("clam")` entfallen; eigene Namen (`Toolbar.TLabel`, `Toolbar.TLabelframe`, `Action.*`) bleiben. Docstring-Altfund korrigiert: bw-gui nutzte `(8, 4)`, nicht `(12, 5)`. Der Wächter baut das echte Fenster mit dem Testkurs aus `tools/gui_e2e/build_env.build` (eine Quelle für dessen `paths.json`). Sichtbar geprüft (Code-Kopie, Testkurs): Unterrichtsansicht vorher/nachher gleich.
- **Guardrail: interne Änderungen ohne CHANGELOG (2026-12-25, Nutzerentscheidung „global“).** Enthält der neu gestagte Eintrag in diesem Log den Satz „Kein CHANGELOG-Eintrag“, verlangt die Guardrail keinen CHANGELOG-Eintrag (`CHANGELOG_OPT_OUT_MARKER` in `guardrail_config.py`, `_staged_added_lines` in `guardrail_support.py`); gleiche Regel in Blattwerk, Kartograph, Korrektor, Kursplaner und Namenfit, siehe AGENTS.md. Kein CHANGELOG-Eintrag.
- [intern] **`resolve_for_key`: leeres Feld = `None` (2026-12-25, Altfund nach Freigabe).** `PathSettingsUseCase.resolve_for_key` versprach `None` für ein leeres Feld, lieferte aber über `ManagedPaths` den Arbeitsbereich (leere Ordnerwerte lösen dort für die Startprüfung so auf). Folge: `lesson_conversion_controller.resolve_subject_sources` hielt einen leeren Baukasten für vorhanden, und auch der Zweig „Fachinhalte nicht eingestellt“ war unerreichbar; die Ordnerauswahl in `settings_window._pick_path_for_issue` startete im Programmordner. Jetzt: leerer oder nur aus Leerzeichen bestehender Rohwert → `None` für jedes bekannte Feld, `ManagedPaths` unverändert. Test `tests/test_path_settings_resolve_for_key.py`.
- [intern] **GUI-Eingang `kursplaner/gui_module.py`, Fenster einbettbar (2026-12-25, Schulpilot-Plan Stufe 1.2).** Passungs-Check gegen bw-gui `MODULE_HOST_CONTRACT.md`: (1) `main_window.main` mischte Fensteraufbau, Startaufgaben und Prozessweites; neu `gui_module.build_window` (Kompositionswurzel ohne Schleife, Startaufgaben `_run_startup_jobs`/`_export_daily_course_log` unverändert in Reihenfolge und Fehlerbehandlung), `main` zieht ins Startskript `app.py` (Prozessidentität, interaktive Pfadprüfung, nach vorn holen). Das doppelte `apply_window_icon` (Fenster und `main`) entfällt. (2) Pfadprüfung eingebettet nur prüfend (`PathSetupRequired`): Der interaktive Weg öffnet eine zweite Tk-Root mit eigener Ereignisschleife. (3) Theme und Textschrift eingebettet beim Fenster (Nutzerentscheidung „wie Theme“, bw-gui `cb7de1c`); `theme_var` startet mit `self.theme_key` (allein = gespeichertes). Abgesichert: `save_text_font_from_values` ohne Schriftfelder speichert nichts (vorher Standard). Tests: `tests/test_gui_module.py` (synthetischer Programmordner, HOME/APPDATA umgebogen; Modul ohne Pfade zeigt die Meldung), `tests/test_text_font_preferences.py`. Das ganze Fenster prüft der sichtbare Test aus einer Code-Kopie.
- [intern] **Etappe B, Kern: Abfrage-Port `FileQueries` über die Verdrahtung (2026-12-25, bw-gui-Plan 4.3, Nutzerentscheidung „Port über Verdrahtung“).**
  - Port `core/ports/file_queries.py`, Implementierung `infrastructure/file_queries.py`; `build_settings_stores` baut ihn (`SettingsStores.file_queries`), Verdrahtung und `GuiDependencies` reichen ihn weiter.
  - 39 Use-Cases mit Pflicht-Schlüsselwort `file_queries` (Docstrings ergänzt); zwölf `@staticmethod`s, die abfragen, sind jetzt Instanzmethoden (u. a. `LoadPlanDetailUseCase.rows_linking`, `RowDisplayModeUseCase.is_linked_day`, `PathSettingsUseCase.suggest_initial_dir`); die GUI ruft `rows_linking` über `gui_dependencies.load_plan_detail_usecase`.
  - Domänenfunktionen mit `queries`-Parameter (Liste in ARCHITEKTUR_KERN §43); `DayColumn.link_is_file` vom bauenden Use-Case, `is_valid_unterricht_link` rein.
  - `WorkspacePaths(root, queries)` (Port zählt nicht zum Wert), `resolve` → `to_path`; Aufrufer in Kern, Infrastruktur, CLI und `tools/` umgestellt.
  - `_contains_markdown_files` fängt nur noch `StorageError` (vorher `except Exception`); die Kompetenz-Textsuche `StorageError` statt `OSError` – im Paket gibt es kein `except OSError` mehr.
  - Zeilenfilter-Dialog baut keinen eigenen `RowDisplayModeUseCase` mehr, sondern bekommt `app.row_display_mode_usecase`; der Kompetenzgraph-Dialog bekommt `file_queries` für seinen Textsuch-Index.
  - `file_signature.py` nach `infrastructure/` verschoben (Importzyklus `file_queries` ↔ `repositories`).
  - Guard `query` im Paket 175 → 0; `tests/test_no_raw_file_io.py` auf `BINDING`; neuer `tests/test_file_queries_port.py`; Tests bauen Use-Cases mit `FILE_QUERIES` (`tests/settings_test_support.py`), die `DayColumn`-Fabrik fragt `link_is_file` echt ab.
- [intern] **Etappe B, GUI und CLI: Abfragen über `bw_gui.files.query` (2026-12-25, bw-gui-Plan 4.3).** Alle Abfragen in 11 Adapter-Modulen (`exists`/`is_file`/`is_dir`/`resolve`, ein `stat` → `file_entry`); Guard `query` in `adapters/` 58 → 2 Fehlalarme (`workspace.resolve` in `planer_cli.py`, Kernteil). Tot und entfernt: `LessonConversionController.markdown_stems_from_folder` (Kopie der Fachquellen-Suche) und `find_named_child` (Ordnernamen-Suche, seit 2026-12-24 abgeschafft). Zeilenlimit §28 nachgeführt.
- [intern] **Etappe B, Infrastruktur: Abfragen über die Fassade (2026-12-25, bw-gui-Plan 4.3).**
  - `storage.py` reicht `list_entries`, `find_files`, `real_path` (übersetzt) und `path_exists`/`is_file`/`is_dir` (werfen nie) weiter; braucht bw-gui `93ee6c0` (leerer Text ist kein Pfad, `real_path`) und `57a8884` (`Entry.ctime_ns`).
  - Alle Repositories ohne rohe `exists`/`is_*`/`stat`/`iterdir`/`glob`/`rglob`/`resolve`; Guard `query` in `infrastructure/` von 136 auf 3 Fehlalarme (`workspace.resolve(raw)`, Kernteil).
  - SSOT: `file_signature.py` bekommt `file_mtime_ns` und `file_change_signature`; vier `_mtime_ns`-Kopien, `_file_signature` im Stundenindex und `_dir`-Stat-Blöcke im Kompetenzgraph entfallen (dort jetzt `except StorageError` statt `OSError`, BAUSTELLE-Kommentare weg). Stundenindex-Schlüssel an einer Stelle (`_cache_keys`, Ordner und Datei getrennt aufgelöst wie vorher). Plan-Tabellen-Cache vergleicht `mtime_ns` statt `st_mtime` (float).
  - `rglob("*")`-Ordnerliste der Fachquellen als `_sub_folders` über `list_entries` (Links zählen, werden aber nicht betreten, wie bei `rglob`); `rglob("*.md")` → `find_files(recursive=True)`. Lesen-wenn-vorhanden → `read_text_or_default(..., tolerate=("missing",))`.
  - Fund (CHANGELOG Fixed): Fachquellen nutzten `Path()` als „nicht eingestellt“ und scannten den aktuellen Ordner samt Manifest-Schreiben; jetzt `None`. Test mit `monkeypatch.chdir`, schlägt mit altem Code fehl.
  - Offen: 175 Funde außerhalb der Infrastruktur, GUI-Adapter und Kern (Abfrage-Port + `WorkspacePaths`).
- [intern] **`pyproject.toml` mit `[project]`, Kursplaner bearbeitbar installiert (2026-12-25, Schulpilot-Plan Stufe 0.4).**
  - Laufzeit-Abhängigkeiten (unverändert gepinnt: `reportlab==4.4.2`, `PyYAML==6.0.3`, `markdown==3.10.2`) samt Begründungen von `requirements.txt` nach `pyproject.toml` (einzige Quelle, Muster Mappenblick/Korrektor/Kartograph); `requirements.txt` = `-e ../bw-gui` + `-e .`. Paket nur `kursplaner*`, package-data `resources/*/*`; Version per `attr` aus der neuen Modulkonstante `app_info.VERSION` (APP_INFO übernimmt sie). GRENZE: `assets/` liegt neben dem Paket (AssetRoot relativ zu `__file__`), funktioniert nur bearbeitbar installiert.
  - GUI-Testkopie geprüft: Sowohl `app.py` in der Kopie als auch `drive_gui.py` (Kopie vorne in `sys.path`) laden den Code der Kopie, nicht das installierte Arbeits-Repo (der Editable-Finder hängt hinten an `sys.meta_path`). `drive_gui.py` bricht jetzt ab, wenn `kursplaner` nicht aus der Kopie kommt.
- [intern] **Öffentlicher Eingang `kursplaner/api/` (2026-12-25, Schulpilot-Plan Stufe 0.5).** Tk-frei, exportiert vorerst nur `APP_INFO`/`AppInfo`; Schulpilot importiert nur `api` und später `gui_module`. `tests/test_public_api.py` prüft mit `bw_gui.testing.hub_guards`, dass `import kursplaner.api` kein Tk lädt und weder Paket noch `app.py`/`planer_cli.py` `schulpilot` importieren. Regel in `ARCHITEKTUR_KERN.md` §3.
- [intern] **`bw_libs` entfernt, bw-gui als installiertes Paket (2026-12-25, Schulpilot-Plan Stufe 0.2).**
  - Anlass: Im geplanten gemeinsamen Schulpilot-Prozess würden sich die gleichnamigen `bw_libs`-Kopien von Blattwerk, Korrektor, Kartograph und Kursplaner gegenseitig verdecken; außerdem waren sie Kopien von bw-gui (SSOT).
  - `requirements.txt` installiert `-e ../bw-gui`; der Pfad-Bootstrap `ensure_bw_gui_on_path()` in `kursplaner/__init__.py`, `tests/conftest.py` und `tools/gui_e2e/drive_gui.py` entfällt. Importe direkt: `bw_gui.contracts.hsm`, `bw_gui.contracts.keybinding`, `bw_gui.laufkern`, `bw_gui.runtime.app_shell.AppShellConfig` (vorher `bw_libs.app_shell`, Obermenge mit Defaults).
  - `tools/gui_e2e/build_env.py` kopiert bw-gui nicht mehr in die Testumgebung: `run.py` startet die Kopie mit demselben Interpreter, bw-gui kommt also aus der Installation; Kursplaner selbst ist (noch) nicht installiert, die Kopie lädt ihren eigenen Code.
  - Guardrails: `_check_gui_bootstrap_single_source` und `_check_ui_contract_bridge_decommission` ersetzt durch `_check_shared_contracts_come_from_bw_gui` (Ordner `bw_libs/` sowie `bw_libs`-Importe und Bootstrap-Aufrufe in `kursplaner/`, `tests/`, `tools/gui_e2e/`, `app.py`, `planer_cli.py` verboten). `bw_libs/` aus Changelog-, Log- und Scan-Listen gestrichen; ruff-Ausnahme `bw_libs/**` entfernt.
  - Docs: AGENTS, Copilot-Anweisungen, PR-Vorlage und `ARCHITEKTUR_KERN.md` verweisen auf den bw-gui-Keyboard-Contract und `resources/shortcuts/shortcut_guide.json`.
- [intern] **Audit `except OSError` (2026-12-25, bw-gui-Plan 4.2 Schritt 6, F7).** Bericht `oserror_handler` + `dead_oserror_handler` über `kursplaner/`: von 29 Handlern (Inventur 4.0) sind 3 übrig, **keiner tot**. Alle drei fangen rohe `stat()`-Abfragen (`kompetenzgraph_text_search_usecase.get_sections`, `kompetenzgraph_repository._process_node_file`/`_process_bereich_file`) und gehören zu Etappe B (4.3); markiert mit `BAUSTELLE`. Der im Kern widerspricht der 1b-Regel „Kern-Handler ohne `OSError`“ nur, weil die Abfrage selbst noch roh ist; ein Einzel-Port vorab würde dem 4.3-Entwurf vorgreifen. Damit ist der Kursplaner-Block 4.2 abgeschlossen.
- [intern] **Entscheidung 39, Rest: Kopf-Sperre an der Schreibgrenze (2026-12-25, bw-gui-Plan 4.2, Kursplaner-Blockende).**
  - Charakterisiert: Alle normalen Schreibpfade (`LessonEditUseCase`, `LessonCommandsUseCase`, Kompetenzhorizont, UB, Einfügen, Neuanlage mit frischem Pfad) laden vorher über `LESSON_SCHEMA` und brechen bei ungültigem Kopf ab, bevor geschrieben wird. Die Rückfrage nach dem Oberthema-Muster ist deshalb nicht nötig (Plan: „wenn nein, hält ein Test die Sperre fest“).
  - Trotzdem an der Schreibgrenze festgehalten statt nur per Test: `save_linked_lesson_yaml` warf den Plattenkopf bei `RuntimeError` bisher still weg (`on_disk_data = {}`, `BAUSTELLE: 39-Rest`); jetzt `LessonHeadRepairRequired` ohne `repair_head=True`. Neu im Port: `save_lesson_yaml(..., repair_head=False)`.
  - Fund dabei (gegen den alten Stand geprüft): Die Reparatur verlor den Blattwerk-Marker `document_type`, weil der ungültige Kopf keine Plattenwerte lieferte. Jetzt liest `_partial_frontmatter` die lesbaren Felder (gemeinsam mit `load_partial_lesson_frontmatter`).
  - Tests: neu `tests/test_lesson_head_write_lock.py` (Sperre, Datei ohne Kopf, normaler Bearbeitungspfad bricht beim Laden ab, Reparatur behält Felder, Marker und Body).
- [intern] **UB-Ordner als Einstellung, keine Ordnernamen-Suche mehr (2026-12-24, bw-gui-Plan 4.2, Kursplaner Teil 5; Nutzerentscheidung „Eigene Pfadeinstellung“).**
  - Anlass: Der UB-Ordner war `<Arbeitsbereich>/` + `UB_ROOT_RELATIVE_PARTS` (persönlicher Vault-Aufbau im Code); den Arbeitsbereich fand `infer_workspace_root_from_path` per Suche nach einem Vault-Ordnernamen. Beides ist entfernt.
  - Neues optionales Pfadfeld `UB_DIR_KEY` („UB-Ordner“), `ManagedPaths.ub_dir`. `FileSystemUbRepository(path_values)` liest es bei jedem Zugriff (Einstellungsänderung gilt sofort); Pfad- und Leseabfragen legen keinen Ordner mehr an. Dateizugriff ohne Ordnerwissen in der Basisklasse `UbFileAccess` (Migrationswerkzeug mit `--ub-dir` liest so keine Konfiguration).
  - Port `UbRepository` ohne `workspace_root`; das Durchreichen entfällt in 17 Use Cases, `action_controller`, `lesson_conversion_controller`. Neu `UbFolderMissingError` (`StorageError`) + `UB_FOLDER_MISSING_MESSAGE` in `core/ports/storage_errors.py`.
  - Schreibpfade prüfen vor dem ersten Schreiben: `MarkUnitAsUbUseCase` und `PasteLessonUseCase` (Ergebnis mit Meldung; „copy“ fordert die GUI nur noch bei UB-Link an), `RenameLinkedFileForRowUseCase` (Vorprüfung über `ub_files_of_unit`), Spalten-Tausch und Ausfall über den Undo-Vorher-Stand, `SaveCellValueUseCase` fängt den Fehler der UB-Synchronisierung. GUI: `_ensure_ub_folder` zeigt den Hinweis und öffnet die Einstellungen (UB markieren, UB-Ansicht, Einfügen, Löschen).
  - Lesepfade: `load_ub_grid_values`, Plan-Übersicht, UB-Plan, Achievements, Impulse, Registry-Rebuild liefern ohne Ordner nichts; `ReconcileUbOverviewUseCase.scan` meldet keine Konflikte (sonst gälte jede UB als fehlend und „Einheit bereinigen“ löschte Links).
  - `ub_redating._existing_ub_path` nutzt `ub_markdown_path` statt die Namensregel nachzubauen (SSOT). `RebuildFileRelationRegistryUseCase` bekommt das UB-Repository.
  - Weitere Ordnernamen-Heuristiken entfernt: Fachinhalte/Fachdidaktik nur aus den Pfadfeldern (`resolve_fachinhalte_root(values, workspace)`, `_find_named_child` weg), `check_einheiten_schema` ohne Vault-Suche (Ordner als Argument, sonst SKIP). GUI-Testfixture `tools/gui_e2e/fixture/Arbeitsbereich` (vorher persönliche Ordnernamen), UB-Ordner per `paths.json` der Kopie. Tests mit neutralen Ordnernamen, Hilfe `settings_test_support.ub_repo_in`; neu `tests/test_ub_folder_missing.py`.
  - BAUSTELLE: `KompetenzGraphRepository`-Port nimmt noch `unterricht_dir`, das seit dem Wegfall des Baukasten-Rückfalls ungenutzt ist (im Port markiert); beim nächsten Umbau des Ports entfernen.
  - Nachzug: `APP_USER_MODEL_ID` = `Kursplaner.Desktop` (vorher mit persönlichem Cloud-Namen; Nutzerentscheidung: neutraler Präfix in allen Apps, Neu-Anheften im CHANGELOG).
- [intern] **Programmordner vom Startskript, keine Standardpfade (2026-12-24, bw-gui-Plan 4.2, Kursplaner Teil 4; Nutzerentscheidungen „Vom Startskript übergeben“ und „Standardpfade leer“).**
  - `core/config/settings.py` bestimmte `SCRIPT_DIR` per `__file__`; daraus folgten Arbeitsbereich, Standardpfade (persönlicher Vault-Aufbau) und `config/`. Jetzt: `app.py`/`planer_cli.py`/`tools/program_root.py` übergeben den Programmordner; `WorkspacePaths` (Kern, rein) übernimmt `resolve`/`normalize`/`serialize` aus `path_store` (vorher Modulfunktionen gegen eine Modulkonstante). `PathValuesStore(document, workspace)`, `get_managed_paths`/`resolve_fachinhalte_root` mit `workspace`, `PathSettingsUseCase.resolve_value` für die GUI.
  - `build_settings_stores(program_root)` nennt zusätzlich `file_relation_registry_path` und `kompetenzgraph_cache_path`; Registry-Repository und Kompetenzgraph-Repository bekommen ihren Pfad (vorher je `SCRIPT_DIR / "config" / …`; Tests mussten den Cache per Monkeypatch umbiegen, `test_kompetenzgraph_text_search_usecase` tat es nicht).
  - `build_gui_dependencies(program_root)`, `build_cli_dependencies(program_root)`, `main(program_root)` in GUI und CLI; `KursplanerApp(dependencies)` ohne stillen Rückfall auf eine Eigenverdrahtung.
  - Standardpfade alle leer (vorher persönliche Vault-Unterordner, auf diesem Rechner nicht einmal vorhanden). Eine Installation ohne `paths.json` fragt beim Start nach jedem Pflichtordner; vorhandene Einstellungen bleiben unberührt. Kompetenz-Manifest optional: leer = mitgeliefert, ohne Rückfrage.
  - Guard Etappe A jetzt verbindlich in `tests/test_no_raw_file_io.py` (0 Funde, keine Opt-outs). Neue Tests `tests/test_workspace_paths.py`.
- [intern] **Gebündelte Programmdateien über `AssetRoot` (2026-12-24, bw-gui-Plan 4.2, Kursplaner Teil 3).**
  - Fassade `infrastructure/storage.py`: `read_resource_bytes`/`read_resource_text`/`resource_path` auf einem `AssetRoot` für `kursplaner/resources` (eine Ortsangabe statt dreier `parents[2]`-Rechnungen), Port-Fehler wie alle Lesezugriffe; reicht außerdem `ExportService`/`bytes_writer` an den Export-Publisher weiter.
  - Eigener Regelbruch aus Teil 2 behoben: `infrastructure/export/export_publisher.py` importierte `bw_gui.files` direkt, §43 erlaubt das nur der Fassade. Neuer Test `tests/test_no_raw_file_io.py` hält die Regel fest.
  - `pdf_fonts.register_pdf_fonts(read_font=...)`: Schriften als Bytes über `io.BytesIO` an `TTFont` (Spike: reportlab bettet sie gleich ein), keine Pfade mehr; `FONTS_DIR` entfällt (Tests über `resource_path`).
  - `FileSystemAchievementRequirementsRepository(read_resource=...)` statt Klassen-Pfad; Tests reichen einen Leser herein statt `_RESOURCE_PATH` zu patchen. `FileSystemKompetenzkatalogRepository`: Standard-Manifest über `resource_path`.
  - GUI: `AssetRoot` je Ordner (Toolbar, Achievement-Icons, `app.ico`, Tastenkürzel); PNGs per `PhotoImage(data=base64)`. `_find_icon_path` suchte `assets/app.ico` in allen Elternordnern, jetzt fester Ort.
  - Schatteneinheiten-Vorschau las Unterrichtsdateien roh in der GUI (`path.read_text`, `except Exception`); jetzt `LessonTransferUseCase.read_lesson_content` (Port, `StorageError`).
  - bw-gui `15d09c1`/`a527801`: Guard-Fehlalarme an der Quelle behoben (`TTFont(name, BytesIO)` und `ASSETS.read_text(name)` galten als Rohzugriff).
  - Guard (Etappe A, Bericht): 14 → 1; übrig nur `core/config/settings.py` (`SCRIPT_DIR` per `__file__`, nächster Teil: Programmordner vom Startskript).
- [intern] **Altfunde: toter PDF-Writer gelöscht, Test-Roots über bw-gui (2026-12-24, Nutzerfreigabe).**
  - `kursplaner/infrastructure/pdf/` (`SimplePdfWriter`, eigener Mini-PDF-Writer aus dem Ur-Commit) war nirgends importiert, auch nicht in Tests; alle PDFs entstehen über die reportlab-Renderer. Paket entfernt; Guard (Etappe A, Bericht) 16 → 14, Rest nur noch Assets.
  - `tests/conftest.py`: eigene Wiederholungs-Kopie `_create_tk_root` (jeder `TclError` galt als Init-Rennen) ersetzt durch `bw_gui.testing.tk_root.create_tk_root` – eine Markerliste fürs Tcl-Init-Rennen wie in Korrektor, Kartograph, Mappenblick, Namenfit; ohne Anzeige wird übersprungen, ein echter Tk-Fehler bleibt sichtbar.
- [intern] **Exporte über `ExportService`, Export-Einstellungen (2026-12-24, bw-gui-Plan 4.2, Kursplaner Teil 2; Entscheidungen 44/46/48).**
  - Renderer erzeugen nur noch Bytes (`render(document, ...) -> bytes`, reportlab in `io.BytesIO`, Markdown UTF-8) und tragen `export_kind` (`"pdf"`/`"md"`); kein Renderer greift mehr auf Dateien zu.
  - Kern-Port `core/ports/export_publisher.py` (`ExportPublisher.publish(kind, target, content) -> PublishedExport(path, notices)`), Fehler `ExportFailedError(StorageError)` mit meldefertigem Text. Alle Export-Use-Cases (`ExportTopicUnitsPdf`, `ExportLearningPath`, `ExportExpectedHorizon`, `ExportAchievementsReport`, darüber `ExportLzkExpectedHorizon`) bekommen den Publisher aus der Verdrahtung; ihre Ergebnisse tragen den tatsächlich geschriebenen Pfad und `notices`.
  - Infrastruktur `infrastructure/export/export_publisher.py` (`ServiceExportPublisher`: `ensure_dir` + `ExportService.export_file(..., bytes_writer(content), on_existing=REPLACE)`, Texte aus `bw_gui.dialogs.export_feedback`). `configure_file_layer()` in `infrastructure/storage.py` (einzige Stelle mit `APP_ID`/`EXPORT_KINDS = ("pdf", "md")`), aufgerufen in `main()` vor dem Bau der Abhängigkeiten; Tests über die autouse-Fixture `recorded_opener` (`RecordingOpener`, `block_real_external_open`).
  - Einstellungen: `ExportPreferences` im `UiPreferencesStore` (Schlüssel `export`, Rohwerte, `None` = bw-gui-Standard); `adapters/gui/export_preferences.py` übersetzt und tauscht den Schnappschuss (`apply_export_settings`) beim Start und nach jedem Commit. Sektion „Export“ mit `export_settings_fields()`; `open_settings_dialog` nimmt jetzt `shared_values`/`on_shared_commit` (Schrift + Export) statt der reinen Schrift-Callbacks. `check_export_settings_offered` grün.
  - LZK-Kompetenzhorizont: Link und Ergebnis nehmen die tatsächlich geschriebene Markdown-Datei (bei „Name (neu)“ sonst ein Link ins Leere).
  - Meldungen: `adapters/gui/export_message.py` (`message_with_notes`, `show_export_success`) ist die eine Form für „Hinweis:“-Listen (vorher doppelt in Sequenz- und LZK-Ablauf).
  - Verhaltensänderungen (bewusst): Markdown-Exporte jetzt mit LF wie alle Kursplaner-Dateien (vorher CRLF über `write_text` unter Windows; Golden-Test angepasst). Gesperrtes Ziel blockiert vorher, statt beim Schreiben mit `OSError` zu scheitern.
  - Tests: `test_export_publisher.py` (atomar ohne Rest, PDF geöffnet, Markdown nie, Öffnen aus, Sperre → `ExportFailedError` mit Weg zur Einstellung, „Name (neu)“ mit Hinweis), `test_export_settings.py` (Felder angeboten, Standards, Commit speichert normalisiert, falsche Typen), LZK verlinkt „Name (neu)“; Spione über `tests/export_test_support.RecordingPublisher` (kein Plattenzugriff, auch nicht auf Testpfade wie `A:/...`).
  - Guard (Etappe A, Bericht): 28 → 16; übrig: Assets (`module_file`/`read_boundary`/`handles`) und der nirgends importierte `infrastructure/pdf/simple_pdf_writer.py` (danach gelöscht, siehe oben).
- [intern] **Tageslog hinter Port, `bw_libs/app_paths.py` und `safe_read.py` gelöscht (2026-12-24, bw-gui-Plan 4.2, Kursplaner Teil 1c).**
  - Kern: `core/ports/daily_log_archive.py` (`DailyLogArchive`: `log_location`, `has_log`, `write_log` mit `StorageExistsError`). `DailyCourseLogUseCase(plan_repo, lesson_repo, archive)` ohne `SCRIPT_DIR`, `mkdir` und `bw_libs`; eine zweite Instanz, die zwischen Prüfen und Schreiben schneller war, ergibt `created=False` statt Überschreiben.
  - Infrastruktur: `infrastructure/config/daily_log_archive.py` (`FileDailyLogArchive`, `config/logs/daily_courses_<ISO>.json`, `atomic_write_json` mit `REFUSE`; Bytes wie bisher), in `SettingsStores.daily_log_archive`.
  - `core/domain/lesson_directory.resolve_lesson_dir` ohne `create_if_missing` (reine Pfadarithmetik); `new_lesson_path` legt den Ordner per `ensure_dir` an.
  - Gelöscht: `bw_libs/app_paths.py`, `bw_libs/safe_read.py` samt Charakterisierungstests (`tests/test_atomic_write_text.py`, `tests/test_safe_read.py`); das Format sichern `tests/test_settings_document_golden.py` und der neue Byte-Test des Tageslogs, die Mechanik bw-gui. Guardrails lesen statt `app_paths.py` jetzt `kursplaner/infrastructure/storage.py` (`check_ai_guardrails.py`, `GUARDRAIL_RELEVANT_PATHS`, `CHANGELOG_CODEV_RELEVANT_PATHS`); `tools/migrate_plan_table_schema.py` schreibt über die Fassade.
  - Guard (Etappe A, Bericht): 30 → 28; übrig: Exporte, Assets (`module_file`), `achievement_requirements_repository` (Ressource).
- [intern] **Repositories über `bw_gui.files`, eigener Port-Fehler (2026-12-24, bw-gui-Plan 4.2, Kursplaner Teil 1b; Nutzerentscheidung „eigener Port-Fehler“).**
  - Kern: `core/ports/storage_errors.py` (`StorageError`, `StorageMissingError`, `StorageExistsError`, keine `OSError`-Unterklassen). Alle Kern-Handler um Port-Aufrufe fangen jetzt diese statt `OSError`/`UnicodeDecodeError`/`FileNotFoundError` (`assign_ablage_rung`, `competence_originals`, `edit_sequence_ladder`, `kompetenzgraph_load_body`, `lesson_commands`, `load_sequence_ladder`, `new_lesson_form`, `sequence_ladder_source`, `ub_files`, `unit_preview`); ebenso `new_course_window` und `planer_cli`. Port-Doku `move_directory` nennt `StorageExistsError`.
  - Infrastruktur: `infrastructure/storage.py` ist die eine Fassade auf `bw_gui.files` mit Übersetzung (`port_errors()`). Alle Repositories lesen/schreiben/verschieben/löschen darüber (`read_text`, `atomic_write_*`, `ensure_dir`, `delete_file`, `delete_tree`, `move`, `file_entry`); `bw_libs.app_paths`/`safe_read` werden dort nicht mehr importiert. `LOAD_ERRORS` = `(StorageError, RuntimeError, TypeError, ValueError)`. `file_signature` über `file_entry`.
  - `safe_read.read_or_default` mit Callable ersetzt: `save_linked_lesson_yaml` parst den schon gelesenen Text und fängt nur `RuntimeError` (alle Kopf-Fehler), `lesson_index_repository` ebenso; ein Programmierfehler wird nicht mehr verschluckt.
  - Verhaltensänderungen (bewusst): `move_file`/`rename_file` überschreiben nie ein belegtes Ziel (`move` mit `REFUSE`; vorher ersetzte `shutil.move` es unter Windows still; beide Aufrufer prüfen das Ziel vorher, im Normalfall also unsichtbar). Undo/Redo-Snapshots (`command_repository`) schreiben atomar und mit LF wie alle anderen Schreibwege (vorher `write_text` mit CRLF unter Windows). Neue Plandatei mit `REFUSE`. Kalender als Text statt offenem Handle.
  - Tests: `tests/test_storage_port_errors.py` (Übersetzung, kein `OSError`, Ursache in `__cause__`, Programmierfehler unübersetzt, `REFUSE` beim Verschieben/Umbenennen/Ordner, Setup, LF-Bytes ohne Temp-Rest, `file_signature`), Index mit kaputtem Kopf und Nicht-UTF-8; Port-Fakes werfen `StorageError` statt `OSError`.
  - Guard (Etappe A, Bericht): 86 → 30 Funde; übrig sind Exporte, Assets, Tageslog und `lesson_directory.py:89` (nächste Teile). `BAUSTELLE` Abfragen → Etappe B (ARCHITEKTUR_KERN §43).
- [intern] **Einstellungs-Stores über `bw_gui.files`, Kern ohne Datei-IO (2026-12-24, bw-gui-Plan 4.2, Kursplaner Teil 1a; Nutzerentscheidung: Objekte über die Verdrahtung statt prozessweiter Bindung).**
  - Kern: `core/ports/settings_document.py` (`SettingsDocument`: JSON-Objekt als Ganzes laden/ersetzen; `SchoolWideCancellationsStore`). `UiPreferencesStore`, `PathValuesStore` (in `path_store.py`, Pfad-Arithmetik bleibt dort als reine Funktionen) und `AppStateStore` sind Klassen über diesem Port; Schlüssel, Defaults und Parsen unverändert. Die doppelte HH:MM-Auswertung ist `_parse_clock_time`, die Spaltensichtbarkeit läuft über eine Feldliste. `resolve_fachinhalte_root(unterricht_dir, values)` lädt nicht mehr selbst. Das ungenutzte `update_path_value` ist entfallen.
  - Infrastruktur: `infrastructure/config/` mit `JsonSettingsDocument` (`read_json_or_default` mit `tolerate=missing/unreadable/invalid` wie bisher `safe_read`, `atomic_write_json`; Golden-Bytes gleich, `tests/test_settings_document_golden.py`), `FileSchoolWideCancellationsStore` (aus `core/config` verschoben; Migration und Ortswechsel über `copy_file(REFUSE)`, `delete_file`, `ensure_dir`, Schreibprobe über `atomic_write_bytes(REFUSE)` + `delete_file`; `except OSError` → `FileServiceError`) und `build_settings_stores(config_dir=None)` als einzige Stelle mit Dateinamen.
  - Verdrahtung: `GuiDependencies.ui_preferences`/`.school_wide_cancellations`, `CliDependencies.path_values`; `FileSystemSubjectSourceRepository`, `FileSystemKompetenzkatalogRepository`, `FileSystemKompetenzGraphRepository` bekommen den `PathValuesStore` (Pflicht, kein Default, der die echte Config liest). GUI-Module lesen über `app.gui_dependencies`; `NewCourseWindow` bekommt `kc_defaults`, `text_font_preferences` den Store als Argument, `MainWindowPathSettingsController` nutzt den `PathSettingsUseCase` aus der Verdrahtung statt eines eigenen.
  - bw-gui-Pfad: `ensure_bw_gui_on_path()` steht jetzt in `kursplaner/__init__.py` (Infrastruktur braucht `bw_gui.files` auch in CLI/`tools/`); Guardrail `GUI_BOOTSTRAP_PATH`/`GUI_BOOTSTRAP_SEARCH_ROOTS` nachgezogen.
  - Tests: Stores mit `tmp_path`-Datei bzw. `tests/settings_test_support.py` (Dokument im Speicher); kein Test biegt mehr `_preferences_file`/`_app_state_file`/`load_path_values` um. Neu: Schreibprobe ohne Rest, Probe lässt vorhandenes Ziel unverändert, App-Status behält andere Einträge. Volle Suite grün.
  - Zeilenlimit: `wiring.py` 520, `action_controller.py` 1587, `overview_controller.py` 430 (§28 nachgetragen).
- [intern] **Ungenutzte Pop-up-Brücke entfernt (2026-12-10, Nutzerentscheidung; Nachzug von Blattwerk `87ec94b`).** `bw_libs/ui_contract/popup.py` reichte bw-guis `PopupPolicy`/`PopupPolicyRegistry` weiter; seit dem Umstieg auf den bw-gui-Overlay-Stack (2026-10-15) nutzt die App sie nicht mehr. Entfernt samt Re-Export in `bw_libs/ui_contract/__init__.py` (jetzt byte-gleich mit Blattwerk, bw-gui `test_consumer_bw_libs_in_sync` wieder grün) und den Guardrail-Einträgen; AGENTS.md, Copilot-Hinweise, PR-Vorlage und Architektur-Doc angepasst. `tests/test_popup_policy_registry.py` testete nur die Brücke und entfällt.
- Charakterisierung `bw_libs/app_paths.py` (2026-12-10, bw-gui-Plan Schritt 4.0, Commit 0a): `tests/test_atomic_write_text.py` hält das heutige Verhalten fest, bevor die Datei nach `bw_gui.files` wandert. Abgedeckt sind die Golden Bytes von Text und JSON (UTF-8 ohne BOM, Zeilenenden unverändert, `indent=2`, `ensure_ascii=False`, kein End-Newline), das Ersetzen eines bestehenden Ziels und der Temp-Name `tmp*{suffix}.tmp`. Festgehalten ist auch der bekannte Fehler, dass die Temp-Datei nach einer Ausnahme liegen bleibt; `bw_gui.files` behebt ihn, dann ändert sich der Test bewusst. Für `AppPaths.discover` sind Anlegen des Ordners, Portable-Marker-Suche nach oben, `APPDATA`-Fallback und leerer Name abgedeckt. Stellvertretend für die fünf byte-gleichen Kopien; nur `tmp_path`, `APPDATA` umgebogen.
- KH-Exportauswahl: Zielarten und Dateien (2026-12-09, Wunsch der Nutzerin; Entscheidungen: Auswahl gilt für jede geschriebene Datei, Format Markdown/PDF/beides beim LZK-Export, Merken je LZK, Zielarten auch im Ad-hoc-Export).
  - Neu `core/domain/expected_horizon_export_choice.py`: `OPTIONAL_GOAL_FIELDS`, `HorizonGoalSelection` (Stundenziel nie abwählbar, `ValueError`), `HorizonExportFormat` (`writes_markdown`/`writes_pdf`/`primary_extension`), `HorizonExportChoice`, `choice_from_lzk_yaml` (tolerant, Groß-/Kleinschreibung egal), `with_choice_fields` (Standard entfernt das Feld). LZK-Felder `Kompetenzhorizont ohne` (in `LIST_FIELDS`) und `Kompetenzhorizont als` in der LZK-Policy, nicht in den Defaults (bestehende LZKs bleiben beim Speichern unverändert).
  - `ExportExpectedHorizonUseCase`: `goals` in `build_sections`/`execute`, `_goals_for_day` liest die Felder über `included_fields` (vorher zwei feste Aufrufe für Teil-/Sonderziele).
  - `ExportLzkExpectedHorizonUseCase.execute(output_path=…, choice=…)` (vorher `markdown_path`): schreibt nur die Dateien des Formats, Merge nur mit Markdown, Ergebnis-Pfade optional, Auswahl in der LZK; `LzkHorizonProposal.stored_choice`, `default_output_path(selection, format, now=)` (ersetzt `default_markdown_path`).
  - `expected_horizon_files.existing_horizon_file` (KH-Instanz = Stamm mit `.md` oder `.pdf`), genutzt von Vorschlag, `CleanupLzkExpectedHorizonLinksUseCase` und `LessonContextController._expected_horizon_status_text`. Altfund mitbehoben: Die Statusanzeige hatte eine eigene Link-Auflösung (`_extract_wiki_stem`, nur Kursordner-Links, nur `.md`) – jetzt `resolve_horizon_link` + Vault-Wurzel.
  - GUI: Themendialog mit Abschnitten „Inhalt“ (Checkboxen) und „Dateien“ (bw-gui `RadioGroup`, nur LZK); Schriftgröße wird nur geprüft, wenn ein PDF entsteht. Flow: Vorbelegung aus `stored_choice`, Speichern-Dialog mit `primary_extension`, Undo-Erfassung nur für die Markdown-Datei, Meldungen nennen geschriebene Dateien und Inhalt (`goals_text`). Hilfetext des LZK-Buttons.
  - Bewusst so gelassen: Abgewählte, bereits bewertete Ziele bleiben im Markdown durchgestrichen (Reconciliation-Regel unverändert) – kein Datenverlust bei Bewertungen.
  - Tests: neu `test_expected_horizon_export_choice.py`; ergänzt Export-, LZK-, Cleanup-, Datei-, Dialog- und Flow-Tests (u. a. nur PDF, nur Markdown mit Zielfilter, Standard ohne Felder, PDF-only-Link bleibt).
- Halbjahres-Token aus einer Quelle (2026-12-07, Fund beim Parser-Bündeln, von der Nutzerin freigegeben): `ExportExpectedHorizonUseCase._extract_term_token`/`_schoolyear_from_term` waren inhaltlich identische Kopien von `export_date_formatting.extract_term_token`/`schoolyear_from_term`. Sie sind entfernt, der Use Case nutzt die Domänenfunktionen. Tests: Export-Tests unverändert grün.
- Altnamen-Einheit im Kurs der Nutzerin umbenannt (2026-12-07, Einmal-Aktion außerhalb des Repos, mit Freigabe): `eyxfde 2` → Zufallscode, über `RenameLinkedFileForRowUseCase` (Datei + Plan-Link). Vorher wurde per Dateinamensuche geprüft, dass nur die Plan-Datei darauf verweist. Kein Code-Anteil.
- Datums-Parser gebündelt (2026-12-07, Altfund aus dem Ordner-Fix, von der Nutzerin freigegeben).
  - Neu: `core/domain/date_parsing.py` mit `DAY_DATE_FORMATS` und `parse_day_date` (aus `export_date_formatting` verschoben, dort entfernt). Die 5 Formate schließen sich aus, die frühere unterschiedliche Reihenfolge in den Kopien änderte also kein Ergebnis.
  - Ersetzte Kopien: `overview_controller._parse_day_date` (exakte Formate jetzt über `parse_day_date`, die Such-Fallbacks für Kopftexte bleiben), `export_expected_horizon_usecase._parse_day_date` (entfernt), `day_label_format._ACCEPTED_FORMATS`, `selection_controller._format_short_date` (vollständige Kopie von `short_day_label`, entfernt), `lesson_naming.parse_mmdd`, `unterrichtsbesuch_policy.parse_ub_yy_mm_dd`, `validators.normalize_optional_start_date` (wirft weiter `ValidationError`), `plan_overview_query_usecase._parse_date` (entfernt), `course_rhythm` `ab`-Datum → `parse_plan_row_date`.
  - Verhaltensunterschiede: `plan_overview_query` akzeptiert jetzt auch Punktformate. Plan-Daten sind immer `DD-MM-YY`, praktisch ändert sich also nichts. Ein unmögliches `ab`-Datum im Rhythmus (z. B. `31-02-26`) wirft weiterhin `ValueError`, jetzt mit eigener Meldung statt der `strptime`-Meldung.
  - Bewusst getrennt (anderer Vertrag): `school_wide_cancellation_dialog.parse_flexible_date` (nur Punktformat, Jahr optional, Schaltjahr-sicher per Regex) und `timetable_change_dialog._parse_date_entry` (strikt `DD.MM.YYYY`).
  - Tests: `tests/test_date_parsing.py` (alle Formate, leer/Müll/ungültiger Tag, abgeleitete Tokens, Startdatum, Rhythmus-Fehler). Die bestehenden Tests der Aufrufer laufen unverändert, volle Suite 2092 grün.
  - Zeilenlimit: `selection_controller.py` liegt mit 296 Zeilen wieder unter dem Limit, die Ausnahme in §28 ist entfernt. Nachgeführt sind `overview_controller.py` 429 und `wiring.py` 509 (letzteres aus dem Ordner-Abgleich).
- Umbenennen prüft Namenskollisionen über beide Einheitenordner (2026-12-07, Altfund aus dem Ordner-Fix, von der Nutzerin freigegeben).
  - Ursache: `compute_rename_target → unique_markdown_path` prüfte nur `candidate.exists()` im eigenen Ordner, und der Zweig ohne Suffix-Erlaubnis in `RenameLinkedFileForRowUseCase` nur `target.exists()`. Ein Stem aus `Alteinheiten/` oder mit anderer Endung (`.ebw`) blieb unentdeckt, danach teilten sich zwei Dateien einen Link.
  - Eine Quelle: `plan_table_file_repository.managed_lesson_stems` (über `managed_lesson_dir_names`). Sie ersetzt die eigene Vereinigung in `new_lesson_path` und erreicht den Kern über den neuen Port `LessonRepository.taken_lesson_stems`. `LessonTransferUseCase.stems_reserved_for_rename(table, link)` (ohne eigenen Stem, `casefold`) speist beide Umbenennen-Zweige. `unique_markdown_path` hat dafür neu `reserved_stems`. `compute_rename_target` bekommt jetzt die Tabelle (einziger Aufrufer).
  - Tests: `test_rename_linked_file_for_row_usecase.py` prüft Kollision in `Alteinheiten/`, mit anderer Endung, Abbruch ohne Suffix und den eigenen Stem. `test_lesson_files_ebw.py` ist auf die neue Signatur umgestellt.
- Einheiten-Ordner folgt dem Datum in beide Richtungen (2026-12-07, Fehlermeldung der Nutzerin: archivierte Einheit blieb nach nachgetragenem Ausfall im Archiv).
  - Ursache: `ArchivePastLessonFilesUseCase` war die einzige Stelle, die Einheitenordner wechselt (nur beim Start, nur `Einheiten → Alteinheiten`); eine Gegenrichtung gab es nicht. Ausfall/Nachrücken/Stundenplanwechsel/Undo ändern nur Plandaten, der Undo-Verlauf lebt nur im Speicher. Deshalb gehört die Regel in den Start-Abgleich und nicht in die Verschiebe-Operationen.
  - Umbau: Der Use Case heißt jetzt `SyncLessonFoldersByDateUseCase` (`core/usecases/sync_lesson_folders_by_date_usecase.py`, Wiring-Feld `sync_lesson_folders_by_date_usecase`). Er gleicht in beide Richtungen ab. Die Regel steht nur in `lesson_directory.lesson_dir_name_for_date`. Pro Datei zählt das späteste Datum aller Zeilen, damit das Ergebnis nicht von der Zeilenreihenfolge abhängt.
  - SSOT: Die private Kopie `_parse_plan_date` ist entfernt, stattdessen gilt `plan_table.parse_plan_row_date`. Direktes `mkdir`/`rename`/`exists` ist durch den Port `LessonFileRepository` (`move_file`, `is_existing_markdown`) ersetzt.
  - `GRENZE:` Links mit Ordnerpräfix werden übersprungen (`_has_folder_prefix`), weil `_resolve_hours_link` bei verwaltetem Präfix keinen anderen Ordner probiert.
  - Befund `eyxfde 2` (Kurs der Nutzerin): Das ist keine Kollision mit dem Archiv, sondern eine Altlast aus dem Einfügen vor `c51d1ee` (Quellname plus Ziffer, nur `Einheiten/` geprüft). Das Suffix entsteht nur, wenn das Original damals noch in `Einheiten/` lag.
  - Tests: `tests/test_sync_lesson_folders_by_date_usecase.py` (umbenannt) prüft Rückweg, Rundlauf Archiv → Ausfall → Rückweg, heute, `.ebw`, belegtes Ziel, spätestes Datum in beiden Reihenfolgen, Präfix-Link und die Domänenregel.
- Textfeld-Schrift einstellbar (2026-12-07, Nutzerregel: mit bw-guis Schriftänderung muss die Einstellung in jedem Repo kommen).
  - Anlass: bw-gui `47f63f3` gibt allen `Text`-Feldern ohne eigene Schrift den Named Font `BwTextFont` (Consolas 10) statt Courier New; Kursplaner hatte dazu keine Einstellung. bw-gui `8b717bd` liefert die Felder fertig (`bw_gui.dialogs.text_font_settings`).
  - Speicher: `ui_preferences_store.TextFontSettings` (Rohwerte, `None` = nicht gesetzt, nur Typprüfung, keine Standardliterale im Kern), `load_/save_text_font_settings`, JSON-Schlüssel `text_font`.
  - GUI: `adapters/gui/text_font_preferences.py` übersetzt Rohwerte ↔ bw-gui-Werte (`stored_text_font_values`, `save_text_font_from_values`, `apply_stored_text_font`). Dialog: Sektion `display` „Anzeige“ aus `text_font_settings_fields()`. Die Schrift läuft nur über bw-guis `on_live_apply`/`on_commit` (`MainWindowPathSettingsController.on_text_font_live`/`on_text_font_commit`), nicht über den Ergebnis-Pfad; Abbrechen nach Live-Änderung speichert sie (bw-gui `TOGGLE_CONTRACT.md`). Jedes (Wieder-)Öffnen liest sie frisch (`text_font_values`).
  - Grid folgt (Nutzerentscheid): `_cell_font` liefert `TEXT_FONT_NAME`/`TEXT_FONT_ITALIC_NAME` statt `("Consolas", preview_font_size)`; `preview_font`/`preview_font_size` entfallen. Zellbreite `(day_column_width − _CELL_CHROME_PX) // text_font_char_width` statt `// 9`, damit die Zelle bei jeder Schrift in die Spalte passt (Tk misst Zeichen × Breite von „0“ plus Polster/Rahmen). Live-Änderung baut das Grid nur bei echter Änderung neu (`_applied_text_font`), Start wendet die Schrift vor `build_ui` an.
  - Zeilenlimit: Spec-Aufbau und Feldschlüssel aus `settings_window.py` nach `adapters/gui/settings_spec.py` (`build_settings_spec`, Schlüssel jetzt öffentlich); `settings_window.py` 388 → 229 Code-Zeilen. `grid_renderer.py` 692 (Ausnahmetabelle §28 nachgeführt).
  - Tests: `tests/test_text_font_preferences.py` (Speicher-Roundtrip/Fallback, Normalisierung, Commit nur Schrift, Sektion, Zell-Fonts, Grid-Neuaufbau nur bei Änderung); tote `preview_font`-Attribute aus zwei Grid-Test-Fakes entfernt.
  - Sichtbarer E2E-Schritt `step_text_font` (`tools/gui_e2e/drive_gui.py`): Zellen tragen `TEXT_FONT_NAME`/`TEXT_FONT_ITALIC_NAME`; bei Standard, Segoe UI 20, Consolas 20 und Consolas 10 fordert keine Zelle mehr Breite an als `day_column_width` (sonst liefe das Grid gegen die Kopfzeile); Wahl landet im Speicher. Lauf 2026-12-07: 43/43 PASS.
- Sequenzleiter: Datei-Code unter dem Datum (2026-12-07, Wunsch der Nutzerin).
  - `RungInfo.lesson_code` (aus `DayColumn.link` über `load_sequence_ladder_usecase.lesson_code`) ist die eine Quelle; die Formatregel bleibt allein `lesson_naming.is_random_lesson_stem`. `board_mapping._row_label` hängt den Code als dritte Zeile an (bw-gui zeigt Folgezeilen gedämpft, keine bw-gui-Änderung).
  - `GRENZE:` Einheiten mit Altnamen zeigen keinen Code (lange Namen würden die Beschriftungsspalte sprengen).
  - Tests: `test_sequence_ladder_board_mapping.py` (Beschriftung), `test_sequence_ladder_usecases.py` (Code, Altname, ohne Datei).
- Sichtbarer GUI-Test im Repo (2026-12-06, Wunsch der Nutzerin: Testumgebung sichern statt jedes Mal neu bauen).
  - Entscheidung: Ins Git kommt, was die Umgebung definiert (statische Fixture `tools/gui_e2e/fixture/`, `build_env.py`, `drive_gui.py`, `run.py`), nicht die gebaute Kopie (wäre doppelter Code und sofort veraltet). `run.py` baut sie bei jedem Lauf in Sekunden aus dem aktuellen Stand.
  - `build_env`: Code und `bw-gui/src` (Pfad über `ensure_bw_gui_on_path`) kopieren, Fixture kopieren, UB-Datei und UB-Übersicht über das UB-Repository erzeugen (Format nur dort), eigene `config/paths.json`; Ziel `<Temp>/kursplaner_gui_e2e`, keine Maschinenpfade im Repo. `COURSE_PLAN` ist die einzige Pfadangabe zum Testkurs, der Treiber bekommt sie übergeben.
  - `drive_gui`: ersetzt nur die Dialog-Instanzen aus `dialog_services`; jeder unerwartete Dialog und jede Fehlermeldung ist ein Fehlschlag; Exit-Code 0 nur bei allen PASS. Stand: 37/37.
  - Testkurs heißt „Testkurs 26-2“ (Halbjahr im Namen, sonst meldet der Sequenz-Abgleich einen Fehler), Termine 2027 (der Start archiviert vergangene Einheiten).
- Link ohne Datei ist terminfest (2026-12-06, Fund aus dem sichtbaren E2E-Lauf: `[[fehlt00]]` rückte bei der Ausfall-Rücknahme nach, obwohl `DayColumn.status` ihn als Fehler zeigt und Fehler-Einheiten fest sein sollen).
  - `wiki_links.has_wiki_link_syntax` als einzige Regel „Zelle verweist auf eine Einheit“ (vorher privat in `DayColumn._has_link_ref`); `PlanCommandsUseCase.is_pinned_row` nutzt sie für Zeilen ohne auflösbare Datei.
  - Tests: `test_plan_row_payload.py` (Fake `_NoLinks` zeigt jetzt auf eine gewöhnliche Datei, neu `_NoFiles` und Test für Link ohne Datei).
- [intern] Auswahldialog nur noch über `dialog_services.choicedialog` (2026-12-06, Freigabe der Nutzerin): Kompetenznetz-Importleiste, Sequenzleiter-Controller und -Host erzeugten je eine eigene `ChoiceDialogService()`. Tests patchen jetzt die gemeinsame Instanz (`test_kompetenzgraph_import_bar.py`, `test_sequence_ladder_host.py`).
- Ausfall mit Verschieben, Altfunde 1/2 (2026-12-06, Schritt 8, ARCHITEKTUR_KERN §40).
  - Passungsprüfung: Der Ausfall kannte nur „Datei löschen?“ (außerhalb des Tracked Write, Link blieb stehen) und wandelte eine behaltene Einheit in `Stundentyp: Ausfall` um (Datenverlust, Rücknahme wirkungslos, weil `DayColumn.is_cancel` auch den YAML-Typ prüft). Entscheidung als Parameter `AusfallUnit` am Use Case statt Dateioperation im Controller.
  - `ConvertToAusfallUseCase` (wiring: +`lesson_file_repo`, `ub_repo`, `unit_warnings`): `has_unit`, `unit_is_pinned`, `shift_count`, `paths_before`, `execute(unit=)`; `shifted_warning_text`, `DATELESS_TARGET_TEXT`. Die Warnung schreibt `UnitWarningsUseCase.add`, die UB-Umdatierung `ub_redating`.
  - GUI: `lesson_conversion_controller._ask_ausfall_unit` (`choicedialog`, „löschen“ nur mit Datei); Fehler als Meldung.
  - Vertretungsmaterial: keine Code-Änderung nötig, `field_is_relevant_for_day` prüft den Schlüsselsatz der Datei; behaltene Unterrichtseinheiten haben das Feld nicht. GRENZE: Früher umgewandelte Schatten-Dateien bleiben `Stundentyp: Ausfall` (Rücknahme zeigt sie weiter als Ausfall).
  - Tests: neu `test_convert_to_ausfall_usecase.py`.
- UB-Umdatierung als gemeinsamer Helfer, Spaltentausch datiert UBs um (2026-12-06, Schritt 7, Altfund der Nutzerin bestätigt).
  - Passungsprüfung: Die Regel lebte nur in `RenameLinkedFileForRowUseCase._sync_ub_after_lesson_rename`; Spaltentausch und die kommende Ausfall-Verschiebung bräuchten Kopien. Daher `core/usecases/ub_redating.py` (`ub_files_of_unit`, `redate_ub_of_unit`); das Umbenennen ruft es nur noch auf.
  - `MoveSelectedColumnsUseCase` (wiring: +`lesson_repo`, `ub_repo`): `ub_paths_before` (Undo-Vorher), `execute` datiert beide Zeilen um und meldet `MoveColumnsResult.ub_paths`; `column_reorder_controller` reicht beides an den Tracked Write.
  - Datumslose Zeile: kein Umbenennen (`parse_plan_row_date`), Verweise werden trotzdem angeglichen.
  - Tests: `test_move_selected_columns_usecase.py` (UB umdatiert, Undo-Pfade), Spy in `test_column_reorder_controller.py`.
- Löschen/Ausfall-Rücknahme mit Nachrücken (2026-12-06, Schritt 6, ARCHITEKTUR_KERN §40).
  - Passungsprüfung: passt; beide Use Cases bekommen `pull_following` und `pull_preview` über `PlanCommandsUseCase.plan_pull`/`pull_following_lessons`. Die Rücknahme rechnet die Vorschau auf einer Kopie (`dataclasses.replace`), weil der Termin erst ohne Marker frei ist; trägt die Zeile noch eine Einheit, rückt nichts nach.
  - GUI: `action_controller._ask_pull_following` als einzige Formulierung (Ja/Nein/Abbrechen, `PINNED_UNITS_HINT`), ohne nachrückbare Einheit keine Frage. Ein Tracked Write je Aktion (Plan-Datei genügt: Links wandern, Dateien nicht).
  - Tests: neu `test_pull_following.py`.
- Verschiebe-Kern (2026-12-06, Schritt 5 des Fehler/Warnungen-Plans, ARCHITEKTUR_KERN §40).
  - Passungsprüfung: `shift_moves` hatte schon die gewünschte Semantik (ein Termin, bis zur nächsten Lücke); es fehlten Gegenrichtung, Planende und eine Festregel. Festregel war `is_lzk_row` (nur LZK, nicht ladbare Datei = beweglich) – UBs rückten still mit.
  - `lesson_yaml_policy.is_pinned_lesson` (+`PINNED_LESSON_TYPES`) als einzige Regel; `PlanCommandsUseCase.is_pinned_row` über `load_lesson_outcome` (nicht ladbar = fest).
  - `plan_row_payload`: `_movable_slots` (gemeinsam), `shift_moves` mit virtuellem Endtermin, `apply_moves` hängt ihn an; neu `pull_moves`/`apply_pull`. `PlanCommandsUseCase.plan_pull`/`pull_following_lessons` (mit `strip_empty_dateless_rows`).
  - Meldungen: `SHIFT_FROM_CANCEL_ERROR` ersetzt „Tabellenende überschreiten“ (LZK-Umwandlung, Einfügen) und `assign_ablage_rung_usecase.NO_FREE_SLOT_ERROR`; `PINNED_UNITS_HINT` ersetzt „LZKs bleiben stehen“ in den Leiter-Dialogen.
  - Tests: `test_plan_row_payload.py` (Endtermin, Ausfall-Start, Festregel inkl. UB/nicht ladbar/Hospitation, Nachrücken, datumslose Zeilen), `test_sequence_ladder_assign_flow.py`.
- Fehler/Warnungen je Einheit, Schritt 4: Warnungs-Aktionen (2026-12-06, ARCHITEKTUR_KERN §42).
  - Passungsprüfung: passt; `warnung` ist seit Schritt 1 ein Listenfeld, geschrieben über den einzigen Feld-Schreibweg. Keine eigene Validierung: `warning_text_violation` = `list_entry_violation` auf den getrimmten Text.
  - `UnitWarningsUseCase` (wiring), Controller-Methoden `add_warning`/`edit_warning`/`delete_warning` mit gemeinsamem `_tracked_write` (auch die Reparatur nutzt ihn jetzt). Auswahl bei mehreren Warnungen per `choicedialog`. Kein Toolbar-Knopf und keine Freigabelogik: Das Menü kennt keine Freigaben; die Aktionen erklären per Hinweis, wenn sie nicht passen.
  - Guardrail: `tools/ci/guardrail_checks._check_unit_status_writes` verlangt `_tracked_write` in allen Schreibaktionen des Controllers.
  - Tests: neu `test_unit_warnings_usecase.py`; Intent- und Menütests.
- Fehler/Warnungen je Einheit, Schritt 3: Grid-Darstellung (2026-12-06, ARCHITEKTUR_KERN §42).
  - Passungsprüfung: Die Farbkette stand doppelt (`_create_text_cell`, `_apply_cell_state`), ebenso die Ausfall-Ausnahmefelder und die Kursiv-Regel. Neu `grid_cell_visual.py` (`CellVisual`, `cell_visual`, `cell_visual_for_day`, `apply_cell_visual`, `CANCEL_EXEMPT_FIELDS`) als einzige Entscheidung; beide Wege wenden nur noch an. Toter Code entfernt: Parameter `lzk_masked` (überall `False`) und die ungenutzte Delegation `KursplanerPlanDelegationMixin._create_text_cell`.
  - `lesson_kind_tints.UNIT_STATUS_TINTS` (Schlüssel = `UnitStatusLevel.value` = Kopfzustand). Kopf: `error`/`warning` vor Terminart, `unresolved` entfällt (fehlende Datei ist Fehler „Datei nicht gefunden“).
  - Tooltips: `_cell_tooltips[(Feld, Tag)]` (beim Remount überschrieben, beim Neuaufbau geleert) und Kopf-Tooltips mit `text_provider` → `_tooltip_text` (Zustand + Feldhilfe).
  - Rohtext: `row_display_mode_usecase.RAW_TEXT_FIELD` in `COMMON_ROWS`, `field_is_relevant_for_day` (nur Fehler-Spalten; dort keine YAML-Felder), `is_editable` (nie), `field_value` (Rohtext). Entscheidung gegen eine Spannzelle: Die Virtualisierung kennt nur Zellen je (Feld, Tag).
  - Verhaltensänderung: Zellen einer Spalte mit fehlender Datei sind jetzt gesperrt, wenn das Feld nicht editierbar ist (vorher eingebbar, aber ohne Wirkung).
  - Tests: neu `test_grid_cell_visual.py`; `test_tint_tokens_in_all_themes.py` (Status-Tönungen, Kopfzustände), `test_grid_renderer_next_unit_header.py`, `test_grid_renderer_column_mount.py`, `day_column_factory` (`load_issue`).
- Fehler/Warnungen je Einheit, Schritt 2: tolerantes Laden, `fehler`-Abgleich, Reparatur als Aktion (2026-12-06, ARCHITEKTUR_KERN §42).
  - Passungsprüfung: `DayColumn` kannte keinen Ladezustand, Laden war alles-oder-nichts; §41 verlangt einen schreibfreien Ladepfad. Daher Laden (`unit_load.load_unit`, schreibfrei) und Spiegeln (`SyncUnitErrorsUseCase` beim Kursladen) getrennt.
  - Port: `LessonLoadOutcome`, `load_lesson_outcome`, `sync_unit_error`, `load_partial_lesson_frontmatter`. FS-Repo: `LOAD_ERRORS` als einzige Liste, Cache trägt das Flag „veralteter `fehler`“, `load_lessons_for_rows` überspringt Fehler-Einheiten.
  - `DayColumn.load_issue` (`UnitLoadIssue`) und `status` (abgeleitet). `MissingLessonYamlFrontmatterError` und der Meldungstext-Vergleich entfallen.
  - Reparatur: `RepairLessonYamlFrontmatterUseCase.existing_type/execute(stundentyp=)` behält vorhandene Keys; GUI in neuem `unit_status_controller.py` (Intent `UNIT_REPAIR_YAML`, Menü Aktion), Art per `askchoice`. `overview_controller._ask_yaml_kind/_normalize_yaml_kind/_prompt_and_repair_missing_frontmatter` entfernt (letzteres war eine Kopie der Alias-Tabelle von `normalize_stundentyp`).
  - Fehler im Bestand behoben: `save_linked_lesson_yaml` setzte bei unparsbarem Kopf einen zweiten Kopf vor den alten (Body = ganzer Text); jetzt immer `body_after_frontmatter`.
  - Fehler-Einheiten überspringen: UB-Abgleich-Scan (sonst Warnung bei jedem Laden), Oberthema-Migration.
  - `dialog_services.choicedialog` als zentrale Instanz (die drei früheren eigenen Instanzen sind inzwischen umgestellt, siehe oben).
  - Tests: neu `test_unit_load.py`; Fake in `test_daily_course_log_usecase.py` um die Port-Methoden ergänzt; Menü- und Intent-Tests.
- Fehler/Warnungen je Einheit, Schritt 1: Schema und Statusmodell (2026-12-06, Wunsch der Nutzerin: fehlerhafte Pläne trotzdem anzeigen, Warnungen per Aktion).
  - Passungsprüfung: Das Schema verwarf jeden nicht gelisteten Key; ein typübergreifendes Feld gab es nicht. Deshalb `lesson_yaml_policy._TYPE_SPECIFIC_KEYS` + `_COMMON_OPTIONAL_KEYS` → `_ALLOWED_BY_TYPE` (abgeleitet). `warnung` ist Listenfeld (Listen-Invariante) und bleibt nur mit Inhalt erhalten.
  - Neu `core/domain/unit_status.py`: `UNIT_ERROR_KEY`/`UNIT_WARNING_KEY`, `UnitStatus`/`UnitStatusLevel`, `derive_unit_status` (einzige Rangfolge Fehler vor Warnung), `single_line_error_text` (einzeilig, Dateiname statt Maschinenpfad).
  - Neu `core/domain/frontmatter_entry.set_frontmatter_scalar`: ändert genau eine Key-Zeile (an ihrer Stelle), Rest byte-gleich; ohne Kopf neuer Kopf, unterminierter Kopf → `None`.
  - `yaml_registry`: `FrontmatterMissingError`, `FrontmatterUnclosedError`, `RequiredKeysError` (mit `keys`) als `RuntimeError`-Unterklassen statt Meldungstext-Vergleich.
  - `tools/ci/check_einheiten_schema.KNOWN_KEYS` + `UNIT_ERROR_KEY`. Tests: neu `test_unit_status.py`, `test_check_einheiten_schema.py`.
- `kc_zuordnung`: Vault-Schema-Invariante 13 gelockert (2026-12-06, Nutzerentscheidung).
  - Regel: Mehrere Einträge je Kontext (Bundesland/Schulform/Niveau/Jahrgang) sind erlaubt, wenn die Zitate verschieden sind und Anforderung und Ebene gleich.
  - `kompetenzgraph_kc_zuordnung_mapping._duplicate_issue` ist die einzige Stelle der Regel. Sie verwirft nur noch ein doppeltes Zitat oder eine widersprüchliche Einordnung (der erste Eintrag gewinnt).
  - Passungsprüfung: Kein Leser setzt einen Eintrag je Kontext voraus. Filter, Ebene, Detailbereich und Filteroptionen iterieren bzw. bilden Mengen.
  - Tests in `test_kompetenzgraph_kc_zuordnung_mapping.py`.
- Datei-Menü ohne eigenes „Beenden“ (2026-12-04, Entscheidung der Nutzerin im Blattwerk-Auftrag „Menü Bearbeiten“): bw-gui `07a7d6f` hängt an „Datei“ jetzt „Einstellungen“ und danach „Beenden“ an (`BwBaseWindow.close()`, also mit `on_close`). `_screen_menus._menu_items_file` streicht Trennlinie und eigenes „Beenden“ (`app.destroy`); `tests/test_menu_labels_from_bindings.py` angepasst.
- [intern] `GridCellPolicyUseCase` entfernt (2026-12-04, Freigabe der Nutzerin): wurde nur in `wiring` gebaut und in `GuiDependencies` gehalten, aber nie aufgerufen; `field_value`/`is_editable` waren Klone von `MainWindowLessonContextController.field_value` bzw. `RowDisplayModeUseCase.is_editable` (offener Punkt im ARCHITEKTUR_UMSETZUNGSPLAN seit 2026-08-09, dort gestrichen). Einzige Zellwert-Projektion ist damit der Controller.
- Grid-Zeile `Beobachtungsschwerpunkte` mit zwei Quellen (2026-12-04, Wunsch der Nutzerin: der UB-Beobachtungsschwerpunkt hatte keine Zelle, obwohl die Zeile per Override in der Unterricht-Ansicht stand; Entscheidung „eine Zeile, zwei Quellen“, UB-Schlüssel `Beobachtungsschwerpunkt` bleibt ohne Migration).
  - Domain: `lesson_yaml_policy.OBSERVATION_FOCUS_KEY` (ersetzt die Literale dort) und `observation_focus_from_ub(lesson_data)` als einzige Routing-Regel (UB-Link → UB-Datei, sonst Stunden-YAML). `unterrichtsbesuch_policy.ub_observation_focus` (einzige Lesestelle) und `with_ub_observation_focus` (einzige Schreibstelle); `MarkUnitAsUbUseCase` und `action_controller._ub_dialog_defaults_for_day` laufen jetzt darüber.
  - Laden: `ub_files.load_development_lists` → `load_ub_grid_values` (Dict mit `Baustellen`, `Ressourcen`, `Beobachtungsschwerpunkt`, eine Dateilesung); `LoadPlanDetailUseCase` mischt es in `day.yaml`. Der UB-Wert steht dort unter dem Singular-Schlüssel und kollidiert so nicht mit `infer_stundentyp` (erkennt Hospitationen am Plural).
  - Zellbau/Anzeige: `UNTERRICHT_ROWS` enthält die Zeile; `field_is_relevant_for_day` gibt bei UB-Einheiten nur in der Unterricht-Ansicht eine Zelle. `MainWindowLessonContextController.field_value` liest bei UB über `ub_observation_focus`.
  - Speichern: `SaveCellValueUseCase._save_to_ub_file` bündelt Listen- und Text-Sync (die Fehlermeldung gibt es nur einmal); `SyncUbDevelopmentFocusUseCase.observation_focus_from_ub`/`save_observation_focus`.
  - Nicht angepasst: `GridCellPolicyUseCase.field_value` (toter Klon), danach entfernt (nächster Eintrag).
  - Tests: `test_row_filter_grid_visibility` (Zelle nur mit UB, Filter wirkt), `test_save_cell_value_usecase` (beide Wege + fehlende UB-Datei), `test_ub_body_preserved` (`load_ub_grid_values`, Sync ändert nur den Schwerpunkt).
- Sequenzleiter-Kopfzeile (2026-12-01, Wunsch der Nutzerin 2026-11-29; Entscheidung: Kopfzeile im Board statt Felder über dem Board, kein Netz-Import in die Leitkompetenzen).
  - Domain `sequence_ladder`: `HEAD_RUNG`, `HEAD_SIDES`, `rung_name`, `SequenceLadder.head`, `side_locked`, `indexed_rungs`, `uniqueness_scope` mit eigenem Kopf-Bereich, `locked_message`/`HEAD_LOCKED_REASON` für den Kopf. `sequence_ladder_ops`: `_require_open` prüft die Zelle (`side_locked`), `_require_single_goal`, `HEAD_MOVE_MESSAGE` in `_relocate`, `_step` bleibt im Kopf, `SetIdeas` über dieselbe Sperrregel.
  - `sequence_ladder_homes`: `SequenceHeadContent`, `head_entries`/`head_with_entries`, `_head_problem`; `compose_ladder(…, head)`, `split_ladder(…, head)` → `LadderSplit.head`.
  - Use Cases: `SequenceLadderSource.read_head` + `LadderSnapshot.head`; `ladder_writes(new_head=…)` über `write_goal_and_focus_competencies`; `EditSequenceLadderUseCase` reicht den Kopf durch (Zuordnen einer Ablage-Sprosse unverändert, Kopf dort nicht beteiligt).
  - GUI: `board_mapping` (`HEAD_ROW_KEY`/`HEAD_ROW_LABEL`, `head_row`, `_cards` als gemeinsamer Kartenbau, Ton, Doppelungs-Hinweis „in der Kopfzeile“), Controller-`_locked` über `side_locked` (mit `0 <=`-Grenze für `view.rungs`; −1 hätte sonst still die oberste Sprosse getroffen), `plan_partial_refresh._touches_sequence_file`, Hilfe „keys“. bw-gui: `BoardRow.locked_lanes` (Commit `e5f2c97`).
  - Tests: neu `test_sequence_ladder_head.py` (Regeln, Rundweg, Sperre, Undo über die echte Sequenzdatei), Board-Tests (Kopfzeile, Drop-Grenze), Zeilen-Tests um die Kopfzeile ergänzt, `test_plan_partial_refresh` (Sequenzdatei-Schreiben → Ableitung mit leerer Zeilenmenge).
- Lernstrecke: Kopf wie eine Station, Thema/Ziel/Kompetenz über Symbole unterschieden (2026-11-30, Wunsch der Nutzerin: Thema als größere Überschrift, Ziel und Kompetenz klarer trennbar, das Verblassen nach unten gefiel nicht).
  - Probebilder: A Schriftschnitt (kursive Kompetenz), B Symbole schwarz, C Kompetenz hinterlegt, D Symbole mit grauer Kompetenz. Gewählt wurde D.
  - `_block_styles(scale)`/`_block_paragraphs` gelten für Kopf (`HEADER_SCALE` 1.55) und Stationen. Damit entfallen die eigenen Kopf-Formate. `_draw_station`/`_draw_date`/`_PathGeometry` sind aus `render` gezogen, `_block_height`/`_draw_block` rechnen `spaceBefore` einheitlich.
  - Kompetenz 10.5 statt 9 pt (so groß wie das Ziel), jede Kompetenz ein eigener Absatz mit ◆. Kapazität mit der Mindeststufe 0.65: 19 Stunden (vorher gut 22). `FONT_SCALES` bleibt, kleiner als etwa 7 pt wäre für ein Schülerblatt zu klein. Test auf 18 Stationen angepasst, neuer Symboltest.
- Exportart Lernstrecke (2026-11-30, Wunsch der Nutzerin: Schülerblatt mit Pfeil bis zum Sequenzziel, „Ihr könnt“/„Wir“, Datum TT.MM.JJ, A4, ohne Material; Sequenzziel Pflicht).
  - SSOT: `core/usecases/sequence_export_source.load_sequence_export` ist die einzige Stelle für Sequenzauswahl, Exportzeilen und Sequenzdatei-Sync. Vorher stand das inline in `ExportTopicUnitsPdfUseCase.execute`; der neue Use Case hätte es kopieren müssen. Satzformen über `with_sentence_prefix(..., replaces=)` und `competency_sentences(entries, prefix, replaces=)` mit `LEARNER_GOAL_PREFIX`/`LEARNER_COMPETENCY_PREFIX` (eine Regel, zwei Ansprachen).
  - `ExportLearningPathUseCase.prepare/render`: Getrennt, damit die GUI ein fehlendes Sequenzziel (`MissingSequenceGoalError`) vor dem Speichern-Dialog meldet. Ziel und Leitkompetenzen kommen frisch aus der Sequenzdatei (Sync), nicht aus der View; es gibt keine neue Repository-Methode. Der Sync schreibt die Export-Tabelle auch dann, wenn der Export blockiert wird (idempotent, wie der Hintergrund-Sync).
  - `learning_path_pdf_renderer`: reportlab-`Canvas`, Textblöcke als `Paragraph.wrap/drawOn`. `station_tops` ist eine reine Funktion: zuerst gleiche Abstände, sonst nach Textmenge, sonst `None`. Danach geht `FONT_SCALES` von 1.0 bis 0.65. GRENZE: Ein Überlauf mit kleinster Stufe ergibt `RuntimeError`, es gibt keinen Seitenumbruch (Entscheidung der Nutzerin). Sichtprüfung mit 7 und 22 synthetischen Stunden: Bei 22 passt es einzeilig mit verkleinerter Schrift.
  - GUI: `sequence_plan_export_flow.SequencePlanExportFlow` übernimmt den Sequenzplan-Ablauf unverändert aus `action_controller` (1612 → 1561 Zeilen) und ergänzt die Lernstrecke. Layout-/Format-Schlüssel sind Konstanten in `export_selection_dialog` (`PDF_ONLY_LAYOUTS` graut Markdown aus); vorher standen sie als Literale in Dialog, Controller und KH-Flow. `dialog_services.REPORTLAB_MISSING_MESSAGE` ersetzt drei Textkopien.
  - Tests: `test_sequence_export_table` (Ihr/Wir), `test_export_learning_path_usecase`, `test_learning_path_pdf_renderer`, `test_sequence_plan_export_flow`, `test_export_selection_dialog`, `test_wiring_reportlab_guard`.
- Sequenzziel im Sequenzplan-Export, wenn gesetzt (2026-11-29, Wunsch der Nutzerin; vorher bewusst nie exportiert).
  - `TopicUnitsPdfDocument.sequenzziel` (Satzanfang „Die SuS können “ über `with_sentence_prefix`) und `meta_rows()` als einzige Stelle für Kopfblock-Labels und -Auswahl (`META_LABEL_*`; Werte über `text_cell`); die Labels standen vorher doppelt in Markdown- und PDF-Renderer.
  - Export-Hinweis in `action_controller` nur noch bei leeren Leitkompetenzen. Entfernt: unbenutztes `TopicSequencePlanView.is_incomplete` (nur Tests nutzten es; kodierte „Sequenzziel Pflicht“).
  - Geplant war zusätzlich, Leitkompetenzen im Kopf über `wiki_link_display_text` anzuzeigen – entfällt: jedes Medium löst Links schon selbst auf (Markdown behält sie für Obsidian, PDF über `pdf_text`/`unwrap_wiki_links`).
  - Tests: `test_export_topic_units_pdf_usecase` (leer → keine Zeile, gesetzt → Zeile), Renderer-Tests (Markdown-Reihenfolge, PDF enthält „Sequenzziel:“), `is_incomplete`-Asserts entfernt.
- Vorrangig geförderte Kompetenz = oberster `Kompetenzen`-Eintrag (2026-11-29, Wunsch der Nutzerin: nur sie in den Sequenzplan, wie das Stundenziel links).
  - Domain: `sequence_ladder_homes.focus_from_right(entries) -> (vorrangig, weitere)` neben `goals_from_left` (einzige Stelle der Regel, leere Einträge zählen nicht); `SideRules.lead_noun` („Stundenziel“/„vorrangig geförderte Kompetenz“/`None`) als einzige Angabe, welche Seiten einen Kopfbaustein haben.
  - Export: `TopicUnitExportRow.kompetenzen` → `vorrangige_kompetenz: str`, befüllt in `build_export_rows`; `export_row_cells` zeigt nur sie. Sequenzdatei-Sync und PDF/Markdown-Export laufen beide darüber.
  - Board: `_tone` hebt den Kopfbaustein jeder Seite mit `lead_noun` hervor (bisher fest `LadderSide.INHALT`); Spaltentitel rechts „Prozessbezogen – vorrangig und weitere geförderte Kompetenzen“; Hilfe „keys“ ergänzt.
  - Verworfen: eigenes YAML-Feld für die vorrangige Kompetenz (Migration aller Einheiten, Grid/Dialoge/Policy ohne Mehrwert).
  - Tests: `test_sequence_ladder_homes` (neu `focus_from_right`), `test_sequence_ladder_board_mapping` (Hervorhebung oben rechts, Ablage nie), `test_sequence_export_table` (nur erste Kompetenz, auch in `build_export_rows`), `test_export_topic_units_pdf_usecase`.
- [intern] `bw_libs/app_paths.atomic_write_text` schreibt mit `newline=""` (2026-11-28, Freigabe der Nutzerin): unter Windows wurde aus jedem `\n` ein CRLF, obwohl der Vault LF nutzt. Gleich in allen `bw_libs`-Kopien (geprüft von bw-gui `tests/test_consumer_bw_libs_in_sync.py`); Test liegt im Kursplaner (`tests/test_atomic_write_text.py`).
- UB-Entwicklungslisten ins Frontmatter: `Baustellen`/`Ressourcen` (2026-11-28, Entscheidung der Nutzerin; Namen gewählt von ihr).
  - Domain: `UB_STEPS_FIELD = "Baustellen"`, `UB_RESOURCES_FIELD = "Ressourcen"`; neu `ub_development_lists(yaml)` (einzige Lesestelle, `raise_on_violation(..., allow_scalar=False)`) und `with_ub_development_list(yaml, field, entries)` (einzige Schreibstelle). Damit gilt die Listen-Invariante auch für UB-Felder; die „Ausnahme“ (ARCHITEKTUR_KERN) und der Mehrzeilen-Verschmelzungsfehler (Eintrag weiter unten) entfallen.
  - `FileSystemUbRepository._UB_ORDERED_KEYS` + Entwicklungslisten (leer als `[]`). `ub_markdown_sections` nur noch `# Reflexion` (`new_ub_body(reflection)`, `parse_reflection`); `parse_list_section`, `parse_development_lists`, `with_development_lists`, `text_to_list_entries` entfernt, ebenso das dadurch tote `markdown_lists.render_markdown_bullet_section`.
  - `SyncUbDevelopmentFocusUseCase`: nur noch `save_list(field, entries)` (eine Liste, Entries aus `parse_list_cell`); `load`/`UbDevelopmentFocus` entfallen, `SaveCellValueUseCase` lädt nicht mehr beide Listen vorab.
  - `LoadLastUbInsightsUseCase`: eine Schleife `_past_ub_lists` statt zwei fast gleicher; Ergebnis `subject`/`paedagogik` als `UbInsightSection` mit `labeled_lists()` (einzige Labelstelle, Labels aus `UB_*`). UB-Ansicht und „Einheit planen“ bauen ihre Überschriften nicht mehr selbst.
  - `MarkUnitAsUbUseCase` übernimmt beim erneuten Markieren die Listen aus dem bestehenden Frontmatter. Sonderfälle für UB-Felder in `GridCellPolicyUseCase.display_value` und `LessonContextController.field_value` entfernt.
  - Migration: `tools/migrate_ub_development_frontmatter.py` (alte `##`-Abschnitte → Frontmatter, Invariante vorab, `--dry-run`, wiederholbar, bricht je Datei bei Konflikt ab). Das erledigte Einmal-Tool `tools/migrate_ub_filenames.py` ist entfernt (Git-Historie).
  - Tests: neu `test_migrate_ub_development_frontmatter.py`; angepasst u. a. `test_ub_body_preserved.py`, `test_ub_markdown_sections.py`, `test_load_last_ub_insights_usecase.py`, `test_save_cell_value_usecase.py`, `test_mark_unit_as_ub_usecase.py` (Listen bleiben beim erneuten Markieren).
- Hospitation ohne `Ressourcen`/`Baustellen` (2026-11-28, Entscheidung der Nutzerin: Stunden-YAMLs tragen nie Entwicklungsfelder, die gehören allein zur UB-Datei).
  - Entfernt aus `LIST_FIELDS`, `_ALLOWED_BY_TYPE["Hospitation"]`, `default_yaml_for_type`, `infer_stundentyp` (Erkennung nur noch über `Beobachtungsschwerpunkte`), `ConvertToHospitationUseCase`, `HOSPITATION_ROWS`, `GridCellPolicyUseCase.display_value`, `DailyCourseLogUseCase`.
  - Altdaten: neues Einmal-Tool `tools/remove_hospitation_development_fields.py` (lädt/speichert über `FileSystemLessonRepository`, `--dry-run`, gibt nur Pfade aus). Lauf auf dem Vault macht die Nutzerin.
  - Tests: `test_lesson_yaml_policy_hospitation_oberthema.py` (Felder fallen weg), neu `test_remove_hospitation_development_fields.py`.
- UB-Ansicht: Kurszuordnung aus dem Unterrichtsordner, eine Stelle (2026-11-28).
  - Befund: `ActionController._unterricht_base_dir_for_ub_view` gab bei offenem Kurs den Kursordner zurück; `list_plan_markdown_files` fand darin keine Plantabellen → Kursspalte „—“, Jahrgangs-Achievements ohne Stufe. Jetzt immer `base_dir_var` (= `unterricht_dir`).
  - SSOT: `QueryUbPlanUseCase._build_course_map` und `QueryUbAchievementsUseCase._build_course_stufe_map` (lt. Docstring gespiegelt) ersetzt durch `ub_course_lookup.courses_by_lesson_stem` → `LessonCourse(course_name, stufe)`, mit Eindeutigkeitsprüfung. Der UB-Plan meldet einen doppelt verlinkten Stamm damit ebenfalls (vorher stillschweigend der erste Kurs).
  - Tests: neu `test_ub_course_lookup.py`.
- Zeilenfilter: Ansicht und Zellexistenz getrennt; Labels je Modus (2026-11-28).
  - Befund: `field_is_relevant_for_day` nutzte nur `effective_modes_for_field`. Ein Override (z. B. `Beobachtungsschwerpunkte` → `unterricht`) erzeugte bei Unterrichtsstunden bearbeitbare Zellen für Felder außerhalb ihres Schemas; `canonicalize_lesson_yaml` verwarf die Eingabe beim nächsten Laden still.
  - Jetzt: Zelle nur, wenn der Filter die Terminart zeigt **und** die Spalte das Feld hat. YAML-Felder über `allowed_keys_for_type(infer_stundentyp(day.yaml))` (Schema der Datei, nicht Terminart der Spalte: ausgefallene Unterrichtsstunden behalten Unterrichtsfelder), `Ausfallgrund` nur bei Ausfall, UB-Felder wie bisher.
  - Neu `lesson_yaml_policy.ALL_LESSON_YAML_KEYS` (Vereinigung aller erlaubten Felder); `tools/ci/check_einheiten_schema.KNOWN_KEYS` nutzt es statt eigener Vereinigung.
  - `row_defs_for_mode`: Label aus den Zeilen des angefragten Modus. Vorher gewann das erste Auftreten in `all_fields_ordered`, „Welche LZK“ war dadurch tot.
  - Tests: `test_row_filter_grid_visibility.py` (Override erzeugt keine Zelle, Ausfallgrund-Override), `test_row_display_mode_usecase_lzk_oberthema.py` (Label je Modus).
- Sequenz-Link der Plantabelle beim Kursladen aus dem YAML ableiten (2026-11-25; ARCHITEKTUR_KERN §41).
  - Befund: Im Kurs ge5 fehlte bei drei Einheiten mit `Oberthema: Dezimalbrüche` der Link `[[ge5 Dezimalbrüche]]` in `Thema/Ausfall`, obwohl der Kursplaner sie korrekt in der Sequenz zeigte. Ursache: Den Spiegel schrieb nur `PlanRegularLessonUseCase.execute_write`; `AssignAblageRungUseCase.execute` (über `LessonEditUseCase.set_lesson_oberthemen`) und `save_oberthema_cell` mit Datei setzen nur das YAML, Obsidian-Bearbeitungen sowieso.
  - Passungsprüfung: Ein gemeinsamer Schreibweg für alle Oberthema-Schreiber hätte Obsidian-Bearbeitungen nie abgedeckt, und `STUNDENPLAN_RHYTHMUS.md` beschrieb die Spalte nur als Fallback. Die Nutzerin hat „Ableiten beim Laden“ gewählt (Alternativen: gemeinsamer Schreibweg, Spiegel abschaffen).
  - Neu: `ReconcilePlanTopicLinksUseCase` (`execute(table, day_columns)` → `ReconcilePlanTopicLinksResult.changed_rows`, `is_derived_cell`); nutzt `PlanRepository.sync_thema_ausfall_to_plan_row` als einzige Regel und speichert nur bei Änderungen. Aufruf in `overview_controller.load_selected_table` nach der Oberthema-Migration, Neuladen bei Änderungen; Verdrahtung in `wiring.py`.
  - Tests: neu `test_reconcile_plan_topic_links_usecase.py` (leere/veraltete Links, LZK-Präfix, entferntes Oberthema leert, Marker/Freitext/Zeilen ohne Datei unberührt, kein Speichern ohne Änderung).
- Formulierung je Leiter-Seite: `titel_infinitiv` als Lernziel-Form (2026-11-25, Wunsch der Nutzerin; ARCHITEKTUR_KERN §37 „Formulierung je Seite“, Vault-Schema-Invariante 18).
  - Passungsprüfung: Beim Kopieren können Netz-Bausteine die Seite wechseln. „Ohne Alias = irgendeine Variante“ hätte die falsche Form auf der falschen Seite legitimiert (Einwand der Nutzerin). Stattdessen gilt „Alias = Abweichung vom Original der eigenen Seite“, und Kopieren überträgt den Alias-Zustand. Das Speichermodell `[[ID|Text]]` bleibt; die SSOT-Variante `[[ID]]` ohne Text hat die Nutzerin verworfen, weil sonst alle Leser von Einheitsfeldern vom Netz abhingen.
  - Domain:
    - `SideRules.wording` (`NetworkWording`); `network` ist daraus abgeleitet.
    - `KompetenzNode.title_infinitive` und `infinitive_title` (einziger Rückfall auf den Titel); das Mapping liest `titel_infinitiv` (Nicht-Text gibt einen weichen Fehler).
    - Neues Modul `competence_wording` (`CompetenceWording.for_side`/`alias_on`/`text_on`, `wording_of`).
    - `sequence_ladder_alias`: `resolve_alias`, `alias_problem` und `shows_original` arbeiten mit Formulierung und Seite; neu ist `CopiedBlock` (Kopierregel aus dem GUI-Controller in die Domain geholt).
  - Use Cases und GUI:
    - Port `CompetenceOriginals.original` liefert `CompetenceWording`, `SequenceLadderView.originals` ist ID → Formulierung.
    - Board-Notiz je Seite.
    - `LadderClipboard` hält einen `CopiedBlock`; `paste` belegt mit `text_for(Zielseite)` vor.
  - Titelprüfung für Titel und Lernziel-Form (`DuplicateTitleDiagnostic.form`, `TITLE_FORM_*`); die Banner-Meldung nennt die Form.
  - Tests:
    - Neu: `test_competence_wording.py`.
    - Angepasst bzw. ergänzt: Alias, Originale, Controller (Kopieren über Spalten, Reset links), Board-Mapping (Notiz je Spalte), Import, Mapping, Titelprüfung.
    - `make_node(title_infinitive=…)`.
- Sequenz als eigentliche Einheit; Mehrthemen-LZK in allen ihren Sequenzen (2026-11-21; ARCHITEKTUR_KERN §30).
  - Passungsprüfung: Die Anforderung „LZK in mehreren Leitern“ passte nicht ins Modell „eine View je Lauf“ (Grid-Blöcke dürfen nicht überlappen). Ein erster, nicht committeter Anbau mit künstlichen Ein-Zeilen-Läufen und zwei Zählweisen wurde verworfen; stattdessen ist die Sequenz jetzt die Einheit.
  - Domain: `TopicSequence.shared_rows`, `own_row_indices`, `own_member_count` (statt doppeldeutigem `member_count`), `covers_in_block`; `compute_topic_sequences` als einziger Einstieg; `find_sequence_for_row_index` Block zuerst, sonst teilende Sequenz.
  - `TopicSequencePlanView(sequence, sequence_path, sequenzziel, leitkompetenzen)` – genau eine je Sequenz, `blocks`/`oberthema` als Properties; `view_blocks` für Grid-Renderer, Sequenzfeld-Renderer, Editor und Diff-Refresh. `views_by_path` entfällt (`view_for_path`, `view_for_rows` in `sequence_choices`).
  - Leiter: `LadderContext = (TopicSequence, Tagesspalten)`; `sequence_term_days(days, sequence)`; Load/Edit/Assign-Use-Cases nehmen `sequence` statt `runs` (Assign ohne doppelten `oberthema`-Parameter). Controller merkt sich die zuletzt gesehene Sequenz für den Fall „fehlt im Kurs“.
  - Tests: gemeinsame Fabrik `tests/sequence_view_factory.py` statt Handbau in fünf Testdateien; neue Fälle für geteilte LZK (Termine, Auswahl).
- Kopf-Suche zusammengeführt (2026-11-21, Altfund aus der Verschiebe-Arbeit): `plan_table.header_index(headers, name)` (case-insensitiv, ohne Rand-Leerzeichen) ist die einzige Kopf-Suche; `PlanTableData.column_index_optional` delegiert (ignoriert jetzt auch Rand-Leerzeichen). Die siebenmal kopierte `_col_index`-Schleife entfällt in `plan_row_placement`, `row_identity`, `apply_school_wide_cancellations_to_new_rows_usecase`, `apply_timetable_change_usecase`, `school_wide_cancellation_apply/preview/revert_usecase`; Spaltennamen dort über `COLUMN_*` statt Literale. Test in `tests/test_plan_table.py`.
- Sequenzleiter „Sprosse zuordnen“: Zielarten, chronologische Auswahl, Einfügen mit Verschieben (2026-11-21; ARCHITEKTUR_KERN §37 „Ablage-Sprosse zuordnen“).
  - Ursache des Bugs „Sprosse weg, keine neue Einheit“: Ziele jenseits der direkt anschließenden Zeile ergaben eine allein stehende Einheit (Lauf der Länge 1, vom Sync verworfen); belegte Zeilen wurden überschrieben statt eingefügt. Behoben durch das erweiterte Sequenzmodell (eigener Eintrag) plus Einfügen.
  - Domain `sequence_ladder_assign`: `TargetKind` (`MEMBER`, `BLOCKED`, `FREE`, `OCCUPIED`, `LOOSE_UNIT`), `target_kind(day, member_rows)` als einzige Regel (frei = leere Nutzlast über `RowPayload.of_cells`, §40); `needs_new_unit` entfällt. `RowPayload.of_cells` ist jetzt die einzige Marker-Regel (auch für `PayloadColumns.read`).
  - `AssignAblageRungUseCase`: `targets` chronologisch (`AssignTarget`, `AssignTargets.targets`), `check`/`execute` mit `table` und `merge`; `_prepare` ist die einzige Entscheidungsstelle (FREE → anlegen, OCCUPIED/LOOSE_UNIT → `plan_shift`-Vorschau + `shift_existing_lessons_forward` + anlegen, LOOSE_UNIT+merge → übernehmen); Rollback sichert die ganze Tabelle. Neuer Konstruktorparameter `plan_commands` (Wiring).
  - GUI: `ChoiceItem` (Tk-frei) im Ablauf, `TkLadderDialogs.choose` bildet auf bw-gui `ChoiceOption(enabled=, emphasized=)` ab (bw-gui `16294e5`). Eigene Termine zusammengefasst und ausgegraut, Vorschlag hervorgehoben, Rückfragen je Zielart.
  - Tests: `test_sequence_ladder_assign.py` (Regression spätere Zeile gehört zur Sequenz, Einfügen mit fester LZK + Undo, Rollback der ganzen Tabelle, Übernehmen), `test_sequence_ladder_assign_flow.py`.
- Sequenzmodell erweitert: Sequenz = alle Läufe eines Oberthemas (2026-11-21, Entscheidung der Lehrkraft; ARCHITEKTUR_KERN §30 „Sequenz = alle Läufe eines Oberthemas“).
  - Domain `topic_sequence_runs`: `TopicSequence(oberthema, runs)`, `group_into_sequences(runs, min_members=MIN_SEQUENCE_MEMBER_COUNT)` (einzige Gruppierungsregel; Konstante aus dem Sync-Use-Case in die Domain gezogen), `find_sequence_for_row_index`; `build_export_rows_for_run` → `build_export_rows(day_columns, member_row_indices)`.
  - `SyncTopicSequencePlansUseCase`: je Gruppe eine Datei, Export über alle Mitglieder (Altfehler: bei mehreren Läufen überschrieb der letzte die Tabelle), eine View je Lauf (auch Läufe mit einer Einheit). Leiter (`views_by_path`, `sequence_term_days`), Sequenzauswahl und Grid-Spannen unverändert, da sie schon mehrere Läufe je Datei konnten.
  - `ExportTopicUnitsPdfUseCase`: ganze Sequenz (`min_members=1`, damit eine einzelne Einheit exportierbar bleibt). Test `test_export_does_not_merge_non_adjacent…` auf das neue Modell umgestellt.
  - Unverändert: Mehrthemen-LZK bleibt Mitglied genau einer Kette.
- Einheiten-Nutzlast als einziger Verschiebeweg (2026-11-21; ARCHITEKTUR_KERN §40).
  - Neu `core/domain/plan_row_payload.py`: `RowPayload` (Link + Thema-Zelle), `PayloadColumns` (`read` ohne Termin-Marker, `write` überschreibt nie einen Termin-Marker, `clear_slot_marker` nur bewusst), `swap_payloads`, reine Planung `shift_moves(table, start, is_fixed)` und `apply_moves`.
  - `PlanCommandsUseCase`: `shift_existing_lessons_forward` und `swap_contents` nur noch über die Primitive (vorher nur `Inhalt` → Thema-Zelle versetzt); neu `is_lzk_row` (gleiche Typregel wie `DayColumn.stundentyp`, `infer_stundentyp`) und `plan_shift` (Vorschau). LZKs sind feste Zeilen, außer der ausdrücklich gewählten Startzeile. Freier Termin = leere Nutzlast (vorher nur leerer `Inhalt`).
  - Schulausfall Anwenden/Rücknahme lesen/schreiben über `PayloadColumns` statt eigener Zellzugriffe. Die Stundenplanänderung baut Zeilen aus `DraftSlot` neu (kein Zeile-zu-Zeile-Kopieren) und bleibt unverändert.
  - Tests: `tests/test_plan_row_payload.py`.
- Sequenzleiter: Netz-Bausteine mit bearbeitbarem Alias, Original darunter (2026-11-21, Wunsch der Nutzerin; ARCHITEKTUR_KERN §37 „Netz-Bausteine: Alias und Original“).
  - Domain (Commit `3bfc3f4`): `collision_keys` nur noch Text (Alias) statt Text oder ID; `SequenceLadder.conflict` ohne `kompetenz_id`. `RenameBlock` erlaubt Netz-Bausteine (ID bleibt), `AddBlock.kompetenz_id` für eingefügte Kopien; Normalisierung in `sequence_ladder_ops._new_block` über `network_block_text`. Neues Modul `sequence_ladder_alias` (`resolve_alias`, `alias_problem` → `AliasProblem` mit freiem „(Kopie)“-Vorschlag nur beim Zurücksetzen per leerer Eingabe, `shows_original`).
  - Puffer: `LoadKompetenzGraphUseCase.last_snapshot`; `CompetenceOriginalsBuffer` (`core/usecases/competence_originals.py`, Port `CompetenceOriginals` in `load_sequence_ladder_usecase`) → `SequenceLadderView.originals`. `ensure_loaded` nur beim ersten `SequenceLadderHost.on_shown` der Sitzung; Kompetenznetz-Dialog/Neuaufbau frischen ihn über denselben Use Case auf. Messung (echtes Netz, 1223 Kompetenzen): Laden 0,37–0,39 s warm, 0,70 s erster Ladevorgang; 200 Nachschlagevorgänge 5 ms. Deshalb kein Laden bei jedem Einblenden.
  - GUI: `board_rows` setzt `BoardCard.note` (bw-gui `72f99a3`); Controller prüft Netz-Bausteine mit `alias_problem` und übersetzt in bw-gui `TextRejection`; `BlockTextInput.validate` ist `TextValidator`. Altfund behoben (Freigabe): `LadderClipboard` (Baustein + Original) liegt im `SequenceLadderHost` statt im Controller → Kopieren zwischen Leitern. Hilfetext und `SHORTCUT_KONFLIKTMATRIX.md` angepasst.
  - Tests: `test_sequence_ladder_alias.py`, `test_competence_originals.py` (ein Ladevorgang je Sitzung, Lesefehler, ohne PyYAML), Ops (Alias-Rename, gleiche ID mit anderem Alias, Material-Einfügen), Codec (gleiche ID/anderer Alias), Board-Mapping (Notiz nur bei Abweichung), Controller (Rename, leer = Original, Kopie-Vorschlag, Kopieren über zwei Leitern).
- Undo/Redo gezielt statt Voll-Reload (2026-11-10, Freigabe der Nutzerin; ARCHITEKTUR_KERN §39).
  - Vorher: jedes Undo/Redo → `reload_keeping_view` (Kursliste aller Pläne parsen, Plan laden mit Reparaturläufen, `_rebuild_grid`): ~8 s im 80-Einheiten-Testkurs.
  - `plan_partial_refresh.refresh_after_history_step(app, entry) -> bool`: liegen alle `entry.deltas` im geöffneten Kurs (Plandatei, verlinkte Einheiten bzw. deren Ordner, `sequence_directory_for_plan`), wird nur die Plandatei über `LoadPlanDetailUseCase.load_table` (neu, `execute` nutzt sie) gelesen; geänderte Zeilen = Plan-Zeilen-Diff ∪ `rows_linking(Deltas)`; danach `refresh_after_write(changed_rows=…)` (inkrementell + Diff-Refresh). ``False`` bei Datei außerhalb, geänderter Zeilenzahl/Kopfzeile/Metadaten oder fehlendem Eintrag → wie bisher `reload_keeping_view`.
  - `action_controller.refresh_after_file_write(entry=None)`: Undo/Redo reichen `HistoryStepResult.entry` durch; „Undo bis Eintrag“ nur bei genau einem Schritt (`UndoToRecentResult` kennt nur den letzten Eintrag).
  - Load-Reparaturen (UB-Abgleich, Oberthema-Migration, LZK-Link-Aufräumen) laufen im gezielten Weg nicht: Undo stellt einen Stand her, den die App selbst erzeugt bzw. schon geladen hatte.
  - Messung: Undo 8,2 s → 0,32 s, Redo 6,9 s → 0,29 s; Zustand nach Undo/Redo identisch mit Neuaufbau.
  - Tests: `test_plan_partial_refresh.py` (Plan + Einheit, neue Einheitsdatei im Einheitenordner, nur Sequenzdatei, Datei außerhalb, geänderte Zeilenzahl, ohne Eintrag/Plan).
- Kurskennzahlen aus einer Quelle (2026-11-10, Freigabe der Nutzerin nach Messung: `summarize_plan` war mit ~1 s/Tausch der größte Posten; ARCHITEKTUR_KERN §39).
  - `PlanOverviewQueryUseCase.summarize_plan(..., lessons_by_row=)`: `_update_selected_lesson_metrics` übergibt `{row_index: DayColumn.yaml}` aus `raw_day_columns` (bereits kanonisiert) → keine Plattenzugriffe auf Einheiten.
  - Ohne `lessons_by_row` (Kursliste, `ListLessonsUseCase`) genau ein Ladeweg `_lesson_data_by_row` über `lesson_repo.load_lessons_for_rows` (kanonisiert, signaturgecacht). Vorher zusätzlich `lesson_index_repo.load_lessons_metadata_for_rows` für Thema/Typ – wirkungslos, weil der volle Load für die UB-Erkennung ohnehin lief, und ungenau: der Index reichte nur `Stundenthema`/`Stundentyp` durch, `infer_stundentyp` erkannte eine LZK ohne `Stundentyp` deshalb nicht (Kursliste ≠ Grid).
  - `lesson_index_repo` aus Konstruktor und Verdrahtung entfernt (kein weiterer Nutzer im Use Case); `tools/benchmarks/overview_query_benchmark.py` und `tests/test_plan_overview_with_index.py` angepasst (toter Index-Aufbau entfernt, erster Test heißt jetzt `test_plan_overview_reads_topic_from_lesson_file`).
  - Tests: `test_plan_overview_lessons_by_row.py` (Ergebnis aus Tagesspalten == Ergebnis von der Platte, inkl. Ausfall, LZK, UB, Leerzeile; mit `lessons_by_row` kein Plattenzugriff), `test_overview_row_metrics_update.py` (Übergabe der Tagesspalten-Daten).
- Schreib-/Refresh-SSOT und Diff-Refresh des Grids (2026-11-10, Nutzerin: „Strg+Pfeile so langsam, SSOT verletzt?“; ARCHITEKTUR_KERN §39).
  - Befund (Messung, synthetischer Kurs 80 Einheiten/16 Sequenzen, Code-Kopie mit isolierter Config): ~1–4 s je Tausch; davon voller `build_day_columns` trotz YAML-Cache, `refresh_grid_content` (alle Köpfe doppelt über `update_header` UND `_refresh_header_styles`, jede Zelle aller Zeilen), `update_action_controls` doppelt, Kennzahlen (`summarize_plan`, separater Eintrag).
  - SSOT: `plan_tracked_write.run_plan_tracked_write` ersetzt vier `_run_tracked_write`-Kopien (Aktionen, Spaltentausch, Editor mit `include_day_index`, Umwandlungen; Registry-Neuaufbau bleibt im Aktions-Controller). `plan_partial_refresh.refresh_after_write(app, selected_index=, changed_rows=)` ersetzt drei `_refresh_after_write`-Kopien; `refresh_after_files_written` (Leiter) nutzt denselben Kern `_rederive_and_patch`.
  - Spaltentausch übergibt `changed_rows={row_a, row_b}` → `build_day_columns_incremental` (der Tausch ändert nur `Inhalt` zweier Planzeilen, schreibt keine Einheitsdatei).
  - `grid_change_refresh`: `GridSnapshot` (Spalten-Tupel, `DayColumn`s, `_row_layout` je Feld, Sequenz-Spannen-Signatur mit sichtbaren Positionen, Auswahl, `next_unit`) vor dem Collect; `refresh_grid_changes` patcht nur ungleiche Spalten (+ alte/neue Auswahl), Felder mit geändertem Layout, Köpfe der geänderten Spalten + alte/neue `next_unit`-Spalte; Fallback `refresh_grid_content()` bei anderem Spalten-Tupel/Struktur.
  - Altfund behoben (Freigabe der Nutzerin): `refresh_grid_content` baute Sequenz-Spannzellen nie nach – nach einem Tausch über eine Sequenzgrenze blieb eine veraltete Spannzelle (per Vergleich mit Neuaufbau nachgewiesen). Jetzt `GridRenderer.remount_sequence_fields` → `SequenceFieldGridRenderer.rerender_cells(with_spans=False)` (Leerzellen über den gemeinsamen Zellbaustein `_render_row_cells`, jetzt gemerkt in `_filler_cells`) + `_reconcile_sequence_field_mounts` (Spannen nur im Mount-Fenster). Neuaufbau nur, wenn Sequenzfeld-Zeilen ganz entstehen/verschwinden.
  - Altfund behoben (Freigabe): doppelte Kopf-Schleife in `refresh_grid_content` entfernt.
  - Renderer: `update_column_cells` (aus `update_column` extrahiert), `row_layout_snapshot` (über `row_defs`, ohne teure Sichtbarkeitsprüfung), `next_unit_index`.
  - Verifikation: Vergleich des sichtbaren Zustands (Zelltexte, Spannzellen mit Spalte/Breite, Leerzellen, Köpfe Text/Farbe/Relief, Zeilenhöhen, Mount-Fenster) gegen `_rebuild_grid()` – identisch, auch nach asymmetrischen Grenz-Tauschen.
  - Tests: `test_plan_tracked_write.py`, `test_grid_change_refresh.py`, `test_plan_partial_refresh.py` (Snapshot vor Collect, Reihenfolge), `test_column_reorder_controller.py` (zwei Zeilen an den Refresh).

- Sequenzplan-Export: auch Kompetenzbezug-Zellen beginnen mit „Die SuS “ (2026-11-10, Korrektur der Nutzerin – „vorrangig geförderte Kompetenzen“ meinte auch die Spalte, nicht nur die Leitkompetenzen). `document_focus_competencies`/`FOCUS_SENTENCE_PREFIX` → `competency_sentences`/`COMPETENCY_SENTENCE_PREFIX` als einzige Regel für Spalte und Kopf; `document_row_cells` nutzt sie über `COMPETENCE_COLUMN_INDEX`. Tests in `test_sequence_export_table`, `test_export_topic_units_pdf_usecase`, `test_export_topic_units_markdown_renderer` angepasst.
- Sequenzplan-Export: Satzanfänge und PDF ohne Wiki-Klammern (2026-11-10, Wunsch der Nutzerin). `sequence_export_table`: `GOAL_COLUMN_INDEX`, `GOAL_SENTENCE_PREFIX`, `FOCUS_SENTENCE_PREFIX`, `with_sentence_prefix`, `document_row_cells`, `document_focus_competencies`; `ExportTopicUnitsPdfUseCase` wendet sie nur auf das Dokument an (Sync/Sequenzdatei und `ExportTopicUnitsPdfResult` bleiben roh), damit gelten sie für PDF- und Markdown-Export. `topic_units_pdf_renderer.pdf_text` löst vor dem Escapen jeden Link über `unwrap_wiki_links` auf (vorher blieben Leitkompetenzen und eingebettete Links wie `[[Mat-GF-29|…]]` im PDF roh, weil `wiki_link_display_text` nur ganze Ein-Link-Einträge auflöst); der Markdown-Export behält Links bewusst (Obsidian). Tests: `test_sequence_export_table` (Präfixregeln), `test_topic_units_pdf_renderer` (keine `[[`/IDs im PDF-Text), `test_export_topic_units_pdf_usecase` (Dokument mit, Sequenzdatei ohne Satzanfang), Erwartungen in `test_export_topic_units_markdown_renderer` angepasst.
- Intent-Hilfen lesen ihre Taste beim Anzeigen (2026-11-10, Freigabe der Nutzerin nach dem Altfund "Tasten als Text" der anderen Apps): `ScreenMenusMixin._add_help(intent=)` baut den Tooltip mit bw-gui `HoverTooltip(text_provider=)`; `tooltip.text` bleibt der reine Hilfetext, der Provider haengt die Taste aus `_runtime_shortcuts` an. Damit entfallen die eigene Liste `ScreenBuilder._intent_help_tooltips` und `_refresh_intent_help_tooltips` (lief nach der Kuerzel-Registrierung in `_screen_shortcuts`); `set_intent_help_text` (Ausfall <-> zuruecknehmen) setzt nur noch `tooltip.text`. Sichtbar unveraendert. Guardrail-Snippet in `tools/ci/guardrail_gui_checks.py` angepasst. Test `tests/test_intent_help_tooltips_tk.py` (Hilfe vor der Bindung gebaut zeigt die Taste, getauschter Text behaelt sie, Hilfe ohne Intent bleibt reiner Text).
- Einheitsvorschau, GUI (2026-11-10, Wunsch der Nutzerin; Entscheidung: Grid wird schmaler statt verdeckt – ein echtes Overlay hätte die letzten Spalten auch bei Vollausschlag verdeckt, und die xview-Brüche hängen an der Scrollregion).
  - `unit_preview_controller.UnitPreviewController`: bw-gui `ResizableSideOverlay` + `ZoomableDocText`, `place()` in Spalte 3 des Editor-Rahmens, deren `minsize` folgt der Panelbreite (`on_resize` am Panel). Neuladen per `after_idle` gebündelt: Auswahl-Listener (nur bei anderer Datei/anderem Platzhalter) und `on_plan_changed` aus `overview_controller._publish_sequence_plans` (jede Neuberechnung, immer neu lesen). Fokussierte Einheit: Spalte der markierten Zelle, sonst `single_selected()`.
  - `unit_preview_events.py`: einzige Layout-Stelle (Feldzeilen „**Feld:** a · b“, Body über bw-gui `html_to_events`, Platzhaltertexte), Tk-frei.
  - Strg+D in `shortcut_guide.json` (`detail.toggle_unit_preview`); neues optionales Guide-Feld `allow_when_text_input` (`ShortcutGuideEntry`, an den Binder durchgereicht), weil Tks `Text` Strg+D sonst als „Zeichen rechts löschen“ ausführt. Intent nicht in `LADDER_SURFACE_INTENTS`; Menüschalter „Ansicht → Einheitsvorschau“.
  - `SearchOverlayView(..., anchor=)`: das Suchfeld steht an der rechten Kante des Spaltenkopfs (`place(in_=header_canvas)`) und damit links neben einer offenen Vorschau.
  - `ui_preferences_store`: `UnitPreviewSettings` (Breite, Schriftgröße), Schlüssel `unit_preview`.
  - Klick in die Vorschau nimmt den Fokus, aber eine deaktivierte `Text` gilt für bw-gui nicht als Texteingabe – Grid-Pfeiltasten wirken weiter.
  - Tests: `test_unit_preview_controller.py` (Event-Layout; echtes Tk mit synthetischer App: Umschalten/Spaltenreserve, Auswahl folgen ohne Doppel-Lesen, Plan-Neuberechnung, ×, Platzhalter, Breite/Zoom gemerkt), `test_menu_labels_from_bindings.py` (Menütext, Guide-Anzahl, Textfeld-Flag).
- Einheitsvorschau, Datenseite (2026-11-10, Wunsch der Nutzerin: Strg+D zeigt das Einheitsdokument gerendert; Entscheidungen: python-markdown optional, Frontmatter-Felder kompakt oben).
  - `LoadUnitPreviewUseCase.execute(path) -> UnitPreview(title, fields, body_html, body_text, error)` nur über bestehende Ports (`load_raw_lesson_frontmatter`, `read_file_content`) und Domain-Helfer (`body_after_frontmatter`, `unwrap_wiki_links`); leere Felder entfallen, Listen bleiben Einzelwerte.
  - Port `MarkdownHtmlRendererPort`, Adapter `infrastructure/rendering/markdown_html_renderer.py` (einzige `markdown`-Importstelle, `MARKDOWN_AVAILABLE`), verdrahtet als `GuiDependencies.load_unit_preview_usecase`; Mini-ADR §38, `requirements.txt` `markdown==3.10.2`.
  - Formfehler im Frontmatter (`RuntimeError` aus `parse_yaml_frontmatter`, z. B. fehlende Pflichtfelder) zeigen nur keine Felder; der Body bleibt sichtbar.
  - Tests: `test_unit_preview_usecase.py` (synthetische Dateien, echte Repositories), `test_markdown_library_import_guardrail.py`.
- Auswahl-Listener in `MainWindowUiState` (2026-11-10, Vorbereitung Einheitsvorschau).
  - `add_selection_listener(cb) -> remove`; gemeldet wird nur bei echter Änderung aus `set_selected_day_indices` (neu), `set_selected_cell`, `clear_selected_cell`. Der Property-Setter `MainWindow.selected_day_indices` delegiert an `set_selected_day_indices`.
  - Ein Haken statt Aufrufen in jedem Controller-Pfad: Fokus (`GRID_EDITOR_FOCUS_IN`), `_refresh_after_write`, Spalten-Umordnung, Konvertierung, Übersicht und Rebuild schreiben die Auswahl teils am `SelectionController` vorbei.
  - Tests: `test_ui_state_selection_listeners.py` (Meldesemantik, Abmelden, Guardrail gegen direkte Zuweisungen an `ui_state.selected_day_indices`/`.selected_cell`).
- UB-Rahmen im Grid: Token `accent` → `secondary` (2026-11-10, Wunsch der Nutzerin: Auswahlrahmen auf UB-Zellen unsichtbar; Entscheidung „Grau-Schiefer“, gestrichelt ist mit dem Tk-Highlight-Ring nicht möglich).
  - `grid_renderer._apply_ub_border` bleibt der einzige Rahmen-Stilweg für Zellen und Köpfe; `selection_bg` ist in jedem Theme eine Akzent-Variante (Steel Morning: identisch zu `accent`).
  - Tests: `test_grid_renderer_ub_border.py` (Stilweg UB-Zelle ausgewählt/nicht ausgewählt; `secondary` ≠ `selection_bg` in jedem registrierten Theme).
- Sequenzleiter: Baustein-Namen direkt im Board statt im Popup (2026-11-09, Wunsch der Nutzerin: „winzige Texteditor-Popups“; dazu bw-gui `askstring` allgemein geräumiger, Fehler inline).
  - `sequence_ladder_controller`: `LadderDialogs.ask_text` (synchron, `simpledialog.askstring`) ersetzt durch das Protocol `BlockTextInput.request(target, *, initial, validate, done)` (`TextTarget` = Kartenschlüssel oder `BoardSlot`); `_ask` baut Ziel und Prüfung (`block_text_error`, dieselbe Regel wie beim Anwenden) einmal für Anlegen, Einfügen, Umbenennen. `TkLadderDialogs` behält Hinweis/Fehler/Auswahl/Rückfrage.
  - `SequenceLadderPanel.request`: Kartenschlüssel → `CardBoard.edit_card`, Slot → `CardBoard.draft_card` (bw-gui, Entwurfsplatz an der Einfügeposition). `sequence_ladder_board_mapping.board_slot` (Umkehrung von `ladder_slot`) als einzige Übersetzung Leiter-Position → Board-Slot. Host reicht das Panel als `text_input` durch.
  - Tasten: Enter auf einem Baustein = umbenennen (`sequence_ladder_keys.activate`); Hilfetext und `SHORTCUT_KONFLIKTMATRIX.md` angepasst.
  - Tests: `FakeDialogs.request` verhält sich wie der Board-Editor (Abbruch/abgelehnter Text → kein `done`); `test_sequence_ladder_panel_tk.py` tippt in den echten Inline-Editor (Enter → Entwurf, F2 mit Fehler inline, Material per „+“, „+ “-Zeilen).
- Sequenzleiter: Material als dritte Bausteinseite, „+ “-Zeilen im Ideenfeld (2026-11-09, Wunsch der Nutzerin; Entscheidungen: zusätzlich kleines „+“ über dem Ideenfeld, beim Zuordnen anhängen).
  - Domain: Regeltabelle `sequence_ladder.SIDE_RULES` (Feld der `LadderRung`, `per_rung`, `network`, `noun`) als einzige Quelle der Seitenregeln; `LadderSide.MATERIAL`, `LadderRung.material` (letztes Feld, positionale Altaufrufe gültig), `blocks`/`with_blocks`/`is_empty` über die Tabelle, `COMPETENCE_SIDES`. `uniqueness_scope`, `conflict_message`, `block_text_error` (`[[`-Verbot nur auf Netz-Seiten) lesen sie.
  - Drei versteckte Zwei-Seiten-Annahmen behoben: `has_both_sides` (`set(LadderSide) <= sides` wäre nie mehr wahr), `_import`-Ziele, Spaltenwahl `ask_mixed_side` (bot sonst „Material“ an) – alle auf `COMPETENCE_SIDES`. `_ideas` baute die Sprosse über `LadderRung(inhalt, prozess, lines)` neu und hätte Material verworfen – jetzt `replace(rung, ideen=…)`.
  - `sequence_ladder_entries`: `block_from_entry(entry, side)` seitenbewusst (Material nie Netz-Baustein), `block_display_text` (Material per `wiki_link_display_text`, wie im Grid).
  - `sequence_ladder_homes`: `UnitContent.material` (YAML `Material`), `unit_goal_fields` → `unit_ladder_fields` (+ `Material`), `unit_entries`/`unit_with_entries` als einzige Zuordnung Seite ↔ Einheiten-Feld; `compose_ladder`/`split_ladder`/`_raw_entries`/`_unrepresentable` generisch über alle Seiten.
  - Codec: `- Material: …` über `LadderSide`-Werte, erlaubte Labels aus `_LABELS`. Zuordnen: Material angehängt ohne Doppelte, Hinweis in `overwrite_warnings`.
  - „+ “-Regel nur in `sequence_ladder_ops.split_material_lines` (führender Block, Leerraum davor erlaubt); `_ideas` legt gültige Zeilen unten im Material-Stapel an, ungültige bleiben wörtlich mit Hinweis im Ideenfeld; Undo-Label „Ideen/Material bearbeiten“.
  - Board: `LANE_IDEEN` ist `LaneKind.CARDS_TEXT` (bw-gui), `SIDE_BY_LANE[LANE_IDEEN] = MATERIAL` – Slots, Drop-Prüfung, „+“ und Navigation laufen ohne Sonderfall; `view_hints` nennt das Nomen aus `SIDE_RULES`.
  - Tests: `test_sequence_ladder_material.py` (neu: Regeln, „+ “-Zeilen, Strg+↓ über Sprossengrenze, Ablage-Rundweg, Zuordnen, echte Dateien, Board), `write_unit(material=)`, Material-Fall in `test_sequence_ladder_homes.py`, `test_kompetenzgraph_import_bar.py` an drei Spalten angepasst.
- Kompetenznetz → Leiter: Spalte wählbar für Kompetenzen mit Inhalts- und Prozessbereich (2026-11-08, Wunsch der Nutzerin; im Vault 214 Kompetenzen mit `I-`-Primärbereich plus `prozessbereiche`).
  - Domain (`sequence_ladder_import`): `has_both_sides` als einzige Stelle der Regel (Bereichsarten aller `referenced_bereich_ids` decken beide `LadderSide` ab), `mixed_side_ids` (übernehmbare IDs, für die gefragt wird), `competence_import_items(..., mixed_side=)` (nur für solche Kompetenzen; sonst Primärbereich). `ladder_import_problem` (Markierbarkeit, Hauptkompetenz-Sperre) bleibt unverändert.
  - Durchreichung `mixed_side` (Default `None` = bisheriges Verhalten): `CompetenceImportTarget.import_ids` → `_LadderTarget`/`_ChooserTarget` → `SequenceLadderHost.import_into` → `SequenceLadderController.import_competences` → `EditSequenceLadderUseCase.import_competences`.
  - GUI: `KompetenzGraphImportBar.do_import` fragt per `ask_mixed_side` (bw-gui `ChoiceDialogService`) einmal vor der Sequenzwahl; Abbrechen übernimmt nichts. Optionstitel aus `sequence_ladder_board_mapping.side_title` (liest `LANES`, keine zweite Spaltenbeschriftung). Tooltip `import_marked` ergänzt.
  - Tests: `test_kompetenzgraph_import_bar.py` (neu, Tk-frei), Domain-Tests in `test_sequence_ladder_import.py`, Host-Durchreichung, Use-Case-Test (gemischte Kompetenzen links, Titel mit `;` als Teilziel ladbar).
- Leiter Drag & Drop: Baustein landete beim Runterziehen in derselben Sprosse eine Position unter der Einfügelinie (2026-11-08, Meldung der Nutzerin).
  - Ursache: zwei Index-Verträge – bw-gui `BoardSlot.index` zählt die gezogene Karte mit, `MoveBlock.target.index` gilt nach dem Herausnehmen (Strg+↓ hält sich daran); `ladder_slot` reichte den Board-Index ungeändert durch. Zusätzlich wurde `MoveBlock(block_ref(key), ladder_slot(slot))` doppelt gebaut (`can_drop`, `controller.drop`).
  - Lösung: `sequence_ladder_board_mapping.drop_move(ladder, key, slot)` als einzige Übersetzung (Index − 1, wenn die Linie in derselben Zelle unterhalb des Bausteins liegt; Grundlage ist die angezeigte Leiter `controller.ladder`, auf der die Linie berechnet wurde). `can_drop` und `controller.drop` nutzen sie. §37-GUI-Absatz ergänzt.
  - Tests: `test_drop_index_counts_the_dragged_card_only_below_it_in_its_own_cell`, `test_drop_lands_exactly_at_the_shown_line_within_the_rung`.
- Listenzellen-Vertrag: Escape `\;` für Semikolons (2026-11-08, Wunsch der Nutzerin: Mat-GF-28 als Teilziel warf „Ungültiger Listeneintrag“).
  - Ursache: Netz-Titel mit `;` landen über die Leiter als `[[ID|Titel]]` in `Teilziele`; `list_entry_violation` verbot `;` (§33 „bewusst keine Escape-Regel“), die Einheit wurde an der Ladegrenze unladbar.
  - Lösung nur in `list_cell_text` (einzige Quelle): `;`-Regel aus der Invariante entfernt; `format_list_cell` maskiert `;` als `ESCAPED_QUICK_SEPARATOR` (`\;`), `parse_list_cell` trennt per `_QUICK_SPLIT_RE` nur an nicht maskierten `;` und löst danach auf. Andere Backslashes bleiben wörtlich (kein `\\`-Escape nötig, Rundweg trotzdem verlustfrei, auch für wörtliches `\;`). Leiter (`block_text_error`), Ladegrenzen und Prüftool erben die Änderung über `list_entry_violation`. §33 und Grid-Hilfetext angepasst.
  - Tests: Rundweg-Fälle mit `;`/`\`, Mat-GF-28-Titel, ladbare Einheit mit `;`-Teilziel; Tests, die `;` als Verstoß-Beispiel nutzten, auf `--` umgestellt. 1756 grün.
- Altfund (Freigabe der Nutzerin „Zusammenführen“): Auswahlregel aus einer Quelle (2026-11-08).
  - `day_column.valid_selection` (gültige markierte Positionen, aufsteigend) und `single_selection` (genau eine) ersetzen sieben Kopien: `selection_controller.selected_indices_sorted`, `select_first_editable_in_selected_column`, `get_single_selected_or_warn` (neu `single_selected()`), `ui_intent_controller` (Klick auf die markierte Spalte), `ActionButtonStateUseCase._selected_index`, `TrackedWriteUseCase`, `RowDisplayModeUseCase.mode_for_selection`, dazu Ausfall-Kontexttooltip (`action_controller`) und Toolbar-Icons (`toolbar_icon_styler`). Die letzten beiden zählten vorher auch veraltete Positionen mit; jetzt fallen sie wie überall weg (nur bei veralteter Auswahl anders, sonst gleich).
  - Befund für einen eigenen Auftrag (Nutzerin: „später“): Kartograph und vermutlich weitere Apps schreiben Tasten als Text in Menüeinträge (z. B. „Dokumentationssicht (Strg+Shift+D)“) – Umstellung auf `compose_menu_label` + Registry; der Kartograph bindet eine eigene bw-gui-Kopie ein und bekommt die deutsche Tastenanzeige erst nach deren Aktualisierung. Erledigt 2026-11-10 (Kartograph, Korrektor, namenfit, Bildschnitt; die bw-gui-Kopie im Kartograph war schon entfernt).
  - Test `test_day_row_lookup.py::test_selection_rules_drop_stale_positions`. 1754 grün, mypy 156.
- Leiter-Ansicht, Schritt 2+3: Sequenzleiter als Oberfläche der Detailansicht statt Popup (2026-11-08, Wunsch der Nutzerin: Wechsel wie Tisch-/Dokuansicht im Kartograph; Entscheidungen: Grid ↔ Leiter im geöffneten Kurs, Sequenz der markierten Spalte + Auswahlliste, eigene Toolbar).
  - Zustand: `MainWindowUiState.detail_surface` (`adapters/gui/detail_surface.py`, `DetailSurface.GRID/LADDER`), gemerkt über Kurswechsel und Neuladen; `is_detail_view` bleibt „Kurs offen“ (Kartograph-Modell mit zwei unabhängigen Quellen statt eines dritten Felds).
  - Tor: `LADDER_SURFACE_INTENTS` (Positivliste) + `intent_allowed`, geprüft zuerst in `MainWindowUiIntentController.handle_intent` – alle Kürzel/Menüs/Knöpfe laufen dort durch, die ~25 einzelnen `is_detail_view`-Prüfungen bleiben unberührt; neue Intents sind in der Leiter automatisch gesperrt.
  - Umschaltweg: `adapters/gui/main_view_switcher.MainViewSwitcher` (`show_overview`, `show_detail` mit gemerkter Oberfläche, `show_surface`, `toggle_ladder`); `ScreenToolbarMixin.show_course_overview/detail` dorthin verlegt (vorher zwei Pane-Wechsel dort). `ScreenBuilder` baut zwei Plätze (Toolbar über, Inhalt unter der gemeinsamen Kopfzeile); Grid (`toolbar_frame`, `grid_body` = Modusleiste + Editor) und Leiter (`SequenceLadderPanel.toolbar/body`) belegen sie; Pack-Optionen nur in `_SLOT_PACK`.
  - Intent `SHOW_SEQUENCE_LADDER` → `TOGGLE_SEQUENCE_LADDER_VIEW` (auch `shortcut_guide.json`), Menü „Ansicht → Sequenzleiter“ als Schalter; Esc → Grid über `_LadderLayer` im `SelectionLayerStack`.
  - `SequenceLadderWindow` (Popup, `NON_MODAL_POPUP`) entfernt → `SequenceLadderPanel` (eigene Toolbar: Titel, Sequenz-Auswahl aus `sequence_choices`, „Aus Kompetenznetz übernehmen…“; Hilfen über `ScreenBuilder._add_help`; `show_empty` mit `_NO_SEQUENCE`). `SequenceLadderHost`: `attach_panel`, `on_shown`, `show_for_sequence` (schaltet um), `resolve_sequence` (explizit → markierte Spalte → zuletzt gezeigt → erste), `on_sequence_plans_changed` lädt nur sichtbar; `TkLadderDialogs(app)`; `_undo/_redo` entfernt.
  - Auswahl: Grid-Spaltenauswahl ist die eine Quelle. Einblenden: Cursor auf die Sprosse der markierten Spalte (Position über `sequence_term_days`, dieselbe Regel wie die Termine); `move_cursor` ist der einzige Cursor-Weg (Klick und Pfeiltaste) und markiert über `RungInfo.row_index` → `select_row` die Spalte. Neue Mapping-Helfer `cursor_rung`, `rung_cursor`.
  - Tasten: `bind_ladder_keys(board, controller_provider, move_cursor)` per `WidgetShortcutBinder` am Board (einmal gebunden, wirkt für jede gezeigte Sequenz); eigene Strg+Z/Y-Zeilen entfallen (Hauptfenster-Bindung, Tor lässt durch).
  - SSOT-Prüfung des Diffs: „Plan-Zeilen der Auswahl“ nur in `_selected_rows` (nutzt `selected_indices_sorted`); Altfund für die Nutzerin: dieselbe Filterung „gültige Auswahl-Indizes“ in `action_button_state_usecase` und `tracked_write_usecase` (Core). Tests: `test_detail_surface.py` (Tor für jeden gesperrten Intent, Escape, Umschalter), `test_sequence_ladder_panel_tk.py` (ersetzt den Fenster-Test; Strg+Z geht ans Hauptfenster), neue Host-Tests (Sequenzwahl, Cursor ↔ Spalte, verborgene Leiter). 1753 grün, mypy 156; `ui_intent_controller` 773, `selection_controller` 313 (§28 nachgezogen).
- Leiter-Ansicht, Schritt 1: `RungInfo.row_index` (Plan-Zeile je Termin-Sprosse, `None` für „??“) als einzige Verbindung Sprosse ↔ Grid-Spalte; `adapters/gui/sequence_choices.py` (`views_by_path`, `sequence_choices`, `SequenceChoice.label`) als eine Quelle der Sequenzliste für den Auswahldialog und die kommende Leiter-Auswahlliste (vorher im Host, `SequenceLadderHost._views_by_path` entfernt) (2026-11-08). SSOT-Prüfung: keine weitere Gruppierung nach `sequence_path`, kein zweiter „N Einheiten“-Text. Test `test_sequence_choices.py`.
- Leiter-Ansicht, Vorarbeit 0e: `MainWindowSelectionController.select_row(row_index, field_key=, ensure_visible=)` als einziger Weg „Plan-Zeile → Spaltenauswahl“ (2026-11-08); `restore_plan_view` nutzt ihn, die Leiter-Sync folgt in Schritt 3. SSOT-Prüfung: übrige `set_single_column_selection`-Aufrufer arbeiten mit Positionen (Navigation, Suche), keine weitere Zeilen-Suche. `test_plan_view_state` prüft den echten `select_row`.
- Leiter-Ansicht, Vorarbeit 0d: Tasten in Menüs, Tooltips und Kürzelübersicht nur aus der Bindung (2026-11-08, bw-gui `8be53b2`).
  - Entscheidung der Nutzerin: intern englische `KeySpec`-Notation, Anzeige automatisch deutsch (bw-gui `humanize_shortcut`, eine Übersetzungstabelle). `shortcut_guide.json` verliert `display_shortcut` (29 Einträge; vorher per Skript geprüft: der Formatierer ergibt für alle exakt den bisherigen Text); `ShortcutGuideEntry.display_shortcut` ist abgeleitet, `is_ctrl_shortcut` prüft den Modifikator statt des Textpräfixes.
  - Menüs (`_screen_menus`): `_menu_label(text, intent)` über `compose_menu_label` + Registry (`shortcut_for_intent`), keine Tasten-Literale mehr; Kopieren/Einfügen zeigen die Taste der Kürzel-Intents. Neu sichtbar (Nutzerin: Aussehen darf sich angleichen): „Markdown finden…“, „Einheit leeren“, „Einheit umbenennen…“, „Als Hospitation markieren“ tragen jetzt ihre vorhandene Taste. `RUNTIME_DEBUG_INTENT` als Konstante (Bindung + Menü).
  - Tooltips: 15 Hilfetexte in `help_catalog` nannten ihre Taste selbst („ – Strg+Q“), während `_add_help(intent=)` sie nochmals anhängte (doppelt). Tasten aus den Texten entfernt, Zusätze („nicht im Textfeld“, „nur im Spaltenauswahlmodus“, „gilt auch in der Kursliste“) bleiben als Satz. Behoben: der Tooltip „Spalte nach rechts“ zeigte „Strg+Links“ (beide Richtungen teilen einen Intent) – Guide-Bindungen tragen ihre Payload als Metadaten (`shortcut_guide.binding_metadata`, einzige Übersetzung Payload → Metadaten), `_add_help(metadata=)`; Kopieren/Einfügen/KH-Export zeigen ihre Taste über `ToolbarActionDefinition.shortcut_intent` (vorher nur über den Text). Kontext-Tooltip „Ausfall zurücknehmen“ (`action_controller`, vorher Literal mit Taste) über `help_catalog["resume_ausfall"]` und `ScreenMenusMixin.set_intent_help_text`; eine Zusammensetzung `_intent_help_text`. Unbenutzte Einträge `cut`/`resume` entfernt. Guardrail-Prüftexte (`guardrail_gui_checks`) an die neue einzige Kompositionsstelle angepasst.
  - SSOT-Prüfung des Diffs: „Strg+“ nur noch in Fließtexten (Navigationshilfe, Leiter-Tastenhilfe, LZK-Dialog, ein Leiter-Hinweis) – bewusst nicht migriert. Tests: `test_menu_labels_from_bindings.py`, Tooltip-Tests in `test_help_catalog_shortcuts_and_popups.py`. 1742 grün, mypy 156.
- Leiter-Ansicht, Vorarbeit 0c: ein Warnbanner, ein Warnzeichen (2026-11-08).
  - `adapters/gui/warning_banner.py` (`WarningBanner.show(messages)`, „⚠“ je Zeile auf `warning_soft`, ohne Meldung verborgen) ersetzt vier Eigenbauten: `KompetenzGraphDiagnosticsBanner`, Leiter-Fenster, Warnzeilen in `expected_horizon_topic_dialog` und die Diagnosezeile in `school_wide_cancellation_dialog` (dort fester Hexwert `#B04A4A` statt Theme-Token entfernt). Die letzten beiden ändern nur ihr Aussehen (Freigabe der Nutzerin: „solange sich nur das Aussehen ändert, gerne mitaktualisieren“).
  - Behoben (vorbestehend): Banner behielten nach einem Theme-Wechsel die alte Farbe, weil `theme_label_token` nur einmal färbt – `WarningBanner` hängt an `register_theme_listener`.
  - `core/domain/warning_marker.py` (`WARNING_GLYPH`, `warning_text`) als einzige Quelle des Zeichens: Banner, `OBERTHEMA_INVALID_MARKER`, `list_lessons_usecase.NOT_LOADED_TOPIC` (vorher zweimal als Literal), Kursliste (`overview_controller`), Spaltenkopf bei unaufgelöstem Link (`grid_renderer`). Texte unverändert.
  - SSOT-Prüfung des Diffs: Grep auf „⚠“ – nur noch Docstrings; übrige `warning_soft`-Färbungen sind Grid-Zellen/-Köpfe. Test `test_warning_banner_tk.py` (Zeilen, Verbergen, Theme-Wechsel).
- Leiter-Ansicht, Vorarbeit 0a/0b: Plan-Zeilen-Suche und Lauf-Spanne aus je einer Quelle (2026-11-08).
  - `day_column.day_index_for_row`/`day_for_row`/`days_by_row` ersetzen sechs Kopien: `ExportTopicUnitsPdfUseCase._find_day_by_row_index` (entfernt), `AssignAblageRungUseCase`, `ExpectedHorizonTopicQueryUseCase._find_anchor`, `ExportLzkExpectedHorizonUseCase._require_lzk`, `plan_view_state.restore_plan_view`, `{day.row_index: day}` in `sequence_term_days` und `SequenceLadderHost.choose_sequence`.
  - `TopicSequenceRun.covers(row)` (über `first_row_index`/`last_row_index`, dieselbe Spanne wie die Sequenzfelder im Grid) ersetzt die `min/max(members)`-Nachrechnungen in `sequence_term_days` und `SequenceLadderHost.selected_sequence_path`. Verhalten unverändert (Mitglieder chronologisch, Zeilenindizes steigend).
  - SSOT-Prüfung des Diffs: Grep auf `row_index ==`, `{… row_index: day}`, `min/max(members)` – verbleibend nur ein Vergleich (`sequence_ladder_assign_flow`) und die Sequenzsuche über die erste Zeile (`editor_controller`, einzige Stelle). Test `test_day_row_lookup.py`.
- Spaltenkopf „nächste Einheit“: Farbe in jedem Theme, Leiter-Töne aus einer Quelle (2026-11-08, Befund aus dem Sichttest).
  - Ursache: `_apply_header_color` tönte `next_unit` mit `info_soft`, das nur die Kursplaner-Themes Ledger/Blackforge definieren; bw-gui mischte den unbekannten Namen still zu Grau (#6E7074). Seit 2026-08-25 unsichtbar, weil das Auswahl-Styling die Tönung sofort überschrieb (behoben in Teil C). Lösung nach Wahl der Nutzerin: `info`-Tokenfamilie in bw-gui (alle Themes) und `tinted_color` wirft bei unbekannten Tokens (bw-gui `b39a3b3`, zuerst pushen). Kursplaner-Code bleibt bei `info_soft`.
  - `sequence_ladder_board_mapping._TINT_KIND` (RungKind → Farbschlüssel) entfernt: `RungKind`-Werte sind seit Teil C die Terminart-Schlüssel, `_kind_tint` liest `LESSON_KIND_TINTS` direkt.
  - Test `test_tint_tokens_in_all_themes.py`: Terminart-, Toolbar- und alle Kopf-Zustandstöne in allen registrierten Themes. 1734 grün, mypy 156. Vorbestehend rot in bw-gui (unabhängig, nicht angefasst): `test_scrollable_image_preview::test_rapid_width_changes_are_debounced_into_one_render`.
- Sequenzleiter: Ablage-Sprosse einer Plan-Zeile zuordnen (2026-11-08).
  - **Domain** `sequence_ladder_assign.py`: `assign_target_error`, `needs_new_unit`, `merge_rung_into_unit` (Seite nur ersetzen, wenn die Sprosse dort Bausteine hat; Ideen anhängen), `overwrite_warnings`. `sequence_ladder_homes.term_home` aus `ladder_homes` herausgelöst (eine Regel für Leiter und Zuordnen), `locked_reason` + `locked_message(rung, reason)` (Nebenfix: echter Sperrgrund; ohne Grund nennt die Meldung jetzt auch „Termin ohne eigene, lesbare Unterrichtsdatei“), `SequenceLadder.without_rung`.
  - **Use Case** `assign_ablage_rung_usecase.py` (`targets`/`check`/`execute`): ein `run_tracked_file_action`; neue Einheit über vorab vergebenen Pfad (`LessonRepository.new_lesson_path` → `create_linked_lesson_file(lesson_path=…)`, Port erweitert), damit Undo/Rollback sie entfernen; Tabellenzeile im Speicher wird bei Fehler zurückgesetzt. Schreibschritte aus `EditSequenceLadderUseCase._writes` als `sequence_ladder_writes.ladder_writes` herausgelöst (beide Use Cases).
  - **GUI:** `board_rows` setzt `action` („→ Einheit“, Konstante `ASSIGN_ACTION_TEXT`) an gefüllten Ablage-Sprossen lesbarer Leitern; `term_label` aus `_row_label` und `rung_info` aus `rung_infos` herausgelöst (Sprossen-Label und Zielauswahl gleich). `AssignRungFlow` (Tk-frei) über `LadderDialogs.choose/confirm` (bw-gui `askchoice`/`askyesno`, Popup-Regeln wie alle `dialog_services`-Dialoge); Controller `assign_rung` schließt über `_finish` ab. Zielauswahl: Knopf-Dialog mit Vorschlag, Terminen und 6 Folgezeilen (Nutzerentscheidung; bw-gui hat keine Listenauswahl). `plan_partial_refresh`: geschriebene Plan-Datei → alle Tagesspalten aus der Tabelle im Speicher (ohne Kursliste/Ladedialog/Widget-Neuaufbau). Hilfe ergänzt. bw-gui `3a04cb1` (`BoardRow.action`) zuerst pushen.
  - Tests: `test_sequence_ladder_assign.py` (Regeln, Ziele/Kompetenzen/Ideen/Oberthema, ein Undo-Schritt, neue Einheit + Undo entfernt sie, Fehler nach Anlegen hinterlässt nichts, nur Kompetenzen lässt Ziele stehen), `test_sequence_ladder_assign_flow.py` (Vorschlag, Nein/Abbruch/Fehler schreiben nichts, Controller-Abschluss), Mapping, Refresh.
- Sequenzleiter: gezielter Refresh statt Strg+R pro Aktion (2026-11-08).
  - **Ursache:** d346f22 hatte `after_write` von `update_action_controls` auf `refresh_after_file_write` → `reload_keeping_view` gestellt: pro Drop/Strg+↑↓/Umbenennen/Ideen `_reload_course_list` (jeder Kursplan zweimal geparst: Archiv-Sync + `ListLessonsUseCase`), Ladedialog mit `update_idletasks`, voller `load_selected_table` (UB-Abgleich, ungecachter Oberthema-Read, LZK-Bereinigung, Sequenz-Sync inkl. Aufräumen aller Sequenzdateien) und `_rebuild_grid` (alle Widgets zerstört/neu). Das bw-gui-Board war nicht der Engpass (Canvas-Pool, gebündelte Renders, `can_drop` nur für den Slot unter dem Zeiger).
  - **Neu:** `adapters/gui/plan_partial_refresh.refresh_after_files_written(app, written)`: Zeilen der geschriebenen Einheiten über das neue `LoadPlanDetailUseCase.rows_linking` (aus `build_day_columns_incremental` herausgelöst – eine Vergleichsregel für beide), `collect_day_columns(rows)` (inkrementell; Sequenz-Sync + Publish lädt die Leiter einmal), `refresh_grid_content` (ohne Widget-Neuaufbau, fällt bei geänderter Struktur selbst auf `_rebuild_grid` zurück). Nur Ablage geschrieben → Grid unberührt, `_finish` lädt die Leiter selbst.
  - `SequenceLadderController.after_write` bekommt `result.written`; Host verdrahtet den gezielten Weg. Undo/Redo bleiben bei `refresh_after_file_write`.
  - **Doppelte Leiter-Reloads entfernt:** `delete()` lud nach `_finish` erneut nur fürs Cursor-Zeichnen (jetzt `_show()`, auch von `reload` genutzt); `SequenceLadderHost._undo/_redo` riefen nach dem Undo-Weg (der schon publiziert) noch `on_sequence_plans_changed()`.
  - Tests: neu `test_plan_partial_refresh.py` (nur betroffene Zeilen inkl. zweiter Zeile derselben Datei, kein `reload_keeping_view`/`_rebuild_grid`, Ablage-only, Pfadauflösung), Controller (Delete liest einmal, `after_write` bekommt die Datei), Host (Undo/Redo ohne Zweit-Reload); Fakes auf die neue Signatur.
- Stundenthema optional, ein Weg für neue Einheiten-Pfade (2026-11-08).
  - **Schema:** `Stundenthema` aus `required_keys`/`non_empty_keys` von `yaml_registry.LESSON_SCHEMA` (vorher brach eine einzige leere Einheit das Laden des ganzen Kurses ab; Fehler erst in `overview_controller` gefangen). `canonicalize_lesson_yaml` schreibt den Schlüssel über `default_yaml_for_type` weiterhin immer (fehlend → `""`).
  - **Kein stiller Ersatz mehr:** `canonicalize_lesson_yaml(topic_hint=…)` und der Fallback „Neue Stunde“ entfernt; `load/save_linked_lesson_yaml` übergaben den Stem (Ursache für „Thema geleert → Dateicode“). `LoadPlanDetailUseCase._ensure_valid_lesson_yaml` ohne `topic` (Nachfüllen aus dem Link-Ziel und `extracted_topic`-Rest aus der Zeit `Gruppe mm-dd Titel` entfernt). `RepairLessonYamlFrontmatterUseCase` legt ein leeres Thema an statt des Stems.
  - **Platzhalter beim Anlegen entfernt:** `create_linked_lesson_file` (`sanitize_hour_title(topic) or "einheit"`), `create_lzk_lesson` (`or "LZK"`), `update_regular_lesson_content`, `ConvertToHospitationUseCase` („Hospitation“, zweimal), `EditorController.ensure_link_for_day`, `PlanRegularLessonUseCase.build_dialog_context` und tote `topic_initial` („Unterrichtseinheit“), `LessonConversionController` (Vorbelegung, Abbruch bei leerem Thema), `LessonBuilderDialog._accept` (Pflichtmeldung). Thema läuft nie mehr durch `sanitize_hour_title`; die Funktion ist nur noch Dateinamen-Helfer (Fallbacks unverändert). Der erzeugte LZK-Titel („LZK Fach Gruppe HJ n“) bleibt.
  - **Einfügen, SSOT Namensvergabe:** neue Einheiten-Pfade nur über `plan_table_file_repository.new_lesson_path` (Port `LessonRepository.new_lesson_path`) – genutzt von `create_linked_lesson_file` und `LessonTransferUseCase.new_pasted_lesson_path`. Entfernt: `next_unique_stem_path` (lieferte `<quellstem> 2`, verletzte das Zufallscode-Format) und die Thema-Nummerierung/Stem-Übernahme in `write_pasted_lesson`; `source_stem`/`preferred_stem` aus Adapter, `LessonTransferFlow` und `PasteLessonUseCase` entfernt. `lesson_dir_for_table` delegiert an `resolve_lesson_dir` (kein zweites `"Einheiten"`-Literal). `unique_markdown_path` bleibt nur für „Einheit umbenennen“.
  - **CI-Schema-Check:** `tools/ci/check_einheiten_schema.py` ersetzt `check_einheiten_schema_consistency.ps1`, das Pflichtfelder, Stundentypen und erlaubte Felder kopierte (die Kopie war schon veraltet: `Sonderziele` fehlte, `.ebw` wurde nicht geprüft). Regeln kommen jetzt aus `LESSON_SCHEMA`, `allowed_keys_for_type`, `lesson_files`, `lesson_directory` und dem neuen `lesson_naming.is_random_lesson_stem`. Ohne Argument wie bisher Vault-Suche bzw. SKIP; mit Argument prüft er einen beliebigen Ordner (Tests). Workflow, README, Governance-Doc umgestellt.
  - **Spaltenkopf:** `DayColumn.header_content` fiel bei leerem Thema auf `content_marker_text()` zurück – bei Einheiten der Dataview-Link mit dem Dateicode (vorher unerreichbar, weil das Thema nie leer war). Jetzt: Spalte mit Einheiten-Datei → Terminart aus `lesson_type()` (leer bei Unterricht); Marker-Text nur für Spalten ohne Datei.
  - Doku: README (Pflichtfelder, Dateinamen – Nebenfix: zwei veraltete Stellen „Lerngruppe mm-dd Titel“), Governance-Doc, ARCHITEKTUR_KERN (Datenvalidierung, §32).
  - Tests: neu `test_optional_stundenthema.py` (Schema, Kanonisierung, Laden eines Kurses, Leeren der Zelle, Anlegen ohne Platzhalter, `new_lesson_path` meidet `.ebw`/Archiv-Stems), `test_check_einheiten_schema.py`; angepasst: Einfügen (`test_lesson_transfer_usecase`, `test_lesson_files_ebw`, Paste-Stubs), Hospitation. 1681 grün, mypy 156 (unverändert).
- SSOT-Altfunde, Teil D: Listenfelder in Kompetenzhorizont und Tageslog (2026-11-07).
  - `ExportExpectedHorizonUseCase._parse_text_list` entfernt: Teil-/Sonderziele über `lesson_list_entries` (Tagesspalten sind über `LoadPlanDetailUseCase` kanonisiert, Listenfelder also immer `list[str]`). Die alte Zerlegung an „|“/Zeilenumbruch griff nur für Text und hätte ein „|“ in einem Ziel zerteilt.
  - `DailyCourseLogUseCase._cells_for_unit`: eigene Listenfeld-Menge durch `lesson_yaml_policy.LIST_FIELDS` ersetzt (gleiches Ergebnis für die Felder des Tageslogs).
  - Test: „|“ im Teilziel bleibt ein Ziel. 1670 grün, mypy 156.
- SSOT-Altfunde, Teil C: Terminart und Spaltenkopf aus je einer Quelle (2026-11-07).
  - **Terminart:** Die Rangfolge Ausfall > Hospitation > LZK > YAML-Typ stand achtmal im Code (`topic_sequence_runs.row_lesson_type`, `RowDisplayModeUseCase.infer_day_mode`, `DailyCourseLogUseCase._status_for_unit`, `UiIntentController.intent_commit_column`, `GridRenderer._header_visual_state`, `ColumnVisibilityProjectionUseCase._kind_for_day`, zweimal `SelectionController`). Jetzt nur `DayColumn.lesson_type()` (+ `lesson_kind()`); `row_lesson_type` entfernt (Aufrufer: Sequenzläufe, Sequenz-Export, PDF-Export, Sequenzleiter). Schlüssel nur in `core/domain/lesson_kinds.py`; `MODE_*`, `ColumnVisibilityProjectionUseCase.KIND_*`, `lesson_kind_tints.KIND_*` und `RungKind` verweisen darauf (`_KIND_BY_LESSON_TYPE` entfernt). Typfarben-Ketten im Renderer (Kopf, ausgeblendete-Spalten-Marker) über `LESSON_KIND_TINTS[kind]`. `DayColumn.stundentyp` als `LessonType` annotiert (war `str`).
  - Verhaltensneutral geprüft (nur Zählung): bei allen 140 lesbaren echten Einheiten stimmen roher und abgeleiteter Stundentyp überein; die Unterschiede der alten Kopien (z. B. `Stundentyp: a`) kommen im Bestand nicht vor. Tageslog-Status bleibt `stundentyp.lower()`.
  - **Spaltenkopf (Fehler behoben):** `SelectionController.refresh_header_styles` lief direkt nach jedem Grid-Aufbau und bei jedem Auswahlwechsel, kannte aber weder die `next_unit`-Tönung noch die UB-/Datumslos-Rahmenstärke – beides wurde sofort überschrieben. Einziger Stilweg jetzt `GridRenderer.apply_header_style` (Auswahl, sonst `_header_visual_state` + Rahmen); `update_header`, `refresh_header_styles` und `_apply_single_header_style` delegieren. Erledigt zugleich den §28-Refaktorierungskandidaten (`selection_controller` 356 → 305, `grid_renderer` 754 → 749, `ui_intent_controller` 772 → 768).
  - Zellfarben bewusst nicht vereinheitlicht: „Ausfall“ ist dort feldabhängig (`Vertretungsmaterial`/`Ausfallgrund` ausgenommen), keine Kopie der Terminart-Regel.
  - Tests: neu `test_lesson_kinds.py` (Schlüssel bei allen Konsumenten gleich, Rangfolge), Kopf-Stil-Regressionstests in `test_grid_renderer_next_unit_header.py` (abgewählte next_unit-Spalte bekommt Tönung zurück), Fast-Path-Tests prüfen Aufrufe von `apply_header_style`. 1669 grün, mypy 156.
- SSOT-Altfunde, Teil B: Wiki-Links nur noch über `wiki_links` (2026-11-07).
  - Umgestellt: `content_markers.normalize_marker_text` (zwei Regexe → `unwrap_wiki_links`), `plan_table_file_repository._resolve_hours_link`/`validate_managed_markdown_yaml` (`LINK_RE` → `first_wiki_link`), `PlanCommandsUseCase.restore_from_cancel` (`LINK_RE` → `first_wiki_link`), `LoadPlanDetailUseCase._extract_markdown_link_target` (→ `first_wiki_link_label`), `LessonTransferUseCase.replace_or_append_first_link` (→ `first_wiki_link`/`replace_first_wiki_link`), `yaml_registry._is_valid_lerngruppe` (→ `whole_wiki_link` ohne `|`) und `_yaml_scalar_line` (`WIKI_LINK_VALUE_RE` → `whole_wiki_link`; Markdown-Link-Regex bleibt, ist kein Wiki-Link), `expected_horizon_files.resolve_horizon_link` (`_WIKI_LINK_RE` → `whole_wiki_link`).
  - Einzige Semantik-Differenz: die alten Regexe erlaubten ``[`` innerhalb eines Links, die gemeinsame nicht. Geprüft (nur Zählung): 0 von 210 echten Unterrichtsdateien betroffen.
  - Ausnahme bewusst: `tools/migrate_ub_filenames.py` sucht eine ganze YAML-Zeile mit festem Stamm (Einmal-Migration, keine Link-Erkennung).
  - Tests: `test_wiki_link_callers.py` (Aufrufstellen + Wächter „keine ``\[\[``-Regex im Paket außer `wiki_links.py`“). §37-Verweis `single_wiki_link` → `whole_wiki_link` korrigiert.
- SSOT-Altfunde, Teil A: Body-Abschnitte, UB-Dateien, Markdown-Tabellen (2026-11-07, Auftrag der Nutzerin „Altfunde sure“ nach der SSOT-Prüfung vom 2026-11-04).
  - **Body-Abschnitte:** `markdown_sections.extract_section_lines` (nur Rand-Leerzeilen weg, Einrückungen bleiben; `extract_section` baut darauf auf) und `replace_section(remove_when_empty=)`; `markdown_body_sections`/`markdown_section_files` liefern Zeilen. Brainstorming der Sequenzdatei läuft darüber (vorher eigene Kopf/Ende-Schleife; Überschrift bleibt bei leerem Inhalt). `## Inhalte`/`## Methodik`: `LessonCommandsUseCase.update_lesson_sections` ersetzt (vorher `set_lesson_markdown_sections`: hängte bei jedem Dialog-Speichern erneut an und renderte das Frontmatter neu, wodurch `.ebw` den `document_type`-Marker verlor; entfernt aus Repository, Port und `plan_table_file_repository`); leere Liste entfernt den Abschnitt (vorher verhinderte ein doppelt vorhandener Guard in `plan_regular_lesson`/`lesson_commands` das Leeren). Lesen über `read_lesson_sections` statt Dateizugriff im GUI-Adapter (`_extract_markdown_section_refs` entfernt); `_coerce_string_list` (trennte an „|“) durch `lesson_list_entries` ersetzt.
  - **UB-Dateien (Datenverlust behoben):** `mark_unit_as_ub` schrieb bei bestehender UB-Datei `reflection_text=""` und löschte so die Reflexion; alle vier Schreiber renderten den ganzen Body neu (fremder Text ging verloren). Jetzt schreibt `UbRepository.save_ub_markdown(path, yaml, body)` den Body wörtlich; Struktur nur in `ub_markdown_sections` (`new_ub_body`, `with_development_lists`, `parse_development_lists`). Markieren/Umbenennen/Kopieren reichen den Body durch, der Grid-Sync ersetzt nur die zwei Listen. Eine bestehende, nicht lesbare UB-Datei wird beim Markieren nicht mehr still überschrieben (Fehler statt blindem `except`). UB-Stamm aus dem Lesson-YAML nur über `unterrichtsbesuch_policy.ub_link_stem` (22 Lesestellen), Dateiname nur über `UbRepository.ub_markdown_path` (10 Stellen), Pfad+Listen über `ub_files.existing_ub_path`/`load_development_lists` (ersetzt zwei identische private Resolver und `LoadPlanDetailUseCase._load_ub_development_lists`); Feld-/Abschnittsnamen `UB_STEPS_FIELD`/`UB_RESOURCES_FIELD`/`UB_REFLECTION_HEADING`/`UB_LESSON_KEY`; `markdown_lists.markdown_bullet_lines`. Die Listenfeld-Kopie in `lesson_context_controller` nutzt `RowDisplayModeUseCase.list_like_fields()`.
  - **Markdown-Tabellen:** `core/domain/markdown_tables.py` (neu) ersetzt drei Kopien von Zeilen-/Trennzeilen-/Blockerkennung (`plan_table_markdown_io`, `sequence_plan_repository`, `expected_horizon_markdown_reader`) und zwei Maskierungen (`markdown_text`, `ExpectedHorizonMarkdownRenderer._escape_cell`); Migrationswerkzeug angepasst. Behobener Fehler: der KH-Reader zerlegte naiv an jedem „|“, obwohl der Renderer `\|` schrieb – ein „|“ in einem Ziel verschob die übernommenen AFB/Aufg/Pkte. Maskiert wird nur `|` ↔ `\|` (Obsidian-Form), andere Backslashes bleiben unverändert. Echte Kurstabellen (7 Dateien, 256 Zeilen) enthalten weder `\|` noch Alias-Links noch Backslashes – byte-neutral (Test: Rundweg).
  - **Wiki-Links (Vorgriff auf Teil B):** eine private Regex in `wiki_links` mit `first_wiki_link`, `whole_wiki_link` (ersetzt `single_wiki_link`), `first_wiki_link_label`, `unwrap_wiki_links`, `remove_wiki_links`, `replace_first_wiki_link`; genutzt bereits von `extract_wiki_link_target`, `wiki_link_display_text`, Inhalte/Methodik-Lesen und dem Ausfallgrund-Prefill.
  - Tests: neu `test_markdown_tables.py`, `test_ub_body_preserved.py`, `test_lesson_inhalte_methodik_sections.py` (ersetzt den GUI-Lesetest), Regressionstest „erneutes Markieren behält Reflexion“, Brainstorming-Einrückung, Link-Operationen; UB-Test-Setups auf `new_ub_body`. 1653 grün, mypy 156, `lesson_conversion_controller` 515 → 484 Zeilen.
- Sequenzleiter ↔ Einheiten synchron (2026-11-04, Auftrag der Nutzerin „Leiter links Lern-/Teilziele, rechts Kompetenzen, Änderungen übertragen sich auf die Einheiten; besondere Wichtigkeit auf den SSOTs“; Plan „Einheit = einzige Quelle“). Die Leiter ist jetzt eine Sicht auf die Einheiten; Details §37.
  - **Domain:** `sequence_ladder_homes` (neu) legt allein fest, wo eine Sprosse lebt (`UnitHome`/`MarkerHome`/`AblageHome`, `ladder_homes`), setzt zusammen (`compose_ladder`) und verteilt zurück (`split_ladder`, Vergleich je Einheit und Teil, unveränderte Bausteine behalten ihren gespeicherten Eintragstext); Positionsregel nur in `goals_from_left`; Feldnamen nur in `unit_content_from_yaml`/`unit_goal_fields`. `sequence_ladder_entries` (neu, aus dem Codec herausgelöst): Eintrag ↔ Baustein für Einheiten und Ablage; Netz-Baustein nur bei `[[ID|Titel]]`. `sequence_ladder`: `locked_rungs`, `collision_keys` (einzige Kollisionsregel; `conflict`, `duplicate_groups`, Zusammensetzen nutzen sie), `duplicate_groups` (zusammenhängende Altbestand-Doppelungen), `block_text_error` prüft den Listenvertrag. `sequence_ladder_ops`: gesperrte Sprossen abgelehnt bzw. übersprungen (Strg+Pfeil, Import), Eindeutigkeitsprüfung beim Verschieben nur bei Bereichswechsel. Codec speichert nur noch die Ablage (`- Ablage n`).
  - **SSOT-Prüfung (auf Hinweis der Nutzerin je Package):** Terminart → `rung_kind` übersetzt nur `topic_sequence_runs.row_lesson_type` (vorher eigene Ableitung mit anderer Reihenfolge LZK/Hospitation); Einzel-Link-Erkennung → neu `wiki_links.single_wiki_link` (auch `wiki_link_display_text` nutzt sie; keine eigene Regex im Leiter-Code); Listenfeld-Lesen → `lesson_yaml_policy.lesson_list_entries` (ersetzt `topic_sequence_runs._yaml_list_field` und eine geplante Kopie); Listenvertrag beim Schreiben nur über `canonicalize_lesson_yaml` (keine zweite Prüfung); Feld-Schreiben → `LessonEditUseCase.set_lesson_fields` als einziger Weg (auch `set_lesson_field`, `set_lesson_duration`; kopiert die Daten statt das gecachte Dict zu verändern); Body-Abschnitte → `markdown_body_sections` (rein; verbindet `split_frontmatter_block` und `markdown_sections`, deren Verträge unberührt bleiben) + `markdown_section_files` (I/O), genutzt von `## Ideen` und der Ablage (vorher je eigene Lese-/Ersetzungslogik im Repository); Neuladen nach Dateischreibvorgang → `ActionController.refresh_after_file_write` (vorher privat `_refresh_after_history_step`, derselbe Weg wie Undo/Redo); `can_drop` fragt `apply_ladder_operation(MoveBlock)` statt Regeln zu wiederholen; Gruppierung der Doppelungen in der Domain, GUI formuliert nur.
  - **Use Cases/Infrastruktur:** `SequenceLadderSource` (neu) einzige Lesestelle für Laden und Bearbeiten; `EditSequenceLadderUseCase` schreibt nur geänderte Teile in einem `run_tracked_file_action`; `HistoryUseCase.run_tracked_action(rollback_on_error=True)` setzt bei einer Exception alle erfassten Dateien byte-genau zurück (nur von `run_tracked_file_action` eingeschaltet). Ports: `LessonRepository.read/write_lesson_section`, `SequencePlanRepository.read/write_ladder_ablage` (vorher `read/write_sequence_ladder`). `yaml_registry.split_frontmatter_block` (verlustfrei, teilt `_frontmatter_bounds`).
  - **GUI:** Mapping setzt `BoardRow.locked`, `CardTone.EMPHASIS` (oberster linker Baustein einer Unterrichts-Sprosse), `CardTone.WARNING` (Altbestand), Banner über `view_hints`; Controller lädt nach einem Schreibvorgang genau einmal neu (Zähler statt Doppel-Reload), fragt bei gesperrten Sprossen nicht nach Text; Host übergibt `refresh_after_file_write`. Offene Grid-Bearbeitungen sind vor Leiter-Aktionen gespeichert (Commit bei Fokusverlust, `grid_pointer_groups`).
  - **Erhebung echter Daten (nur Anzahlen):** 39 Unterrichtseinheiten in `Einheiten`-Ordnern, keine Links in Zielen/Kompetenzen, kein mehrzeiliges Stundenziel, keine leere-Stundenziel-mit-Teilzielen-Einheit, keine Doppelung innerhalb einer Einheit, kein `## Ideen`-Abschnitt; 2 Einheiten nicht parsebar (unverändert, nicht angefasst).
  - **Offene SSOT-Altfunde (nicht migriert, der Nutzerin gemeldet):** Body-Abschnitte: `## Brainstorming` (eigene Kopf/Ende-Schleife in `sequence_plan_repository`), `_extract_table_blocks`/`_is_separator_row` doppelt (`sequence_plan_repository`, `plan_table_markdown_io`), UB-Body (`save_ub_markdown` rendert den ganzen Body neu, fremder Body-Text geht verloren), `set_lesson_markdown_sections` (hängt `## Inhalte`/`## Methodik` an statt zu ersetzen, rendert Frontmatter neu und verliert den `.ebw`-Marker), `lesson_conversion_controller._extract_markdown_section_refs` (Dateizugriff im GUI-Adapter). Link-Regexe außerhalb `wiki_links` an acht Stellen (`content_markers`, `plan_table_file_repository`, `plan_commands_usecase`, `load_plan_detail_usecase`, `lesson_transfer_usecase`, `yaml_registry`, zweimal `lesson_conversion_controller`). Terminart-Ableitung vierfach (`row_lesson_type`, `RowDisplayModeUseCase.infer_day_mode`, `DailyCourseLogUseCase._status_for_unit`; die Leiter nutzt jetzt `row_lesson_type`).
  - Tests: neu `test_sequence_ladder_homes.py`, `test_markdown_body_sections.py`, `sequence_ladder_test_support.py` (synthetische Sequenz mit echten `.md`/`.ebw`-Einheiten); Use-Case-, Controller-, Mapping-, Ops-, Codec-, Repository-, Wiki-Link-Tests erweitert. 1633 grün, mypy 156 (unverändert), Guardrails ok.
- Exporte zeigen Link-Titel (2026-11-04, Nebenfix aus dem Plan „Sequenzleiter ↔ Einheiten“): Netz-Bausteine landen künftig als `[[ID|Titel]]` in `Stundenziel`/`Teilziele`/`Kompetenzen`. Alle drei Exporte nutzen dafür `wiki_links.wiki_link_display_text` als einzige Anzeigeregel: `sequence_export_table` (aus `material_cell` wird `entries_cell` für Kompetenzen und Material, das Stundenziel läuft über die Anzeigeregel; die Domain-Zeile `TopicUnitExportRow` bleibt roh), `ExportExpectedHorizonUseCase._goal_text` (Anzeigetext, dann Kompetenz-Präfix entfernen) und `DailyCourseLogUseCase._LINK_DISPLAY_FIELDS` (Stundenziel, Kompetenzen; wie beim Oberthema trägt der Tageslog den Anzeigetext, Material bleibt roh). Offen und nicht angefasst: `ExportExpectedHorizonUseCase._parse_text_list` trennt Text-Werte an „|“ (widerspricht dem Listenvertrag, betrifft aber nur nicht kanonisierte Skalarwerte); der Tageslog führt eine eigene Liste der Listenfelder statt `LIST_FIELDS`.
- Toter Umbenennungs-Pfad entfernt (2026-11-04, Auftrag der Nutzerin): `SaveCellValueUseCase.build_edit_plan` setzte `should_rename_topic` fest auf `False`; der Zweig in `execute` (Umbenennen der Einheit über `RenameLinkedFileForRowUseCase`), die Planfelder `desired_stem`/`rename_target_preview`, die Parameter `allow_rename`/`allow_plan_save_for_rename` sowie `SaveCellConfirmationPlan`/`build_confirmation_plan` (kein Aufrufer) sind entfernt, ebenso die Konstruktor-Abhängigkeit und ihre Verdrahtung. `RenameLinkedFileForRowUseCase` selbst bleibt – er wird von `action_controller` und `lesson_context_controller` weiter genutzt. Der Test, der nur den toten Zweig prüfte, ist entfallen; übrige Tests ohne die Argumente.
- Kompetenz-Auswahldialog (2026-11-04, Nebenfix im Auftrag der Nutzerin): `MainWindowEditorController.handle_editor_focus_in` verband mehrere gewählte Kompetenzen mit `" | "`; `parse_list_cell` trennt laut Listenvertrag nicht an `|` (Alias-Links), also entstand ein einziger Listeneintrag. Jetzt `format_list_cell(refs)` (einzige Darstellungsform von Listenzellen) – Rundweg `parse_list_cell(format_list_cell(x)) == x` ist dort garantiert; Einträge, die den Vertrag verletzen (z. B. mit `;`), werden mit Fehlermeldung abgelehnt statt verbunden. Bestand geprüft: 0 Einheiten mit einem `" | "`-Kompetenzeintrag, keine Nacharbeit nötig. Test `test_editor_controller_kompetenzen_dialog.py`.
- Listenfeld-SSOT (2026-11-04, Nebenfix im Auftrag der Nutzerin, Vorarbeit Leiter ↔ Einheiten): Die Menge der Listenfelder stand dreimal im Code (`lesson_yaml_policy.LIST_FIELDS`, eine Kopie in `LessonEditUseCase.set_lesson_field`, eine erweiterte Kopie in `RowDisplayModeUseCase.list_like_fields`), die UB-Entwicklungsfelder fünfmal (`SaveCellValueUseCase.UB_DEVELOPMENT_FIELDS`, `list_like_fields`, `field_is_relevant_for_day`, `GridCellPolicyUseCase`, `lesson_context_controller`). Jetzt `LIST_FIELDS` bzw. neu `unterrichtsbesuch_policy.UB_DEVELOPMENT_FIELDS` als einzige Quellen; `list_like_fields() = LIST_FIELDS | UB_DEVELOPMENT_FIELDS`. Die abweichende Feldmenge in `GridCellPolicyUseCase.display_value` (ohne Teilziele/Sonderziele) bleibt bewusst eigenständig, nur die UB-Literale sind ersetzt. Verhalten unverändert.
- Hauptkompetenzen (2026-11-04, Auftrag der Nutzerin): `kc_zuordnung[].ebene` (Wertebereich `EBENE_VALUES = {"haupt"}` in `kompetenzgraph_types`, fehlend = Einzelkompetenz; unbekannter Wert = Warnung, Eintrag bleibt – dafür verwirft `parse_kc_zuordnung_list` einen Eintrag nur noch, wenn der Einzel-Parser keinen liefert). Neu `kompetenzgraph_ebene.is_hauptkompetenz(node, context)` als einzige Auswertung: maßgeblich sind die zum Kurs-KC-Kontext passenden Einträge (sonst alle), Haupt = alle maßgeblichen `haupt`. `sequence_ladder_import.ladder_import_problem` ist die einzige Sperrregel (unbekannt, ohne Primärbereich, inhaltsbezogene Hauptkompetenz); `competence_import_items` und die Markierung im Netz (`toggle_mark`/`mark_visible` mit Prädikat `markable`, Abwählen bleibt immer möglich) fragen beide dort. Der Kontext kommt vom Übernahme-Ziel (`CompetenceImportTarget.kc_context`, im Host aus `current_table.metadata`) und wird bis `EditSequenceLadderUseCase.import_competences(kc_context=…)` durchgereicht. Darstellung: doppelter Rahmen (`haupt_ids` im Renderer, Rahmenstil in `_style_outline` zusammengefasst), Detailbereich zeigt „Hauptkompetenz“. Titelprüfung: Hauptkompetenz + genau eine gleichnamige direkte Teilkompetenz ist erlaubt, sonst Diagnose mit `hint` (Teilkompetenz-Kante ergänzen); Verweise auf Schema-Invariante 17 statt 16.
- KC-Kontext des Kurses (2026-11-04, Auftrag der Nutzerin): neu `core/domain/course_kc_context.py` als einzige Quelle für die Plan-Felder `Bundesland`/`Schulform` (`BUNDESLAND_KEY`/`SCHULFORM_KEY`, `CourseKcContext`, `course_kc_context`, `kc_context_fields`) und für den Schulform-Abgleich mit dem Netz (`STUFEN_SCHULFORMEN`, `schulform_matches`: `SekI` passt zu jeder Schulform, `SekII` nur zu Gymnasium/Gesamtschulen/Abendgymnasium/Kolleg – Quellen `Informatik/_Schema.md` und Mathe-Log #36). `kompetenzgraph_filter` vergleicht Schulformen darüber, `build_initial_kompetenz_graph_filter` belegt Bundesland/Schulform aus dem Kurs; das Filter-Panel nimmt die Kurs-Schulform in die Auswahlliste auf. `PLAN_METADATA_SCHEMA` validiert die optionalen Felder (wenn vorhanden nicht leer). Anlage: `NewLessonFormData` → `StartRequest.kc_context` → `write_plan_metadata(kc_context=…)`; Umstellung bestehender Kurse: `update_plan_kc_context` (chirurgisch, nach `Stufe`) und Werkzeug `tools/set_course_kc_context.py` (aktiv + Archiv, nur fehlende Felder, `--overwrite`, `--dry-run`, gibt nur Anzahlen aus). Standardwerte in `ui_preferences.json` (`course_kc_defaults`, gleiche Feldnamen) über `load/save_course_kc_defaults`, Einstellungsreiter „Neue Kurse“.
- Sequenzleiter, Eindeutigkeit je Spalte (2026-11-04, Auftrag der Nutzerin): Rechts (Prozesskompetenzen) darf derselbe Baustein in mehreren Sprossen stehen, nur nicht zweimal in einer; links bleibt der Text spaltenweit eindeutig, die Spalten werden nicht mehr gegeneinander geprüft. Die Regel steht allein in `sequence_ladder.uniqueness_scope`, geprüft wird nur über `SequenceLadder.conflict` (Text oder Kompetenz-ID) – von `block_text_error`, `_relocate` (Verschieben/Strg+Pfeil), `_import`, dem Parser (neuer `LadderFormatError` bei Verstoß) und `can_drop` (keine Einfügelinie in einer Sprosse, die den Baustein schon trägt). Weil der Text allein kein Schlüssel mehr ist, sprechen Operationen Bausteine über `BlockRef(rung, side, text)` an (`locate`/`contains_kompetenz` entfernt, neu `find`/`ref_at`); Board-Kartenschlüssel kodieren den Verweis (`card_key`/`block_ref`, Trenner Zeilenumbruch). `LadderApplyResult`/`EditSequenceLadderResult.focus` liefern den neuen Verweis eines angelegten oder bewegten Bausteins, der Controller wählt ihn danach aus. §37 aktualisiert.
- Typprüfung nachgezogen (2026-11-04): `ScreenShortcutsMixin` deklariert `app: Any` (setzt `ScreenBuilder`), damit der neue `_event_in_main_window` und die vorhandenen `self.app`-Zugriffe des Mixins typgeprüft sind; `SequenceLadderController.add` prüft den Slot explizit. mypy gesamt 156 statt vorher 158 Befunde.
- Sequenzleiter, Doku-Abschluss (2026-11-04): §37 um den GUI-Schnitt ergänzt; `ARCHITEKTUR_UMSETZUNGSPLAN.md` führt die offenen Folgearbeiten (Leiter → Einheitenfelder, Sequenzdatei bei Oberthema-Umbenennung übernehmen, kursübergreifende Sequenzauswahl).
- Informatik-`ergaenzung-optional` (2026-11-04, Nebenfix im Auftrag der Nutzerin): `ANFORDERUNG_VALUES` kannte nur `basis`/`weiterfuehrend-optional`; die von `Informatik/_Schema.md` erlaubte Stufe `ergaenzung-optional` (KC-Spalte „Ergänzung“) wurde als ungültig verworfen, 29 Informatik-Knoten fielen dadurch ganz aus dem Netz (gemessen: 143 statt 172 Knoten). Jetzt `kompetenzgraph_types.ANFORDERUNG_FACH_ERWEITERUNGEN` (einzige Tabelle fachspezifischer Stufen, Quelle im Docstring) + `anforderung_values_for(subject)`; `parse_kc_zuordnung_list(..., subject=)` bekommt das Fach aus `source.subject`. Andere Fächer lehnen die Stufe weiter ab. Kein Cache-Versionssprung nötig (der Cache hält rohes Frontmatter).
- Hauptfenster neben Werkzeugfenstern bedienbar (2026-11-04, Nebenfix im Auftrag der Nutzerin): `_has_active_popup()` sperrte alle Hauptfenster-Handler, sobald irgendein `ScrollablePopupWindow` offen war – auch ein nicht-modales (Kompetenznetz, jetzt Sequenzleiter). Umgekehrt konnten Tasten aus Fenstern ohne eigene Bindung (z. B. Shortcut-Debug-Fenster) Hauptfenster-Aktionen auslösen, weil der `ApplicationShortcutBinder` in jedem Toplevel feuert. Jetzt eine Regel an einer Stelle: alle Hauptfenster-Bindungen tragen `applies_when=_event_in_main_window` (bw-gui `event_in_toplevel`), `_has_active_popup()` meldet nur noch blockierende Overlays (modal/Menü), und der globale Klick-Beobachter übernimmt nur Klicks im Hauptfenster. Bewusst beibehalten: Esc im Hauptfenster schließt weiterhin das oberste Popup (bw-gui `topmost_window`). Test `test_shortcut_handler_blocks_when_popup_is_active` auf das neue Verhalten umgestellt (`…_blocks_only_for_blocking_overlays`), neue Tk-Tests in `test_shortcut_binder_tk.py`.
- Sequenzleiter-Editor und Kompetenznetz-Übernahme (2026-11-04, §37): neue GUI-Module `sequence_ladder_board_mapping.py` (einzige Übersetzung Leiter ↔ bw-gui-`CardBoard`: Spalten, Schlüssel, Sprossen-Label „Sprosse n / Datum · Typ“, Typ-Farbton aus `LESSON_KIND_TINTS`, Spaltensperre), `sequence_ladder_controller.py` (jede Aktion genau eine Operation über `EditSequenceLadderUseCase`; Dialoge über das Protocol `LadderDialogs`/Adapter `TkLadderDialogs`, Namensabfrage mit bw-gui-`askstring(validate=…)` und `block_text_error`), `sequence_ladder_keys.py` (Fensterscope, alle Handler `HANDLED`, `allow_when_text_input=False`), `sequence_ladder_window.py`, `sequence_ladder_host.py` (Einzelinstanz, Sequenz der markierten Spalte inkl. innenliegender Ausfälle, Sequenzübersicht über bw-gui `ChoiceDialogService`, Übernahme-Ziele). `overview_controller._publish_sequence_plans` ist jetzt die einzige Stelle, die `app.topic_sequence_plans` setzt, und benachrichtigt die Leiter (Laden, Edits, Undo/Redo, Kurswechsel). Intent `SHOW_SEQUENCE_LADDER`, Menü „Sequenzleiter öffnen…“, Guide-Eintrag Strg+Shift+L, Hilfe `SEQUENCE_LADDER_HELP`, Matrix-Abschnitt „Sequenzleiter (Fensterscope)“. Kompetenznetz: `marked_ids` im UI-Zustand, `kompetenzgraph_marking.py` (rein), `kompetenzgraph_import_bar.py` mit Protocol `CompetenceImportTarget` (Netz kennt den Host nicht), Strg+Klick/Leertaste markieren, Renderer zeigt Markierung (`selection_bg`, ✓); `show_kompetenzgraph(import_target=…)` bindet ein offenes Popup um. Titel-Duplikate: `DuplicateTitleDiagnostic` + `kompetenzgraph_title_check.py`, `KompetenzGraphLoadResult.title_diagnostics`, Banner und Warnfenster beim Öffnen über die eine Formulierung `duplicate_title_summary`. §28 nachgezogen.
- Einheitstyp-Farbtöne als SSOT (2026-11-04, Vorarbeit Sequenzleiter, vorab im Plan benannt): Die Tints für Ausfall/LZK/Hospitation standen 16-mal hart codiert in `grid_renderer.py` (Marker, Spaltenkopf, Zellen, neu erzeugte Zellen) und `selection_controller.py` (Auswahl-Kopfzeilen). Jetzt `adapters/gui/lesson_kind_tints.py` mit `LESSON_KIND_TINTS` (+ `muted()` für maskierte LZK-Zellen, Kurzlabels) und `apply_label_tint`/`apply_text_tint`/`apply_canvas_tint`; die Sequenzleiter liest dieselbe Tabelle. Parameter unverändert (Test `tests/test_lesson_kind_tints.py`). §28-Zahlen nachgezogen (754/356).
- Undo-Verlauf 30 → 100 (2026-11-04, Nebenfix im Auftrag der Nutzerin): Die Sequenzleiter erzeugt pro Strg+Pfeil-Schritt einen Eintrag. Der Standardwert stand doppelt (`HistoryUseCase.__init__` und `build_gui_dependencies`); jetzt eine Konstante `history_usecase.DEFAULT_MAX_HISTORY`, die beide nutzen (SSOT).
- Sequenzziel/Leitkompetenzen undo-fähig (2026-11-04, Nebenfix im Auftrag der Nutzerin): `editor_controller.save_sequence_field` schrieb über `UpdateSequenceGoalFieldUseCase` ohne History-Eintrag in die Sequenzdatei. Da Undo Datei-Snapshots zurückschreibt, hätte ein Undo einer späteren Sequenzleiter-Aktion (gleiche Datei) einen dazwischenliegenden Sequenzziel-Edit stillschweigend mit zurückgedreht. Jetzt über `run_tracked_file_action` (Label „Sequenzziel bearbeiten“/„Leitkompetenzen bearbeiten“); Test `tests/test_sequence_field_undo.py` mit echter History.
- Sequenzleiter, Use Cases (2026-11-04, §37): `TrackedWriteUseCase.run_tracked_file_action` (History-Eintrag nur für die übergebenen Dateien, ohne Plan-Bezug und ohne Vault-Scan). `EditSequenceLadderUseCase` ist der einzige Schreibweg der Leiter: neu lesen → `apply_ladder_operation` → nur bei Änderung ein Eintrag mit `operation_label`; Regel-/Formatfehler schreiben nichts; `import_competences` übernimmt Netz-Kompetenzen als ein Schritt. `LoadSequenceLadderUseCase` liefert Leiter + Sprossen-Termine (`sequence_term_days`: pro Lauf Mitglieder und innenliegende Ausfälle, vereinigt über alle Läufe derselben Datei; `RungKind`; Labels über `short_day_label`, jenseits `??`; eine Reserve-Sprosse) und bei Formatfehler eine schreibgeschützte Ansicht. Verdrahtung in `wiring.py` (§28 nachgezogen: 460).
- Kurzes Tageslabel als SSOT (2026-11-04, Vorarbeit Sequenzleiter): `GridRenderer._format_header_date` (mit eigener Wochentagstabelle neben `course_rhythm.WEEKDAY_TOKENS`) ist nach `core/usecases/day_label_format.py::short_day_label` gewandert; der Grid-Kopf delegiert, die Sequenzleiter nutzt dieselbe Funktion für ihre Sprossen-Labels. Akzeptierte Formate und Ausgabe unverändert.
- Sequenzleiter, Infrastruktur (2026-11-04, §37): `markdown_sections.replace_section` (generisches Ersetzen/Anlegen/Entfernen eines Abschnitts; Abschnittsende über den neuen gemeinsamen Helfer `_section_end`, den auch `extract_section` nutzt, damit Lesen und Schreiben dasselbe Ende sehen). `FileSystemSequencePlanRepository.read_sequence_ladder`/`write_sequence_ladder` (Abschnitt vor `## Export`, leere Leiter entfernt ihn, unveränderter Inhalt wird nicht geschrieben) samt Port. `is_trivial` zählt den rohen Leiter-Abschnitt als Inhalt (ohne Parsen): eine Leiter schützt die Sequenzdatei vor `_prune_stale_sequence_documents`, ein Formatfehler legt den Sync nicht lahm. Brainstorming bleibt auf dem bisherigen Pfad (kein unangekündigter Umbau).
- Sequenzleiter, Domain (2026-11-04, Auftrag der Nutzerin; Mini-ADR §37 in `ARCHITEKTUR_KERN.md`): `core/domain/sequence_ladder.py` (Modell: Sprossen unten→oben, Spalten Inhalt/Prozess, Ideenzeilen; Baustein-Text als Primärschlüssel über `block_key`, Regeln in `block_text_error`), `sequence_ladder_ops.py` (ein Operation-Objekt pro Nutzeraktion, ein Registry-Dispatcher `apply_ladder_operation`, Undo-Labels aus `operation_label`; Bausteine per Text statt Index referenziert), `sequence_ladder_codec.py` (Abschnitt `## Sequenzleiter` als verschachtelte Liste, strikter Parser mit Zeilennummer; Netz-Links nur über `wiki_links`, `network_block_text` garantiert den Rundweg des Primärschlüssels), `sequence_ladder_import.py` (Spalte aus der Art des Primärbereichs, Meldung statt Raten). **Benannter Nebenumbau (SSOT):** `BereichKind`/`BEREICH_KIND_INHALT`/`BEREICH_KIND_PROZESS` in `kompetenzgraph_node.py`; Erzeuger (`kompetenzgraph_bereich_mapping.py`) und Filteroptionen nutzen sie statt der Literale.
- Abgerundete Rechtecke aus bw-gui (2026-11-04, Vorarbeit Sequenzleiter): `create_rounded_rectangle` lag nur in `kompetenzgraph_canvas_shapes.py`; die Sequenzleiter braucht dieselbe Form. Die Funktion liegt jetzt in bw-gui (`bw_gui.widgets.canvas_shapes`, mit reiner Punktfunktion `rounded_rect_points` für `CanvasItemPool`), der Kompetenznetz-Renderer importiert sie von dort, die lokale Kopie und ihre Tests sind entfernt (SSOT; Tests jetzt in bw-gui). `ray_rectangle_intersection` bleibt hier, weil nur der Graph sie nutzt.
- Reste aufgeräumt (2026-11-01, Auftrag der Nutzerin): `bw_libs` an die anderen Programme angeglichen (Code war gleich, nur Docstrings liefen auseinander); bw-gui prüft das jetzt zentral (`tests/test_consumer_bw_libs_in_sync.py`). `_contract_marker`-Importe in `main_window.py`/`screen_builder.py` entfernt: Sie existierten nur für die Textprüfung pro Einstiegsdatei. Die Prüfung `_check_shared_gui_api_in_use` verlangt die Bausteine jetzt als echte Nutzung irgendwo im GUI-Paket. `test_focus_into_field...` hängt nicht mehr am OS-Fokus: Ein erzeugtes `<FocusIn>` kommt ohne echten Fokus nicht an (dieselbe Assertion schlug beim gezielten Weglassen von `focus_force` immer fehl), der Test ruft nun die registrierten Rückrufe direkt auf.
- `ruff format` auf die restlichen 52 Dateien angewendet, reine Formatierung (2026-11-01): Der Hook hätte jede davon beim nächsten Anfassen abgelehnt.
- bw-gui-Bootstrap auf die übrigen GUI-Module und Tests ausgerollt, `per-file-ignores` für `bw_libs` und Guardrail ergänzt (2026-11-01; Begründung im folgenden Eintrag).
- Altlasten zusammengeführt (2026-11-01, Auftrag der Nutzerin). **Undo/Redo:** `_refresh_after_history_step` nutzt jetzt `reload_keeping_view` (löst den Vermerk im Eintrag darunter ab); in der Übersicht öffnet Undo den Kurs nicht mehr. **Kursfokus:** `focus_course` ersetzt die Kopien in `ui_intent_controller` und `action_controller`, doppelter `ensure_course_selected`-Aufruf in `close_detail_view` entfernt. **bw-gui-Bootstrap:** `ensure_bw_gui_on_path()` steht nur noch in `kursplaner/adapters/gui/__init__.py` statt in 59 Modulen; Tests nutzen `conftest.py`. Damit entfällt die Ursache von 306 E402-Funden samt ihrer `noqa`. Neuer Guardrail `_check_gui_bootstrap_single_source`; die Pflicht-Zeichenkette für Entrypoints entfällt dafür. `bw_libs` setzt den Pfad weiter selbst (von `_check_ui_contract_bridge_decommission` verlangt) und ist per `per-file-ignores` ausgenommen. **Tk-Tests:** vier Kopien der Root-Erzeugung ersetzt durch `_create_tk_root` und die Fixture `root` in `conftest.py`; Wiederholung bei jedem `TclError`, weil die Meldung wechselt (`auto.tcl` fehlte in der alten Liste und ließ etwa jeden vierten Lauf scheitern). Bewusst kein gemeinsamer Root für alle: `test_shortcut_binder_tk.py` hängt Tastenkürzel und Attribute an. **Kleinfunde:** `tk`/`ttk`-Aliasse in `ui_intent_controller` entfernt, ungenutzte `set_/get_theme_intensity`-Re-Exporte entfernt, `apply_window_theme` als expliziter Re-Export markiert, `lambda`-Zuweisung in `screen_builder` durch `partial` ersetzt. `ruff check .` ist erstmals ohne Befund.
- Manuelles Neuladen behält die Sicht (2026-11-01, Auftrag der Nutzerin): `refresh_overview` vermischte „Daten neu lesen“ und „Übersicht zeigen“. Aufgeteilt in `_reload_course_list` und `_show_reloaded_overview`; neu `reload_keeping_view` für `TOOLBAR_REFRESH`, das bei offenem Plan die Ansicht nie wechselt. Neu `plan_view_state.py`: Auswahl über `row_index` statt `day_index`, weil das Neuladen die gefilterte Spaltenliste neu aufbaut. Der offene Editor wird vorher über `_leave_edit_mode_to_cell` gespeichert; scheitert das, unterbleibt das Neuladen. Doppelter Code zusammengeführt: `_reset_selection` (aus `clear_plan_table`/`close_detail_view`), `_focus_course` (aus `ensure_course_selected`). `overview_controller.py`: E402 nach Repo-Konvention mit `noqa` markiert. Unverändert: `_refresh_after_history_step` (Undo/Redo) springt weiter zur nächsten Einheit. Tests: `test_plan_view_state.py`.
- Veraltete Zelle nach dem Speichern (2026-11-01, Fehlermeldung der Nutzerin): `save_cell`/`handle_editor_focus_in` übergaben `day_index` (Position unter den sichtbaren Spalten) an `_collect_day_columns(changed_row_indices)`. `apply_value` schrieb korrekt über `day.row_index`, `build_day_columns_incremental` las aber eine fremde Zeile neu; die bearbeitete Zelle bekam aus `raw_day_columns` den alten Wert zurück. Seit dem Inkrementell-Pfad der Performance-Arbeit vorhanden, sichtbar nur bei ausgeblendeten Zeilen davor. Neu `_refresh_after_cell_write` (ersetzt die Kopie der vier Refresh-Aufrufe). Offen bleibt: „Kursplan neu laden“ springt zur Übersicht zurück. Test: `test_editor_controller_pending_text.py`.
- Fenstertitel als abgeleitete Property (2026-10-27): `AppInfo.window_title` war ein eigenes Datenfeld neben `name` und stand nach der Umbenennung noch auf „Kurs-Manager“. Jetzt `@property` aus `name` (SSOT), das Feld ist entfernt; einziger Leser bleibt `adapters/bootstrap/wiring.py`. `appdata_folder` bleibt bewusst eigenständig: Es ist ein stabiler Speicherschlüssel, keine Kopie des Anzeigenamens, und darf sich bei einer Umbenennung nicht mitändern (sonst wären Einstellungen/Daten verwaist).
- Entscheidungen der Nutzerin umgesetzt (2026-10-18): (1) Strg+, oeffnet die Einstellungen (neuer Guide-Eintrag `app.open_settings`, Tk-Test in `test_shortcut_binder_tk.py`); die nicht blockierende Guardrail-Warnung `shortcut-coverage (open-settings)` meldete genau dieses fehlende Kuerzel (Blattwerk und Kartograph haben es). Ihre Marker suchten noch die alten Tk-Schreibweisen `<Control-comma>`/`<Control-,>` und pruefen jetzt die KeySpec-Notation `"key": "Ctrl+,"`. (2) Der gemeinsame Zeilenpruefer `bw_gui.testing.line_limits` liest jetzt auch die Ausnahmetabelle in §28 (bw-gui ccb66d8); neuer Test `tests/test_line_limit_exceptions.py` (jede Ausnahme mit Begruendung, existiert und liegt wirklich ueber dem Limit). Er fand einen veralteten Eintrag: `export_expected_horizon_usecase.py` hat 194 ausfuehrbare Zeilen (der Eintrag nannte ~312 roh inkl. Docstrings) und ist aus der Tabelle entfernt.
- Scrollbars über die bw-gui-Primitive (bw-gui-Wunschliste Schritt 3, 2026-10-18): `widgets.Scrollbar` ist seit bw-gui 1948211 die native, themenfolgende Scrollbar (Win32-Darkmode); die App nutzte schon nur diese, deshalb ohne Codeänderung. Neuer Guard `tests/test_no_raw_scrollbars.py` (`bw_gui.testing.scrollbar_guard`: keine `ttk`/`tk`/`ui.Scrollbar`).
- Guard gegen rohe Tk-Nutzung (Wunschliste Schritt 2j, 2026-10-17): `tests/test_no_raw_tk_usage.py` nutzt `bw_gui.testing.tk_usage_guard` (Bindings mit Tk-Sequenz, Sequenz-Literale, `return "break"`, rohe Ereignisfelder, rohe Auswahl-Mutationen; Opt-outs `# bw-tk:` muessen leer bleiben). Er fand mehrzeilige Bindings, die die zweite Runde uebersehen hatte: Fokus der Raster- und Sequenzfeld-Zellen (`<FocusIn>`, zwei `<FocusOut>` je Zelle) laeuft jetzt ueber eine gemeinsame Fokus-Gruppe in `GridPointerGroups` (`PointerGroup.on_focus_change`, ein Binding fuer alle Zellen; Reihenfolge Commit -> Fokus-verlassen wie zuvor, Tk-Test `tests/test_grid_pointer_groups_focus_tk.py`); Marker-Canvas `<Configure>` -> `on_resize`; Dialog „Schulweite Ausfaelle“ `<Destroy>` -> `on_destroy` -- das fruehere Binding am Toplevel-Tag lief fuer jedes zerstoerte Kind-Widget und lud die Uebersicht beim Schliessen vielfach neu, jetzt einmal (gleiches Ergebnis). `grid_renderer.py` 803 -> 776.
- Zweite Migrationsrunde auf den bw-gui-Widget-Events-Contract (Wunschliste Schritt 2h, 2026-10-15): keine rohen Lifecycle-/Virtual-Event-Bindings, kein `tag_bind` und keine rohen Auswahl-Mutationen mehr in `kursplaner/adapters/gui`. `<Configure>` -> `on_resize` (Raster-Canvases/-Inhalte, Detail-Toolbar, Kompetenznetz-Seitenleiste; alles Nicht-Toplevels, Semantik gleich); `<FocusIn>` -> `on_focus_change` (Unterrichts-Dialoge: Feld oeffnet Overlay; Dialog mit `within=True`, wie frueher am Toplevel-Tag); `<Motion>` der Kursliste -> `bind_hover(on_motion=...)`; `<<ListboxSelect>>`/`<<TreeviewSelect>>`/`<<ComboboxSelected>>` -> `on_listbox_select`/`on_treeview_select`/`on_combobox_select`; Kompetenznetz-Knoten `tag_bind` -> `bind_canvas_item` (ersetzt beim Neuzeichnen wie `tag_bind`, gibt den alten Callback frei). Mutationen: Listbox -> `listbox_selection.set` (Tk meldete programmatische Aenderungen nie, also `notify=False` = 1:1); Kursliste und Stundenplan-Baum -> `treeview_selection.set(notify=False)` (kein Auswahl-Handler); Schulweite Ausfaelle -> `notify=True`, weil der Handler dort nach programmatischem `selection_set`/`selection_remove` schon frueher (nachgereicht) lief; Kompetenznetz-Bereichsfilter -> `combobox_selection.set_index`. Neuer Tk-Test: Fokus ins Feld oeffnet, Fokus auf ein anderes Dialog-Widget schliesst das Overlay.
- Toten Clipboard-Code entfernt und Hauptfenster aufgeteilt (2026-10-15, Entscheidung der Nutzerin): `MainWindowUiIntentController.should_handle_global_clipboard_shortcut` und `KursplanerApp._should_handle_global_clipboard_shortcut` hatten keinen Aufrufer mehr (Clipboard-Kuerzel laufen ueber den `ApplicationShortcutBinder`) und lasen als letzte Stelle noch `modifiers_from_event` -- entfernt, samt verwaister Imports. `main_window.py` lag mit 442 ausfuehrbaren Zeilen ohne dokumentierte Ausnahme ueber dem Limit; die duennen Controller-Delegationen fuer Plantabelle/Detailansicht/Raster liegen jetzt in `main_window_plan_delegation.py` (`KursplanerPlanDelegationMixin`), Zeilenmodus/Spaltensichtbarkeit/Zeilenfilter in `main_window_row_mode.py` (`KursplanerRowModeMixin`); `main_window.py` 267. Der Guardrail pruefte woertlich `class KursplanerApp(BwBaseWindow)` und prueft jetzt strukturell, dass `KursplanerApp` von `BwBaseWindow` erbt. Beim Aufteilen hatte das Hilfsskript die drei `noqa: F401`-Contract-Marker-Imports als ungenutzt entfernt; wiederhergestellt (Pruefung aller anderen Aufteilungen der letzten Tage: keine weiteren Verluste).
- Popup-Sperre der Hauptfenster-Kuerzel auf den bw-gui-Overlay-Stack umgestellt (bw-gui-Wunschliste Schritt 2b, 2026-10-15): (1) Bisher bestimmte `ScreenBuilder._sync_popup_sessions_from_windows` bei jeder Pruefung per Scan der direkten Kind-Toplevels des Hauptfensters, ob ein Popup offen ist (jedes sichtbare galt als `dialog.modal`, ausser per `_track_popup_window(..., "dialog.non_blocking")` markiert), und fuehrte dazu eine eigene `PopupPolicyRegistry`. Jetzt liest `_shortcut_dialog_open` den Overlay-Stack mit `blocking(include_menus=True)`. Inventar: 14 modale `ScrollablePopupWindow`-Dialoge melden sich selbst als `MODAL_DIALOG` an; der Kompetenznetz-Dialog als `NON_MODAL_POPUP` (neu: `overlay_category` an `popup_window.py`, bw-gui `ScrollablePopupWindow(overlay_category=...)`); Ladehinweis und Shortcut-Debug-Fenster (rohe Toplevels) ueber `_register_non_modal_window`; Menue-Popups sind direkte Kinder des Roots und zaehlten im alten Scan mit -- deshalb `include_menus=True` statt des im Contract zuvor genannten `modal_affecting_mode` (Contract korrigiert); das Auswahl-Overlay der Unterrichts-Dialoge meldet sich als `TRANSIENT` an (nie Sperre, zaehlte als verschachteltes Fenster auch frueher nicht); Tooltips sind `TRANSIENT` (bw-gui), Textabfragen laufen ueber `_run_modal`. `_has_active_popup` bleibt strenger (Preset **oder** irgendein `ScrollablePopupWindow`, auch das Kompetenznetz) wie zuvor. (2) Charakterisierung `tests/test_overlay_gating_tk.py`: der alte Scan ist dort als Referenz konserviert und muss fuer jede Popup-Art (modal, Werkzeugfenster, roher Hinweis, Menue, Tooltip, Auswahl-Overlay) und fuer Kombinationen mit dem Preset uebereinstimmen; `unregistered_visible_toplevels` bleibt leer. Der Menue-Fall braucht den ausgesetzten Fokus-Watchdog fuer die ganze Szene (sonst schliesst er das Popup, sobald Testfenster den Fokus zurueckholen). (3) `tests/test_popup_tracking_guard.py` verlangt jetzt die Overlay-Anmeldung roher `ui.Toplevel(self.app)` (`_register_non_modal_window`/`register_overlay`) statt `_track_popup_window`; Handler-Tests mit `SimpleNamespace`-App setzen `_shortcut_dialog_open` explizit (kein Tk-Interpreter). (4) Guardrail: `_check_runtime_shortcut_integration` verlangte woertlich den alten Scan; verlangt jetzt Preset und Overlay-Anmeldung und meldet eine Rueckkehr von `_sync_popup_sessions_from_windows`/`PopupPolicyRegistry()`. `tools/ci/check_ai_guardrails.py` (768 ausfuehrbare Zeilen, keine Ausnahme) aufgeteilt in `guardrail_config.py` (Daten), `guardrail_support.py`, `guardrail_process.py`, `guardrail_checks.py`, `guardrail_gui_checks.py` (je <= 178); das Einstiegsskript nimmt seinen Ordner in `sys.path` auf (Skriptstart und Paketimport aus Tests); die neuen Module stehen in den Relevanz-, Co-Dev- und Docstring-Listen und in der Ruff-Liste von `quality_checks.yml`. Hinweis: Der gemeinsame bw-gui-Zeilenchecker liest Ausnahmen nur im Bullet-Format; Kursplaners Tabelle in §28 erkennt er nicht (Formatfrage, Ausnahmen gelten).
- Unterrichts-Dialoge auf bw-gui-Tastatur-Contract (bw-gui-Wunschliste Schritt 2i, Kursplaner Teil 3, 2026-10-15): (1) `lesson_builder_dialog.py` hatte die komplette Verdrahtung (Overlay-Felder, Tab-Reihenfolge, Strg+Enter, Klick/Fokus schliesst Overlay) in allen drei Dialogklassen kopiert -- 52 rohe `bind`-Aufrufe und rund 20 `"break"`. Neu: `lesson_dialog_keys.py` mit `LessonDialogKeysMixin`: Textfeld-Kuerzel ueber je einen `WidgetShortcutBinder` (vor der `Text`-Klasse, sonst fuegt `Text` Enter/Tab ein), Dialog-Kuerzel ueber den `WindowShortcutBinder`, Feld-Klick `bind_click`, Filter-Refresh `on_key(phase="after")`, Klick ausserhalb `on_global_click(owner=dialog)` mit Filter auf das eigene Toplevel (1:1 zum frueheren Toplevel-Tag). Unterschiede bleiben als Overrides im Builder (↓ oeffnet ein ausgeblendetes Overlay wieder; Strg+Enter schliesst das Overlay nicht, weil `_accept` an der Pflichtfeldpruefung scheitern kann). Datei 785 -> 562 ausfuehrbare Zeilen (Ausnahme bleibt, Zahl aktualisiert). (2) **Gefundener Fehler, durch den Contract behoben**: Der Filter-Refresh hing an `<KeyRelease>` und lief damit auch nach ↓/↑ -- `SelectionOverlayController.refresh()` setzt die Auswahl auf Zeile 0, die Pfeil-Navigation in Inhalte/Methodik lief also ins Leere. Die Nach-Phase sieht nur Tasten, die kein Kuerzel verbraucht hat; reine Modifier-Tasten (`Key.OTHER`) werden uebergangen. (3) Migration: ↑/↓ und Enter tolerieren Shift, Tab/Shift+Tab exakt (`ISO_Left_Tab` = Shift+Tab in bw-gui), Strg+↑/↓ und Strg+Tab gehen an das native `Text`-Verhalten, Ziffernblock-Enter wie Enter. Fokus-`<FocusIn>` bleibt roh bis zum Widget-Events-Contract. (4) bw-gui: `on_global_click(..., owner=)` (Abgleich ueber den Tk-Pfad, auch fuer `ScrollablePopupWindow` als Wrapper). Tests: `tests/test_lesson_dialog_keys_tk.py` (echter Root, synthetische Optionen, `press_key`), Bestandstests auf `EventResult`. Damit sind alle `"break"`-Rueckgaben in den Kursplaner-Adaptern ersetzt.
- Dialog-Tastatur auf bw-gui-Contract, Bug 2 behoben (bw-gui-Wunschliste Schritt 2i, Teil 2, 2026-10-15): (1) **Bug 2**: `timetable_change_dialog.py` band `bind_all("<Control-z>")` und entfernte es nie -- nach dem Schliessen lief Strg+Z weiter gegen den zerstoerten Dialog (und stand als fremdes Binding auf dem `all`-Tag des Routers); jetzt `WindowShortcutBinder(self)` (`Ctrl+Z`, nur im Dialog). Regressionstest in `tests/test_shortcut_binder_tk.py`. (2) Neues `local_keys.py` (`bind_keys` + Konstanten `ENTER`/`ESCAPE`/`SPACE`/Pfeile mit Shift-Toleranz, `CTRL_ENTER`). Spalten-Sichtbarkeit und Zeilenfilter (Matrix-Pfeile/Leertaste), Erwartungshorizont-Themen (↑/↓/Leertaste) ueber `WidgetShortcutBinder` je Checkbox; LZK-Dialog Strg+Enter ueber einen `WindowShortcutBinder` (frueher Dialog **und** Titelfeld doppelt gebunden); UB-Ansicht-Notebook ←/→ ueber den Fenster-Binder des Popups (dessen Toplevel-Tag gehoert bw-gui). (3) Auswahl-Overlay: Enter/Leertaste per Widget-Binder, Doppelklick `bind_click(count=2)`, Loslassen `bind_drag(on_end=...)`; Notengruppen-Aufklapper `bind_click`. (4) Kompetenzgraph: Pfeil-Kombination (`_KEY_TO_VECTOR` auf `Key` statt `keysym`), Enter, Zoom-Tasten (`Ctrl++`/`Ctrl+=`/`Ctrl+-`, Ziffernblock gleich) per `WidgetShortcutBinder` am Canvas, Mausrad `bind_wheel` (ganze Rasten), Strg+Tab per Fenster-Binder, Textsuche Enter, Zitat-Klick `bind_click`. Seitenleisten-Mausrad als bw-gui-`PointerGroup` (idempotente Mitgliedschaft ersetzt die Pfad-Menge gegen Mehrfachbindung, `Text` weiter ausgenommen). Alle `"break"` ausserhalb des Unterrichts-Dialogs sind `EventResult`. Offen: Canvas-Item-Klicks (`tag_bind` der Graph-Knoten) haben noch keinen bw-gui-Contract; `lesson_builder_dialog.py` folgt als Teil 3.
- Hauptfenster-Tastatur auf bw-gui `ApplicationShortcutBinder`/`KeySpec`/`EventResult`, Übergangsbrücke entfernt (bw-gui-Wunschliste Schritt 2i, Teil 1, 2026-10-15): (1) `tk_sequence_keyspec.py` ersatzlos gelöscht (BAUSTELLE vom 2026-10-10 erledigt). (2) `shortcut_guide.json`: Feld `key_sequence` (Tk-Syntax) → `key` in `KeySpec`-Notation (`"Ctrl+Shift+E"`), `ShortcutGuideEntry.key: KeySpec` (Parsing in `shortcut_guide._parse_key`, Tk-Syntax → `ValueError`); `<Control-Shift-e>` (feuerte nur mit CapsLock) → `Ctrl+Shift+E`. (3) `_screen_shortcuts.py` (335 → 140 Zeilen): ein `ApplicationShortcutBinder` am `all`-Router statt `bind_all`; Festkürzel als `ShortcutRow`-Tabelle (`_shortcut_rows`, auch für Tests lesbar), Guide-Einträge, Gating aus Popup-Scan (`_shortcut_dialog_open`), `is_detail_view` (PREVIEW) und Offline-Schalter; `<Return>`/`<KP_Enter>` und `<Control-Return>`/`<Control-KP_Enter>` je eine Definition; Shift-Toleranz bei ↑/↓, Pos1/Ende, Entf/Rücktaste, F2, Esc, Alt+←/→, Strg+Enter; `<Control-Shift-d/o>` → `Ctrl+Shift+D/O`. Globaler Klick-Commit über `bw_gui.runtime.on_global_click` (Beobachter am Router, Texteingabe ausgenommen) statt `bind_all("<Button-1>")`. (4) `_screen_key_handlers.py`: `_control_or_unknown_modifiers` entfällt (exakte Modifier liefern Strg+↑/↓ nicht mehr an die Navigation). Alle Intent-Ergebnisse (`ui_intent_controller.py`, `selection_layer_stack.py`, Handler) sind `EventResult` statt `"break"`; `intent_course_confirm_selection` liest Klick-/Loslass-Ereignisse aus `ClickEvent`/`DragEvent` statt `event.type`/`event.num`. (5) Raster: neues `grid_pointer_groups.py` -- Klick- und Mausrad-Verhalten aller Zellen, Spaltenköpfe, Zeilenbeschriftungen und Sequenzfeld-Zellen über bw-gui-`PointerGroup`s (ein Binding je Geste statt je Zelle; Zuordnung Widget-Pfad → Koordinaten); `_on_grid_mousewheel` arbeitet auf `WheelEvent` (ganze Rasten), Canvas-Mausrad über `bind_wheel`. Kursliste: Enter über `WidgetShortcutBinder`, Doppelklick `bind_click(count=2)`, Loslassen `bind_drag(on_end=...)`, ↑/↓-Hover-Sperre `on_key`; Suchfeld Enter/Umschalt+Enter über `WidgetShortcutBinder`. FocusIn/FocusOut/Motion bleiben bis zu den Widget-Event-Contracts direkt gebunden. (6) Tests: neues `tests/test_shortcut_binder_tk.py` (echter Root mit Router, `press_key`: exakte Navigation, Ziffernblock-Enter, `Ctrl+Shift+E`, Popup-Sperre, Klick-Beobachter); `test_grid_nav_modifiers.py` prüft jetzt das `KeySpec`-Matching; übrige Tests auf `EventResult`/`KeySpec`. Ein Start des kompletten Hauptfensters im Test ist bewusst nicht enthalten: die Verdrahtung liest die echte Pfadkonfiguration. Die Dialoge (Unterricht, Spalten, Filter, Kompetenzgraph, Stundenplan inkl. Bug 2) folgen als Teil 3. Fund (nicht geändert, Rückfrage): `MainWindowUiIntentController.should_handle_global_clipboard_shortcut` und `KursplanerApp._should_handle_global_clipboard_shortcut` werden nirgends aufgerufen.
- Kursübersicht: Spalten-IDs als SSOT (2026-10-12): `_update_selected_lesson_metrics` schrieb per Positionsindex (`values[1..5]`) aus der Zeit vor der Spalte `stufe` → nach jeder Bearbeitung verrutschte die Übersichtszeile. Neu: `adapters/gui/overview_columns.py` mit `OVERVIEW_COLUMNS` (genutzt von `screen_builder`) und `overview_row_values()` (Befüllen in `overview_controller`, wirft `ValueError` bei fehlenden/unbekannten Spalten); das Aktualisieren schreibt per `lesson_tree.set(iid, column_id, …)`. Regressionstest `tests/test_overview_row_metrics_update.py` mit echter Treeview (vorher war die Methode in allen Tests per `lambda: None` ersetzt). Gleicher Smell in anderen Stellen/Repos als Wunschlisten-Einträge notiert.
- KeySpec-Übergangsbrücke (2026-10-10, REINE ÜBERGANGSLÖSUNG): bw-gui `6d32767` stellt `KeyBindingDefinition` von `sequence` auf `keys: tuple[KeySpec, ...]` um, der Kursplaner stürzte beim Start ab. Neues Modul `kursplaner/adapters/gui/tk_sequence_keyspec.py` übersetzt die weiterhin per `bind_all` gebundenen Tk-Sequenzen nur für Registry, LaufKern-Manifest (`metadata.sequence` = `str(primary_key)`) und Debug-Ansicht. `<Button-1>` (global.click-commit) ist kein Keybinding mehr und wird ohne Registry-Eintrag nur auf Texteingabe-Fokus gegatet. BAUSTELLE: Migration auf `ApplicationShortcutBinder` + `KeySpec` + `EventResult`, danach entfällt das Modul ersatzlos.
- Schritt-0-Invariante (bw-gui-Wunschliste, 2026-10-09): neuer Test `tests/test_bw_gui_import_source.py` prüft per `bw_gui.testing.import_source.assert_bw_gui_from_sibling`, dass bw_gui aus dem Geschwister-Checkout und nie aus einer verschachtelten `bw-gui/`-Kopie geladen wird. Bleibt dauerhaft, auch nach Entfernen des Fallbacks 3 in `ensure_bw_gui_on_path`.
### Changed (2026-10-08) — Einheitliche Marker für akzeptierte Grenzen

Reine Kommentar-/Doku-Migration, keine Verhaltensänderung. Bewusst akzeptierte Einschränkungen
tragen jetzt projektübergreifend den Marker `GRENZE:` bzw. `GRENZE(<scope>):`, offene Punkte
künftig `BAUSTELLE:` (globale Suche: `rg -n "\b(GRENZE|BAUSTELLE)\b"`, case-sensitiv).
Umgestellt: `# deliberate exception: long by necessity` → `# GRENZE(dateigroesse): long by necessity`
in `grid_renderer.py::_rebuild_grid` und `ui_theme.py::configure_ttk_theme` (Regeltext in
`ARCHITEKTUR_KERN.md` §28 entsprechend, Ausnahmetabelle als `GRENZE(dateigroesse)` überschrieben);
Höhenmessungs-Grenze in `grid_renderer.py` (`GRENZE(viewport)`), Kantenkreuzungs-Trade-off in
`kompetenzgraph_layout.py`/`kompetenzgraph_layout_forces.py` und die zugehörigen Einträge in
diesem Log (Kräfte-Layout, YAML-Cache-Rename-Pfad). Ältere Log-Einträge, die den alten
Markernamen als damaligen Stand zitieren, bleiben unverändert.

### Fixed (2026-10-07) — Rhythmus-Picker zu breit für „Neuer Kurs“

- Vom Nutzer gemeldet: Im Kurs-Erstelldialog lag Freitag außerhalb des Fensters. `WeekdayRhythmPicker._build_day` setzte Checkbox, Wochenmodus-Combobox und Eingabezeile nebeneinander — headless gemessen 1185 px bei 980 px Fensterbreite (minsize 920). Jetzt gestapelt je Zelle: Checkbox + Modus oben, Startzeit/Stunden darunter, im A/B-Modus die uKW-Zeile darunter. Breite 690 px — exakt wie vor der Wochenmodus-Erweiterung (gegen den Stand `8816502` gemessen), also auch im Kopf des Stundenplanänderungs-Dialogs kein Breitenzuwachs; nur die Höhe wächst um eine Zeile (A/B: zwei).
- Regressionstest `test_picker_fits_into_new_course_window_width` (alle Tage im A/B-Modus, `winfo_reqwidth() <= 880`).

### Added (2026-10-07) — Nutzeranleitung `docs/STUNDENPLAN_RHYTHMUS.md`

- Neue Anleitung zum `Rhythmus`-Format (Zeilenaufbau, `gKW`/`uKW`, A/B-Tage, `ab`-Abschnitte mit Ganz-Segment-Regel und Basis-Pflicht, ISO-KW-53, Dialoge „Neuer Kurs“/„Stundenplanänderung…“ inkl. Rückkehr-Segment, Verlängern, CLI, Plantabelle mit Markern, Fehlerbilder). Alle Rhythmus-Beispiele der Anleitung gegen `parse_rhythm`/`hours_for_date` geprüft.
- README: Abschnitte „Plan-Datei“, „Plan-Tabelle“ und „Neu-Fenster“ waren veraltet (Feld `Fach` statt `Kursfach`, kein `Rhythmus`, Tabelle noch mit der seit 2026-08-09 entfernten `Stunden`-Spalte, Ferien als „Stunden = 0“ statt Marker `X <Grund> X`) — auf den aktuellen Stand gebracht und auf die Anleitung verlinkt.

### Fixed (2026-10-07) — pre-commit-Hooks liefen nie (Pfade aus Eltern-Repo-Zeit)

- `.pre-commit-config.yaml` filterte `ruff`/`ruff-format` auf `^Code/kursplaner/.*\.py$` und `ai-guardrails` auf `^Code/kursplaner/`, die `entry`-Pfade lauteten `python Code/kursplaner/tools/...` — Überbleibsel aus der Zeit, als kursplaner in einem übergeordneten Repo lag. Relativ zur heutigen Repo-Wurzel passte kein Pfad, jeder Commit meldete „no files to check — Skipped“; die Gates waren unbemerkt wirkungslos. Filter entfernt (ruff filtert per Hook-Definition auf Python-Dateien, die Guardrails liefen ursprünglich bei jeder Änderung im Repo), `entry`-Pfade relativ zur Repo-Wurzel.
- `tools/ci/run_pytest_hook.py`/`run_mypy_hook.py`: `ROOT = parents[4]` (Desktop-Ordner) + `Code/kursplaner` ersetzt durch `parents[2]` (Repo-Wurzel, wie bereits `check_ai_guardrails.py`); funktionierte vorher nur zufällig am aktuellen Ablageort. Tote erste `cmd`-Zuweisung in `run_mypy_hook.py` entfernt, Docstrings ergänzt.
- Projekt-venv um `requirements.txt` + `requirements-dev.txt` ergänzt (u. a. fehlte `pypdf`); damit sammeln/laufen auch die PDF-Renderer-Tests — komplette Suite 1421 grün (der Umgebungshinweis im Eintrag „Wochen-Auswahl im Rhythmus-Picker“ ist damit erledigt).
- Hinweis: Mit aktiven Hooks formatiert `ruff-format` künftig jede angefasste Python-Datei vollständig — Commits können daher auch Formatierungsänderungen an bisher unformatierten Stellen derselben Datei enthalten. Installiert ist aktuell nur der `pre-commit`-Hook; `pre-push` (mypy, pytest) laut README separat per `pre_commit install -t pre-push`.

### Added (2026-10-07) — Wochen-Auswahl im Rhythmus-Picker, CLI und Eingabe-Normalisierung

- `core/domain/validators.py::normalize_day_rhythm` nimmt jetzt `{(weekday, week_parity): (start_raw, hours_raw)}` — bewusst eine reine Boundary-Struktur zwischen Picker/CLI und Validator, keine eigene Dataclass. Gleiche Prüfungen wie zuvor, danach `validate_rhythm` (Überschneidungsregel; ohne `valid_from`, da ein `ab`-Segment allein keine Basis ist), `ValueError` → `ValidationError`. `NewLessonFormUseCase.day_rhythm_raw` entsprechend typisiert. Diese Umstellung kam erst mit dem Picker, damit GUI/CLI zwischen den Commits lauffähig blieben.
- `adapters/gui/weekday_rhythm_picker.py` neu aufgebaut: je Wochentag Checkbox + readonly-`Combobox` (`jede Woche | gKW | uKW | gKW + uKW`) + Eingabezeile (Startzeit, Stunden); im A/B-Modus zweite Zeile für uKW, Zeilen mit „g“/„u“ beschriftet. Quelle der Wahrheit: Checkbox = Tag aktiv (aus → alle Eingaben deaktiviert, `collect_raw` ignoriert den Tag, Werte bleiben stehen); Modus = erzeugte Schlüssel (`_MODE_PARITIES`); die zweite Zeile wird nur im A/B-Modus gezeigt und gelesen. Sichtbarkeit/Aktivierung zentral in `_refresh`, ausgelöst über `trace_add` auf der Modus-Variable (greift auch bei programmatischem Setzen, z. B. `set_from_rhythm`). `mode_for_parities` leitet den Modus aus dem gültigen Segment ab. Nur bw-gui-Widgets; `new_course_window.py`/`timetable_change_dialog.py` unverändert (reichen `collect_raw` nur durch).
- `adapters/cli/planer_cli.py`: `_ask_week_parities` fragt je Tag `Woche (leer = jede, g, u, gu)` (normalisiert per `strip().lower()`, Wiederholung bei ungültiger Eingabe); bei `gu` werden Startzeit/Stunden für gerade und ungerade KW getrennt abgefragt.
- Tests: `test_weekday_rhythm_picker.py` (echter Picker auf der off-screen `tk_root`-Fixture: Checkbox aus → kein Eintrag, Einzelmodi, versteckte zweite Zeile nie gelesen, A/B zwei unabhängige Schlüssel, `set_from_rhythm`-Rundlauf über alle Modi, Segment am Referenzdatum), `test_normalize_day_rhythm.py`, `test_planer_cli_week_parity.py`; `test_new_lesson_competencies.py`/`test_new_lesson_form_horizon.py` auf die neuen Schlüssel umgestellt.
- Umgebungshinweis: Im Projekt-venv fehlt das Test-Paket `pypdf` (`requirements-dev.txt`), daher sammeln `test_achievements_report_pdf_renderer.py`/`test_topic_units_pdf_renderer.py` nicht und `test_expected_horizon_pdf_renderer.py::test_smoke_unicode_sentinels_and_dejavu` schlägt fehl — unabhängig von dieser Änderung; übrige Suite (1411 Tests) grün.

### Fixed (2026-10-07) — Stundenplanänderung mit „Bis“ vor Kursende: Rückkehr-Segment

- Neu `core/domain/course_rhythm.py::splice_segment(existing, new_segment, *, date_from, date_to, has_row_before, has_row_after)` (reine Funktion) ersetzt die Segment-Logik in `ApplyTimetableChangeUseCase.execute`. Feste Schrittfolge: (1) Rückkehr-Rhythmus `ab date_to+1` aus dem **unveränderten** `existing` bestimmen (`current_segment(existing, date_to+1)`), nur wenn `has_row_after` und dort nicht ohnehin ein Segment beginnt — steht bewusst vor jeder Mutation, sonst würde im Ersatz-Zweig der temporäre Rhythmus als Rückkehr erscheinen; (2) überdeckte Segmente entfernen: Beginn in `[date_from, date_to]`, im Ersatz-Zweig (keine Zeile vor `date_from`) ab `date.min` — korrigiert nebenbei, dass ein altes `ab`-Segment vor `date_from` die neue Basis sonst überstimmt hätte; (3) neues Segment einsetzen (Ersatz-Zweig ohne `valid_from`); (4) kanonisch sortieren; (5) `validate_rhythm` als Absicherung. Spätere Segmente bleiben erhalten.
- Neu `ApplyTimetableChangeUseCase._has_row_after`: jede Zeile mit parsebarem Datum > `date_to` (Unterricht, Ferien, Ausfall), datumslose Slots nicht — Spiegelbild von `_has_row_before`, gleichwertig mit „`Bis` liegt vor dem letzten Plandatum“. Ferien nach `Bis` lösen die Rückkehr bewusst aus (späteres Verlängern soll den ursprünglichen Rhythmus nutzen).
- `add_segment` bleibt als Baustein bestehen, wird von der Stundenplanänderung aber nicht mehr direkt genutzt.
- Tests: `test_course_rhythm_splice.py` (Rückkehr, keine Rückkehr ohne Folgezeile, entfernte Segmente im Bereich, Rückkehr aus dem Original inkl. im Bereich beginnender Segmente, Ersatz-Zweig mit ursprünglicher Basis in der Rückkehr, älteres `ab` vor `date_from` im Ersatz-Zweig, kein Duplikat bei vorhandenem `date_to+1`, späteres Segment bleibt, Parität bleibt erhalten), `test_apply_timetable_change_usecase.py` (Bis < Kursende, Von = erster Plantag, nur Ferienzeile danach, datumslose Zeile danach, Vorschau von `TimetableChangeUseCase.compute` = Stunden laut persistiertem Rhythmus auch mit bestehendem Segment im Bereich).

### Added (2026-10-07) — Zweiwöchige Unterrichtstage (`gKW`/`uKW`) im Rhythmus

- `core/domain/course_rhythm.py`: `WeekdayRhythm.week_parity` (`0` = gerade, `1` = ungerade ISO-KW, `None` = jede Woche) mit `__post_init__` (Wochentag `0..6`, Parität `None|0|1` — die Invariante sitzt im Typ, weil Einträge auch außerhalb des Parsers entstehen). md-Format: optionales Kürzel am Zeilenende, `"Do 07:50 2 gKW"`; alte Zeilen ohne Kürzel bleiben gültig (keine Migration). `parity_token`/`parity_from_token`, `_sort_key` jetzt (Segment, Wochentag, Parität; „jede Woche“ vor gKW vor uKW). `validate_rhythm` erlaubt je Segment und Wochentag entweder genau einen Eintrag ohne Kürzel oder je einen gKW/uKW-Eintrag (A/B-Tag mit eigener Startzeit/Stundenzahl).
- Einzige Stelle mit Paritätslogik: `entry_applies_on(entry, day)` (`date.isocalendar().week % 2`). `rhythm_for_date` nutzt sie; `hours_for_date`/`start_time_for_date` und damit Grid (`DayColumn`), Kursübersicht und Lesson-Kontext folgen ohne eigene Änderung. Neu `is_teaching_day`. KW 53: zwei ungerade KW in Folge (z. B. 53/2026 und 1/2027) — Eigenschaft der ISO-Regel, bewusst so übernommen.
- **Vertrag `planner.generate_rows(start, end, rhythm, events, include_end_even_if_not_weekday)`**: erhält statt eines Wochentag-Sets den vollständigen Rhythmus mit allen Segmenten und prüft je Tag `is_teaching_day`; der Rhythmus wechselt innerhalb eines Aufrufs an jeder `ab`-Grenze. Aufrufer-Audit: `create_plan_result` (beide Zweige) reicht den Rhythmus durch; `ExtendPlanToNextVacationUseCase` übergibt jetzt den vollständigen Rhythmus statt `current_segment(...)` (ein späteres `ab`-Segment im Verlängerungszeitraum wurde vorher ignoriert; `current_segment` dient dort nur noch der Leerprüfung, `CreatePlanUseCase` schreibt den Rhythmus nicht zurück); `TimetableChangeUseCase.compute` übergibt bewusst nur das neue Segment, weil es im Änderungsbereich nach dem Zusammenführen der Segmente per Konstruktion der vollständige Rhythmus ist (Kommentar im Code).
- `include_end_even_if_not_weekday` unverändert (aus dem Code rekonstruiert, vorher ohne Test): fügt eine Zeile am Tag `end` ein, falls die normale Generierung dort keine erzeugt hat; sie trägt immer einen Ferien-Marker (Grund aus dem Kalender, sonst `Ferienbeginn`). Einziger Aufrufer ist der Übernahme-/Verlängern-Zweig mit `end` = erster Ferientag. Ferienzeilen haben in `DayColumn.stunden()` 0 Stunden, bevor der Rhythmus befragt wird — eine gKW/uKW-Stunde am Ferienbeginn wird daher nie gezählt.
- Tests: `test_planner_generate_rows.py` (Charakterisierung C1–C5 vor der Umstellung mit unveränderten Erwartungswerten auf die neue Signatur portiert; P1–P5 Abschluss-Flag mit Parität/Segment/A/B, P5 prüft bewusst Rhythmus-Semantik und Ferienzeilen-Darstellung getrennt; Segmentwechsel innerhalb eines Aufrufs, Segmentwechsel plus Parität), `test_course_rhythm.py` (Roundtrip, Sortierung, Überlappungen, Konstruktor-Invarianten, A/B-Tag, KW 53/1), `test_extend_plan_rhythm_segments.py` (Verlängern über späteres Segment ohne weggefallenen Tag, zweiwöchig), `test_timetable_change_usecase.py` (zweiwöchige Slots mit A/B-Stunden). Die Eingabe-Normalisierung (`normalize_day_rhythm`) zieht zusammen mit Picker/CLI nach, damit GUI und CLI zwischen den Commits lauffähig bleiben.

### Fixed (2026-10-07) — Rhythmus: Ganz-Segment-Regel statt Auflösung je Wochentag

- `core/domain/course_rhythm.py::current_segment` löste `ab`-Segmente bisher je Wochentag auf: Ein bei einer Stundenplanänderung weggefallener Wochentag blieb über sein älteres Segment aktiv (`Mo, Do` → `ab X Di` ergab nach X `Mo, Di, Do`). Betroffen war u. a. `ExtendPlanToNextVacationUseCase`, das mit `current_segment(rhythm, takeover_start)` wieder Zeilen am weggefallenen Tag erzeugte. Neue Semantik: Ein `ab`-Segment beschreibt den vollständigen Rhythmus ab diesem Datum. Nicht aufgeführte Wochentage entfallen. `current_segment` liefert genau die Einträge des Segments mit dem spätesten `valid_from <= on` (neu: `segment_start`, `None` = `date.min`).
- Neu `validate_rhythm` (öffentlich, weil auch Eingabe-Validierung/Segment-Zusammenführung sie brauchen), aufgerufen in `parse_rhythm`: Basis-Segment ohne `ab` ist Pflicht (alle Schreibpfade erzeugen eines; ohne wäre die Zeit vor dem ersten `ab` undefiniert), je Segment höchstens ein Eintrag pro Wochentag. Verstöße machen `is_valid_rhythm_value` falsch, das Plan-Schema lehnt die Datei ab. Gemeinsamer Sortierschlüssel `_sort_key` (`valid_from or date.min`, Wochentag) für `format_rhythm`/`current_segment`.
- Beide Dialoge schreiben ohnehin immer den vollständigen Rhythmus, dort ändert sich nichts. Hand-Dateien, die per `ab` nur einen Tag geändert hatten, müssen die übrigen Tage im neuen Segment wiederholen.
- Tests: `test_course_rhythm.py` (Ganz-Segment-Wechsel, `segment_start`, Basis-Pflicht, doppelter Wochentag, Legacy mit mehreren historischen Segmenten, Ablehnung über `parse_yaml_frontmatter` + `PLAN_METADATA_SCHEMA`). Vorab-Charakterisierung `test_planner_generate_rows.py` (Commit `5cdb3ba`) für die anstehende Umstellung der Zeilengenerierung.

### Removed (2026-10-06) — Migrationstool `Leitkompetenz` → `Leitkompetenzen`

- Echter Lauf über den Vault: 17 Sequenzdateien migriert, 0 Konflikte, Exit 0; alle 17 mit `read_goal_and_focus_competencies` ladbar. Vorab: ein alter Markdown-Export (`-ALT/Mat lila-5 26-2/Sequenzen/Sequenzplan-Export 2026-06-05.md`, kein Frontmatter) aus `Sequenzen/` in den Kursordner verschoben; 5 Listeneinträge mit `;` in zwei Stunden (`Inf gr6 26-2/Alteinheiten`) in einzelne Einträge aufgeteilt (Body byte-identisch). Offen bleiben zwei `.ebw`-Stunden ohne `Stundentyp`/`Dauer` (bestanden schon vorher).
- `tools/migrate_sequence_focus_competencies.py` und `tests/test_migrate_sequence_focus_competencies.py` entfernt (Hard Cut abgeschlossen, Git-Historie `8df8f2f`). README/CHANGELOG-Upgrade-Hinweis und ARCHITEKTUR_KERN §29/§34 auf „historisch“ gesetzt.

### Changed (2026-10-06) — Sequenzplan-Export nach Ref-Vorlage

- Export-Zeilenmodell: `TopicUnitExportRow` typisiert (Datum/Startzeit/Stundenzahl/Listen statt vorformatierter Strings), `_yaml_list_field` ersetzt `_format_competencies_text` (keine `str()`-Umdeutung mehr), `EXPORT_TABLE_HEADERS` von `topic_sequence_runs` nach `core/usecases/sequence_export_table.py` verschoben (jetzt „Datum und Stunde | Kompetenzbezug | Stundenthema | Stundenziel | Material“). `export_date_formatting.format_day_date` entfernt (durch diese Änderung ohne Aufrufer).
- Neu: `core/ports/sequence_export.py` (`ExportCell`, `ExportTableRow`), `core/usecases/sequence_export_table.py` (`export_row_cells` u. a.), `wiki_links.wiki_link_display_text`, `infrastructure/export/markdown_text.py`. Die doppelte Listenbildung in Export- und Sync-Use-Case ist durch `export_row_cells` ersetzt.
- `TopicUnitsPdfDocument` neu geschnitten (Titel „Sequenzplan“, Kurszeile, Thema, Leitkompetenzen, Zellen; ohne Header/Sequenzziel). Markdown- und PDF-Renderer neu; `FileSystemSequencePlanRepository.render_markdown_table` delegiert an `markdown_table_lines` (Sequenzdatei-Tabelle = Markdown-Export-Tabelle, mehrzeilige Zellen mit `<br>` statt Zusammenziehen auf eine Zeile).
- Abweichung von den festgelegten Spaltenbreiten, bewusst: Bei 10 % Breite bricht „Mo 07.09.2026“ in DejaVu 9,5 pt um (benötigt 71,4 pt, verfügbar 67,8 pt); die Datumsspalte wächst deshalb auf die gemessene Datumsbreite (≈ 10,7 % im Querformat), die übrigen Spalten behalten ihr Verhältnis.
- Tests: neu `test_sequence_export_table.py`, `test_markdown_text.py` (test-lokaler GFM-Splitter als Orakel, Roundtrip inkl. `\`, `|`, `\|`, `\\|`, `&<>`), `test_topic_units_pdf_renderer.py` (Kopf/Meta, Sonderzeichen, Mindesthöhe kurz/lang, viele Zeilen, einzelne überlange Zeile mit 300 Sentinels und Kopf auf jeder Seite, Spaltenbreiten); angepasst `test_export_topic_units_pdf_usecase`, `test_export_topic_units_markdown_renderer`, `test_sequence_plan_repository`, `test_sequence_focus_competencies`.

### Changed (2026-10-06) — DejaVu Sans für alle PDF-Exporte

- Neues Modul `infrastructure/export/pdf_fonts.py` (`register_pdf_fonts()` idempotent, `PdfFonts`, `FONTS_DIR`, Fehler bei fehlender Datei). Schriften: DejaVu 2.37 aus dem offiziellen Release-Archiv, `kursplaner/resources/fonts/` + `LICENSE` + `SOURCE.md` (URL, SHA-256 von Archiv und Dateien, Abrufdatum).
- Alle drei Renderer: `fontName` aus `self._fonts`, `initialFontName=self._fonts.regular` am DocTemplate und `("FONTNAME", …)` in der `TableStyle` — ohne die beiden letzten blieb `/Helvetica` als Canvas-Startschrift bzw. Tabellenzellen-Standard im PDF.
- KH-Datumsspalte: Breite jetzt per `stringWidth("00.00.00", bold, size)` + 14 pt statt `3.9 em + 12` (der Faktor war auf Helvetica geeicht; mit DejaVu brach `TT.MM.JJ` bei 14 pt um — im Regressionsvergleich gefunden).
- Regressionsvergleich (synthetische Daten, vorher/nachher, Sichtprüfung): KH Standard 4 → 4 Seiten, Achievement-Report 3 → 3 Seiten, KH mit Aufgaben-Spalte bei 14 pt 10 → 14 Seiten (DejaVu läuft breiter; Layout intakt, nur mehr Umbrüche).
- Spike `minRowHeights` + `splitInRow` (reportlab 4.4.2) für den Sequenzplan: kurze Zeile = 68 pt, lange wächst (330 pt), eine einzelne extrem lange Zeile wird ohne `LayoutError` über 10 Seiten geteilt, Kopf wiederholt, alle 400 Sentinels im Text. Eigene Höhenmessung über `rowHeights` damit unnötig.
- Tests: `tests/pdf_assertions.py` (gemeinsame Kriterien, pypdf neu in `requirements-dev.txt`), `test_pdf_fonts.py` (Dateien, Prüfsummen gegen SOURCE.md, Idempotenz, Fehlerfall), `test_achievements_report_pdf_renderer.py` (neu, bisher kein Renderer-Test), `test_topic_units_pdf_renderer.py` (neu), `test_expected_horizon_pdf_renderer.py` erweitert (Unicode/Sentinels, Datumsspalte gemessen).
- Nebenfund (unverändert): `achievements_report_pdf_renderer` escaped Titel nicht für das Paragraph-Markup (`&`/`<` im Titel würden das Rendering brechen); Titel stammen aus `resources/achievements/requirements.json`.

### Changed (2026-10-06) — Hard Cut auf `Leitkompetenzen: tuple[str, ...]`

- `SEQUENCE_PLAN_SCHEMA.required_keys` + `Leitkompetenzen`; neue Dateien schreiben `Leitkompetenzen:` (leere Liste). Kein Lesepfad für `Leitkompetenz` mehr (Schema-Fehler bei Altbestand).
- Port/Repository: `read_goal_and_focus_competency` → `read_goal_and_focus_competencies` (liefert `tuple[str, tuple[str, ...]]`, prüft über `raise_on_violation(allow_scalar=False)`), `write_goal_and_focus_competency` → `write_goal_and_focus_competencies(leitkompetenzen=...)` (validiert vor dem Schreiben, ersetzt komplette Key-Blöcke über `_without_key_blocks`, damit keine verwaisten `- …`-Zeilen bleiben), `_FOCUS_COMPETENCY_KEY` → `_FOCUS_COMPETENCIES_KEY`.
- Use Cases: `TopicSequencePlanView.leitkompetenzen` + neue `field_text(field_key)` (einzige Grid-Darstellung beider Felder, ersetzt dreifaches `view.sequenzziel if … else view.leitkompetenz` in `sequence_field_grid_renderer`, `grid_renderer`, `editor_controller`), `SequenceExportSyncResult.leitkompetenzen`, `UpdateSequenceGoalFieldUseCase` (`SequenceFieldKey = Literal["Sequenzziel", "Leitkompetenzen"]`, parst den Zelltext mit `parse_list_cell`; Name bleibt — „goal field“ = eines der beiden Sequenz-Zielfelder), `ExportTopicUnitsPdfResult`/`TopicUnitsPdfDocument.leitkompetenzen` (Renderer vorerst `; `-verbunden, Neugestaltung folgt).
- GUI: Feldschlüssel/Zeilenbeschriftung `Leitkompetenzen` (`SEQUENCE_FIELD_ROW_ORDER`), Warntext in `action_controller`; `overview_controller._sync_topic_sequence_plans` fängt `RuntimeError` (inkl. `ListFieldViolationError`) und zeigt die Meldung als Dialog (dieselbe Meldung nur einmal, da der Sync nach jedem Grid-Rebuild läuft), Sequenz-Views dann leer.
- README: Abschnitt „Upgrade auf mehrere Leitkompetenzen“; ARCHITEKTUR_KERN §34. Tests: neu `tests/test_sequence_focus_competencies.py`; umgestellt `test_sequence_plan_repository`, `test_sync_topic_sequence_plans_usecase`, `test_update_sequence_goal_field_usecase`, `test_grid_renderer_sequence_field_mount`, `test_export_topic_units_pdf_usecase`. Abschluss-Check (alter Vertrag) ohne unerlaubte Treffer.

### Added (2026-10-06) — Migrationstool `Leitkompetenz` → `Leitkompetenzen`

- Neues einmaliges Upgrade-Werkzeug `tools/migrate_sequence_focus_competencies.py` (`python -m tools.migrate_sequence_focus_competencies [--dry-run] [--no-archive] [--unterricht-dir]`), Vorbereitung des Hard Cuts auf `Leitkompetenzen` (YAML-Liste). Einziger Ort mit Wissen über den alten Key; wird nach bestätigtem Lauf entfernt.
- Typbestimmung per PyYAML mit `_UniqueKeyLoader` (doppelte Keys → Konflikt statt „letzter gewinnt“). Text → genau ein Eintrag, `""`/`null` → leere Liste, Liste aus Texten → unverändert; jeder Eintrag muss `list_entry_violation` bestehen (kein Trimmen/Verwerfen). Konflikte: anderer Typ, Invariantenverstoß, Duplikat eines Keys, beide Keys, eingerückter Key, Backslash im Altwert (alte App las ihn wörtlich, PyYAML deutet Escapes), nicht parsebar (inkl. Tab vor/nach dem Wert), Abweichung Zeilen-Scan ↔ YAML-Struktur. Übersprungen: „bereits migriert“, „nicht betroffen“ (kein Key → nichts einfügen).
- Ersetzt nur den Block des alten Keys; Strukturprüfung: neues Frontmatter muss exakt altes − `Leitkompetenz` + `Leitkompetenzen` ergeben. Schreibt atomar als Bytes (`_atomic_write_bytes`), weil `atomic_write_text` im Textmodus unter Windows LF → CRLF umwandeln würde; Zeilenenden, BOM und Body bleiben byte-identisch. Leere Liste wird als `Leitkompetenzen:` ohne Wert geschrieben (der Projektparser liest `[]` als Text).
- Trockenlauf gegen den echten Bestand (nur Zählung): 17 von 18 Sequenzdateien migrierbar, 1 Konflikt (Datei ohne Frontmatter, Altlast).
- Mini-ADR §29 um die Tool-Ausnahme für PyYAML ergänzt. Tests: `tests/test_migrate_sequence_focus_competencies.py`.

### Changed (2026-10-06) — Verlustfreier Listenzellen-Vertrag (`--`/`;`)

- Neues Domain-Modul `core/domain/list_cell_text.py` als einzige Quelle für Anzeige (`format_list_cell`, Trennzeile `--`), Eingabe (`parse_list_cell`: Trenner = Zeile aus ≥ 2 `-` und `;`) und Gültigkeit (`list_entry_violation`, `list_field_violations(allow_scalar=)`, `raise_on_violation`, `ListFieldViolationError`). Roundtrip `parse(format(e)) == e` für alle Einträge, die die Invariante erfüllen (nicht leer, kein Rand-Whitespace, einzeilig, kein `;`, nicht nur Striche). Siehe ARCHITEKTUR_KERN §33.
- Ersetzt drei unabhängige Implementierungen: `GridCellPolicyUseCase.format_list_entries` (`—`), `MainWindowLessonContextController.format/parse_list_entries` (+ tote Wrapper `main_window._format/_parse_list_entries` entfernt) und `SaveCellValueUseCase._parse_list_entries`. Letzterer trennte zusätzlich an `|` (zerlegte Alias-Links `[[x|y]]`) und an Leerzeilen; beide Parser entfernten undokumentiert Nummerierungs-Präfixe (`[1]`, `1)`, `1.`) und beschädigten damit Einträge wie „2. Binomische Formel“.
- Oberthema (LZK, mehrere Themen) nutzt denselben Vertrag: `DayColumn.oberthema_display` formatiert über `format_list_cell`, `OBERTHEMA_DISPLAY_SEPARATOR` (` | `) entfällt. Ein Thema, das sich nicht verlustfrei darstellen lässt, erscheint als `OBERTHEMA_INVALID_MARKER` (Speichern ignoriert den Marker).
- Ladegrenze: `canonicalize_lesson_yaml(..., source_label=)` → `_normalize_list(field, value)` prüft roh über `raise_on_violation` (kein vorheriges `strip()`/Filtern/`str()` mehr). Aufrufer mit Pfad: `plan_table_file_repository.load_linked_lesson_yaml`, `LoadPlanDetailUseCase._ensure_valid_lesson_yaml`.
- `yaml_registry.parse_yaml_frontmatter` verwirft leere Listeneinträge (`- ""`, `- `) nicht mehr still, damit sie die Prüfungen erreichen. Test-Fixtures, die `- ""` als Leerlisten-Muster nutzten, auf leere Keys umgestellt (im echten Bestand kommt das Muster laut Prüftool nicht vor).
- Neues Prüftool `tools/check_list_field_entries.py` (nur lesend, `python -m tools.check_list_field_entries`) + gemeinsamer Kurs-Iterator `tools/vault_courses.py`. Prüft die je Stundentyp übernommenen Listenfelder und `Leitkompetenzen` in Sequenzdateien (`allow_scalar=False`), meldet alle Verstöße gesammelt. Neue Konstante `sequence_planning.SEQUENCE_YAML_FOCUS_COMPETENCIES_KEY`.
- Bekannt, unverändert: UB-Felder (`Professionalisierungsschritte`/`Nutzbare Ressourcen`) werden zeilenweise angezeigt, beim Speichern verschmelzen mehrere Zeilen aber zu einem Eintrag (der Parser trennt nicht an einfachen Zeilenumbrüchen) — bestand schon vorher.
- Tests: `tests/test_list_cell_text.py`, `tests/test_check_list_field_entries.py`; angepasst: `test_day_column_oberthemen`, `test_lesson_context_controller`, `test_oberthema_write_invariant` sowie fünf Fixture-Dateien.

### Fixed (2026-10-06) — Symmetrisches Quoting von YAML-Skalaren

- Neues Domain-Modul `core/domain/yaml_scalars.py`: `yaml_double_quote()` (maskiert erst `\`, dann `"`) und `decode_yaml_scalar()` (Gegenstück; löst nur `\\` und `\"` auf, andere Backslash-Folgen aus Altbestand bleiben stehen; ungequotete Werte behalten das alte `strip('"')`-Verhalten).
- `yaml_registry.parse_yaml_frontmatter` liest Skalare und Listeneinträge über `decode_yaml_scalar`; `render_yaml_frontmatter`/`_yaml_scalar_line` schreiben über `yaml_double_quote`. `plan_repository._yaml_quote` und `sequence_plan_repository._yaml_quote` delegieren an `yaml_double_quote` (vorher drei unabhängige, unterschiedlich unvollständige Implementierungen).
- Anlass: Listeneinträge wurden als `- "{item}"` ohne Maskierung geschrieben (ein `"` ergab ungültiges YAML), und die Repositories maskierten `"` als `\"`, ohne dass der Parser es zurückwandelte — der Backslash wuchs bei jedem Speichern. Vorbereitender Schritt für den Sequenzplan-Umbau (Listen-Invariante, `Leitkompetenzen`). Tests: `tests/test_yaml_scalars.py`.

### Fixed (2026-10-05) — Guardrail nach `screen_builder`-Aufteilung

- `tools/ci/check_ai_guardrails.py` prueft die ScreenBuilder-Vertraege (Runtime-Shortcuts, Popup-Registry, Shared-Menu/Hover-Tooltip, Future-GUI-Entry-Snippets) jetzt ueber `_read_screen_builder_family()` = `screen_builder.py` + `_screen_*.py`. Seit dem Mixin-Split (7f4d194) lagen die geforderten Snippets in den Mixins, der Check schlug deshalb fehl. Mixin-Dateien zusaetzlich in `GUARDRAIL_RELEVANT_PATHS`.

### Added (2026-10-05) — `.ebw`-Stundendateien (Blattwerk-Kurzentwurf)

- Neues Domain-Modul `core/domain/lesson_files.py` als einzige Regel "was ist eine Stundendatei" (`LESSON_FILE_SUFFIXES = (.md, .ebw)`, `resolve_lesson_file`, `list_lesson_files`, `lesson_stems`, `strip_lesson_suffix`).
- Umgestellt: `_resolve_hours_link` (`.md` vor `.ebw`), `lesson_index_repository.rebuild_index`, Schattendateien im `action_controller`, Zufallsstem-Kollision in `create_linked_lesson_file`, `extract_wiki_link_target`, `is_existing_markdown`.
- Endung bleibt erhalten: `unique_markdown_path(..., suffix=)`, `compute_rename_target`, Rename ohne Konfliktsuffix, Einfügen (`build_execution_plan(..., suffix)` aus der kopierten Quelle).
- `save_linked_lesson_yaml` reicht `document_type` von der Platte als letzte Frontmatter-Zeile durch (sonst entfernt die Kanonisierung ihn, Blattwerk meldet dann FM009).
- Anlass: Blattwerk-Migration der Vault-Einheiten mit Kurzentwurf-Struktur nach `.ebw`. Tests: `tests/test_lesson_files_ebw.py`.

### Changed (2026-10-01) — `screen_builder.py` in Mixins aufgeteilt (Dateigrößen-Regel)

- Reine Verschiebung, Methodenrümpfe unverändert: `ScreenBuilder` erbt jetzt von `ScreenKeyHandlersMixin`,
  `ScreenShortcutDebugMixin`, `ScreenShortcutsMixin`, `ScreenMenusMixin`, `ScreenToolbarMixin`
  (Module `adapters/gui/_screen_*.py`). Code-Zeilen: 996 → 271 (+104/146/131/218/136).
- Ausnahme-Eintrag in `ARCHITEKTUR_KERN.md` entfernt. Tests patchen `ScrollablePopupWindow` jetzt in
  `popup_window` statt über `screen_builder` (der Name wird dort nicht mehr nachgeschlagen).

### Added (2026-09-30) — KH-PDF: Aufgaben-Spalte und Schriftgröße

- Neuer Wertetyp `core/domain/expected_horizon_pdf_layout.py::ExpectedHorizonPdfLayout` (`with_task_column`,
  `font_size`, begrenzt auf 6–16 pt, Default `DEFAULT_FONT_SIZE = 9.5` = bisherige feste Zellgröße).
- Durchreichung: `ExpectedHorizonDialogResult` (Themen + Layout) aus `ask_expected_horizon_topics(..., with_pdf_layout=)`
  → `ExpectedHorizonExportFlow` → `ExportLzkExpectedHorizonUseCase.execute(pdf_layout=)` bzw.
  `ExportExpectedHorizonUseCase.execute(layout=)` → `ExpectedHorizonRendererPort.render(layout=)`.
  Der Markdown-Renderer akzeptiert `layout` und ignoriert es (hat mit `Aufg` schon eine Aufgaben-Spalte).
- Dialog zeigt die PDF-Optionen nur, wenn ein PDF entsteht (LZK-Export immer, Ad-hoc nur bei PDF); ungültige
  Schriftgröße sperrt „Übernehmen“.
- `ExpectedHorizonPdfRenderer`: Tabellenstile werden pro `render` via `_apply_layout` neu gebaut (Kopf/Abschnitt
  skalieren mit `layout.scale`); Datumsspalte `max(10 %, 3.9 em + 12)`, mit Aufgaben-Spalte 3×7 % Smileys + 20 %
  Aufgaben, Rest „Ich kann“. Smiley-Zeichnung nach `infrastructure/export/pdf_face_symbols.py` ausgelagert, damit
  der Renderer unter dem Dateigrößen-Limit bleibt.

### Fixed (2026-09-29) — `Oberthema` nur bei LZKs als Liste

Korrektur einer zu weit gefassten Umsetzung von Schritt 1/2: Die Listenform war für *alle* Stundentypen
eingeführt worden, gebraucht wird sie nur bei der LZK (einziger Typ mit mehreren Themen).

- `lesson_yaml_policy._normalize_oberthema_structure(value, stundentyp)`: LZK → Liste; Unterricht/Hospitation →
  Einzelwert (Liste mit einem Eintrag → Wert, leer → `""`, mehrere Themen bleiben unverändert und werden gemeldet).
  Defaults: LZK `[]`, sonst `""`.
- Schreiber: `LessonEditUseCase.set_lesson_oberthemen` (Zelle) und `LessonCommandsUseCase.update_regular_lesson_content`
  schreiben bei Unterricht/Hospitation wieder den eingegebenen Text als Einzelwert (wie vor der Änderung); nur die
  LZK bekommt `encode_oberthemen`. Neu: `oberthema_values.distinct_raw_entries`.
- Migration: LZK-Skalar → Liste; Unterricht/Hospitation-Liste mit genau einem Eintrag → Einzelwert (repariert ggf.
  bereits umgestellte Dateien); Einzelwerte werden nicht angefasst. Ein leerer Einzelwert (vom Parser als `[]`
  gelesen) gilt als unverändert, damit kein Schreibzyklus bei jedem Laden entsteht.
- Lesen bleibt für alle Typen tolerant; Schreib-Invariante für ungültige Werte gilt weiter für alle Typen.
- Tests angepasst/ergänzt (`test_migrate_oberthema_list_usecase.py`, `test_oberthema_write_invariant.py`,
  `test_lesson_yaml_policy_hospitation_oberthema.py` wieder im Originalzustand).

### Added (2026-09-29) — KH-Themenauswahl: Export-Use-Cases und GUI-Flow (Schritte 5+6)

- **`ExportExpectedHorizonUseCase.execute(table, raw_day_columns, oberthemen, cutoff, output_path, export_date, merge_source=None)`**: eine Section je gewähltem Thema, chronologisch nach erstem Auftreten; nur zugelassene, datierte Unterrichtsstunden mit gültigem Oberthema; Titel `Kompetenzhorizont: A, B`. `default_adhoc_output_path()` für „Exportieren als…“. Die alte API (`day_columns` + `selected_day_index`, projizierte Liste) entfällt — damit fehlen ausgeblendete Spalten nicht mehr.
- **`ExportLzkExpectedHorizonUseCase`**: `resolve_targets` → `build_proposal()` (`LzkHorizonProposal` mit Optionen, kanonischem Speicherort, `is_same_identity()`, `default_markdown_path()`); `execute(..., proposal, selection, markdown_path)`. Identität = LZK + bereinigte Themenwahl; Merge-Quelle: existierende Zieldatei, sonst bei gleicher Identität die bisher verlinkte Datei, sonst keine. Schreibt `Oberthema` kanonisch/chronologisch, `Kompetenzhorizont`, `created_at`. Der frühere Dateiname `KH-<slug>` entfällt.
- **`core/domain/expected_horizon_files.py`**: Default-Namen (LZK/Ad-hoc; Themenanteil max. 3 Themen + „weitere“, 80 Zeichen, verbotene Zeichen entfernt) und Link-Form (`build_horizon_link`/`resolve_horizon_link`: Kursordner `[[stem]]`, Vault `[[pfad/stem]]`, außerhalb kein Link).
- **Vault-Wurzel**: neu `path_store.infer_obsidian_vault_root` (Ordner mit `.obsidian`). **Abweichung vom Plan**: `infer_workspace_root_from_path` liefert den Ordner *über* dem Vault und ist für Obsidian-Pfad-Links ungeeignet.
- **Cleanup** (`CleanupLzkExpectedHorizonLinksUseCase`): löst Links über `resolve_horizon_link` auf; vorher wurde der Ordneranteil verworfen und nur im Kursordner gesucht (gültige Links in andere Ordner wären gelöscht worden). Pfad-Links ohne bekannte Vault-Wurzel bleiben unangetastet.
- **Dateigrößen-Limit**: Der Oberthema-Zellen-Save liegt in `core/usecases/save_oberthema_cell.py` (`save_oberthema_cell`), damit `save_cell_value_usecase.py` unter 300 ausführbaren Zeilen bleibt (293).
- **GUI**: `adapters/gui/expected_horizon_topic_dialog.py` (Checkbox-Liste, Warnungen, Alle/Keine, Pfeil-/Leertasten, Übernehmen erst ab einer Auswahl) und `adapters/gui/expected_horizon_export_flow.py` (orchestriert nur: Proposal/Optionen → Themendialog → Speichern-Dialog → Use Case → Meldung). `action_controller.py` delegiert beide KH-Wege und ist um ~70 Zeilen geschrumpft. `ExpectedHorizonTopicQueryUseCase` in `GuiDependencies`.
- **Tests**: `test_export_lzk_expected_horizon_usecase.py` (neu geschrieben: alle drei Identitätsfälle, Default-Name, Stichtag, nicht verfügbare Themen, Link außerhalb des Vaults, ungültiges LZK-Oberthema), `test_expected_horizon_files.py`, `test_expected_horizon_export_flow.py` (raw inkl. ausgeblendeter Spalten, Abbruch), `test_expected_horizon_topic_dialog.py`, Cleanup-Fälle mit Pfad-Links; bestehende Export-/Renderer-Tests auf die neue API umgestellt.

### Changed (2026-09-29) — KH als Sections, Reconciliation aus dem Renderer herausgelöst (KH-Themenauswahl, Schritt 4)

- **Modell**: `GoalKind`, `ExpectedHorizonLine` und neu `ExpectedHorizonSection` liegen in `core/domain/expected_horizon.py`, da sie fachliche Zielstruktur sind und die Domain-Reconciliation sie braucht (Domain darf nicht aus Use Cases importieren). `ExpectedHorizonDocument` bleibt Render-DTO im Use-Case-Modul, jetzt mit `sections` statt `rows` (`rows` als abgeleitete Property). `export_date_text` bleibt bewusst, konsistent mit `TopicUnitsDocument`/`AchievementsReportDocument`. Das Use-Case-Modul re-exportiert die Modelltypen.
- **Warum Sections statt `GoalKind.TOPIC_HEADING`**: Eine Überschrift wäre eine Pseudo-Zielzeile ohne Datum/AFB/Merge-Schlüssel, die Renderer und Merge herausfiltern müssten; mit Sections ist Zeile → Thema strukturell eindeutig.
- **Reconciliation** (`core/domain/expected_horizon_reconciliation.py`, rein): `reconcile(sections, existing_rows) -> ReconciledHorizon`. Regeln unverändert zur früheren `_merge_with_existing`, Schlüssel bleibt `(Datum, Ziel)`. Neu: Zuordnung entfallener bewerteter Zeilen zur alten Section, sonst zur Section des Ankers, sonst zu „Nicht mehr enthalten“.
- **Port** `core/ports/expected_horizon.py::ExistingExpectedHorizonReaderPort`, implementiert von `infrastructure/export/expected_horizon_markdown_reader.py` (liest Legacy-Tabellen und `### <Thema>`-Sections). `wiring.py` injiziert den Leser in den Markdown-`ExportExpectedHorizonUseCase` (PDF ohne Leser).
- **Renderer**: Der Markdown-Renderer formatiert nur noch (eine Section = bisheriges Format, mehrere = `### <Thema>` + Tabelle je Section). Der PDF-Renderer setzt bei mehreren Sections je eine Überschriftenzeile über die volle Breite (SPAN) und ignoriert `reconciled`. `ExpectedHorizonRendererPort.render(..., *, reconciled=None)`.
- **Tests**: `test_expected_horizon_reconciliation.py` (Merge über Sections, Legacy → mehrere Sections, Verankerung, entfallene/abgewählte Zeilen, Reader, Round-Trip, **Byte-Gleichheit bei einem Thema** gegen eine mit dem alten Renderer erzeugte Referenz), `test_expected_horizon_pdf_renderer.py`. Bestehende Merge-Tests laufen unverändert über den injizierten Leser.

### Added (2026-09-29) — Stichtag und Kandidatenabfrage für den KH (KH-Themenauswahl, Schritt 3)

- **`core/domain/expected_horizon_cutoff.py`** (`HorizonCutoff`): `before(lzk_date)` bzw. `up_to_and_including(day)`, `admits(date | None)`. Die Semantik „vor“ vs. „bis einschließlich“ steht damit im Code statt in einem losen Bool. Datumslose Stunden werden nie zugelassen (bewusste Exportsemantik).
- **`core/usecases/expected_horizon_topic_query_usecase.py`** (Application, kein Domain-Konzept): `ExpectedHorizonTopicQueryUseCase.query(raw_day_columns, anchor_row_index)` → `ExpectedHorizonTopicOptions` (Stichtag, chronologische Optionen mit Zeitraum/Anzahl, Vorbelegung, gespeicherte bzw. nicht verfügbare Themen, Anzahl zugelassener Stunden mit ungültigem Oberthema). „Chronologisch“ = Sortierung nach `(frühestes zugelassenes Datum, row_index)`. `ordered_selection()` bereinigt eine Auswahl (duplikatfrei, nur Kandidaten, chronologisch).
- Arbeitet auf `raw_day_columns` + `row_index`, nicht auf der projizierten Liste.
- **Tests**: `tests/test_expected_horizon_topic_query_usecase.py`.

### Added (2026-09-29) — Migration `Oberthema` Skalar → Liste (KH-Themenauswahl, Schritt 2)

- **`core/usecases/migrate_oberthema_list_usecase.py`** (`MigrateOberthemaListUseCase`): läuft beim Kursladen in `overview_controller.load_selected_table` *vor* dem KH-Link-Cleanup. Vergleicht den rohen Plattenwert (`load_raw_lesson_frontmatter`) mit `canonical_oberthema_value` und schreibt nur bei Abweichung. Bereits kanonische Dateien werden nicht angefasst.
- **Probleme statt stiller Korrektur**: nicht unterstützter Typ oder mehrere Themen bei einer Nicht-LZK → Datei bleibt unverändert, Eintrag in `MigrateOberthemaListResult.problems`. `OverviewController._show_oberthema_problems` zeigt das bei jedem Laden erneut, bis korrigiert.
- Verdrahtet in `wiring.py` (`GuiDependencies.migrate_oberthema_list_usecase`).
- **Tests**: `tests/test_migrate_oberthema_list_usecase.py` (Skalar, Wiki-Link-Skalar, leer, Duplikat-Liste, Dict, Mehrthemen-Nicht-LZK, bereits kanonisch ohne Schreibzugriff, Regression „Laden meldet Problem → normaler Schreibvorgang lässt Oberthema unverändert“).

### Changed (2026-09-29) — `Oberthema` als Liste, Schreib-Invariante für ungültige Werte (KH-Themenauswahl, Schritt 1)

Grundlage für den Kompetenzhorizont mit Themenauswahl (Plan: LZK + Themenwahl = KH-Identität).

- **Neues Domain-Modul `core/domain/oberthema_values.py`** mit getrennten Verantwortlichkeiten:
  - `parse_oberthema_field`: nur Typprüfung; `None`/String (Legacy)/`list[str]` erlaubt, alles andere → `UnsupportedOberthemaValue`, nie umgedeutet.
  - `normalize_oberthemen`: Invarianten auf Strings (entschlüsseln, Whitespace, keine Leer-/Doppeleinträge).
  - `encode_oberthemen`: kanonische Schreibform `[[gruppe thema]]`.
  - `read_oberthema_state` → `OberthemaState(topics, invalid_raw)`: hält „leer“ und „ungültig“ getrennt.
  - `ensure_oberthema_write_allowed`: die Schreib-Invariante.
  - `plan_table.read_yaml_oberthema` bleibt Legacy-Helfer (Haupt-Oberthema = erstes Element).
- **Parser (`yaml_registry.py`)**: opt-in `YamlSchema.preserve_raw_block_keys` (nur `LESSON_SCHEMA` → `Oberthema`). Ein eingerückter Nicht-Listen-Block wird als `RawYamlBlock` erhalten und von `render_yaml_frontmatter` zeilengetreu zurückgeschrieben. Vorher ging er still als `[]` verloren. Andere Keys/Schemata unverändert.
- **Kanonisierung (`lesson_yaml_policy.py`)**: `Oberthema` wird strukturell zur Liste (Defaults `[]`); ungültige Werte werden unverändert durchgereicht. Die Wiki-Link-Form setzen die Schreiber, die die Lerngruppe kennen.
- **Schreibgrenze**: `LessonRepository.save_lesson_yaml(lesson, *, repair_oberthema=False)` prüft in `save_linked_lesson_yaml` gegen den Plattenwert. Neuer Port `load_raw_lesson_frontmatter` (geparst, nicht kanonisiert). Nur das bewusste Speichern der Oberthema-Zelle (`LessonEditUseCase.set_lesson_oberthemen`) und ein im „Einheit planen“-Dialog gesetztes Oberthema gelten als Korrektur.
- **`DayColumn`**: `oberthema_state()`, `oberthemen()`, `oberthema_display()` (Grid: ` | `-verbunden bzw. Warnmarker). Beide Anzeigepfade (`lesson_context_controller`, `grid_cell_policy_usecase`) nutzen sie; das tote `_raw_group_name` entfällt.
- **Themenfolgen (`topic_sequence_runs.py`)**: Eine LZK setzt die *laufende* Kette fort, wenn deren Thema unter ihren `oberthemen()` ist, sonst startet sie mit ihrem Haupt-Oberthema. Keine Einheit gehört zu mehreren Läufen.
- **Sequenz-Sync**: `SyncTopicSequencePlansUseCase` pausiert (inkl. Bereinigung), solange eine Einheit ein ungültiges Oberthema hat (`rows_with_invalid_oberthema`).
- **Plantabelle**: `sync_thema_ausfall_to_plan_row` nutzt das entschlüsselte Haupt-Oberthema (vorher `str(...)` des Rohwerts) und lässt die Zelle bei ungültigem Wert unverändert.
- **Tests**: `test_oberthema_values.py`, `test_oberthema_write_invariant.py` (echtes Repository auf `tmp_path`), `test_day_column_oberthemen.py`, Mehrthemen-LZK-Fälle in `test_topic_sequence_runs.py`, Sync-Pause in `test_sync_topic_sequence_plans_usecase.py`, Parser-Fälle in `test_yaml_registry.py`. Fakes von `save_lesson_yaml` an die Port-Signatur angepasst.

### Changed (2026-09-27) — Modifier-Auswertung über den bw-gui-Keybinding-Contract

- **Grid-Navigation:** `screen_builder.py::_on_grid_nav_up/_down` fragen Strg jetzt über `ScreenBuilder._control_or_unknown_modifiers` ab, also über `bw_gui.contracts.modifiers_from_event`. Ein unbekannter Zustand wird wie „Strg gehalten“ behandelt (fail-closed).
- **Mausrad:** `grid_renderer.py::_on_grid_mousewheel` fragt Strg/Shift ebenfalls über den Contract ab. Ein unbekannter Zustand bedeutet normales Scrollen.
- **Clipboard:** `ui_intent_controller.py::should_handle_global_clipboard_shortcut` wertete `state & 0x0008` als Alt. Unter Windows ist das das NumLock-Bit. Jetzt gilt `modifiers.alt`.
  - **Toter Code (Review-Befund):** Die Methode und ihr Wrapper `main_window.py::_should_handle_global_clipboard_shortcut` werden nirgends aufgerufen. Der Fehler war deshalb nicht nutzer-sichtbar. Ob sie entfernt werden sollen, ist beim Nutzer angefragt.
- **Guard:** `tests/test_no_raw_tk_state_bitmasks.py` nutzt den zentralen AST-Guard `bw_gui.testing.tk_state_guard`, der auch Zwischenvariablen wie `state = getattr(event, "state", 0)` erkennt.
- **Tests:** `tests/test_grid_nav_modifiers.py` ist der Regressionstest. `tests/conftest.py` bindet `bw_gui.testing.background_windows` ein; damit geben Tk-Testfenster den OS-Fokus sofort zurück.

### Fixed/Changed (2026-09-27) — Kompetenznetz-Bereichsfilter: einheitliche Semantik, drift-robuste Auswahl

Bug: `node_matches_filter()` prüfte beim Prozessbereich-Filter nur `prozessbereich_ids` (Sekundärbereiche).
Mathe-Prozesskompetenzen (`Mat-KO-*`, `Mat-AR-*`, …) tragen ihren Prozessbereich aber als
`primarer_bereich` -- sie fielen komplett heraus. Als Sekundärbereich kommt `P-Argumentieren` in den
aktuellen Daten nur bei `Mat-RF-64` vor, `P-Kommunizieren` gar nicht (daher das Symptom).

- **Eine Wahrheitsquelle:** Neue Property `KompetenzNode.referenced_bereich_ids` (primär ∪ sekundär).
  Beide Bereichsfilter und `compute_visible_bereich_ids()` nutzen sie. Die Semantik ist bewusst
  präfixunabhängig: Auch der Inhaltsbereich-Filter trifft jetzt Sekundärreferenzen (in den aktuellen
  Daten ohne Auswirkung), damit ein Eintrag an der "falschen" Stelle nicht stillschweigend herausfällt.
- **Filteroptionen als Value-Objects:** `KompetenzGraphFilterOptions.inhaltsbereiche/prozessbereiche`
  sind jetzt `tuple[BereichFilterOption(id, subject, label)]` (vorher `*_ids: tuple[str]`). Die Domain
  sortiert nach Fach → Titel → ID und baut das Label mit dem Fachkürzel.
- **Auswahl per Index statt Label:** `kompetenzgraph_filter_panel.py` löst die Combobox-Auswahl über
  `combo.current()` gegen eine index-gleiche ID-Liste auf. Das bisherige `label_to_id`-Dict hätte bei
  doppelten Bereichstiteln (z. B. künftig „Argumentieren“ in Mathe und Deutsch) stillschweigend eine ID
  überschrieben. Eine nicht mehr existierende Initial-ID fällt auf "(alle)" zurück.
- **Fach-Helper in `course_subject.py`:** `subject_short_or_name()` (Kürzel aus `COURSE_SUBJECT_TO_SHORT`,
  Fallback voller Name, wirft nie -- anders als `short_subject_for_course_subject()`) und
  `subject_sort_key()` (casefold + Umlaut-Faltung). Auch `subjects` wird jetzt damit sortiert.

### Changed (2026-09-21) — Kompetenznetz öffnet standardmäßig in "Fort-/Voraussetzung"

Nutzerwunsch: Das Kompetenznetz-Popup soll direkt im Reiter "Voraussetzungen" starten. Der Reiter
ist die Ansicht `MODE_FORT_VORAUS` ("Fort-/Voraussetzung", `kompetenzgraph_view_mode_toggle.py`) --
keine `ttk.Notebook`-Reiter; die Sidebar-Reiter "Filter"/"Details" sind davon unabhängig und bleiben
unverändert (Wechsel nur per Klick, siehe `kompetenzgraph_sidebar_tabs.py`).

Der Default lebt ausschließlich im Dataclass-Feld `KompetenzGraphUiState.view_mode`
(`kompetenzgraph_ui_state.py`, vorher `MODE_OBER_TEIL`). `kompetenzgraph_dialog.py` erzeugt den State
ohne expliziten `view_mode` und reicht ihn als `initial_mode` an `KompetenzGraphViewModeToggle`
durch -- dadurch keine zweite Stelle, die den Default kennt. Bewusst keine Persistenz in
`ui_preferences_store.py` (der Nutzer wollte einen festen Default, keinen zuletzt-benutzt-Speicher).
Neuer Test `tests/test_kompetenzgraph_ui_state.py` fixiert den Default; die bestehenden 223
Kompetenzgraph-Tests laufen unverändert grün, keiner hing vom alten Default ab.

### Fixed (2026-09-14) — Bereiche blieben auch ungefiltert durchmischt; Bereichs-Hubs standen nicht über ihren Knoten

Zwei zusammenhängende Nachmeldungen zum vorherigen Primärbereich-Kohäsion-Fix (Eintrag direkt
darunter), beide am ungefilterten Gesamtgraphen entdeckt:

**1) Kohäsions-Gewicht griff im Regelfall kaum.** Der vorherige Fix unterschied zwei Gewichte:
`0.15` für einen Knoten MIT sichtbarem Hierarchie-Nachbarn, `0.8` ohne. Im ungefilterten Graphen
hat aber praktisch jeder Knoten außer echten Wurzeln einen Elternteil oder ein Kind -- die schwache
Stufe griff damit für nahezu den gesamten Graphen, nicht nur für seltene Waisen, und verfehlte das
eigentlich gewünschte Bereichs-Clustering im Normalfall. Nutzer-Feedback nach Vorlage von drei
Optionen (Gewicht anheben / harte Block-Sortierung pro Schicht / feste Bereichs-Spalten über den
ganzen Graphen): den bestehenden, bereits als stabil bewiesenen Fix-Anker-Mechanismus
wiederverwenden, aber auf EIN einziges Gewicht vereinheitlichen (`_BEREICH_COHESION_WEIGHT = 0.8`,
`kompetenzgraph_layout_forces.py`), unabhängig von Hierarchie-Nachbarschaft. Gefahrlos, weil die
Konvergenzgarantie des fixen Ankers (`x_{t+1} = a·x_t + c`, `|a| = 1-w < 1`) für JEDEN Gewichtswert
gilt -- die zuvor gefundene Instabilität entstand ausschließlich durch einen LIVE neu berechneten,
nicht durch einen fixen Anker. `has_hierarchy_neighbor` als Parameter/Vorberechnung entfernt, da
nirgends mehr gebraucht.

**2) Bereichs-Hub-Zentroide wurden von Sekundärbereich-Referenzen weggezogen.** Nach dem ersten Fix
fiel auf: Bereichs-Hubs standen sichtbar nicht über ihrer eigenen Knoten-Gruppe, sondern gebündelt
in der Graphenmitte. Root Cause: `_build_bereich_classification_edges()`
(`kompetenzgraph_layout.py`) positionierte JEDEN Hub aus dem Schwerpunkt aller Kompetenzen, die ihn
über `primarer_bereich_id` ODER `prozessbereich_ids` referenzieren. Da ~67% der Kompetenzen
zusätzlich mehrere `prozessbereich_ids` tragen, wurde ein Hub oft von zig fachfremden Kompetenzen
mitgezogen, die ihn nur sekundär mit-referenzierten -- am synthetischen 144-Knoten-Snapshot landete
ein Hub mit 96 fremden Sekundärbereich-Referenzen bei x=1292 statt beim tatsächlichen Schwerpunkt
seiner 16 Primärmitglieder bei x=89.5. Bereits vorher vorhanden, aber kaum auffällig, solange die
Primärbereich-Kohäsion selbst schwach war -- durch Fix 1) umso sichtbarer.

**Begriffsklärung (per Nutzerkorrektur, wichtig, leicht zu verwechseln):** "Primär" vs. "Sekundär"
ist eine Eigenschaft der BEZIEHUNG zwischen einer Kompetenz und einem Bereich (welches Feld
referenziert: `primarer_bereich_id` vs. `prozessbereich_ids`) -- NICHT eine Eigenschaft des
Bereichs selbst. `BereichNode.kind` ("inhaltsbereich"/"prozessbereich") ist ein davon UNABHÄNGIGES
Attribut des Bereichs-Knotens; ein Bereich mit `kind="prozessbereich"` kann sehr wohl
`primarer_bereich_id` einer Kompetenz sein ("primärer Prozessbereich") und muss dann wie jeder
andere Primärbereich ganz normal positioniert werden. Ein erster Fix-Versuch unterschied
fälschlich nach `kind` des HUBS statt nach der tatsächlichen Beziehung -- korrigiert.

**Fix (explizite Nutzervorgabe: Sekundärbereich-Referenzen dürfen KEINE Positionierung
beeinflussen)**: jeder Bereich wird jetzt AUSSCHLIESSLICH aus den Kompetenzen positioniert, für die
er der PRIMÄRE Bereich ist -- unabhängig von seinem eigenen `kind`. Ein Bereich, der NIE
`primarer_bereich_id` irgendeiner sichtbaren Kompetenz ist (nur über Sekundärbereich-Referenzen
erreichbar), bekommt bewusst KEIN Ersatzsignal aus diesen Referenzen und fällt auf den regulären
Fallback in `compute_bereich_centroid_positions()` zurück (x=0.0) -- explizit akzeptiert, keine
Lücke. Sekundärbereich-Zugehörigkeit einer Kompetenz bleibt weiterhin über Detail-Panel, Filter und
die auswahlgebundenen gestrichelten Kanten einsehbar -- nur die Layoutkraft ignoriert sie
vollständig, für jeden Hub gleichermaßen.

Tests in `tests/test_kompetenzgraph_layout_forces.py` an das vereinheitlichte Gewicht angepasst
(Streuungs-Assertions verschärft statt nur "kleiner als vorher"; ein Test zeigt jetzt explizit,
dass hierarchie-vernetzte und -freie Bereichsmitglieder vergleichbar stark gezogen werden; neuer
Regressionstest für den ursprünglich gemeldeten Fall -- mehrere Bereichsmitglieder mit echten,
weit auseinanderliegenden Hierarchie-Zielen, kein Filter -- clustern trotzdem deutlich).

### Fixed (2026-09-13) — Primärbereich-Kohäsion: Filter-Waisen frieren nicht mehr an arbiträrer Position ein

Ausdrücklicher Nutzerwunsch nach dem Overlap-/Clutter-Fix (Eintrag weiter unten): *"Ich wünsche
mir, dass sich in dem Kompetenznetz alles entsprechend der wirkenden Kräfte verschiebt, wenn sich
die angewendeten Filter ändern. Jede Filteransicht sollte kräftemäßig komplett austariert sein."*

**Root Cause**: `_pull_toward_neighbor_median()` (`kompetenzgraph_layout_forces.py`) lässt einen
Knoten ohne jeden sichtbaren Hierarchie-Nachbarn exakt an seiner arbiträren Slot-Index-
Startposition einfrieren. `_build_visible_parent_edges()` (`kompetenzgraph_layout.py`) filtert
Elternkanten strikt auf die sichtbare Menge -- fällt der echte Elternteil oder alle Kinder eines
Knotens durch einen Filter heraus, wird er zu einem Grad-0-Knoten in der Hierarchie, obwohl er im
Vollgraphen echte Struktur hat. `draw_classification_edges()` zeichnet die
`primarer_bereich`-Kante trotzdem immer -- das erzeugte den ursprünglich gemeldeten Effekt (viele
Linien laufen sternförmig von verstreuten Knoten auf einen einzigen Bereich-Hub zu).

**Erster Entwurf (verworfen, ECHT instabil)**: ein Blend Richtung des live pro Sweep neu
berechneten Mittelwerts der beweglichen Bereichs-Peers. Beim Durchrechnen konkreter Szenarien
(mehrere Peers desselben Bereichs, von denen mindestens einer zusätzlich eine externe
Hierarchie-Verbindung hat) zeigte sich eine Übergangsmatrix mit Eigenwert exakt `1.0` --
kein Konvergenzpunkt, sondern unbegrenzter linearer Drift. Mechanismus: sobald zwei
Gruppenmitglieder-Ziele näher zusammenlanden als `min_spacing`, erzwingt
`_resolve_min_spacing()`s PAVA-Pooling eine asymmetrische Auflösung ("wer landet links/rechts"),
die über den gemeinsamen externen Hierarchie-Nachbarn in den nächsten Sweep zurückgekoppelt wird
und sich unbegrenzt aufschaukelt -- verifiziert über 200+ Sweeps (konstanter Drift pro Zyklus,
z. B. -325/Zyklus) bei jeder getesteten `min_spacing`-Skala (1000 bis 0.1) und unabhängig von der
Gruppengröße (2 wie 6 Mitglieder). Per kontrollierten, unbeteiligten Füllknoten bestätigt: kein
harmloses Mitverschieben des gesamten Graphen, sondern eine echte, unbegrenzt wachsende
Differenz zum Rest des Graphen (Lücke zu einem unbeteiligten Füllknoten: 232→297→525→1175→3450
über wachsende Sweep-Zahl).

**Erwogene Alternative (verworfen)**: eine globale "Gravitation" jedes Knotens Richtung seiner
EIGENEN Startposition eliminiert das Eigenwert-1-Problem mathematisch nachweisbar (verifiziert:
konvergiert zu einer stabilen, begrenzten Lücke statt unbegrenzt zu driften). Verworfen, weil sie
innerhalb des festen Sweep-Budgets (`_DEFAULT_ITERATIONS = 6`) nur bei einem Gewicht (~0.3) stark
genug konvergiert, das gleichzeitig JEDE legitime Hierarchie-/Bereichs-Neupositionierung im
GESAMTEN Graphen spürbar abbremst -- eine globale Steuer auf jede Knotenbewegung, um ein lokal
begrenztes Problem zu beheben.

**Finaler Entwurf**: jeder Knoten mit `primarer_bereich_id` bekommt einen pro Knoten, EINMALIG vor
der Sweep-Schleife berechneten "Bereichs-Anker" (Mittelwert der Start-Positionen ALLER ANDEREN
sichtbaren Knoten desselben Bereichs, selbst-exkludiert, `_estimate_bereich_anchor_positions()`),
geblendet in das Hierarchie-Ziel jedes Sweeps mit einem Gewicht, das ALLEIN davon abhängt, ob der
Knoten einen sichtbaren Hierarchie-Nachbarn hat (`_WEAK_BEREICH_COHESION_WEIGHT = 0.15` falls ja,
`_STRONG_BEREICH_COHESION_WEIGHT = 0.8` falls nein) -- der Anker selbst wird während der
Relaxation NIE aktualisiert. Mit einem FIXEN Anker wird die Rekursion zu einer reinen affinen
Form `x_{t+1} = a·x_t + c` mit `|a| < 1` (da `w < 1`), nachweislich konvergent zu `x* = c/(1-a)` --
kein Eigenwert-1-Term möglich, da die Bereichs-Seite der Gleichung nie von einer sich noch
entwickelnden Position abhängt. Hat ein Knoten als einziger sichtbarer Träger seines
`primarer_bereich_id` keinen Anker verfügbar (kein anderes sichtbares Mitglied), fällt er exakt
auf sein reines Hierarchie-Ziel zurück -- kein Selbst-Anker-Bug (während der Entwicklung selbst
gefunden und in `test_sole_visible_bereich_member_falls_back_cleanly_to_pure_hierarchy_target`
festgeschrieben). `prozessbereiche` fließen nirgends in diese Kraft ein, nur `primarer_bereich_id`.

`bereich_of_node` wird in `compute_layered_layout()` pro Aufruf frisch aus der AKTUELL sichtbaren
Knotenmenge gebaut -- ein Knoten, der durch einen Filter zum alleinigen sichtbaren Träger seines
Bereichs wird, verliert damit automatisch seinen Anker und fällt sauber auf sein Hierarchie-Ziel
zurück, ohne dass Filter-/Dialog-Code angefasst werden musste.

Vollständige Testabdeckung in `tests/test_kompetenzgraph_layout_forces.py`: Gewichtswahl nach
Hierarchie-Nachbarschaft, Selbst-Anker-Fallback, Filter-Waisen-Fallback,
`primarer_bereich_id is None`-Unberührtheit, Konvergenznachweis (6 vs. 40 Sweeps identisch), und
ein Integrationstest auf der 144-Knoten-Fixture (eine ganze Schicht gefiltert, gleicher
Bereich-Knoten liegen danach messbar enger beieinander als Knoten verschiedener Bereiche).

### Fixed (2026-09-13) — Repository-Protocol-Drift: vier von mypy gefundene Bugs behoben, systemischer Schutz ergänzt

Ein routinemäßiger `mypy kursplaner`-Lauf zeigte 28 Fehler; vier davon wurden root-gecausalt und
behoben (keiner war ein aktiver Laufzeit-Crash, alle tatsächlichen Aufrufstellen verifiziert):

1. **`CommandRepository`-Protocol** deklarierte nur `read_file_content`, obwohl
   `command_executor_usecase.py::apply_deltas()` bereits `write_file_content` aufruft und die
   einzige Implementierung (`FileSystemCommandRepository`) diese Methode korrekt hat. Protocol
   war schlicht unvollständig -- `write_file_content` ergänzt.
2. **`SubjectSourceRepository`-Protocol** deklarierte `rebuild_index` gar nicht, obwohl
   `RebuildSubjectSourceIndexUseCase` es aufruft und `FileSystemSubjectSourceRepository.
   rebuild_index(unterricht_dir, subject_folder=None) -> int` existiert und korrekt verdrahtet
   ist -- ergänzt (Vorsicht: es gibt in derselben Datei eine ANDERE, unabhängige Protocol-Klasse
   mit einem gleichnamigen `rebuild_index(unterricht_dir) -> None` ohne `subject_folder`, nicht
   verwechseln).
3. **`KompetenzkatalogRepository`-Protocol** deklarierte umgekehrt `write_file_content`, obwohl
   `FileSystemKompetenzkatalogRepository` diese Methode nie hatte UND der einzige Konsument
   (`NewLessonFormUseCase`) sie nirgends aufruft (per Grep über den gesamten Aufrufbaum
   verifiziert) -- toter, vermutlich kopierter Protokoll-Eintrag, ersatzlos entfernt.
4. **`editor_controller.py::handle_editor_focus_in()`**: eine Variable `selection` wurde in zwei
   sich gegenseitig ausschließenden Zweigen mit strukturell unterschiedlichen Typen belegt
   (`str | None` vs. `LessonKompetenzenSelectionResult | None`) und im zweiten Zweig mit
   `.kompetenzen_refs` verwendet. Funktional korrekt (die Zweige sind konsistent gepaart), aber
   für mypy unverifizierbar und ohne Schutz gegen einen künftigen Refactor, der diese Kopplung
   versehentlich bricht -- in zwei eigene, korrekt typisierte, je nur im eigenen Zweig verwendete
   Variablen aufgeteilt (reiner Umbenennungs-Refactor, keine Verhaltensänderung).

**Root Cause hinter den ersten drei Fällen**: Protocols in `core/ports/repositories.py` und ihre
konkreten Implementierungen in `infrastructure/repositories/` werden manuell synchron gehalten,
ohne automatisierte Prüfung -- mypy erkennt eine Lücke nur zufällig, an der jeweiligen
Aufrufstelle, die tatsächlich durch den Protocol-Typ hindurch aufruft. Das ist strukturell,
nicht drei unabhängige Tippfehler. **Systemischer Schutz**: neue Datei
`kursplaner/infrastructure/repositories/_protocol_conformance.py` mit je einer nie aufgerufenen
Funktion pro (Protocol, Implementierung)-Paar (`def _conforms_to_command_repository() ->
CommandRepository: return FileSystemCommandRepository()` usw.) -- ein reiner Compile-Zeit-Guard,
mypy prüft jede Datei im Paket unabhängig vom Import-Graphen. Bewusst in
`infrastructure/repositories/` platziert, nicht in `core/ports/`: Hexagonal-Architektur erlaubt
Infrastructure, von core/ports UND den eigenen konkreten Klassen abzuhängen, umgekehrt nicht.
Bewusst auf die drei betroffenen Paare begrenzt, nicht auf alle 14 Protocol-Klassen in
`repositories.py` ausgeweitet (separater, größerer Auditierungs-Schritt) -- Datei ist trivial
erweiterbar.

### Fixed (2026-09-13) — Kompetenznetz-Graph: Bereich-Hub-Overlap, Prozessbereich-Kanten-Clutter, Sidebar-Tabs

Nutzer-Feedback anhand eines Screenshots (Fach Informatik): Bereich-Hub-Boxen überlappten
sichtbar, und der Graph wirkte insgesamt als Gewirr. Empirisch gegen die echten
Informatik-Vault-Daten verifiziert (144 Kompetenz-Knoten, 9 Bereich-Hubs):

**Bereich-Hub-Overlap**: `compute_layered_layout()` (`kompetenzgraph_layout.py`) übergab an
`compute_bereich_centroid_positions(...)` denselben `_NODE_SPACING` (110px, für die 92px breiten
Kompetenz-Boxen bemessen) wie für die tatsächlich 170px breiten Bereich-Hub-Boxen -- real
überlappten 5 von 8 benachbarten Hub-Paaren. Fix: neue, eigene Konstante `_BEREICH_SPACING =
190.0`. Da `core/domain` `_BEREICH_WIDTH` aus `adapters/gui` nicht importieren darf
(Hexagonal-Architektur), erzwingt ein bewusster Cross-Layer-Contract-Test
(`test_bereich_spacing_constant_stays_wider_than_render_width`) die Übereinstimmung statt eines
bloßen Kommentars.

**Prozessbereich-Kanten dominierten die Kantenzahl**: `draw_classification_edges()`
(`kompetenzgraph_canvas_edges.py`) zeichnete ansichtsunabhängig IMMER eine Kante von jedem Knoten
zu jedem seiner `prozessbereich_ids`-Hubs -- real 447 von 591 Klassifikationskanten (96 von 144
Knoten haben mehr als einen Prozessbereich), gegenüber nur 152 echten Hierarchiekanten. Fix:
Prozessbereich-Kanten erscheinen jetzt nur noch bei expliziter Auswahl -- ist ein Bereich-Hub
selektiert, zeigen sich alle seine Mitglieder; ist ein Kompetenz-Knoten selektiert, zeigt sich nur
dessen eigene Zugehörigkeit (Bereich-Hubs waren bereits über denselben `selected_id`-Mechanismus
klickbar, keine neue Interaktion nötig). `compute_bereich_centroid_positions()`/
`_build_bereich_classification_edges()` bleiben unverändert -- Hub-Positionierung berücksichtigt
weiterhin die volle Mitgliedschaft, unabhängig davon, was gezeichnet wird. Regressionstest
`test_prozessbereich_ids_never_influence_competency_positions` beweist die Trennung von
Layoutkraft und Rendering explizit. Ein Primärbereich-Clustering in der Kräfte-Relaxation (gegen
das verbleibende "Durchmischen" unabhängiger Bereiche) ist als Konzept durchdacht, aber bewusst
NICHT umgesetzt -- höheres Risiko (dieselbe Relaxation hatte bereits zwei subtile
Konvergenzfehler, siehe Eintrag vom 2026-09-11), separat zu genehmigen nach Begutachtung dieses
Fixes.

**Sidebar-Tabs**: neues Modul `kompetenzgraph_sidebar_tabs.py::KompetenzGraphSidebarTabs`
(Vorbild: `kompetenzgraph_canvas_area.py`) ersetzt den einen gemeinsamen
`KompetenzGraphSidebarScroll`-Container durch ein `widgets.Notebook` mit zwei Tabs ("Filter":
Filter- + Textsuche-Panel; "Details": Detail-Panel), je mit eigener
`KompetenzGraphSidebarScroll`-Instanz -- kein Scrollen mehr durch alle drei Panels für den
Detailbereich. Tab-Wechsel ist bewusst ausschließlich klickgesteuert: kein
`notebook.enable_traversal()` (würde Strg+Tab beanspruchen, das bereits dialogweit für den
View-Mode-Wechsel gebunden ist) und keine zusätzliche Pfeiltasten-Bindung (kollidiert sonst
potenziell mit der Knoten-Navigation auf dem Graph-Canvas). Eine Knoten-Selektion wechselt
niemals automatisch den aktiven Tab -- `render_detail_panel()` aktualisiert nur den Inhalt.

### Fixed (2026-09-13) — Mausrad-Bindung häufte sich bei jeder Kompetenz-Selektion an

Beim Schreiben der Sidebar-Tabs-Tests (vorheriger Eintrag) gefunden, unabhängig vom Tab-Feature:
`KompetenzGraphSidebarScroll.bind_mousewheel_to_content(root=...)` band bei jedem Aufruf über
`_bind_recursively()` erneut auch auf das übergebene `root`-Widget SELBST (`add="+"`), nicht nur
auf dessen jeweils neu erzeugte Kind-Widgets. Da `detail_panel.frame` nie zerstört/neu erzeugt
wird (nur sein innerer `_content_frame` pro Selektion), häufte sich mit jeder Kompetenz-Selektion
eine weitere Mausrad-Bindung auf `frame` selbst an -- ein einzelner Mausrad-Tick hätte nach N
Selektionen um das N-fache gescrollt. Bestand bereits identisch in der alten
`kompetenzgraph_dialog.py::_render_detail_panel()`, also unabhängig vom Tab-Feature.

**Architektonische Ursache**: die Funktion ging implizit davon aus, dass der komplette per `root`
übergebene Teilbaum bei jedem Aufruf frisch ist -- zutreffend für ihren ersten Anwendungsfall
(Filter-Sidebar, nur einmal aufgerufen), aber falsch für den zweiten (Detailbereich, wiederholt
aufgerufen mit einem teils stabilen, teils frischen `root`). Der bisherige Docstring-Hinweis
("`root` sorgfältig eingrenzen") schützte nur benachbarte, unveränderte Teilbäume vor erneuter
Bindung, nicht das übergebene `root`-Widget selbst.

**Fix**: `bind_mousewheel_to_content()`/`_bind_recursively()` verfolgen jetzt gebundene Widgets
über ein `_bound_widget_paths`-Set (Schlüssel: der stabile Tk-Widget-Pfad `str(widget)`) und
binden jedes Widget höchstens einmal über die Lebensdauer der `KompetenzGraphSidebarScroll`-
Instanz -- Aufrufer müssen nicht mehr zwischen "stabilem" und "frischem" Teilbaum unterscheiden,
wiederholte Aufrufe mit demselben `root` sind jetzt gefahrlos. Bewusst kein Aufräumen beim
Zerstören eines Widgets (Speicherzuwachs durch verwaiste `str`-Einträge über eine realistische
Popup-Sitzung vernachlässigbar). Neue Tests in `tests/test_kompetenzgraph_sidebar_scroll.py`
reproduzieren exakt das frühere Bug-Szenario (persistentes Root-Widget mit wechselndem Inhalt);
der zuvor als `xfail` dokumentierte End-zu-Ende-Test in `test_kompetenzgraph_sidebar_tabs.py`
läuft jetzt regulär grün.

### Added (2026-09-13) — Kursplanerweite Konsolidierung der Markdown-Struktur-Interpretation

**Ausgangslage**: Bei der Kompetenznetz-Textsuche wurde behauptet, `kompetenzgraph_mapping.py`
sei "das einzige Markdown-interpretierende Modul" im Projekt -- falsch. Eine vollstaendige
Untersuchung fand mindestens sieben unabhaengige Reimplementierungen derselben
Grundoperationen: Frontmatter/Body-Trennung (`yaml_registry.py::body_after_frontmatter()`
bereits korrekt zentralisiert, aber zwei neue Duplikate seither entstanden --
`kompetenzgraph_repository.py::_extract_frontmatter_text()`, `plan_repository.py::
write_plan_metadata()`) sowie Ueberschriften-Erkennung/benannte Abschnitts-Extraktion, nie
zentralisiert, in fuenf Dialekten: `kompetenzgraph_mapping.py`, `kompetenzgraph_bereich_mapping.py`
(byte-identische `_HEADING_RE`-Kopie), `ub_markdown_sections.py`, `lesson_conversion_controller.py::
_extract_markdown_section_refs()`, `sequence_plan_repository.py::_find_heading_line()`. Keiner der
bestehenden Tests verankerte die tatsaechliche Regex-/Scan-Implementierung, nur das abgeleitete
Ergebnis -- die Konsolidierung konnte die Interna also frei aendern, solange die Ausgabe pro
Aufrufer identisch blieb.

**Kritischer Befund beim Design der gemeinsamen API**: die vier Nicht-Kompetenz-Dialekte suchen
ihre Ziel-Ueberschrift auf einer FEST codierten Ebene (immer exakt `## ...`, bei UB-Reflexion
exakt `# Reflexion`), waehrend der Kompetenz-Dialekt seine Ziel-Ueberschrift auf BELIEBIGER Ebene
sucht. Eine einzige `extract_section(text, heading, stop_at_level)`-Funktion ohne getrennten
Ziel-Ebene-Parameter haette fuer 4 von 5 Aufrufern still das Verhalten geaendert -- behoben durch
einen zusaetzlichen, von `stop_at_level` unabhaengigen `target_level`-Parameter. Zweiter Befund:
`lesson_conversion_controller.py`s Regex hatte kein `IGNORECASE` (unbeabsichtigt, da alle vier
uebrigen Dialekte case-insensitiv vergleichen) -- Nachpruefung zeigte, dass `"Inhalte"`/
`"Methodik"` im gesamten Repo ausschliesslich in dieser einen Gross-/Kleinschreibung vorkommen
(Schreiber: `markdown_lists.py::render_markdown_bullet_section`), eine Vereinheitlichung auf
case-insensitiv konnte daher keine echte Datei anders behandeln -- umgesetzt.

**Neues Modul `core/domain/markdown_sections.py`** (analog `wiki_links.py`: klein, rein, I/O-frei):
vier oeffentliche Funktionen -- `derive_first_heading_title()`, `extract_section()`,
`find_heading_line_index()`, `extract_bullet_items()`. `_HEADING_RE` bleibt Implementierungsdetail
(fuehrender Unterstrich, nicht exportiert); abgesichert durch
`tests/test_markdown_consolidation_guardrails.py`, das kein anderes Modul eine eigene
Heading-Regex definieren/importieren laesst. Kennt ausdruecklich nichts von Dateizugriff, YAML,
Wiki-Link-Syntax, fachlichen Titel-Fallback-Ketten, UB-Reflexions-/Listen-Semantik oder
Sequenzplan-Schreib-/Splice-Logik -- all das bleibt lokale, fachliche Logik bei den jeweiligen
Aufrufern (Zustaendigkeiten bewusst nicht mitzentralisiert, nur die strukturelle Erkennung selbst).

**Migration** (Verhalten fuer jede der fuenf Aufrufstellen unveraendert, durch
Semantik-Regressionstests mit absichtlich verschachtelten Ueberschriften abgesichert):
`kompetenzgraph_mapping.py::_derive_title()`/`split_kompetenz_body_sections()`,
`kompetenzgraph_bereich_mapping.py::_derive_bereich_title()` (eigene `_HEADING_RE` entfaellt),
`ub_markdown_sections.py::parse_list_section()`/`parse_reflection()`,
`sequence_plan_repository.py::_find_heading_line()` (duenner Wrapper, Signatur/Callsites
unveraendert), `lesson_conversion_controller.py::_extract_markdown_section_refs()` (Wikilink-
Alias-Aufloesung bleibt lokal -- andere Frage als `wiki_links.py::extract_wiki_link_target`).

**Frontmatter-Ebene**: `yaml_registry.py` bekam eine neue `frontmatter_text()`-Funktion
(Gegenstueck zu `body_after_frontmatter()`, bewusst ANDERE Fehlersemantik -- `None` statt stillem
Passthrough bei fehlendem/kaputtem Frontmatter, da `kompetenzgraph_repository.py` das als
Diagnosefall behandelt); beide teilen sich intern `_frontmatter_bounds()` als einzige
Grenzerkennung. `kompetenzgraph_repository.py::_extract_frontmatter_text()` entfaellt zugunsten
eines Aufrufs von `frontmatter_text()`; `plan_repository.py::write_plan_metadata()`s stille
Duplizierung der Grenzerkennung wurde durch einen Aufruf von `body_after_frontmatter()` ersetzt.

**Bewusst nicht angefasst**: `plan_table_file_repository.py::set_lesson_markdown_sections()`
haengt `## Inhalte`/`## Methodik` bei jedem Aufruf blind ans Bodyende an, ohne eine vorhandene
gleichnamige Sektion zu ersetzen (wiederholtes Speichern kann Abschnitte duplizieren) -- ein
Verhaltens-Bug, kein Interpretations-Duplikat, separate Entscheidung noetig. Die
Wikilink-Alias-vs-Ziel-Semantik-Differenz bleibt ebenfalls bewusst getrennt.

Neue Tests: `tests/test_markdown_sections.py` (generische Primitiven inkl. Verschachtelungsfaelle),
`tests/test_ub_markdown_sections.py` (schloss eine bestehende Testluecke), `tests/
test_lesson_conversion_controller_markdown_sections.py` (ebenfalls neue Testluecke geschlossen),
`tests/test_markdown_consolidation_guardrails.py`, plus Frontmatter-Vertragstests in
`tests/test_yaml_registry.py` und je ein Semantik-Regressionstest in den bestehenden Testdateien
der fuenf migrierten Quellen.

### Added (2026-09-13) — Strg+F-Einheitensuche: `SelectionLayerStack` als einzige Enter/Escape-Autorität

**Ausgangslage**: Enter/Escape liefen bisher über mehrere verstreute Prüfungen --
`ScrollablePopupWindow.has_active_popup()`-Kurzschluss ganz oben in `handle_intent()`, danach eine
HSM-Prioritätsauflösung (`resolve_escape_action(has_popup, has_inline_editor, has_parent_state)`)
in `intent_escape()`, plus je eine eigene if/elif-Kette in `intent_escape()`/`intent_grid_enter()`
auf `ui_state.selection_level`. Funktional korrekt, aber genau die Art "wachsender
Sonderfall-Haufen", die eine neue, fünfte Ebene (Strg+F-Suche) nur als weiteren Ad-hoc-Sonderfall
hätte anhängen können -- explizit nicht gewünscht.

**`SelectionLayerStack`** (neu: `adapters/gui/selection_layer_stack.py`) ist jetzt die einzige
Stelle, die für alle fünf Ebenen (COURSE/COLUMN/CELL/EDIT/SEARCH) entscheidet, was Enter, Escape
und Umschalt+Enter ("vorheriger Treffer") tun. Fünf dünne Layer-Adapter (`_CourseLayer` ...
`_SearchLayer`) mit `on_enter()`/`on_escape()`/`on_find_previous()` delegieren ausschließlich an
bereits bestehende, unveränderte Mutator-/Controller-Funktionen (`selection_controller.
set_single_column_selection`, `overview_controller.close_detail_view`,
`MainWindowUiIntentController._leave_edit_mode_to_cell`, ...) -- jede Methode ist eine wörtliche
Verlagerung der vorherigen Logik, Zeile für Zeile abgeglichen, inklusive des Edge-Case-Fallbacks
für einen inkonsistenten `is_detail_view=True`+`selection_level=COURSE`-Zustand (landet über
`top()`s "otherwise"-Zweig korrekt bei `_ColumnLayer.on_escape()`, wie zuvor). `top()` liest
weiterhin ausschließlich `ui_state.selection_level`/`is_detail_view` (unverändert die einzige
Quelle für diese vier Basisebenen, auch von Maus-/Ziffern-Navigation aktualisiert) -- nur SEARCH
ist ein echtes An/Aus (`search_state.is_active`), das in `top()` immer zuerst gewinnt. Bewusst
KEIN echter Push/Pop-Stack für alle fünf Ebenen: das hätte jede bestehende Nicht-Enter/Escape-
Selektionsänderung (Klick, Ziffernsprung) gezwungen, denselben Stack mitzupflegen -- eine deutlich
größere, hier nicht gewollte Ausweitung.

`MainWindowUiIntentController.intent_grid_enter()`/`intent_escape()` behalten Name/Signatur exakt
bei (Testkompatibilität, u. a. `tests/test_selection_controller.py::
test_intent_grid_enter_focuses_freshly_materialized_cell_after_navigation`), ihr Körper wird zur
dünnen Weiterleitung an `self._selection_layer_stack`. Der Popup-Vorrang bleibt bewusst
**außerhalb** der Stack, unverändert an Position/Semantik in `intent_escape()` -- geteilte,
app-übergreifende Infrastruktur (`ScrollablePopupWindow`), keine der "fünf Auswahlebenen". Der
`HsmContract` (`bw_libs/ui_contract/hsm.py`) wird nicht mehr für die Escape-Prioritätsauflösung
gebraucht (nur noch `validate_intent()`) -- er bleibt bewusst unangetastet, da er unabhängig auch
von Blattwerk/Kartograph/Korrektor/Namenfit mit jeweils eigener Semantik genutzt wird.

Auch die Kursauswahl läuft jetzt durch dieselbe SSOT: die `lesson_tree`-Bindings `<Return>`/
`<KP_Enter>` (`screen_builder.py`) rufen jetzt `_on_tree_enter()` (emittiert `GRID_ENTER`) statt
direkt `COURSE_CONFIRM_SELECTION` -- `<Double-1>`/`<ButtonRelease-1>` bleiben unverändert auf
`_on_tree_confirm_selection` (Maus-Trigger). `_CourseLayer.on_enter()` delegiert an das bereits
bestehende `intent_course_confirm_selection(None)`.

**Strg+F-Suche selbst**: `search_state.py` (`SearchOverlayState`), `search_controller.py`
(`MainWindowSearchController.open_search/close_search/update_query/find_next/find_previous`,
ruft für den Sprung ausschließlich das bestehende `set_single_column_selection(day_index,
ensure_visible=True)` auf), `core/domain/day_column_search.py` (`day_column_matches_query`, prüft
`inhalt`/`thema_ausfall`/`header_content()`/`oberthema()`, case-sensitiv, kein Substring-Fallback
bei ungültigem Regex), `search_overlay_view.py` (schwebendes Suchfeld via `place()`, nutzt die
neue `bw_gui.widgets.RegexEntryField`). **Wichtig**: die View selbst entscheidet NICHT, ob Enter
vorwärts oder Umschalt+Enter rückwärts bedeutet -- ihre lokalen Bindings lösen ausschließlich
`UiIntent.GRID_ENTER`/`UiIntent.SHORTCUT_FIND_PREVIOUS` (neu) über `app._handle_ui_intent(...)`
aus; welche Aktion das tatsächlich auslöst, entscheidet einzig `SelectionLayerStack`. Abgesichert
durch `tests/test_search_architecture_guardrails.py::
test_search_overlay_view_has_no_direct_selection_mutator_calls` (Quelltext-Grep gegen
`find_next(`/`find_previous(`/Selection-Mutatoren). `<Control-f>` (öffnet, nur `UI_MODE_PREVIEW`)
und `<Shift-Return>` (vorheriger Treffer, `modes=(UI_MODE_PREVIEW, UI_MODE_EDITOR),
allow_when_text_input=True`, analog `<Control-Return>`) sind neue Runtime-Shortcuts in
`screen_builder.py`. Neue Tests: `tests/test_selection_layer_stack.py` (jede Ebene ×
Enter/Escape/Umschalt+Enter, Popup-Vorrang, Rückfall auf die Basis-Hierarchie nach Suche-Schließen,
Escape-Korrektheit unabhängig vom tatsächlichen Tk-Fokus), `tests/test_day_column_search.py`.

### Added (2026-09-13) — Kompetenznetz: Regex-Textsuche (KC-Verweis/Kompetenzname/Beispiel/Rest), buttongesteuert

Neues Suchfeld in der Kompetenznetz-Sidebar (`kompetenzgraph_text_search_panel.py`) mit vier
Toggle-Boxen (KC-Verweis/Kompetenzname/Beispiel/Rest des Dokuments, alle standardmäßig aktiviert)
und einem "Suchen"-Button. **Bewusste Entscheidung gegen Live-Suche**: die Auswertung passiert
ausschließlich auf Klick des Buttons (bzw. Enter im Suchfeld), nie bei jedem Tastendruck und nie
als Nebenwirkung eines anderen Filterwechsels (Jahrgang, Fach, ...) -- dadurch bleibt die
bestehende "Lazy Body"-Entscheidung (`KompetenzNode` trägt bewusst keinen vollständigen Markdown-
Body, `kompetenzgraph_repository_cache.py` cached ihn nie) vollständig unangetastet: Beispiel-/
Rest-des-Dokuments-Treffer erfordern einen Body-Zugriff, der dadurch nur bei tatsächlichem
Suchen-Klick passiert, beschränkt auf die bereits strukturell vorgefilterte Kandidatenmenge
(`compute_visible_node_ids`), nie für den gesamten Snapshot.

**Eine einzige Markdown-lesende Quelle**: `split_kompetenz_body_sections()` (neu in
`core/domain/kompetenzgraph_mapping.py`, direkt neben `_derive_title()`/`_HEADING_RE`, dieselbe
Konstante wiederverwendet statt einer zweiten Heading-Regex) zerlegt den rohen, unveränderten
`body_after_frontmatter()`-Text in `BodySections(beispiel_text, rest_text)` -- Trennung an der
ersten `## Beispiel`-Überschrift (case-insensitiv), alles andere wird `rest_text`. "Rest des
Dokuments" bleibt dabei roher Markdown-Text, keine zweite/normalisierte Darstellung. Abgesichert
durch `tests/test_search_architecture_guardrails.py::
test_only_one_module_interprets_kompetenz_markdown_structure` (Quelltext-Grep: keine zweite
"beispiel"-erkennende `re.compile(...)`-Konstruktion außerhalb dieses einen Moduls) und
`test_kompetenz_text_search_index_uses_load_body_usecase_exclusively`.

`KompetenzTextSearchIndex` (neu: `core/usecases/kompetenzgraph_text_search_usecase.py`) ist ein
pro Dialog-Sitzung lebender, **mtime-basierter** Cache (`dict[Path, tuple[mtime_ns, BodySections]]`)
über dem bestehenden `LoadKompetenzNodeBodyUseCase` -- ändert sich eine Datei zwischen zwei
Suchen-Klicks, wird sie automatisch neu gelesen, unveränderte Dateien nie ein zweites Mal.
`compute_text_search_matches()` prüft `kc_zuordnung[].kc_verweis`/`title` zuerst (reine In-Memory-
Felder, kein I/O), liest `BodySections` nur, wenn Beispiel- oder Rest-Toggle aktiv UND die
I/O-freien Felder nicht schon gematcht haben.

**`compute_kompetenz_graph_view()`** (`core/domain/kompetenzgraph_view.py`) bleibt der einzige Ort,
an dem Filter/Matchingtiefe/Fokus/Textsuche zu einer Ansicht kombiniert werden: ein neuer,
keyword-only `text_search_matches: frozenset[str] | None`-Parameter (Default `None`, alle
bestehenden Aufrufer unverändert lauffähig) schneidet `primary_ids`/`context_ids` -- exakt nach
demselben, bereits bestehenden Muster wie die Fokus-Einschränkung -- NACH dem Fokus, sodass ein
Textsuchtreffer außerhalb des Fokus-Abschlusses nicht nachträglich wieder sichtbar wird.
`KompetenzGraphFilter` bekommt 5 neue Felder (`text_query`, `text_search_kc_verweis/_titel/
_beispiel/_rest`); `node_matches_filter`/`compute_visible_node_ids`/`compute_visible_set` bleiben
unverändert und ignorieren sie -- die reine, I/O-freie strukturelle Pipeline wird nicht angetastet.
Ein ungültiges, nicht-leeres Regex lässt die sichtbare Menge in `kompetenzgraph_dialog.py::
_on_text_search_triggered` unverändert (roter Rahmen im `RegexEntryField` zeigt den Fehler, kein
stiller Substring-Fallback). Verdrahtungs-Detail: `_on_filter_changed()` übernimmt die
Textsuchfelder jetzt explizit aus dem alten Filter (`dataclasses.replace`), da
`KompetenzGraphFilterPanel.current_filter()` bei jeder eigenen Änderung einen komplett neuen
`KompetenzGraphFilter` baut und sie sonst zurücksetzen würde.

Neue geteilte bw-gui-Komponente `RegexEntryField` (`bw-gui/src/bw_gui/widgets/regex_entry_field.py`,
plus Re-Export-Shim `kursplaner/adapters/gui/regex_entry_field.py`) -- kompiliert bei jedem
Tastendruck case-sensitiv (`re.compile`, keine implizite `IGNORECASE`), roter Rahmen
(`theme_widget_border(..., color_token="danger")`) bei ungültigem Muster, optionaler
`on_change`-Callback für Verwender mit Live-Anzeige (z. B. die Strg+F-Trefferzahl); wird sowohl
hier als auch von der Strg+F-Einheitensuche verwendet. Neue Tests:
`tests/test_kompetenzgraph_body_sections.py`, `tests/test_kompetenzgraph_text_search_usecase.py`.

### Added (2026-09-11) — Kompetenznetz-Graph: dritte Ansicht „Kompetenz-Abhängigkeiten", Zoom-Fix, sanftes Recenter

**Neue Ansicht `MODE_ABHAENGIGKEITEN`** (`kompetenzgraph_view_mode.py`): zeigt Teilkompetenz- UND
Voraussetzungs-Kanten GEMEINSAM, weil beide dieselbe Frage beantworten ("was braucht diese
Kompetenz?"), aber semantisch unterschiedlich bleiben (Teilkompetenz = analytischer Bestandteil,
oft kein sauberes Vorher/Nachher; Voraussetzung = extern mitgebrachtes, zeitlich vorgelagertes
Werkzeug). `ancestors_of`/`descendants_of` bekommen einen dritten Zweig:
`ancestors_of(N, ABHAENGIGKEITEN) = N.oberkompetenzen_ids ∪ weiterfuehrung_by_id[N]`,
`descendants_of(N, ABHAENGIGKEITEN) = teilkompetenzen_by_id[N] ∪ N.voraussetzungen_ids` -- eine
REIN VISUELLE Abhängigkeits-Projektion für Layout/Fokus/Kontext, keine neue fachliche Kante (die
Rohdaten `oberkompetenzen_ids`/`voraussetzungen_ids` bleiben unverändert die einzige Quelle).
`_closure()`/`ancestor_closure()`/`descendant_closure()`/`bidirectional_closure()` und
`compute_layered_layout()` bleiben dabei vollständig unverändert generisch -- keine separate
Traversierungslogik für den neuen Modus nötig. `kompetenzgraph_canvas_edges.py::
draw_hierarchy_edges()` rendert Teilkompetenz-Kanten durchgezogen (`teilkompetenzen_by_id`, d. h.
`oberkompetenzen` beim Zeichnen UMGEDREHT: Eltern→Kind statt wie gespeichert Kind→Eltern) und
Voraussetzungs-Kanten gestrichelt (eigenes Dash-Muster `(4, 2)`, unterscheidbar vom
Klassifikations-Dash `(2, 3)`), damit im UI alle Pfeile konsistent "X braucht Y" bedeuten.

**Gemischte Zyklen** (z. B. A ist Teilkompetenz von B UND B ist Voraussetzung von A -- nur durch
Mischen beider Kantentypen zyklisch, keiner für sich) werden von den bestehenden getrennten
Zyklen-Diagnosen (`kompetenzgraph_dag.py`, je eine für `hierarchy`/`prerequisite`) NICHT erkannt --
bleibt bewusst unverändert so (eine dritte, kombinierte Diagnose wäre eine separate, hier nicht
umgesetzte Erweiterung). Für Render-Stabilität unkritisch: `find_back_edges()` neutralisiert jeden
verbleibenden Zyklus generisch für die Schichtberechnung, Terminierung ist durch die
Visited-Set-Konstruktion von `_closure()` strukturell garantiert -- durch einen Regressionstest mit
künstlichem Mischzyklus abgesichert (`test_abhaengigkeiten_mode_mixed_cycle_terminates_in_
closure_and_layout`, `tests/test_kompetenzgraph_view_mode.py`).

**Zoom-Level übersteht jetzt ein volles Redraw**: `KompetenzGraphCanvasZoomPan._scale` wurde bei
jedem Ansichts-/Filterwechsel (volles `canvas.delete("all")` + Neuzeichnen bei rohen 1:1-Koordinaten
in `KompetenzGraphCanvasRenderer.render()`) NIE zurückgesetzt, aber die Darstellung ging optisch auf
1:1 zurück -- man musste "von vorne" zoomen, kam wegen des stehengebliebenen `_scale` aber nicht
weiter heraus als vorher (`_scale` stand bereits nahe `_MIN_SCALE`). Fix: neue Methode
`reapply_zoom()` wendet die gehaltene `_scale` nach jedem Redraw erneut per `canvas.scale(...)` an
(Anchor: Viewport-Mitte) und aktualisiert die Scrollregion -- exakt dasselbe Muster wie das bereits
bestehende `reapply_label_visibility()`. `_scale` bleibt dabei die alleinige, nie künstlich
zurückgesetzte Zustandsquelle.

**Sanftes Recenter nach passivem Rebuild**: bisher wurde nach jedem Filter-/Ansichts-/
Matchingtiefe-Wechsel unbedingt auf die Auswahl zentriert. Jetzt bleibt die Ansicht stehen, solange
die ausgewählte Kompetenz im Sichtfeld bleibt -- nur wenn sie dadurch tatsächlich außerhalb des
sichtbaren Ausschnitts geraten würde, wird automatisch recenter. Neue Geometriefunktion
`is_node_fully_visible()` (`kompetenzgraph_canvas_recenter.py`) vergleicht `canvas.bbox(node_tag)`
mit dem über `canvas.canvasx()`/`canvas.canvasy()` ermittelten tatsächlich sichtbaren Ausschnitt
(bewusst NICHT die `scrollregion`, die `recenter_on_node()` nutzt). Aktive Navigation
(Pfeiltasten, Fokus-Toggle) bleibt unverändert bedingungslos zentrierend
(`recenter_on_selection()`); passiver Rebuild nutzt stattdessen zentral
`recenter_on_selection_if_offscreen()`, aufgerufen aus `_recompute_and_redraw()`.

**Refactoring für das 300-Zeilen-Budget**: `_recenter_on_selection`/`_recenter_if_offscreen`
wurden aus `kompetenzgraph_dialog.py` in zwei neue freie Funktionen in
`kompetenzgraph_canvas_recenter.py` verschoben (`recenter_on_selection`/
`recenter_on_selection_if_offscreen`, nehmen `canvas`/`selected_id` statt `self`); die
Pfeiltasten-Zielsuche aus `_on_arrow_direction()` wurde als reine, canvas-freie Funktion
`select_nearest_in_direction()` nach `kompetenzgraph_canvas_selection.py` ausgelagert (unabhängig
vom Dialog testbar). `KompetenzGraphViewModeToggle._VIEW_MODE_LABELS` bekam einen dritten Eintrag,
`other_mode()` (binär) wurde zu `next_mode()` (zyklisch mit Wraparound); neuer optionaler
`mode_help_text`-Parameter bindet `HoverTooltip` auf Buttons mit Eintrag in
`help_catalog.py::KOMPETENZGRAPH_HELP` (aktuell nur für "Abhängigkeiten" befüllt).

### Fixed (2026-09-11) — Kompetenznetz-Graph-Layout: Kräfte-Positionierung ohne Crossing-Fixierung

Rückmeldung: eine Kompetenz erschien "ganz allein weit links" im Graphen. Diagnose gegen den
echten Vault-Snapshot (1055 Knoten) zeigte die eigentliche Ursache: zwischen zwei benachbarten
Knoten derselben Schicht klaffte eine Lücke von 109.780px bei einem `_NODE_SPACING` von 110.
Zwei erste Lösungsansätze (Obergrenze für Abstände; isotonische Regression bei weiterhin
FIXIERTER crossing-minimierter Reihenfolge) wurden zu Recht als Symptombehandlung zurückgewiesen.

**Tatsächliche Ursache**: die Schicht-Reihenfolge wurde von der Crossing-Minimierung (einem
fachfremden Ziel: wenige Kantenkreuzungen) vorgegeben und über den gesamten Relaxations-Lauf
fixiert -- stand darin ein Knoten mit einem legitim weit entfernten Ziel vor einem unabhängigen
Knoten mit kleinem Ziel, wurde Letzterer stur auf "Vorgänger + Mindestabstand" gezwungen,
unabhängig von der Diskrepanz. **Fix**: die Kopplung ist vollständig aufgelöst.
`relax_horizontal_positions()` (`kompetenzgraph_layout_forces.py`) sortiert eine Schicht jetzt
in JEDEM Sweep neu nach ihrem gerade berechneten Kräfte-Ziel, bevor der Mindestabstand angewendet
wird -- die crossing-minimierte Eingabe dient nur noch als Sweep-0-Startpunkt. GRENZE (bewusster,
dokumentierter Trade-off): Kantenkreuzungen werden dadurch nicht mehr aktiv minimiert (rein
visuelles Artefakt, keine Korrektheitsbedingung mehr) -- die tatsächliche Verbindung bleibt über
Kante + sichtbaren Andockpunkt erkennbar (siehe unten). `kompetenzgraph_layout_crossing.py` und
sein Test-Modul wurden vollständig entfernt (kein anderer Aufrufer vorhanden), das
Performance-Budget wanderte als `MAX_NODES_FOR_RELAXATION` in `kompetenzgraph_layout_forces.py`.

**Zweiter, während der erweiterten Testmatrix gefundener Fehler**: die zunächst als "einfacher,
ausreichender Sweep" dokumentierte Mindestabstandsauflösung erwies sich im
Iterations-Stabilitätstest (`test_more_iterations_stabilize_instead_of_drifting_further`) als
NICHT konvergent -- zwei Elternteile, die denselben Kindknoten anziehen, drifteten über
wiederholte Sweeps unbegrenzt auseinander (Ursache: der Sweep behandelt Gleichstände einseitig,
der erste Knoten behält sein Ziel exakt, jeder Folgeknoten wird stur weitergeschoben, was den
Schwerpunkt bei jeder Rückkopplungs-Runde weiterverschiebt). Behoben durch eine transformierte
**isotonische Regression** (Pool-Adjacent-Violators-Algorithmus): `y_i = ziel_i - i *
min_spacing` macht Mindestabstand äquivalent zu Monotonie, PAVA liefert dazu die im
Least-Squares-Sinn nächstgelegene nicht-fallende Folge -- Konfliktgruppen bekommen den
MITTELWERT ihrer Ziele statt einer einseitigen Verschiebung, wodurch sich Rückkopplungen stabil
einpendeln. Reales Ergebnis: maximale Schicht-Lücke im echten Vault sank von 109.780px auf
~21.000px (nachweislich legitime Trennung zweier unabhängiger Fachbereiche, nicht mehr
künstliches Drag eines unbeteiligten Knotens), mittlere Lücke liegt bei ~207-506px (nahe am
`min_spacing`).

**Zusätzlich**: sichtbare Andockpunkte an Kanten (`kompetenzgraph_canvas_edges.py`, neu
ausgelagert aus `kompetenzgraph_canvas_render.py` -- 300-Zeilen-Budget). Da Kanten jetzt Schichten
überspringen dürfen und Kreuzungen nicht mehr minimiert werden, konnte bisher unklar sein, ob
eine Linie an einem Knoten tatsächlich andockt oder nur optisch dahinter verläuft. Neue
Geometriefunktion `ray_rectangle_intersection()` (`kompetenzgraph_canvas_shapes.py`) berechnet
den tatsächlichen Schnittpunkt einer Kante mit dem Rechteckrand (statt des unsichtbaren
Mittelpunkts); ein kleiner gefüllter Punkt in Kantenfarbe markiert dort jeden echten
Kanten-Endpunkt (nicht bei Unresolved-Link-Markern, die bereits eindeutig sind).

### Fixed (2026-09-10) — Kompetenznetz-Graph-Popup: fehlendes Recenter nach Fokus-Toggle, verschachtelte Scrollbars

Zwei weitere Usability-Probleme: (1) `Enter` (Fokus setzen/lösen) berechnet Sichtbarkeit +
Layout komplett neu (`_recompute_and_redraw()`), der betroffene Knoten kann dabei an eine
andere Position wandern -- die Ansicht scrollte bisher nicht mit (anders als bei
Pfeiltasten-Navigation, wo `recenter_on_node()` bereits aufgerufen wurde). Fix: neuer
`_recenter_on_selection()`-Helfer, jetzt auch nach `_on_enter_key()`/`_on_node_double_clicked()`
aufgerufen. (2) Das Popup erbte von `ScrollablePopupWindow`, das den GESAMTEN Inhalt in einen
eigenen Canvas+Scrollbar-Wrapper mit fensterweitem Mausrad-Handler packt -- konkurrierte mit
dem ohnehin scrollbaren Graph-Canvas und der Sidebar-Dropdowns. Fix: `bw_gui.dialogs.
ScrollablePopupWindow` (a:\Code\bw-gui, eigenes Repo, Pfad-Dependency) bekommt einen neuen
Opt-out-Parameter `scrollable: bool = True` (Default unverändert für alle anderen Popups,
u. a. Blattwerk); das Kompetenzgraph-Popup öffnet sich jetzt mit `scrollable=False` und die
neue Sidebar-eigene `kompetenzgraph_sidebar_scroll.py::KompetenzGraphSidebarScroll` übernimmt
das Scrollen ausschließlich für Filter-/Detailbereich (Mausrad-Bindung lokal, rekursiv auf alle
Kind-Widgets -- ein Canvas empfängt sonst keine Mausrad-Events mehr, sobald seine Fläche
komplett von Kind-Widgets bedeckt ist; `ui.Text`-Widgets bewusst ausgenommen, da sie bereits
eigenes Scrollverhalten haben). `kompetenzgraph_canvas_area.py` (Graph-Canvas-Aufbau) neu
ausgelagert, um `kompetenzgraph_dialog.py` innerhalb des 300-Zeilen-Budgets zu halten.

### Added (2026-09-10) — Kompetenznetz-Graph: deutlich weiteres Rauszoomen möglich

`_MIN_SCALE` in `kompetenzgraph_canvas_zoom_pan.py` von 0.2 auf 0.03 gesenkt -- bei mehreren
hundert Knoten reichte die bisherige Untergrenze nicht aus, um den gesamten Graphen ins
Sichtfeld zu bekommen.

### Fixed (2026-09-10) — Kompetenznetz-Graph-Layout: Kräfte-Relaxation ignorierte nicht-benachbarte Eltern/Kinder

Nutzerfeedback: eine Kompetenz mit zwei Oberkompetenzen landete unter der linkesten davon,
statt (wie bei echtem Kräftegleichgewicht) mittig zwischen beiden -- kein
Determinismus-Problem, sondern ein echter Logikfehler. Ursache:
`relax_horizontal_positions()` zog Knoten pro Sweep nur Richtung der Nachbarn in EINER fest
adressierten, unmittelbar benachbarten Schicht (Top-Down: Schicht i-1, Bottom-Up: Schicht
i+1) -- ein Muster 1:1 aus `kompetenzgraph_layout_crossing.py::_reorder_by_barycenter`
übernommen, das dort für die paarweise definierte Crossing-Zählung korrekt ist. Beim
longest-path-Layering (`layer(kind) = 1 + max(layer(eltern))`) landen zwei direkte Eltern
eines Knotens aber regelmäßig in UNTERSCHIEDLICHEN Schichten (der Elternteil mit der
tieferen Kette bestimmt die Kind-Schicht, ein anderer Elternteil kann beliebig viele
Schichten höher liegen) -- ein solcher "Schicht-überspringender" Elternteil wurde von der
Relaxation komplett ignoriert. Fix: `_pull_toward_neighbor_median()` befragt jetzt pro
Sweep das laufend aktualisierte GLOBALE Positions-Dict statt einer schichtbeschränkten
Teilmenge, Eltern/Kinder zählen unabhängig von ihrer Schicht-Distanz (Gauss-Seidel-Stil,
Schichten werden pro Sweep in topologischer Reihenfolge durchlaufen). Neuer
Regressionstest reproduziert den gemeldeten Fall exakt (Kind mit Eltern in Schicht 0 und
Schicht 2, `iterations=1` macht das Ergebnis von Hand nachrechenbar).

### Added (2026-09-10) — Kompetenznetz-Graph: vertikaler Spielraum + quadratischere Knoten

Zusätzliche Rückmeldung zum Redesign: die horizontale Dimension wirkte trotz Kräfte-Layout
noch zu sehr wie "eine eeeewig lange Reihe". Zwei ergänzende, rein kosmetische Maßnahmen
(Konstanten-Tuning, kein Architektureingriff): (1) Kompetenz-Knoten bekommen einen kleinen,
deterministischen Y-Versatz innerhalb ihrer Hierarchie-Schicht (`_VERTICAL_JITTER_PATTERN`,
zyklisch `-20/0/+20` nach Position in der Schicht) -- `_LAYER_SPACING` wurde dafür von 150 auf
180 erhöht, damit die "höher/niedriger"-Aussage schichtweise garantiert eindeutig bleibt (mit
Test abgesichert: selbst maximaler Versatz auf beiden Seiten einer Schichtgrenze kann sie nie
überschreiten). Bereichs-Hub-Zeile bleibt bewusst ohne Versatz (klare "Kopfzeile"). (2)
Kompetenz-Knoten sind jetzt nahezu quadratisch (92×88 statt 150×46), `_NODE_SPACING`
proportional von 170 auf 110 reduziert -- weniger horizontaler Platzbedarf pro Knoten,
zusätzlich zum Kräfte-Fix. Kürzere sichtbare Beschriftung (`_MAX_COMPETENCY_LABEL_CHARS`
22 statt 30) wird über den bestehenden Hover-Tooltip kompensiert; Bereichs-Hubs bleiben
bewusst breiter/flacher (170×38), um als Landmarke von den jetzt quadratischen
Kompetenz-Chips unterscheidbar zu bleiben.

### Added (2026-09-09) — Kompetenznetz-Graph-Popup: visuelles Redesign + Navigations-Entrucklung

Nutzerfeedback zum bestehenden Popup: einheitlich graue eckige Rechtecke ohne
Gruppierung, stur linksbündige horizontale Anordnung, spürbar ruckelige
Klick-/Pfeiltasten-Navigation. Drei unabhängige Maßnahmen, ohne Eingriff in
die bereits getestete Sichtbarkeits-Pipeline/DAG-Diagnose/Determinismus-Garantien:

**Rendering** (`kompetenzgraph_canvas_shapes.py` neu, `kompetenzgraph_canvas_colors.py`
neu): Knoten werden jetzt als abgerundete Rechtecke gezeichnet
(`create_rounded_rectangle()`, Standard-Polygon+`smooth=True`-Technik, Radius
intern auf max. halbe Kantenlänge begrenzt). Jeder Bereichs-Hub bekommt einen
über die Popup-Sitzung stabilen Farbton (`assign_bereich_hues()`, deterministisch
nach sortierter ID gleichmäßig über den Farbkreis verteilt, einmalig aus ALLEN
Snapshot-Bereichen berechnet, nicht nur den sichtbaren -- verhindert
Farbwechsel beim Filtern); zugehörige Kompetenz-Knoten tragen einen dünnen
(1.5px) Rahmen in derselben Farbe (`node.primarer_bereich_id` als alleinige,
dokumentierte Farbquelle), deutlich dünner als die unverändert bei 2.5px/Token
`"accent"` bleibende Selektions-Markierung. Kontextknoten (Matchingtiefe)
bekommen eine gedämpfte Farbvariante, damit die bestehende Fill-basierte
Kontext-Kennzeichnung das dominante Signal bleibt. Alle neuen Farben laufen
über die bereits vorhandenen `bw_gui.theming.canvas_domain_fill`/
`canvas_domain_outline` -- kein hartkodierter Hex-Wert, Hell-/Dunkel-Theme
bleibt automatisch konsistent.

**Layout** (`kompetenzgraph_layout_forces.py` neu): die bisherige starre
Slot-Index-Platzierung innerhalb einer Hierarchie-Schicht ist ersetzt durch
eine kräfte-inspirierte Relaxation (`relax_horizontal_positions()`,
abwechselnde Top-Down-/Bottom-Up-Sweeps, jeder Knoten wird Richtung
Median-X seiner Eltern/Kinder in der Nachbarschicht gezogen, danach
schichtinterne Mindestabstands-Auflösung). Bereichs-Hubs stehen jetzt über
dem Schwerpunkt der sie tatsächlich klassifizierenden Kompetenzen
(`compute_bereich_centroid_positions()`) statt alphabetisch nebeneinander.
Y-Position (= Hierarchietiefe, "oben"/"unten") bleibt unverändert die
fachliche Aussage der Ansicht. Harte Invariante (mit Test abgesichert): die
bereits crossing-minimierte Schicht-Reihenfolge wird durch die Relaxation
NIE verändert, nur die Abstände. Bewusst KEINE Anforderung an bitgenau
reproduzierbare Koordinaten über verschiedene Layout-Läufe hinweg (Nutzer-
Entscheidung nach Plan-Feedback) -- nur Stabilität *innerhalb* eines Laufs.

**Navigation** (`kompetenzgraph_dialog.py`): Befund -- `_redraw_canvas()`
berechnete bislang bei JEDER Interaktion (auch reinem Klick, jedem
Pfeiltastendruck) die komplette Sichtbarkeits-Pipeline UND das volle
Sugiyama-Layout inkl. Crossing-Minimierung neu, obwohl eine reine
Selektionsänderung nachweislich weder die sichtbare Menge noch das Layout
verändert -- das war die eigentliche Ursache der Ruckler, nicht das Zoomen.
Aufgeteilt in `_recompute_and_redraw()` (Filter-/Ansichtswechsel,
Fokus-Toggle) und die neue, deutlich günstigere `_reapply_selection()`
(Klick, Pfeiltasten -- rendert mit zwischengespeicherter View/Layout-
Momentaufnahme, ohne Neuberechnung). Regressionstest
(`test_kompetenzgraph_dialog_navigation.py`) belegt technisch, dass Klick/
Pfeiltasten die View-/Layout-Berechnung nicht erneut auslösen, während ein
Filterwechsel sie weiterhin auslöst. Zusätzlich: Knoten-Beschriftungen
blenden sich unterhalb einer Zoom-Schwelle (`kompetenzgraph_canvas_zoom_pan.py`,
neue Konstante `_LABEL_HIDE_BELOW_SCALE`) automatisch aus (Titel bleibt über
den bestehenden Hover-Tooltip abrufbar) -- ein einziger tag-basierter
`itemconfigure`-Aufruf über das neue `LABEL_TAG`, nur bei tatsächlichem
Schwellen-Übergang, nicht pro Zoom-Tick; `reapply_label_visibility()` stellt
den Sichtbarkeitszustand nach jedem vollen Canvas-Redraw wieder her (neu
erzeugte Items starten sonst wieder sichtbar).

`kompetenzgraph_view_mode_toggle.py` neu ausgelagert (Segmented-Control-
Aufbau) um `kompetenzgraph_dialog.py` innerhalb des 300-Zeilen-Budgets zu
halten. Mit echtem Vault-Snapshot (996 Kompetenz-Knoten, 11 Bereichs-Hubs)
end-zu-Ende gegen einen echten `tk.Canvas` gerendert (Vollansicht ~0.38s,
gefilterte Alltagsansicht ~0.08s, kein Crash) -- kein Bestandteil der
Testsuite, manuelle Verifikation.

### Added (2026-09-09) — Kompetenznetz-Graph-Popup: Fokus, Pfeiltasten-Navigation, Hover, Diagnosen (Meilenstein 5 von 5 — Feature abgeschlossen)

**Fokus-Modus** (`adapters/gui/kompetenzgraph_canvas_selection.py`, reine Zustands-
übergangsfunktionen ohne Tk-Abhängigkeit, daher mit 6 dedizierten Tests): Doppelklick
bzw. Enter auf der aktuellen Auswahl togglet `focus_id` exakt nach Spezifikation --
einfacher Klick auf einen anderen Knoten ändert nur die Auswahl (Rahmen), der Fokus
(Füllfarbe + eingeblendete Teilmenge) bleibt beim alten Knoten; erst ein erneuter
Doppelklick/Enter auf den neuen Knoten macht ihn zum Fokus. Manuell mit einem
Diamant-Fixture verifiziert: Fokus auf einen Knoten mit zwei Kindern zeigt nur dessen
eigene Vorfahren/Nachfahren, nicht das andere ("über Eck" verbundene) Geschwister.

**Pfeiltasten-Navigation** (`kompetenzgraph_canvas_arrow_nav.py`): kombiniert kurz
gemeinsam gehaltene Pfeiltasten (150ms-Fenster) zu einem addierten Richtungsvektor
(ermöglicht Diagonalen wie "obenrechts") und übergibt ihn an die bereits domain-seitig
getestete, reine `find_nearest_node_in_direction()` (60°-Kegel + Distanz + Tie-Break).
Kandidatenmenge ist immer die zuletzt gerenderte sichtbare Knotenmenge (nie
Bereich-Hubs, nie Unresolved-Link-Platzhalter). Nach jeder erfolgreichen Verschiebung
zentriert `kompetenzgraph_canvas_recenter.py::recenter_on_node()` die Ansicht auf den
neu ausgewählten Knoten (auch im Fokus-Modus) -- nutzt bewusst die AKTUELLEN,
zoom-transformierten Canvas-Koordinaten über `canvas.bbox()`, nicht die ursprünglichen
Layout-Weltkoordinaten, da `canvas.scale()` Item-Positionen in-place verändert.

**Hover-Tooltip** (`kompetenzgraph_canvas_tooltip.py`): zeigt bei Mouse-Over den
vollständigen (nicht auf dem Knoten selbst gekürzten) Kompetenz-/Bereichstext als
zusätzliche, obenliegende Canvas-Items -- kein `HoverTooltip`-Reuse, da Canvas-Items
keine eigenständigen Widgets sind und ein separates `Toplevel` bei Zoom/Pan komplexere
Koordinatenmathematik bräuchte.

**Diagnosebanner** (`kompetenzgraph_diagnostics_banner.py`, `ui.Label` mit
`theme_label_token(bg_token="warning_soft")`): fasst Zyklen-, Datei- und
Duplicate-ID-Diagnosen zusammen. Rein informativ -- ein Zyklus bleibt ein
Datenintegritätsproblem, aber der Graph wird davon unabhängig immer vollständig
aufgebaut und bleibt vollständig interaktiv (siehe `kompetenzgraph_dag.py`).

**Unresolved-Link-Platzhalter** (bereits in Meilenstein 4 positioniert, hier
interaktions-seitig abgesichert): nicht klickbar (kein `tag_bind`), nicht Teil der
Pfeiltasten-Kandidatenmenge, nicht Teil der Fokus-/Kontext-Berechnung (schon durch
`ancestors_of`/`descendants_of` sichergestellt, die nie über nicht existierende
Knoten navigieren) -- rein visueller Hinweis.

**Renderer erweitert**: `KompetenzGraphCanvasRenderer` nimmt jetzt optional
`on_node_double_click` und `tooltip` entgegen; `NODE_TAG_PREFIX` ist jetzt öffentlich
(wird von `kompetenzgraph_canvas_recenter.py` zum Wiederfinden des Canvas-Items
gebraucht).

**Manuell verifiziert** (kein automatisierter GUI-Test für die Tk-Integration, Projekt-
Usus): Fixture mit Diamant (Fokus-Test), unabhängigem 2-Knoten-Zyklus
(Diagnosebanner-Test) und einem Unresolved-Link (Marker-Test) in echtem Tk-Root
konstruiert. Geprüft: Banner erscheint bei vorhandenem Zyklus; Doppelklick fokussiert
korrekt ohne das über Eck verbundene Geschwister einzublenden; zweiter Doppelklick und
Enter heben den Fokus korrekt auf/wieder her; Pfeiltaste "runter" von der Wurzel eines
Diamanten wählt korrekt eines der beiden Kinder aus.

**Tests**: 6 neue Tests für die reinen Fokus-/Auswahl-Übergangsfunktionen
(`test_kompetenzgraph_canvas_selection.py`). 908/908 Tests grün.

**Damit ist das Kompetenznetz-Graph-Popup-Feature (alle 5 Meilensteine) abgeschlossen.**
Siehe `docs/GEPLANTE_IMPLEMENTATIONEN_KURSPLANER.md` für den Gesamtüberblick.

### Added (2026-09-09) — Kompetenznetz-Graph-Popup: Canvas-Graph-Renderer, Sugiyama-Layout (Meilenstein 4 von 5)

**Layout-Pipeline** (`core/domain/kompetenzgraph_layout.py` + `kompetenzgraph_layout_crossing.py`,
weiterhin Tk-/PyYAML-frei, pur testbar): (1) `find_back_edges()` (wiederverwendet aus
`kompetenzgraph_dag.py`) neutralisiert Rückkanten NUR für die Tiefenberechnung; (2)
Kahn-artige topologische Schichtzuordnung (`layer(node) = 1 + max(layer(eltern))`,
iterativ, kein Rekursionslimit-Risiko); (3) initial deterministisch nach
`(primarer_bereich_id, id)` sortiert; (4) Barycenter-Crossing-Minimierung
(`minimize_crossings()`, abwechselnde Top-Down-/Bottom-Up-Sweeps, **Best-so-far**:
jeder Sweep wird nur übernommen, wenn er die Kreuzungszahl verbessert, sonst sofortiger
Abbruch -- das Ergebnis ist damit garantiert nie schlechter als die Eingangsreihenfolge);
(5) Koordinatenzuweisung. Bereich-Hubs bekommen unabhängig davon immer eine feste eigene
Zeile (`_BEREICH_ROW_Y`) -- eine reine Rendering-Entscheidung dieses Schritts, keine
Graph-Invariante. Unresolved-Link-Ziele nehmen an 1-4 nicht teil, werden erst danach als
versetzte Marker neben ihrem referenzierenden Knoten positioniert.

**Kreuzungszählung in O(E log E) statt O(E²)**: `count_crossings()` nutzt den
klassischen Bilayer-Cross-Counting-Algorithmus (Barth/Mutzel/Jünger) -- pro Knoten der
unteren Schicht werden die Elternpositionen aufsteigend sortiert gesammelt (verhindert
Scheinkreuzungen zwischen Kanten, die im selben Knoten zusammenlaufen), alle
Teilsequenzen aneinandergehängt und die Inversionen der Gesamtsequenz per Merge-Sort
gezählt. Zusammen mit dem bestehenden Performance-Budget
(`MAX_NODES_FOR_CROSSING_MINIMIZATION = 2000`, oberhalb dessen die Crossing-Minimierung
übersprungen wird) bleibt die Berechnung auch für deutlich größere, künftig
fachübergreifende Vaults schnell und terminiert garantiert.

**Bewusste Vereinfachung gegenüber "echtem" Sugiyama-Layout**: Kanten, die mehr als eine
Schicht überspringen (Multi-Parent-DAGs mit unterschiedlich tiefen Elternpfaden), werden
weiterhin vollständig gerendert, tragen aber nicht zur Crossing-Minimierung bei (kein
Dummy-Knoten-Ketten-Mechanismus) -- angemessen für das Ziel "sichtbar gute,
reproduzierbare Ergebnisse", nicht mathematisch perfektes Crossing-Minimum.

**Canvas-Renderer** (`adapters/gui/kompetenzgraph_canvas_render.py`): volles Redraw pro
Sichtbarkeits-/Ansichtswechsel. Klassifikationskanten (`primarer_bereich` durchgezogen,
`prozessbereiche` gestrichelt) sind ansichtsunabhängig immer sichtbar; Hierarchie-/
Voraussetzungskanten zeigen ausschließlich die des aktiven View-Mode. Primärtreffer vs.
Kontextknoten sowie Auswahl/Fokus sind visuell unterschieden. Alle Farben ausschließlich
über die geteilten Theme-Canvas-Helfer (`bw_gui.theming.canvas_fill`/
`canvas_outline_color`/`canvas_text_fill`) -- kein hartkodierter Hex-Wert, Hell-/
Dunkel-Theme bleiben automatisch konsistent.

**Zoom/Pan** (`kompetenzgraph_canvas_zoom_pan.py`): Strg+/-/Strg+Mausrad zoomt
inkrementell über `canvas.scale()` (kein Voll-Redraw pro Zoom-Schritt), Mausrad
vertikal/Shift+Mausrad horizontal scrollt. Alle Bindings lokal auf den Popup-Canvas
beschränkt.

**View-Mode-Umschaltung**: Segmented-Control (`Segmented.TButton`/`SegmentedActive.TButton`
-- dieselben, bereits von Kursplaner und Blattwerk gemeinsam genutzten `bw_gui`-Styles,
keine neue Abhängigkeit) plus Tastenkürzel `Strg+Tab` (lokal auf das Popup beschränkt).
Die transitionale Treeview-Liste aus Meilenstein 3 (`kompetenzgraph_node_list.py`) wurde
vollständig durch den Canvas ersetzt und entfernt.

**Manuell verifiziert** (kein automatisierter GUI-Test, Projekt-Usus): Popup mit
synthetischem Snapshot (inkl. Mehrfach-Eltern, Prozessbereich, Unresolved Link) in
echtem Tk-Root konstruiert, Canvas-Item-Anzahl nach Render geprüft, Knotenauswahl per
Klick-Handler, View-Mode-Umschaltung (Toggle + Tastenkürzel), Zoom in/out, sowie
Filterwechsel bis zur vollständigen Leerung der sichtbaren Menge samt korrekter
Selektions-Invalidierung durchgespielt -- keine Exceptions, Canvas-Item-Zahl reagiert
korrekt (22 → 0 bei einem nicht erfüllbaren Jahrgangsfilter).

**Tests**: 14 neue Tests (`test_kompetenzgraph_layout.py`,
`test_kompetenzgraph_layout_crossing.py`), u. a. Diamant-DAG-Schichttiefen, Determinismus
bei wiederholtem Aufruf, zyklische Daten liefern ein vollständiges, terminierendes
Layout, Bereich-Hubs immer in eigener Zeile, Unresolved-Link-Marker korrekt versetzt,
ein bekanntes 2-Schichten-Kreuzungsbeispiel wird auf 0 Kreuzungen optimiert,
`minimize_crossings()` liefert nachweislich nie eine schlechtere Kreuzungszahl als die
Eingabe. 902/902 Tests grün.

### Added (2026-09-09) — Kompetenznetz-Graph-Popup: Popup-Grundgerüst, Sidebar, Detailbereich (Meilenstein 3 von 5)

**Neuer Menüpunkt „Kompetenznetz anzeigen…"** (Menü Ansicht, `UiIntent.SHOW_KOMPETENZGRAPH`,
Shortcut Strg+Shift+K neu in `resources/shortcuts/shortcut_guide.json` +
`docs/SHORTCUT_KONFLIKTMATRIX.md` -- K war bereits durch LZK belegt, Shift trennt
beide). Wiring exakt nach bestehendem Muster: `screen_builder.py` (`_menu_items_view`)
→ `ui_intent_controller.py` → `action_controller.py::show_kompetenzgraph()`.

**`show_kompetenzgraph()`** löst `unterricht_dir` über `path_settings_usecase.resolve_unterricht_dir()`
auf, lädt über `load_kompetenz_graph_usecase`, baut den initialen Filter über die neue
`build_initial_kompetenz_graph_filter(course_metadata)` (`core/domain/kompetenzgraph_filter.py`
-- `Kursfach`→`subjects`, `Stufe`→`jahrgang`, Bundesland/Schulform/Niveau bleiben "alle",
keine neuen Kursfelder/Heuristiken) aus `self.app.current_table.metadata`, und öffnet das
Popup nicht-modal (`policy_id="dialog.non_blocking"`, exakt wie das bereits vorhandene
Shortcut-Runtime-Debug-Fenster) -- ein bereits offenes Popup wird nur in den Vordergrund
geholt statt doppelt geöffnet. Zeigt einen Hinweis statt abzustürzen, wenn `PyYAML` fehlt
oder keine strukturierten Kompetenzdaten gefunden wurden.

**Neue GUI-Module** (`adapters/gui/kompetenzgraph_*.py`):
- `kompetenzgraph_ui_state.py` -- veränderlicher Popup-Zustand (Filter/View-Mode/Auswahl/Fokus).
- `kompetenzgraph_filter_panel.py` -- Fach als echte Mehrfachauswahl (Checkbutton-Liste,
  Muster aus `column_visibility_dialog.py`), alle übrigen Filter als Single-Select-
  Comboboxen, Matchingtiefe als Spinbox mit Hover-Tooltip. Optionslisten ausschließlich
  aus `compute_filter_options(snapshot)` abgeleitet.
- `kompetenzgraph_node_list.py` -- Treeview-Übergangsliste der sichtbaren Knoten
  (Primär-/Kontext-Kennzeichnung in eigener Spalte), wird in Meilenstein 4 durch die
  Canvas-Klickauswahl ersetzt.
- `kompetenzgraph_detail_panel.py` -- alle Felder des gewählten Knotens; jedes
  `kc_zuordnung`-Zitat ist klickbar und kopiert sich per `clipboard_clear()`/
  `clipboard_append()` (Muster `ui_intent_controller.py:780-799`) in die Zwischenablage,
  mit kurzem visuellem Feedback ("✓ In Zwischenablage kopiert"). Markdown-Body wird lazy
  über `LoadKompetenzNodeBodyUseCase` nachgeladen, erst wenn ein Knoten hier angezeigt wird.
- `kompetenzgraph_dialog.py` -- `KompetenzGraphDialog(ScrollablePopupWindow)`, nicht-modal
  (kein `grab_set()`/`wait_window()`, `_requires_close_confirmation()` liefert `False` --
  reine Leseansicht). Jede Filter-/Auswahländerung ruft ausschließlich den neuen
  `ComputeKompetenzGraphViewUseCase` (`core/usecases/kompetenzgraph_view_usecase.py`, dünner
  Wrapper um die reine Domain-Pipeline `compute_kompetenz_graph_view()`, analog
  `RowDisplayModeUseCase` als Usecase ohne eigene Port-Abhängigkeit) auf und wendet danach
  die Selektions-Gültigkeitsregel an (Auswahl/Fokus werden automatisch aufgehoben, sobald
  der jeweilige Knoten aus der sichtbaren Menge fällt). Rechte Spalte zeigt vorerst die
  Knotenliste statt des Graphen -- Platzhalter für Meilenstein 4.

**Manuell verifiziert** (kein automatisierter GUI-Test, Projekt-Usus): Popup mit
synthetischem Snapshot in echtem Tk-Root konstruiert (`KompetenzGraphDialog` direkt sowie
die Einzelwidgets), Fach-Mehrfachauswahl, Matchingtiefe-Änderung und Knotenauswahl
ausgelöst -- keine Exceptions, Sichtbarkeitsberechnung reagiert korrekt.

**Tests**: 3 neue Tests für `build_initial_kompetenz_graph_filter()` in
`test_kompetenzgraph_filter.py`. 888/888 Tests grün.

### Added (2026-09-09) — Kompetenznetz-Graph-Popup: Repository, Cache, Usecases (Meilenstein 2 von 5)

**Mini-ADR umgesetzt**: `PyYAML==6.0.3` neu in `requirements.txt` (Kommentar-Stil wie
`reportlab`), ausschließlich importiert in `infrastructure/repositories/kompetenzgraph_repository.py`
(siehe `docs/ARCHITEKTUR_KERN.md` §29). `KOMPETENZGRAPH_YAML_AVAILABLE`-Flag exakt nach
dem `REPORTLAB_AVAILABLE`-Muster (try/except `ImportError` beim Modulimport) --
`wiring.py` verdrahtet die drei neuen Usecases nur, wenn PyYAML verfügbar ist, sonst
bleiben sie `None` und das Popup-Menü wird deaktiviert statt beim Öffnen abzustürzen.

**Pfadauflösung dedupliziert statt neu gebaut**: `resolve_fachinhalte_root(unterricht_dir)`
(neu in `core/config/path_store.py`) übernimmt die zuvor nur in
`FileSystemSubjectSourceRepository._subject_roots()` vorhandene Fachinhalte-Hälfte
(konfigurierter `FACHINHALTE_DIR_KEY`-Pfad, sonst Fallback-Suche unter dem
Baukasten-Ordner nach `"34 fachinhalte"`/der historischen Falschschreibung
`"34 fachenhalte"`) -- `_subject_roots()` delegiert jetzt dorthin, statt die Logik ein
zweites Mal zu pflegen. `_find_named_child()` (die zugehörige Suchhilfe) wurde dafür
ebenfalls nach `path_store.py` verschoben (vorher als `@staticmethod` in der
Infrastructure-Klasse dupliziert). **Dabei einen latenten Bug gefunden und behoben**:
ein leerer/nur-Leerzeichen-Rohwert für `FACHINHALTE_DIR_KEY`/`BAUKASTEN_DIR_KEY` wurde
zuvor ungeprüft an `resolve_path_value("")` übergeben, was auf den Workspace-Wurzelordner
auflöst (existiert zufällig und ist ein Verzeichnis) statt als "nicht konfiguriert" zu
gelten -- `resolve_fachinhalte_root()` prüft jetzt vorab `.strip()` auf beide Rohwerte.

**Repository** (`FileSystemKompetenzGraphRepository`, einziger Ort mit `import yaml`):
scannt pro Fachordner flach (`iterdir()`, kein `rglob()`) nach Kompetenz-Dateien
(Stem-Muster `^[A-Z][a-zA-Z]{1,9}-[A-Z]{2,3}-\d+$`, z. B. `Mat-AZ-12`, `.sync-conflict-*` ausgeschlossen) und Bereichs-Hubs
(`Bereiche/`-Unterordner). `discover_structured_subjects()` erkennt ein Fach nur, wenn
BEIDE Bedingungen erfüllt sind (mindestens eine passend benannte Datei UND ein
`Bereiche/`-Unterordner) -- Plausibilitätsschranke gegen einen zufällig passend
benannten Einzeltreffer in einem irrelevanten Ordner, ohne Manifest-/Registry-Architektur.
Persistenter Cache (`config/kompetenzgraph_cache.json`, ausgelagert nach
`kompetenzgraph_repository_cache.py`) mit `cache_version`-Feld (Formatwechsel ->
voller Neuaufbau statt Fehlzustand) und Gültigkeit pro Datei über `mtime_ns` UND `size`
gemeinsam. Cache speichert bei Kompetenz-Dateien nur Frontmatter + vorab abgeleiteten
Titel (nie den vollständigen Body -- siehe Lazy Body unten); bei den ~11 kleinen
Bereichs-Dateien pro Fach bleibt der volle Text im Cache (unkritische Größe). Eine
einzelne nicht lesbare/inkonsistente Datei (`OSError`/`UnicodeDecodeError`/
`yaml.YAMLError`, z. B. durch gleichzeitigen externen Schreibzugriff) erzeugt nur eine
`KompetenzFileDiagnostic` statt eines Abbruchs und bekommt keinen Cache-Eintrag --
automatischer Retry beim nächsten Laden, ohne Lock-/Two-Phase-Mechanismus.

**Lazy Body**: `parse_kompetenz_node_from_raw()` (`core/domain/kompetenzgraph_mapping.py`)
um `title_override: str | None = None` erweitert -- bei einem Cache-Treffer wird der
bereits gecachte Titel direkt übergeben, statt den (nicht gecachten) Body erneut von der
Platte zu lesen. `LoadKompetenzNodeBodyUseCase` liest den Body ausschließlich on-demand
für den gerade in der GUI ausgewählten Knoten.

**Usecases**: `LoadKompetenzGraphUseCase` (lädt + ruft danach immer
`check_kompetenz_graph_for_cycles()` -- die automatische DAG-Prüfung nach jedem Laden),
`RebuildKompetenzGraphUseCase` (invalidiert vollständig, delegiert dann an
`LoadKompetenzGraphUseCase` statt die Lade-/Diagnose-Logik zu duplizieren),
`LoadKompetenzNodeBodyUseCase`. `InvalidateRepositoryCachesUseCase` um den neuen
Repository-Port ergänzt, damit die globale "Alle Caches invalidieren"-Aktion auch den
Kompetenzgraph-Cache erfasst.

**Tests**: 22 neue Tests (`test_kompetenzgraph_repository.py`,
`test_kompetenzgraph_load_usecase.py`, `test_path_store_resolve_fachinhalte_root.py`),
u. a. Cache-Hit ohne erneuten Dateizugriff (Assertion via monkeypatchtem
`Path.read_text`), Cache-Miss bei geänderter Größe, `.sync-conflict-*` ignoriert,
kaputtes/versions-inkompatibles Cache-JSON → voller Neuaufbau, künstlich nicht lesbare
Datei → Diagnose statt Absturz + Retry beim nächsten Aufruf, Fach-Erkennung ignoriert
Ordner ohne `Bereiche/`. `test_subject_source_repository.py` unverändert grün
(Verhaltensgleichheits-Nachweis für den Path-Store-Refactor). 885/885 Tests grün.

### Added (2026-09-09) — Kompetenznetz-Graph-Popup: Domain-Modell (Meilenstein 1 von 5)

**Anlass**: Neues Popup zum Nachschlagen/Zitieren des im Vault unter `<Fachinhalte>\<Fach>\`
gepflegten, Wikilink-verlinkten Kompetenznetzes (Ober-/Teilkompetenz- und
Fort-/Voraussetzungs-Beziehungen im YAML-Frontmatter). Komplett unabhängig von der
bestehenden, flachen `Kompetenzkatalog`-JSON-Domäne (Informatik-Lektionsauswahl) --
siehe Abgrenzung in `GEPLANTE_IMPLEMENTATIONEN_KURSPLANER.md`. Dieser Eintrag deckt
ausschließlich die reine Domain-Schicht ab (kein Dateisystemzugriff, kein GUI) --
Repository/PyYAML-Anbindung folgt in Meilenstein 2.

**Neue Module** (`core/domain/kompetenzgraph_*.py`, Namenspräfix zur klaren Abgrenzung
von `kompetenzkatalog.py`):

- `kompetenzgraph_types.py`/`kompetenzgraph_node.py`: `SourceRef` (physische
  Herkunft -- Pfad/mtime/size/Fach -- ausdrücklich KEIN Bestandteil der fachlichen
  Identität einer Kompetenz, die bleibt die vault-weit eindeutige ID),
  `KcZuordnungEintrag`, `EdgeKind` (`"hierarchy"`/`"prerequisite"`/`"classification"`),
  `KompetenzNode`/`BereichNode`. `KompetenzNode` trägt bewusst keinen vollständigen
  Markdown-Body (Lazy Body folgt in Meilenstein 2), nur eine eager abgeleitete `title`.
- `kompetenzgraph_mapping.py` (+ `kompetenzgraph_kc_zuordnung_mapping.py`) /
  `kompetenzgraph_bereich_mapping.py`: reine Mapping-Funktionen von bereits per PyYAML
  geparstem Frontmatter + Body-Text auf die Domain-Objekte. Nutzen zwingend
  `wiki_links.py::extract_wiki_link_target` für jede Wikilink-Auflösung. Mehrlagige,
  pro Feld/Eintrag unterschiedliche Fehlerklassifizierung (hart: Knoten verwerfen, z. B.
  fehlendes `primarer_bereich` oder kein gültiger `kc_zuordnung`-Eintrag nach
  Bereinigung; weich: nur den betroffenen Teil verwerfen, z. B. ein ungültiger
  `kc_zuordnung`-Eintrag oder ein nicht auflösbarer Wikilink in `oberkompetenzen`).
- `kompetenzgraph_snapshot.py`/`kompetenzgraph_snapshot_builder.py`: `KompetenzGraphSnapshot`
  als unveränderliches Read-Model (`types.MappingProxyType`, keine externe Mutation
  möglich) -- fachübergreifend, kein `subject`-Feld auf Snapshot-Ebene (siehe
  Modellentscheidung im Implementierungsplan: die Vault-Invariante "ID vault-weit
  eindeutig" macht den Graphen strukturell zu einem einzigen, fachübergreifenden
  ID-Raum). `build_kompetenz_graph_snapshot()` löst ID-Kollisionen über mehrere
  Quelldateien/Fächer deterministisch auf (`DuplicateIdDiagnostic`) und erkennt
  `UnresolvedLink`s (laut Schema kein Fehler, nur Diagnose) statt sie stillschweigend
  zu ignorieren.
- `kompetenzgraph_dag.py`: iterative DFS mit weiß/grau/schwarz-Färbung
  (`find_back_edges`/`find_cycles`), getrennt für `oberkompetenzen`- und
  `voraussetzungen`-Kanten. Reines Diagnoseinstrument -- ein Zyklus führt nie dazu,
  dass der Snapshot unvollständig aufgebaut oder das Laden abgebrochen wird.
- `kompetenzgraph_view_mode.py`: Ober-/Teilkompetenz- vs. Fort-/Voraussetzung-Ansicht
  mit nicht-trivialer, gegenläufiger Richtungssemantik (`oberkompetenzen` zeigt nach
  oben, `voraussetzungen` nach unten). Drei Closure-Varianten über eine gemeinsame
  BFS-Maschine: `ancestor_closure`/`descendant_closure` (je nur eine Richtung, für den
  Fokus-Modus -- verhindert "über Eck" zu Geschwistern zu gelangen) und
  `bidirectional_closure` (beide Richtungen gemischt pro Schritt, für Kontext-Matching,
  wo genau das gewollt ist).
- `kompetenzgraph_focus.py`: Fokus-Sichtbarkeit = `ancestor_closure ∪ descendant_closure`
  ab dem fokussierten Knoten.
- `kompetenzgraph_context.py`: "Matchingtiefe" (0 = kein Kontext, Default -- bisherige
  Filterintuition bleibt erhalten; n>0 = zusätzliche Graph-Nachbarn bis n Hops über
  `bidirectional_closure`). Fachübergreifend by construction -- prüft beim Erreichen
  eines Nachbarn keinerlei Filterkriterium, ein Nachbar aus einem anderen Fach wird
  ganz normal Kontext, nie Primärtreffer.
- `kompetenzgraph_filter.py`: `KompetenzGraphFilter` mit `subjects: frozenset[str] | None`
  als echte, ODER-verknüpfte Mehrfachauswahl (nicht auf ein Fach reduziert). Explizite
  Semantik für `kc_zuordnung`-bezogene Kriterien (Jahrgang/Schulform/Bundesland/
  Niveau/Anforderung müssen gemeinsam auf demselben Zuordnungs-Eintrag erfüllt sein,
  nicht über mehrere Einträge gemischt).
- `kompetenzgraph_view.py`: `compute_kompetenz_graph_view()` als einziger Ort, an dem
  Filter → Matchingtiefe (Primär-/Kontext-Trennung) → optionaler Fokus kombiniert
  werden. Fokus kann die Filter nie umgehen -- er schränkt die bereits erlaubte Menge
  nur per Schnittmenge ein, erweitert sie nie.
- `kompetenzgraph_filter_options.py`: alle Filter-Auswahllisten dynamisch aus dem
  Snapshot abgeleitet, nie aus der (nachweislich veralteten) Kürzel-Prosa in
  `_Schema.md` und nie fachspezifisch hartkodiert.
- `kompetenzgraph_arrow_navigation.py`: reine, tkinter-freie 60°-Kegel-Nächster-Nachbar-
  Funktion für die spätere Pfeiltasten-Navigation (Winkelberechnung + deterministischer
  Distanz/Winkel/ID-Tie-Break).

**Tests**: 81 neue Tests über 12 `test_kompetenzgraph_*.py`-Dateien, u. a. Diamant-DAG-
Fälle (Mehrfach-Eltern ≠ Zyklus), das Adversarial-Filterbeispiel (zwei
`kc_zuordnung`-Einträge mit unterschiedlichem Bundesland/Jahrgang dürfen nicht
kreuzweise kombiniert matchen), Fach-Mehrfachauswahl (ODER-verknüpft), fachübergreifende
Kontext-Nachbarn, und ein zentraler Kombinationstest (`test_kompetenzgraph_view.py`),
der explizit beweist, dass ein Fokus die Filter-/Matchingtiefe-Grenze nicht umgehen
kann. Gemeinsame Fixture-Fabriken in `tests/kompetenzgraph_test_support.py` (kein
`test_`-Präfix, wird von pytest nicht eingesammelt). 862/862 Tests grün.

### Added (2026-08-30) — Stufe-Spalte in der Kursübersicht

`LessonOverviewItem` (`core/domain/models.py`) um `grade_level: int | None` erweitert, in `ListLessonsUseCase.execute()` aus `table.metadata.get("Stufe")` befuellt. Dafuer neue oeffentliche `parse_stufe()` in `yaml_registry.py` (volle 1-13-Bandbreite, anders als das UB-spezifische, auf 5-13 eingeschraenkte `parse_jahrgangsstufe`) -- `_is_valid_stufe()` (Schema-Validator) delegiert jetzt an dieselbe Funktion statt eine zweite, potenziell abweichende Pruefung zu pflegen. Der bereits bestehende Ad-hoc-Umgang mit `Stufe` in `action_controller.py` (`extend_plan_to_next_vacation`-Flow, `stufe_raw.isdigit()`/`int(stufe_raw)`) auf `parse_stufe()` umgestellt -- ein Mechanismus statt zweier.

Kursübersicht (`screen_builder.py`/`overview_controller.py`): neue Spalte "Stufe" direkt nach dem Kursnamen, leer wenn `grade_level` `None` ist.

**Tests**: `test_yaml_registry.py` um `parse_stufe`-Faelle ergaenzt. Neue `test_list_lessons_usecase.py` (bisher keine direkte Testdatei fuer diesen Usecase) mit zwei Faellen: Stufe wird uebernommen, fehlende/ungueltige Stufe bleibt `None`.

### Added (2026-08-30) — PDF-Export des Achievement-Reports

Neuer Button "Als PDF exportieren" im Achievements-Tab, exakt nach dem bestehenden `reportlab`-Renderer-Muster (`ExpectedHorizonPdfRenderer`/`TopicUnitsPdfRenderer`): `ExportAchievementsReportUseCase` (`core/usecases/export_achievements_report_usecase.py`) nimmt das bereits geladene `UbAchievementsResult` entgegen (dasselbe, das auch die Ringe zeichnet -- kein erneutes Abfragen von Stufen/Fortschritt), baut daraus per `group_achievements_by_domain()` ein `AchievementsReportDocument` und uebergibt es an `AchievementsReportPdfRenderer` (`infrastructure/export/achievements_report_pdf_renderer.py`, `SimpleDocTemplate`, eine Tabelle pro Fach: Titel/Stand/Status). Renderer enthaelt keine eigene Gruppierungs-/Sortierlogik -- stellt nur dar, was ankommt. Wie die drei bestehenden PDF-Exporte hinter `REPORTLAB_AVAILABLE` in `wiring.py` verdrahtet (`None` ohne `reportlab`, GUI zeigt dann denselben Hinweis wie bei den anderen drei Exportstellen).

**Tests**: `test_export_achievements_report_usecase.py` (Renderer-Spy, prueft Gruppierung/Sortierung/Datumformat ohne `reportlab`), `test_wiring_reportlab_guard.py` um Assertions fuer die vierte PDF-Usecase erweitert. Manuell verifiziert: echte PDF-Generierung mit echtem `reportlab` end-to-end (Datei entsteht, nicht-triviale Groesse) -- konsistent mit der bestehenden Konvention, dass die Renderer-Klassen selbst (anders als die Usecases) keine automatisierten Tests haben.

### Added (2026-08-30) — Achievements-Tab nach Fach gruppiert

`show_ub_achievements_view` iteriert jetzt ueber `group_achievements_by_domain(achievements.items)` (siehe vorheriger Log-Eintrag "Kurs statt UB-eigenem Feld") statt ueber die flache `achievements.items`-Liste: pro Fach eine eigene Ueberschrift + eigenes 4-Spalten-Grid, Kacheln innerhalb einer Gruppe nach `current/target` absteigend sortiert. Keine Gruppierungs-/Sortierlogik in der GUI selbst -- kommt vollstaendig aus der bereits vorbereiteten, Framework-unabhaengigen Abstraktion, die als naechstes auch der PDF-Export verwendet.

### Fixed (2026-08-30) — Achievement-Ring-/Icon-Rendering (unsichtbarer Fortschritt, leerer Ring bei Komplettierung, statisches Icon)

**Drei getrennte Bugs in `_draw_progress_ring()` (`action_controller.py`), gemeinsam gemeldet als "Ringe wirken nie angefangen"**:

1. **"Halbzeit"-Kategoriefarbe fast identisch mit der Track-Farbe**: `ACHIEVEMENT_COLORS_LIGHT["half"]` (`#B8BDC9`) lag nur 1-2 RGB-Einheiten neben dem Standard-`border`-Token (`#B9C0CB`, `bw_gui/_theme_data.py`) — der Fortschrittsbogen war gegen den grauen Track-Ring optisch nicht unterscheidbar. Ersetzt durch deutlich kontrastreichere Werte (`#6B7280` hell / `#9CA6B8` dunkel).
2. **Komplettierter Ring zeigt sich leer**: `canvas.create_arc(..., extent=-360, style="arc")` ist ein bekannter Tk-Sonderfall — bei exakt 360 Grad Extent wird der Bogen unsichtbar gerendert (intern als degeneriert behandelt: `start == start + extent`). `extent` wird jetzt auf maximal 359 gedeckelt.
3. **Icon-Symbol immer hellgrau**: `canvas.create_image(...)` zeichnete das PNG-Domain-Icon ohne jede Faerbe-Logik — der (bereits vorhandene, aber effektiv nie erreichte) Text-Fallback-Branch hatte zwar `is_fulfilled`-Faerbung, das Icon-Branch aber gar keine.

**Icon-Dreifarbigkeit ergaenzt** (hellgrau/schwarz/vollfarbig je Fortschrittsstatus, wie von den anderen Statustexten der Kachel bereits bekannt): dafuer musste `bw-gui` zunaechst um einen Baustein ergaenzt werden, der ein `PhotoImage` auf eine vom Aufrufer definierte Farbe (statt eines bw_gui-Kontrakttokens) einfaerben kann — `recolor_photo_domain(photo, *, light_color, dark_color)`, das `PhotoImage`-Gegenstueck zu `canvas_domain_fill`/`canvas_domain_outline`, siehe `a:/Code/bw-gui` CHANGELOG/DEVELOPMENT-Historie. Icon-Faerbung in `_draw_progress_ring`: `current == 0` → `recolor_photo_token(icon, "fg_muted")`, `0 < current < target` → `recolor_photo_token(icon, "fg_primary")`, `is_fulfilled` → `recolor_photo_domain(icon, light_color=light_c, dark_color=dark_c)` (dieselbe Kategoriefarbe wie der Fortschrittstext). Die eingefaerbte Kopie wird pro Kachel am `frame`-Widget referenziert gehalten (`frame._achievement_icon_ref`), da Tkinter `PhotoImage`s ohne aktive Python-Referenz einsammelt, auch wenn sie noch auf dem Canvas angezeigt werden.

**Manuell verifiziert** (kein automatisierter GUI-Test, konsistent mit der bestehenden Konvention — weder kursplaner noch bw-gui instanziieren in Tests echte Tk-Widgets): reales `ac_paedagogik.png` mit echtem Tk-Root durch alle drei Zustaende gefaerbt, resultierende Pixelwerte gegen die erwarteten Theme-/Kategoriefarben verglichen (`fg_muted`/`fg_primary`/neue `half`-Farbe), alle drei sichtbar unterschiedlich.

### Changed (2026-08-30) — Jahrgangsstufe fuer UB-Achievements: Kurs statt UB-eigenem Feld als Single Source of Truth

**Anlass**: Nutzer-Feedback: Paedagogik-UBs zaehlten nicht auf die Jahrgangs-Achievements, obwohl jeder Kurs seine Stufe (`Stufe`-Metadatenfeld, Pflicht bei Kursanlage) laengst kennt. Ursache: die UB-Datei trug ein eigenes, im Markierungsdialog manuell einzutippendes `Jahrgangsstufe`-Feld (optional, oft leer) — eine redundante Zweitquelle statt den bereits vorhandenen Kurswert zu nutzen. Nutzerentscheidung: das Feld wird ersatzlos entfernt, nicht nur per Default vorbefuellt.

**Ableitung statt Doppelpflege**: `QueryUbAchievementsUseCase._build_course_stufe_map()` baut, analog zu `QueryUbPlanUseCase._build_course_map()`, ein `lesson_stem -> Stufe`-Mapping ueber alle Kurstabellen unter dem Unterrichtsordner (`plan_repo.load_plan_tables()`, "Inhalt"-Spalte). Eine UB referenziert ihre Einheit bereits ueber das bestehende `Einheit`-Feld (Wiki-Link); `execute()` loest darueber live die Stufe des zugehoerigen Kurses auf (`parse_jahrgangsstufe(table.metadata.get("Stufe"))`) statt ein UB-eigenes Feld zu lesen. Kein Registry-/Cache-Mechanismus (waere ein Frische-Risiko) — die Ableitung laeuft bei jedem Oeffnen der Achievements-Ansicht neu, wie bereits bei `QueryUbPlanUseCase` etabliert.

**Eindeutigkeits-Guardrail**: Eine Einheit gehoert strukturell genau einem Kurs. `_build_course_stufe_map()` prueft das aktiv (anders als `_build_course_map()`s stillschweigendes `setdefault`/"erster gewinnt"): ist derselbe `lesson_stem` in zwei verschiedenen Kursen verlinkt, wirft die Methode `RuntimeError` mit Klartext-Diagnose, statt eine falsche Stufe zu liefern. Faengt sich im bestehenden GUI-Fehlerpfad (`show_ub_achievements_view`s generisches `except Exception` → `messagebox.showerror`).

**Feld komplett entfernt** (nicht nur Default-Vorbefuellung): `UB_YAML_KEY_JAHRGANGSSTUFE`-Konstante, das Dialogfeld in `ub_mark_dialog.py`, der `jahrgangsstufe`-Parameter durch `MarkUnitAsUbUseCase.execute()`/`UbMarkDialogResult` — alles entfernt. `parse_jahrgangsstufe`/`JAHRGANGSSTUFE_MIN`/`MAX` bleiben (wenden sich jetzt auf den Kurs-`Stufe`-Wert an, Docstring entsprechend umformuliert). Altbestand mit noch vorhandener `Jahrgangsstufe:`-Zeile laedt weiterhin fehlerfrei (`_UB_SCHEMA` prueft nur `required_keys`/`non_empty_keys`, kein geschlossenes Schluesselset) und verliert die Zeile beim naechsten Speichern automatisch, da sie nicht mehr in `_UB_ORDERED_KEYS` steht — keine Backfill-Migration noetig.

**Neue gemeinsame Praesentationsabstraktion**: `group_achievements_by_domain()` (+ `AchievementDomainGroup`) in `query_ub_achievements_usecase.py` — reine, Framework-unabhaengige Funktion, die "nach Fach gruppiert (Reihenfolge `DOMAIN_ORDER`), je Gruppe nach Erfuellungsgrad absteigend sortiert" genau einmal definiert. Vorbereitet fuer zwei Konsumenten (GUI-Fachgruppierung, PDF-Report), die beide in einem separaten Schritt darauf umgestellt werden, statt Gruppierung/Sortierung unabhaengig voneinander zu implementieren. Aendert nichts an der bestehenden Sortierung von `QueryUbAchievementsUseCase.execute()`.

**Tests**: `test_query_ub_achievements_usecase.py` komplett auf das neue Kurs-Mapping umgestellt (`_FakePlanRepo`/`_plan_repo_for()` bauen je Stufe einen synthetischen Kurs); neue Faelle: Ableitung aus dem Kurs statt UB-Feld, ein noch vorhandenes Alt-Feld auf der UB wird ignoriert (Kurs gewinnt immer), Duplicate-`lesson_stem`-Mapping wirft `RuntimeError`. `test_ub_repository.py`: neuer Migrationstest (Alt-Datei mit `Jahrgangsstufe:` laedt, verliert Feld beim Resave). `test_mark_unit_as_ub_usecase.py`: Assertion auf geschriebenes Jahrgangsstufe-Feld ersetzt durch Abwesenheits-Check. Neue Datei `test_group_achievements_by_domain.py` fuer die Gruppierungsfunktion. 684/684 Tests gruen.

### Added (2026-08-30) — Sequenzfeld-Spannzellen virtualisiert; Gap-Verdacht geprüft und widerlegt (Kursplaner Item 4, Stufe 6 — Abschluss)

**Anlass**: letzte Stufe der Viewport-Virtualisierung, laut Plan die "trickiest correctness surface" -- Sequenzziel-/Leitkompetenz-Zellen sind keine "eine Zelle pro Tag", sondern überspannen via `columnspan` mehrere Tages-Spalten gleichzeitig.

**Design-Korrektur gegenüber dem ursprünglichen Plan-Entwurf**: der dort noch vorgesehene Force-Commit über `save_sequence_field()` beim Evicten entfällt ersatzlos -- Stufe 4 hat dasselbe Prinzip für normale Zellen bereits zugunsten von `pending_cell_text` verworfen (Force-Commit beim Scrollen verletzt die harte Anforderung "Scrollen speichert nie"); dieselbe Entscheidung gilt konsequent auch für Sequenzfelder. `pending_cell_text` wird direkt mitgenutzt (Schlüssel `(field_key, first_row_index)`, eigener Namensraum ohne Kollisionsrisiko, da "Sequenzziel"/"Leitkompetenz" nie als Feld-Schlüssel normaler Zeilen vorkommen).

**Vorbereitende Extraktion** (`sequence_field_grid_renderer.py`): `SEQUENCE_FIELD_ROW_ORDER`-Konstante (einzige Quelle der Wahrheit für den bisher zweifach hart kodierten, aber deterministischen `row_idx` von Sequenzziel/Leitkompetenz) und `compute_row_index_to_grid_col()` (aus `render()` herausgezogen, jetzt von `render()` UND der neuen Reconciliation gemeinsam genutzt, garantiert identische Abbildung statt zweier potenziell divergierender Kopien) -- verifiziert verhaltensgleich (745 Tests unverändert grün vor der eigentlichen neuen Logik).

**`GridRenderer._reconcile_sequence_field_mounts()`** (neu, aufgerufen aus `_reconcile_column_mounts()`, damit nie einer der beiden Reconciliation-Pfade vergessen wird, wenn sich der andere ändert): der volle logische Span eines Sequenzlaufs (`_run_span()`, unverändert) wird mit dem in Grid-Spalten übersetzten Mount-Fenster geschnitten (`sub_span = full_span ∩ mounted_col_range`) -- **bei jedem Aufruf neu berechnet, nie fortgeschrieben**. Leerer `sub_span` → Eviction (`_evict_sequence_field_to_cold()`, spiegelt `_evict_cell_to_cold()`: ungespeicherten Text nach `pending_cell_text` retten, `destroy()`); nicht-leerer `sub_span` bei bereits existierendem Widget → nur neu `.grid()`en, falls sich `column`/`columnspan` geändert haben (kein unnötiger Tcl-Call); bei fehlendem Widget → Neu-Erzeugung, aus `pending_cell_text` vorbelegt falls vorhanden, sonst dem Domain-Wert. Sequenzfeld-Zellen tragen kein `active_editor`-Äquivalent (Fokus-/Klick-Intents sind bewusste No-ops), nichts dort zu bereinigen.

**Zwischenzeitlicher Verdacht, geprüft und widerlegt**: während der Umsetzung kam der Verdacht auf, das Verkleinern/Entfernen einer Spannzelle könnte sichtbare Lücken hinterlassen, da die ursprüngliche (statische) Leerzellen-Logik in `_render_one_row()` (für Tage, die zu KEINER Sequenz gehören) nie für dynamisches Mounten gebaut wurde. Auf Nutzerwunsch vor der Umsetzung in einer eigenen Planungsrunde genau hergeleitet: Eine Grid-Spalte wird von der statischen Leerzellen-Erzeugung nur dann ausgeschlossen, wenn sie Teil des `full_span` einer Sequenz ist. Liegt dieselbe Spalte zusätzlich im aktuellen Mount-Fenster, ist sie per Definition der Schnittmenge zwangsläufig auch in `sub_span` enthalten -- es kann keine Spalte geben, die gleichzeitig "Sequenz-Territorium", "im Fenster" und "nicht durch das Sequenz-Widget abgedeckt" ist. Spalten außerhalb des Fensters sind für keine Zeile gemountet (normale Zellen werden dort durch dieselbe Fenstergrenze ebenfalls evictet), daher entsteht dort keine Inkonsistenz zwischen Zeilen. **Kein Leerzellen-Verwaltungsmechanismus gebaut** -- hätte eine Ursache gelöst, die es nicht gibt.

**Tests** (`tests/test_grid_renderer_sequence_field_mount.py`, 16 Fälle): 13 Fälle isolierte Mechanik (Eviction, Dirty-Rettung, Respan-statt-Recreate, No-op-Guards, Remount aus Pending/Domain-Wert, voller Rundlauf) -- reine Logik-Fälle stub-basiert ohne Tk-Root, Remount-Fälle mit echtem off-screen `tk.Tk()`. Zusätzlich, auf Nutzer-Feedback hin bewusst NICHT als Nachrechnung derselben Mengenoperation, sondern am **beobachtbaren Ergebnis** (`sequence_field_widgets` + echtes `grid_info()`): ein durchgehender Szenario-Test über 7 real überlappende Fenster-Übergänge (rechts abgeschnitten, beidseitig abgeschnitten, links abgeschnitten, echte Nicht-Sequenz-Lücke zwischen zwei Läufen, ein Lauf vollständig sichtbar während der andere evictet ist, beide Läufe vollständig außerhalb, Wiedereintritt) beweist am tatsächlichen Mount-Zustand nach jedem Schritt, dass nie eine Lücke oder ein Waisen-Widget entsteht; ein Idempotenz-Test (dasselbe Fenster zweimal hintereinander: keine neuen Widgets, keine erneute `grid()`-Platzierung, Widget-Identität stabil); ein struktureller Kein-Save-Test über dieselbe volle Fenster-Folge (App-Stub ohne `save_sequence_field`/`editor_controller`, würde bei Persistenz-Berührung mit `AttributeError` crashen). Volle Suite: 761/761 (758 vorher + 3 neue Testfunktionen, die zusammen 16 statt vormals 13 Fälle in dieser Datei abdecken).

**Damit ist Kursplaner Item 4 (Viewport-Virtualisierung) vollständig abgeschlossen** -- alle sechs Stufen umgesetzt, getestet, committet.

### Added (2026-08-29) — Echte COLD-Eviction via destroy() + pending_cell_text (Kursplaner Item 4, Stufe 4)

**Anlass**: Höchste Risikostufe des gesamten Virtualisierungs-Plans -- die einzige Stufe, in der tatsächlich Widgets zerstört werden und damit Daten verloren gehen könnten, wenn die Mechanik falsch ist. Baut direkt auf Stufe 3 auf (Mount-Fenster-Logik, `_reconcile_column_mounts()` existiert bereits) und ersetzt deren `grid_remove()`-Zwischenlösung durch echtes `destroy()`.

**Design-Klarstellung gegenüber der ursprünglichen Stufen-Beschreibung**: HOT und WARM werden NICHT als zwei unterscheidbare Zustände geführt (sichtbar vs. `grid_remove()`t), sondern als EIN gemeinsames, immer `grid()`'tes Mount-Fenster. Grund: die Reconciliation läuft asynchron/gedebouncet (`HorizontalViewportSync.on_view_changed()`, 40ms, Stufe 3). Würde der Pufferbereich `grid_remove()`t, könnte eine Spalte, die durch einen kleinen Scroll neu ins Sichtfeld rückt, für die Dauer des Debounce-Fensters als leere Lücke erscheinen -- die Canvas-Sichtbarkeit hängt nur vom Scroll-Offset ab, nicht vom `grid()`/`grid_remove()`-Zustand der Zelle (Spaltenbreiten sind über `grid_columnconfigure()` unabhängig von Zellinhalt reserviert). `grid_remove()` hat ab dieser Stufe deshalb keine Rolle mehr im Mechanismus: alles innerhalb des Mount-Fensters bleibt durchgängig `grid()`'t, alles ausserhalb wird jetzt echt COLD.

**Neue, vom Widget entkoppelte Struktur** `self.pending_cell_text: dict[(field_key, day_index), str]` (`main_window.py`, analog zu den bereits bestehenden koordinatenbasierten `selected_cell`/`active_editor`). Wird ausschliesslich befüllt, wenn eine Zelle mit vom Domain-Wert abweichendem Text `destroy()`t wird (`_evict_cell_to_cold()`) -- ein reines Lesen-und-Merken, **kein I/O, kein `save_cell()`-Aufruf, keine Domain-Mutation**. Geleert wird ausschliesslich bei einem erfolgreichen echten Commit (`editor_controller.save_cell()`, jetzt an beiden `return True`-Stellen inkl. dem "Wert stimmt bereits mit Domain überein"-Frühausstieg, da dort ein veralteter Pending-Eintrag sonst nie verschwinden würde) -- niemals durch Scrollen.

**`_evict_cell_to_cold()`** prüft zusätzlich `ui_state.active_editor`: ein Nutzer kann eine Zelle fokussiert halten und trotzdem den Viewport wegscrollen (Tk-Fokus hängt nicht von Sichtbarkeit ab), und `<FocusOut>` feuert nicht zuverlässig vor `destroy()` -- der State wird deshalb hier explizit bereinigt statt sich auf das Event zu verlassen. `selected_cell` (Navigations-Markierung) wird bewusst NICHT angefasst: ihre Gültigkeit ist eine reine Domain-Frage (bereits seit Stufe 2 unabhängig von Widget-Präsenz), sie bleibt über COLD hinweg korrekt bestehen und wird beim Remount automatisch wieder korrekt gestylt.

**Remount**: `_reconcile_column_mounts()` erweitert um einen zweiten Durchlauf -- für jedes domain-sichtbare (Feld, Tag) innerhalb des Fensters ohne existierendes Widget wird eines neu erzeugt, mit `pending_cell_text` als Vorbelegung falls vorhanden, sonst dem aktuellen Domain-Wert. **Wichtige Vorab-Refaktorierung**, um das ohne Code-Duplikation zu ermöglichen: die komplette Pro-Zelle-Erzeugungslogik aus `_rebuild_grid()`s Schleife (Theming, Editierbarkeit, alle Event-Bindings, `cell_widgets`-Registrierung -- ca. 70 Zeilen) wurde in eine neue, gemeinsame Methode `_create_and_mount_cell()` extrahiert, die JETZT von beiden Pfaden (voller Rebuild UND Einzelzellen-Remount) verwendet wird -- garantiert identisches Zellen-Setup statt zweier potenziell divergierender Kopien. `self.app.day_grid_columns` (Tag → Grid-Spalte) wird dafür jetzt persistiert statt nur lokal in `_rebuild_grid()` zu existieren (analog zu `day_column_x_positions`); `row_idx` wird über das bereits bestehende `_row_index_for_field()` aufgelöst (liest die immer vollständig gemountete Feld-Label-Zeile).

**Speichergrenze jetzt real wirksam**: `cell_widgets` bleibt ab dieser Stufe tatsächlich auf das Mount-Fenster begrenzt (`R × (V + 2·B)` statt `R × Gesamtspaltenzahl`, s. Plan) -- vorher (Stufen 1-3) blieb trotz aller Vorbereitung jede domain-sichtbare Zelle im Speicher.

**Tests**: `tests/test_grid_renderer_column_mount.py` komplett neu geschrieben (11 Fälle) -- reine Eviction-Szenarien (kein Remount nötig) bleiben Stub-basiert ohne echten Tk-Root; Remount-Szenarien (echte Widget-Erzeugung über `_create_and_mount_cell()`) brauchen einen echten, off-screen positionierten Tk-Root (Kartograph-Konvention). Deckt ab: dirty Zelle wird vor Eviction gerettet, clean Zelle bekommt keinen Pending-Eintrag, `active_editor`-Bereinigung bei Treffer/Nicht-Treffer, beide No-op-Guards, bereits gemountete Zelle wird nur regridded statt neu erzeugt, Remount seedet aus `pending_cell_text` bzw. Domain-Wert, und -- strukturell erzwungen -- kein Persistenzpfad wird je berührt (App-Stub ohne `save_cell`/`editor_controller`, würde mit `AttributeError` crashen). Neue `tests/test_editor_controller_pending_text.py` (4 Fälle) für `save_cell()`s neues Clearing-Verhalten: erfolgreicher Commit löscht den Eintrag, der "unverändert"-Frühausstieg löscht einen veralteten Eintrag ebenfalls, ein fehlgeschlagener Save lässt den Eintrag bewusst bestehen, unabhängige Einträge anderer Zellen bleiben unberührt. Volle Suite: 744/744 (735 vorher + 9 neue).

### Added (2026-08-29) — HOT/WARM-Zellen-Mounting via grid()/grid_remove() (Kursplaner Item 4, Stufe 3)

**Anlass**: Erste Stufe der Virtualisierung, die tatsaechlich Laufzeitverhalten aendert (Stufen 0-2 waren rein strukturelle Vorbereitung ohne Verhaltensaenderung). Explizit auf `grid_remove()`/`grid()` beschraenkt, kein `destroy()` -- damit ist diese Stufe von vornherein frei von jedem Datenverlust-Risiko: `grid_remove()` entfernt ein Widget nur aus dem Tk-Geometrie-Manager, das Objekt (Textinhalt, Undo-Stack) bleibt vollstaendig erhalten, `grid()` ohne Argumente stellt exakt dieselbe Platzierung wieder her (natives Tk-Verhalten).

**Wichtige Zwischenerkenntnis beim Entwerfen**: der ursprünglich für diese Stufe vorgesehene `pending_cell_text`-Mechanismus (ungespeicherten Zellentext unabhaengig vom Widget zwischenspeichern) wurde bewusst auf die naechste Stufe verschoben. Sein einziger Zweck ist, Text vor einem `destroy()` zu retten -- bei reinem `grid_remove()` bleibt das Widget-Objekt aber vollstaendig am Leben, es gibt nichts zu retten und keinen Remount-Codepfad, der ihn lesen würde. Ihn hier schon zu bauen hätte ungenutzten, nicht sinnvoll testbaren Code bedeutet; er entsteht jetzt zusammen mit der `destroy()`-Stufe, wo er eine echte Aufgabe hat und gegen ein reales Szenario getestet werden kann, statt gegen ein künstlich simuliertes.

**Neu**: `GridRenderer._reconcile_column_mounts()` -- iteriert `cell_widgets`, ruft `grid()` fuer Zellen innerhalb des aktuellen Mount-Fensters (`viewport_sync_h.mounted_day_index_range()`), `grid_remove()` fuer alle anderen. `grid()`/`grid_remove()` sind idempotent, deshalb bewusst ohne zusaetzliche Zustands-Buchfuehrung -- ein voller Durchlauf pro Aufruf. Nur `cell_widgets` betroffen, Header (immer vollstaendig gemountet) und `sequence_field_widgets` (bewusst isolierte, spaetere Stufe) bleiben unangetastet. Guards: No-op waehrend eines laufenden Rebuilds, No-op wenn kein Mount-Fenster berechenbar ist (Grid noch nicht layoutet).

**Anbindung**: `HorizontalViewportSync.on_view_changed()` (Stufe 1) plant jetzt zusaetzlich zur bereits synchronen Scrollbar-/Header-Synchronisation einen gedebouncten Aufruf von `_reconcile_column_mounts()` (40ms, exakt nach dem Muster von `GridRenderer._schedule_zoom_rebuild()`) -- ein schneller Drag-Scroll erzeugt viele `on_view_changed()`-Ticks pro Sekunde, ohne Debounce wuerde jeder Tick synchron ueber die gesamte `cell_widgets`-Map laufen. `_rebuild_grid()` ruft die Reconciliation zusaetzlich einmal synchron am Ende auf (nach `_on_grid_inner_configure()`, damit `bbox()`/Scrollregion bereits aktuelle Geometrie hat) -- sonst blieben nach einem frischen Rebuild alle Spalten sichtbar, bis der naechste Scroll-Event feuert.

**Harte Anforderung strukturell erzwungen, nicht nur behauptet**: `_reconcile_column_mounts()` beruehrt weder `active_editor` noch Fokus noch `save_cell()` -- der neue Test-Stub in `tests/test_grid_renderer_column_mount.py` enthaelt bewusst KEIN `save_cell`/`editor_controller`-Attribut; ein versehentlicher Save-Aufruf wuerde dort mit `AttributeError` crashen statt still zu bestehen.

**Tests**: `tests/test_grid_renderer_column_mount.py` (6 Faelle, neu, isoliert per `object.__new__(GridRenderer)`, Stub-Stil nach `test_toolbar_geometry_guard.py`) -- Zellen innerhalb/ausserhalb des Fensters, Widget-Identitaet bleibt ueber die Reconciliation stabil (kein Destroy/Recreate), beide No-op-Guards, der strukturell erzwungene "kein Save"-Test. `tests/test_horizontal_viewport_sync.py` um 3 Faelle erweitert (Debounce-Mechanik: Reconciliation wird geplant, nicht synchron ausgefuehrt; schnelle Ticks kollabieren zu einem Timer; der geplante Callback ruft tatsaechlich den `GridRenderer` auf). Volle Suite: 735/735 (726 vorher + 9 neue).

### Changed (2026-08-29) — Dreiwertige `_grid_structure_matches_state()` (Kursplaner Item 4, Stufe 2)

**Anlass**: Zweite, letzte noch verhaltensgleiche Stufe vor dem eigentlichen Mount/Unmount-Risiko (Stufe 3+). `_grid_structure_matches_state()` prüfte bisher binär "domain-sichtbar == hat Widget" für JEDE (Feld, Tag)-Kombination und löste bei jeder Abweichung einen vollen `_rebuild_grid()` aus. Nach der geplanten Virtualisierung wird "domain-sichtbar, aber ausserhalb des Mount-Fensters kein Widget" ein routinemaessiger, korrekter Zustand -- die alte Prüfung wuerde das faelschlich als strukturellen Fehler werten und bei jedem Scroll einen unnoetigen Voll-Rebuild ausloesen, genau das Gegenteil dessen, was Virtualisierung erreichen soll.

**Fix**: die Prüfung bleibt fuer "nicht mehr sichtbar, aber Widget vorhanden" (verwaistes Widget) unveraendert strikt -- das ist immer ein Fehler, unabhaengig vom Mount-Fenster. Fuer "sichtbar, aber kein Widget" gilt das nur noch als Fehler, wenn die Zelle INNERHALB des aktuellen Mount-Fensters liegt (`self.app.viewport_sync_h.mounted_day_index_range()`, aus Stufe 1); ausserhalb des Fensters ist das jetzt erlaubt. Degradiert defensiv auf die alte volle Pruefung, wenn `viewport_sync_h` fehlt oder `mounted_day_index_range()` `None` liefert (Grid noch nicht layoutet) -- damit bleiben leichtgewichtige Test-Stubs ohne echten `HorizontalViewportSync` unveraendert funktionsfaehig. **Ist eine strikte Lockerung, keine Verhaltensaenderung**: alles, was die alte Gleichheitspruefung erfuellte, erfuellt auch die neue -- solange kein echtes Mount/Unmount existiert (vor Stufe 3), bleibt `cell_widgets` fuer jede domain-sichtbare Zelle ohnehin vollstaendig befuellt, das Mount-Fenster wirkt sich also praktisch noch nicht aus.

**Tests**: `tests/test_grid_structure_matches_state.py` (7 Faelle, neu, isoliert per `object.__new__(GridRenderer)`) -- deckt beide Richtungen ab (verwaistes Widget bleibt immer ein Fehler; fehlendes Widget ist nur innerhalb des Fensters ein Fehler, ausserhalb nicht mehr -- der eigentliche Verhaltensunterschied), plus die Fallback-Pfade (kein `viewport_sync_h`, `mounted_day_index_range()` liefert `None`) und die unveraenderten Sanity-Checks (Header-Anzahl, Row-Label-Liste). Bestehende Item-2-Fast-Path-Guard-Tests bleiben unveraendert gruen (Abnahmekriterium laut Plan). Volle Suite: 726/726 (719 vorher + 7 neue).

### Added (2026-08-29) — Zentrale horizontale Viewport-Synchronisation: `HorizontalViewportSync` (Kursplaner Item 4, Stufe 1)

**Anlass**: Erste Stufe der geplanten Viewport-Virtualisierung (Kursplaner Item 4, bedingte Folgearbeit) -- reine, verhaltensgleiche Zentralisierung ohne jedes Mount/Unmount-Risiko, als risikoarmer erster Schritt. Anders als die vertikale Achse (`GridViewportSync`, bereits durch `tests/test_vertical_scroll_architecture_guard.py` erzwungen zentralisiert) war die horizontale Achse auf DREI unabhaengige Stellen verstreut: `grid_renderer.py::_on_horizontal_scroll()`, ein inline-Closure `_on_grid_xscroll` in `screen_builder.py`, und `selection_controller.py::ensure_column_visible()`s direkter `xview_moveto()`-Aufruf. Beim Schreiben des neuen Guard-Tests (s.u.) kamen zwei WEITERE, vom vorherigen Audit nicht erfasste direkte Zugriffe zum Vorschein: ein `grid_canvas.xview_moveto(...)` in `overview_controller.py::_scroll_to_next_unit()` und ein `grid_canvas.xview()`-Lesezugriff in `ensure_column_visible()` selbst -- genau der Fall, fuer den ein automatisierter Guard-Test gebaut wird, statt sich auf eine manuelle Bestandsaufnahme zu verlassen.

**Neue Klasse `HorizontalViewportSync`** (`grid_viewport_sync.py`, gleiche Datei wie `GridViewportSync` -- der bestehende Guard-Test-Allowlist-Mechanismus ist auf Dateiname geschlüsselt, deckt eine zweite Klasse in derselben Datei also automatisch mit ab): `xview()`/`xview_scroll()`/`xview_moveto()`/`xview_range()` nach exaktem Vorbild von `GridViewportSync`s vertikalen Pendants. `on_view_changed(first, last)` ersetzt den bisherigen `_on_grid_xscroll`-Closure als `xscrollcommand` des Grid-Canvas (Tk ruft das bei jeder horizontalen Positionsaenderung auf, unabhaengig von der Quelle) -- dafuer wird der bisher rein lokale `x_scroll`-Scrollbar jetzt als `self.app.x_scroll` gehalten, analog zu den bereits als App-Attribute gehaltenen Canvases.

**`visible_day_index_range()`/`mount_window()`/`mounted_day_index_range()`**: reine, bereits jetzt isoliert testbare Funktionen fuer die eigentliche Virtualisierung (Stufe 3+) -- berechnen die sichtbaren bzw. zu mountenden Tage-Indizes aus `xview_range()` + `day_column_x_positions` + `day_column_width`, dieselbe Pixel-Quelle, die `ensure_column_visible()` bereits nutzt. **Bewusst schon jetzt gebaut, aber noch ungenutzt** (kein Aufrufer verlangt aktuell ein Mount-Fenster) -- der Plan sieht das ausdruecklich so vor, da diese pure Logik unabhaengig vom riskanteren Mount/Unmount-Mechanismus entwickelt und getestet werden kann. `buffer_columns=3` (HOT+WARM-Puffer) ist der im Plan festgelegte Standardwert.

**Neuer Architektur-Guard** `tests/test_horizontal_scroll_architecture_guard.py`, exaktes Gegenstueck zu `test_vertical_scroll_architecture_guard.py` (grept `adapters/gui/*.py` nach direkten `grid_canvas.xview*`/`header_canvas.xview*`-Aufrufen außerhalb von `grid_viewport_sync.py`). Deckte sofort die zwei oben genannten, nicht migrierten Altstellen auf (`overview_controller.py`, `selection_controller.py`) -- beide auf `self.app.viewport_sync_h` umgestellt.

**Tests**: `tests/test_horizontal_viewport_sync.py` (11 Faelle, neu, Stub-Stil wie `test_grid_viewport_sync.py`) -- deckt `xview`/`xview_scroll`/`xview_moveto`(inkl. Clamping)/`xview_range`/`on_view_changed` sowie `visible_day_index_range()`/`mount_window()`/`mounted_day_index_range()` inkl. Rand- und Pufferklemmung ab. Bestehende Tests (`test_selection_controller.py`, `test_row_filter_navigation.py`) um `_HorizontalViewportSyncStub`/`viewport_sync_h` ergaenzt, da `ensure_column_visible()` jetzt darueber statt direkt ueber `grid_canvas` laeuft. Volle Suite: 719/719 gruen (708 vorher + 11 neue).

### Changed (2026-08-29) — Architektur-Audit: `cell_widgets`-Zugriffe von Widget-Praesenz auf Domain-Fragen umgestellt (Kursplaner Item 4 Vorarbeit)

**Anlass**: Vorarbeit fuer die geplante Viewport-Virtualisierung (Item 4, bedingte Folgearbeit). Bevor irgendein Mount/Unmount-Mechanismus gebaut wird, muss `cell_widgets` von "immer vollstaendig" auf "kann legitim eine Teilmenge sein" umgestellt werden koennen, ohne bestehenden Code zu brechen. Ein systematischer Read-Only-Audit (Explore-Agent) aller Lese-/Membership-Zugriffe auf `cell_widgets`/`sequence_field_widgets` (21 Stellen ueber 4 Dateien) hat diese in drei Kategorien eingeteilt: *must-exist* (braucht spaeter echtes Mount-vor-Zugriff, z.B. `ensure_row_visible()`s Abhaengigkeit von live Widget-Geometrie -- bewusst NICHT Teil dieser Aenderung, da die dafuer noetige Layout-Infrastruktur noch nicht existiert), *may-be-absent* (bereits sicher, kein Handlungsbedarf), und *architecture-smell* (Widget-Praesenz wird als Proxy fuer eine eigentliche Domain-Frage missbraucht -- "ist dieses Feld fuer diesen Tag ueberhaupt relevant", "ist das Grid ueberhaupt aufgebaut" -- obwohl die richtige Antwort direkt verfuegbar waere). Nur die zweite Kategorie wurde jetzt behoben: sie ist unabhaengig von noch fehlender Virtualisierungs-Infrastruktur korrekt fixbar und reduziert das Risiko, dass diese Stellen beim spaeteren Bau der Virtualisierung sofort beim ersten Scroll falsch reagieren (unnoetige Voll-Rebuilds, faelschlich geloeschte Selektion).

**Fixes** (7 von 8 gefundenen architecture-smell-Stellen; die achte, `_grid_structure_matches_state()`, bleibt bewusst unveraendert -- ihre korrekte dreiwertige Fassung braucht die Mount-Fenster-Infrastruktur aus der eigentlichen Virtualisierungsarbeit, ein Fix jetzt waere entweder wirkungslos oder verfrueht):

- `ui_intent_controller.py::_copy_selected_cell_to_clipboard()`: liest jetzt `self.app._field_value(day, field_key)` (Domain-Wert) statt `cell_widget.get("1.0", "end-1c")` (Widget-Text). Kopieren ist nur auf `SELECTION_LEVEL_CELL` erreichbar (nie waehrend eines laufenden Edits, s. `intent_clipboard_shortcut`s Level-Gating), beide Werte sind an dieser Stelle also ohnehin identisch -- verifiziert durch Nachlesen von `update_cell()` (`grid_renderer.py`), das exakt denselben `_field_value()`-Aufruf als alleinige Quelle fuer den Widget-Inhalt verwendet. Der sauberste Fix im ganzen Audit: eliminiert die must-exist-Abhaengigkeit komplett, statt sie nur zu verschieben.
- `ui_intent_controller.py::_ensure_selected_cell_visible_after_layout_change()`: prueft jetzt `grid_renderer._field_is_visible_for_day(field_key, day)` statt `(field_key, day_index) not in cell_widgets`. Die alte Pruefung war selbstwidersprechend -- ihr einziger Zweck ist, eine Zelle nach einem Layout-Wechsel per `ensure_*_visible()` in den Sichtbereich zu scrollen, aber der Guard brach genau dann ab, wenn die Zelle (weil gerade ausserhalb des Sichtbereichs) noch kein Widget hatte.
- `grid_renderer.py::_rebuild_grid()`: die Selektions-Loeschung nach einem Rebuild (Modus-/Filterwechsel kann die zuvor selektierte Zelle ungueltig machen) in eine eigene, isoliert testbare Methode `_clear_selection_if_selected_cell_no_longer_visible()` extrahiert, die ebenfalls `_field_is_visible_for_day()` statt `cell_widgets`-Membership prueft (nach dem Vorbild von `_grow_row_minsize_for_cell()`, das denselben Isolations-Testmuster bereits fuer Item 2 etabliert hat).
- `grid_renderer.py::refresh_grid_content()`, `selection_controller.py::_restyle_headers_for_selection_change()`/`clear_selected_cell()`/`set_selected_cell()`: alle vier hatten einen "ist das Grid ueberhaupt aufgebaut"-Bootstrap-Guard, der `cell_widgets`-Wahrheitswert statt `header_labels`-Wahrheitswert prüfte -- obwohl `header_labels` (ein Eintrag pro Tag, unabhaengig von Feld-Sichtbarkeit/-Filtern) das tatsaechlich stabile Signal dafuer ist. Mit restriktiven Zeilenfiltern kann `cell_widgets` legitim leer sein, obwohl das Grid korrekt aufgebaut ist (alter Bug, durch den Fix nebenbei behoben: `refresh_grid_content()` haette in diesem Fall bei jedem Aufruf unnoetig neu gebaut). Die inneren Einzel-Widget-Lookups (bereits defensiv None-geprueft) bleiben unveraendert -- das ist die separate, hier bewusst nicht angefasste must-exist-Frage "existiert das Widget fuer GENAU diese Zelle gerade".

**Tests**: `tests/test_grid_renderer_selection_visibility.py` (5 Faelle, neu, isoliert per `object.__new__(GridRenderer)` ohne echten Tk-Root). `tests/test_selection_controller_column_fast_path.py`: bestehender Test `test_column_selection_falls_back_to_full_refresh_when_grid_not_built` umgestellt auf `header_labels={}` als "nicht aufgebaut"-Simulation (vorher `cell_widgets={}`, was nach dem Fix nicht mehr "nicht aufgebaut" bedeutet); neuer Test `test_column_selection_takes_fast_path_even_when_cell_widgets_empty` beweist explizit die Verhaltensaenderung: bei leerem `cell_widgets`, aber vorhandenen Headern, bleibt der Fast Path aktiv statt auf den vollen Sweep zurueckzufallen. `tests/test_main_window_intents.py`: vier Tests (`test_shortcut_copy_in_cell_selection_copies_selected_cell_content`, `test_shortcut_cut_in_cell_selection_copies_and_clears_selected_cell`, `test_ctrl_down_expands_selected_row_in_cell_mode`, `test_ctrl_up_collapses_selected_row_in_cell_mode`) von `cell_widgets`-Stubs auf `day_columns`/`_field_value`- bzw. `grid_renderer`-Stubs umgestellt. Volle Suite: 707/707 gruen (701 vorher + 6 neue).

### Changed (2026-08-29) — Performance: `DayColumn.stundentyp`/`is_valid_unterricht_file` gecacht (Kursplaner Item 3)

**Anlass**: Fortsetzung der Performance-Analyse. `is_valid_unterricht_file()` (Datei-Existenzcheck) und `stundentyp()` (liest `Path.exists()` transitiv ueber `is_valid_unterricht_file()`, dann `infer_stundentyp(self.yaml)`) wurden pro Grid-Zelle mehrfach unabhaengig neu berechnet: `stundentyp()` selbst ruft `is_valid_unterricht_file()` auf, UND `is_lzk()`/`is_hospitation()`/`is_unterricht()` rufen alle wiederum `stundentyp()` auf — bis zu vier Neuberechnungen derselben beiden Werte fuer dieselbe Zelle.

**Vor der Umsetzung verifiziert statt nur angenommen** (Nutzervorgabe): `DayColumn` ist laut eigenem Klassendocstring ein unveraenderlicher Daten-Snapshot, der bei jeder Aenderung neu gebaut wird — aber das allein reicht nicht, wenn irgendein Code `self.yaml`/`self.link` nach der Konstruktion in-place mutieren wuerde (frozen dataclasses verhindern nur das Neuzuweisen des Feldes selbst, nicht das Mutieren eines darin referenzierten mutablen Dicts). Repoweiter Grep nach `.yaml[...] = `/`.yaml.update(` und allen Stellen, die `day.yaml`/`lesson_yaml`/`yaml_data` als Alias binden: ausschliesslich Lesezugriffe gefunden, keine einzige In-Place-Mutation eines bestehenden `DayColumn`. Die Invariante haelt also tatsaechlich im Code, nicht nur in der Dokumentation.

**Fix**: `is_valid_unterricht_file`/`stundentyp` von parameterlosen Methoden auf `functools.cached_property` umgestellt (funktioniert nachweislich mit `@dataclass(frozen=True)` ohne `slots=True`, da `cached_property` direkt in `instance.__dict__` schreibt statt ueber `__setattr__` — kurz mit einem isolierten Testskript verifiziert, nicht nur als bekanntes Python-Verhalten angenommen). Da beides jetzt Attribute statt Methoden sind, mussten alle zehn echten Aufrufstellen im Code (`day.stundentyp()` -> `day.stundentyp`, `day.is_valid_unterricht_file()` -> `day.is_valid_unterricht_file`) angepasst werden — verteilt ueber `topic_sequence_runs.py`, `daily_course_log_usecase.py`, `export_expected_horizon_usecase.py`, `grid_cell_policy_usecase.py`, `lesson_context_controller.py` sowie zwei interne Aufrufe in `day_column.py` selbst. Ein vergessener Aufrufer waere sofort und laut mit einem `TypeError: '...' object is not callable` aufgefallen, nicht still falsch gelaufen — alle 701 Tests bleiben nach der Anpassung gruen, kein stiller Fehlschlag.

**Tests**: `tests/test_day_column_cached_properties.py` (3 Faelle, neu) — zaehlt Aufrufe der zugrunde liegenden freien Funktionen (`is_valid_unterricht_link`, `infer_stundentyp`) statt nur den zurueckgegebenen Wert zu vergleichen (das wuerde auch bei versehentlich unGecachten Properties gelten): mehrfacher Zugriff auf dieselbe Instanz berechnet nur einmal, `is_lzk()`/`is_hospitation()`/`is_unterricht()` teilen sich einen einzigen `stundentyp`-Cache-Treffer, und der Cache ist Instanzzustand (zwei verschiedene `DayColumn`-Objekte cachen unabhaengig, kein Cross-Talk ueber ein Modul-Global).

### Changed (2026-08-29) — Performance: "partielle" Grid-Updates wirklich partiell (Kursplaner Item 2)

**Anlass**: Fortsetzung der App-uebergreifenden Performance-Analyse. `grid_renderer.update_column(day_index)` hiess so, war aber trotz Namen ein voller Grid-Sweep: es rief fuer jedes Feld `update_row_style(field_key)` auf, das seinerseits ueber ALLE Tage loopt (`for day_index in range(len(self.app.day_columns))`), sowie `_refresh_header_styles()` (alle Header). Spalten-Navigation (`toggle_column_selection()`/`set_single_column_selection()` in `selection_controller.py`) rief unbedingt denselben vollen Header-Sweep plus `_refresh_grid_content()` (kompletter Grid-Sweep) auf — obwohl fuer den Zell-Selektions-Fast-Path in `set_selected_cell()` bereits ein echtes Vorbild existierte (`_apply_single_header_style()`, dort bereits fuer genau diesen Zweck gebaut, hier bisher ungenutzt).

**Fix, drei Stellen, alle nach demselben bereits etablierten Fast-Path-Muster**:
1. `update_column()` (`grid_renderer.py`) patcht jetzt nur noch die Zellen der einen betroffenen Spalte (`update_cell(..., sync_row_style=False)`, derselbe Baustein, den `update_row_style()` intern nutzt) und nur deren Header (`_apply_single_header_style()`). Neue `_grow_row_minsize_for_cell()`: vergroessert die Zeilenhoehe bei Bedarf, verkleinert sie aber bewusst NICHT (das muesste alle Zellen der Zeile neu vermessen — genau die vermiedenen Kosten). Eine Zeile, die kurzzeitig hoeher bleibt als fuer diese eine Zelle noetig, ist rein kosmetisch und heilt beim naechsten vollen `refresh_grid_content()` selbst aus.
2. `toggle_column_selection()`/`set_single_column_selection()` (`selection_controller.py`) restylen jetzt nur die Header, deren Selektionszugehoerigkeit sich tatsaechlich geaendert hat (`_restyle_headers_for_selection_change()`, neue kleine Hilfsmethode), und rufen `_refresh_grid_content()` gar nicht mehr auf — verifiziert im Code, dass Zell-Styling (`_border_thickness()`/`_apply_cell_selection_style()`) nirgends von `selected_day_indices` abhaengt, nur Header-Styling tut das.
3. `clear_selected_cell()` (`selection_controller.py`) restylt jetzt nur das Widget der zuvor selektierten Zelle statt den ganzen Grid-Inhalt neu zu zeichnen — analog zum bestehenden Fast Path in `set_selected_cell()`.

Alle drei fallen auf den vollen Sweep zurueck, solange das Grid noch nicht aufgebaut ist oder gerade neu aufgebaut wird (`cell_widgets` leer bzw. `_is_rebuilding_grid`) — derselbe Guard wie beim bereits bestehenden Fast Path.

**Tests**: `tests/test_selection_controller_column_fast_path.py` (7 Faelle: nur betroffene Header werden gestylt, alte UND neue Spalte bei Wechsel, Toggle an/aus, `clear_selected_cell()` trifft nur die vorherige Zelle, No-Op wenn nichts selektiert war, Fallback bei leerem `cell_widgets`/laufendem Rebuild), `tests/test_grid_renderer_column_fast_path.py` (3 Faelle fuer `_grow_row_minsize_for_cell()`: vergroessert bei Bedarf, verkleinert bewusst nicht, No-Op fuer unbekanntes Feld). Alle 698 Tests gruen.

### Changed (2026-08-29) — Performance: Einzelzeilen-Patching statt Voll-Reload bei jeder Zellenbearbeitung (Kursplaner Item 1)

**Anlass**: App-uebergreifende Performance-Analyse, Nutzerbeschwerde "manchmal viel zu langsam". `editor_controller.save_cell()`/`handle_editor_focus_in()` riefen nach jedem einzelnen Zellen-Edit `_collect_day_columns()` auf, das `LoadPlanDetailUseCase.build_day_columns()` fuer die **gesamte** Planungstabelle neu ausfuehrte: fuer jede verlinkte Zeile die YAML-Datei erneut lesen und parsen, unabhaengig davon, welche einzelne Zeile tatsaechlich bearbeitet wurde. Bei einem ueber ein Schuljahr gewachsenen Plan mit Dutzenden bis ~100 verlinkten Dateien las damit ein einzelner Tastendruck-Commit den gesamten Kurs neu ein.

**Konzeptionelle Entscheidung (Nutzervorgabe)**: nicht nur einen Cache um den bestehenden Voll-Reload legen (das behandelt das Symptom), sondern die eigentliche Ursache beheben — eine Zellbearbeitung soll den Plan gar nicht erst vollstaendig rekonstruieren.

**Primärfix — Einzelzeilen-Patch** (`core/usecases/load_plan_detail_usecase.py`): `build_day_columns()` in einen gemeinsamen Zeilen-Konstruktionshelfer (`_build_one_day_column()`) plus duennen Aufrufer aufgeteilt. Neue `build_day_columns_incremental(table, previous_day_columns, changed_row_indices)`: unveraenderte Zeilen bekommen ihr bisheriges `DayColumn`-Objekt zurueck (sicher wiederverwendbar — `DayColumn` ist laut eigenem Klassendocstring ohnehin ein unveraenderlicher, bei jeder Aenderung frisch gebauter Snapshot, Invariante vor der Umsetzung im Code verifiziert statt nur angenommen), nur tatsaechlich geaenderte Zeilen werden ueber denselben Helfer neu von der Platte gelesen. Faellt auf einen vollstaendigen Rebuild zurueck, sobald eine Sicherheitsannahme nicht zutrifft (kein vorheriger Stand, andere Zeilenanzahl, geaenderte Lerngruppe/Rhythmus) — lieber einmal zu viel lesen als eine strukturelle Aenderung uebersehen. Behandelt den Randfall "mehrere Zeilen verlinken dieselbe Datei" (von `FileSystemLessonRepository.load_lessons_for_rows()` an anderer Stelle bereits antizipiert): jede Zeile, deren aufgeloester Link-Pfad mit dem alten ODER neuen Link-Pfad einer geaenderten Zeile uebereinstimmt, wird ebenfalls neu gebaut. Eine leere `changed_row_indices`-Menge gibt den kompletten vorherigen Bestand unveraendert zurueck (kein Rebuild, kein Festplattenzugriff) statt unnoetig auf einen Voll-Rebuild zurueckzufallen.

**Ergaenzung — Datei-signaturbasierter YAML-Cache** (`infrastructure/repositories/lesson_repository.py::FileSystemLessonRepository`, Singleton fuer die App-Laufzeit, Cache daher Instanzzustand statt Modul-Global): fuer Faelle, die trotz Punkt 1 einen vollstaendigen Neu-Einlesevorgang brauchen (initiales Laden eines Plans, Kurswechsel). Nutzt dieselbe `(mtime_ns, size)`-Signatur, die bereits fuer die Plan-Datei selbst existierte (`PlanTableData.source_mtime_ns`/`source_size`, `save_plan_table()`) — dafuer in eine geteilte `infrastructure/repositories/file_signature.py` extrahiert statt eine zweite, potenziell abweichende Variante zu erfinden. Auf Nutzervorgabe bewusst mehr als nur `mtime` (manche Sync-Tools aktualisieren `mtime` nicht immer zuverlaessig): zusaetzlich abweichende Dateigroesse erkennt zumindest die haeufigste Aenderungsklasse auch dann. Der Cache ist ausschliesslich eine Optimierung, nie Quelle der Wahrheit — `save_lesson_yaml()`/`set_lesson_markdown_sections()` verwerfen ihren Cache-Eintrag explizit statt sich auf die Signaturpruefung allein zu verlassen. GRENZE: der (aktuell im Editor-Zell-Flow nicht erreichbare) Rename-Pfad in `RenameLinkedFileForRowUseCase` invalidiert den Cache-Eintrag des *alten* Pfads nicht explizit — praktisch folgenlos, da der Pfad danach nicht mehr existiert und wegen der zufaelligen Dateinamens-Vergabe kaum je erneut belegt wird.

**Verkabelung**: `OverviewController.collect_day_columns()`/`MainWindow._collect_day_columns()` bekommen einen neuen optionalen `changed_row_indices`-Parameter; nur die beiden Einzelzell-Edit-Aufrufer in `editor_controller.py` (`save_cell()`, `handle_editor_focus_in()`) uebergeben ihn (`{day_index}`). Alle anderen sieben Aufrufer (Spaltentausch, Lesson-Konvertierung, Sequenzfeld-Edits, Aktions-Controller, UI-Intent-Controller) bleiben unveraendert beim vollstaendigen Rebuild — dort koennen mehrere/unbekannte Zeilen betroffen sein.

**Bewusst nicht angefasst**: `_project_visible_day_columns()` (Sichtbarkeits-Projektion) und `_sync_topic_sequence_plans()` laufen weiterhin bei jedem Aufruf auf der vollen (jetzt aber guenstig gebauten) Liste — reine In-Memory-Listenoperationen, nicht der Engpass.

**Tests**: `tests/test_load_plan_detail_usecase_incremental.py` (7 Faelle: Korrektheitsgleichheit mit Voll-Rebuild, Objekt-Identitaet fuer unveraenderte Zeilen, leere Aenderungsmenge, kein vorheriger Stand, Fallback bei Zeilenzahl-/Lerngruppen-Aenderung, geteilte Link-Datei ueber zwei Zeilen), `tests/test_lesson_repository_yaml_cache.py` (4 Faelle, darunter der vom Nutzer als Pflicht vorgegebene Test: Datei extern mit einem anderen Programm veraendern, waehrend Kursplaner offen ist — muss beim naechsten Lesevorgang sichtbar werden, unveraenderte Dateien bleiben weiterhin aus dem Cache bedient). Alle 688 Tests gruen.

**Nachtraegliche Korrektur beim Benchmarken**: der neue `tools/benchmarks/day_columns_incremental_benchmark.py` zeigte zunaechst nur x1.1–x1.3 zusaetzlichen Gewinn des Einzelzeilen-Patches gegenueber dem Cache allein — der geteilte-Datei-Sicherheitscheck rief fuer JEDE unveraenderte Zeile `resolve_row_link_path()` (Dateisystemzugriff: `Path.resolve()` + `exists()`/`is_file()`, mit Verzeichnis-Fallback-Scan) erneut auf, wodurch der Patch selbst wieder O(Zeilen) teure Aufrufe machte statt O(1). Behoben: der Vergleich nutzt jetzt `previous_day_columns[row_index].link` (bereits aufgeloest, reiner In-Memory-Zugriff) statt erneut aufzuloesen — korrekt, weil eine nicht in `changed_row_indices` enthaltene Zeile ihre Inhalt-Zelle per Definition nicht angefasst hat, ihr Link sich also seit dem Bau von `previous_day_columns` nicht geaendert haben kann (externe Aenderungen an nicht betroffenen Dateien bleiben weiterhin explizit ausserhalb des Scopes, dieselbe Grenze wie beim mtime-Cache). Nach der Korrektur (300 Zeilen, 15 simulierte Edits): Cache allein x1.5, Einzelzeilen-Patch zusaetzlich x44.1, gesamt x64.1 gegenueber dem Zustand vor Item 1 — bei 100 Zeilen x30.6 gesamt. Die wachsende Speedup-Zahl mit der Zeilenanzahl bestaetigt die erwartete O(Zeilen)-zu-O(1)-Verbesserung; alle 7 Korrektheitstests bleiben nach der Aenderung gruen.

### Changed (2026-08-29) — Performance: Sequenzdatei-Sync schreibt nur noch bei echter Aenderung

**Anlass**: App-uebergreifende Performance-Analyse (Kartograph/Kursplaner/Blattwerk, siehe Plan `f-hre-eine-analyse-durch-polished-journal.md`) — Nutzerbeschwerde "Zellen-Navigation/-Bearbeitung manchmal viel zu langsam". Beim Einstieg in den geplanten Kursplaner-Item-1-Fix (Einzelzeilen-Patching statt Voll-Reload bei jedem Zellen-Edit) ein eigenstaendiger, zusaetzlicher Fund: `SyncTopicSequencePlansUseCase.execute()` laeuft nach *jedem* `collect_day_columns()`-Aufruf, also nach jedem einzelnen Zellen-Edit irgendwo im Plan — fuer *jede* erkannte Themen-Sequenz (2+ benachbarte Einheiten mit gleichem Oberthema) rief das bisher unconditional `replace_trailing_table()` auf: Datei lesen, Export-Tabelle neu rendern, **immer** zurueckschreiben, danach nochmal lesen (`read_goal_and_focus_competency`). Bei z. B. 15 ueber ein Schuljahr erkannten Sequenzen also potenziell ~45 Datei-Operationen pro Edit, unabhaengig davon, ob der Edit die jeweilige Sequenz ueberhaupt betrifft.

**Fix**: `FileSystemSequencePlanRepository.replace_trailing_table()` (`infrastructure/repositories/sequence_plan_repository.py`) berechnet den neuen Dateiinhalt jetzt vor dem Schreiben und vergleicht ihn mit dem bereits eingelesenen Originaltext — bei Uebereinstimmung wird `atomic_write_text()` gar nicht erst aufgerufen. Minimal-invasiv: keine Verhaltensaenderung am Enddateizustand, nur ein uebersprungener No-Op-Schreibvorgang. `read_goal_and_focus_competency()`s separater Lesevorgang direkt danach sowie `_prune_stale_sequence_documents()`s Verzeichnis-Scan bleiben bewusst unveraendert (reine Lesevorgaenge, deutlich guenstiger als die vermiedenen Schreibvorgaenge; nicht im Rahmen dieses Fixes angefasst).

**Tests**: `tests/test_sequence_plan_repository.py::test_replace_trailing_table_skips_write_when_content_unchanged` (neu) — zweiter Aufruf mit identischem Tabelleninhalt laesst `mtime_ns` der Datei unveraendert, ein dritter Aufruf mit tatsaechlich geaendertem Inhalt schreibt weiterhin. Alle 677 Tests gruen.

### Changed (2026-08-28) — Achievement-Vorgaben in einem gemeinsamen JSON zusammengefuehrt

**Anlass**: Nutzer-Feedback nach der vorherigen Jahrgangsstufen-Achievement-Session — die neu gebaute `grade_requirements.json` deckte nur die Jahrgangsstufen-Gruppen ab, waehrend die *bereits bestehenden* Halbzeit/Voll/UBplus/BUB-Schwellenwerte weiterhin als Zahlen-Literale direkt in `query_ub_achievements_usecase.py` standen. Zwei Konfigurationsquellen fuer dieselbe fachliche Kategorie sind ein Smell ("die Zahlen sollten definitiv nicht in einem Usecase stehen").

**Eine Ressource statt zwei**: `resources/achievements/requirements.json` (ersetzt `grade_requirements.json`) enthaelt jetzt pro Fach sowohl `targets` (half/full/ubplus/bub) als auch `grade_groups` — inkl. eines `schema_version`-Felds analog zum bestehenden, unvalidierten Praezedenzfall in `resources/kompetenzkataloge/catalog_manifest.json:2`.

**Getyptes Domain-Modell statt `dict[str, int]`**: `core/domain/achievement_grade_rules.py` → `achievement_requirements.py`, neues `AchievementTargets(half, full, ubplus=None, bub=None)` (frozen dataclass, analog zu `Kompetenzkatalog`/`KompetenzkatalogManifestEntry` — keine generischen Dicts fuer strukturierte Fachdaten). Neuer dedizierter Fehlertyp `AchievementRequirementsParseError(RuntimeError)` ersetzt das zuvor verwendete generische `ValueError` (Konventionsangleichung an `KompetenzkatalogParseError`). Parser prueft `half`/`full` als Pflicht-Positivwerte, `ubplus`/`bub` optional aber wenn vorhanden positiv, unbekannte Target-Keys als Fehler.

**`UBPLUS_BUB_SUBJECTS`-Konstante entfernt, zwei Bedeutungen entkoppelt** (vorher zufaellig dieselbe Fachliste fuer zwei unterschiedliche Zwecke): die Kachel-Gates eines Fachs (eigene UBplus-/BUB-Kachel) pruefen jetzt unabhaengig `targets.ubplus is not None` bzw. `targets.bub is not None`; Paedagogiks BUB-Kreuzverweis (`paed_bub_total`) leitet die relevanten Fremdfaecher spezifisch aus `targets.bub is not None` ab (die fachlich gemeinte Bedingung: "Fach trackt BUB"), nicht aus `ubplus`. Mit den heutigen Werten liefert das dieselben zwei Faecher (Mathematik, Informatik) wie zuvor — Regressionstest `test_query_ub_achievements_ubplus_and_bub_are_independently_gated_per_subject` deckt den Fall ab, in dem beide Bedingungen erstmals auseinanderfallen wuerden.

**Konfiguration ist jetzt Pflicht statt optional**: `QueryUbAchievementsUseCase.__init__` verlangt `achievement_requirements_repo` ohne Default; ein fehlendes/kaputtes Manifest wirft `AchievementRequirementsParseError` statt still eine leere Achievement-Liste zu liefern (vorher: `try/except` mit `{}`-Fallback nur fuer die Jahrgangsstufen-Teilmenge).

**Nebenbei entfernt**: der `title`-Parameter von `_achievement()` wurde nie gelesen (die Methode baute den Titel immer selbst aus `DOMAIN_SHORT_LABELS`/`CATEGORY_LABELS`) — beim vollstaendigen Neuschreiben der Methode mitentfernt, da direkt im ueberarbeiteten Code sichtbar.

**Paedagogik scharf geschaltet**: `requirements.json` enthaelt jetzt die vom Nutzer bereits zu Beginn der Achievement-Arbeit genannten Jahrgangsstufen-Vorgaben (je mind. 1 UB in 5./6., 7.-10., 11.-13.) — sichtbar im Achievements-Tab. Mathematik/Informatik/Darstellendes Spiel bleiben mit `grade_groups: []` unkonfiguriert.

**Migrationskontrolle**: repoweiter Grep bestaetigt keine verbliebenen Referenzen auf `grade_requirements`, `AchievementGradeRequirementsRepository`, `FileSystemAchievementGradeRequirementsRepository`, `parse_grade_requirements` oder `UBPLUS_BUB_SUBJECTS` (ausser erklaerenden Kommentaren, die den Wegfall dokumentieren); alte Modul-/Test-/JSON-Dateien geloescht, nicht nur umbenannt-und-liegen-gelassen.

**Tests**: `tests/test_achievement_requirements.py` (Parser-Validierung inkl. unbekannter Keys, fehlender Pflichtfelder, ungueltiger Werte), `tests/test_achievement_requirements_repository.py` (reale Produktivwerte, fehlende Datei → Fehler statt leerem Ergebnis), `tests/test_query_ub_achievements_usecase.py` (neuer Verhaltensgleichheits-Test `test_query_ub_achievements_matches_full_production_baseline` vergleicht alle current/target-Werte gegen die vorherige Zahlen-Baseline, plus die entkoppelte ubplus/bub-Logik). 676/676 Tests gruen.

### Added (2026-08-27) — App startet auch ohne `reportlab` (nur PDF-Export deaktiviert)

**Präzisierung**: `reportlab` bleibt in `requirements.txt` und wird bei der Standardinstallation ganz normal mitinstalliert — es geht ausschließlich um Laufzeit-Robustheit, falls das Paket in einer konkreten Umgebung (kaputte/unvollständige venv) dennoch fehlt.

**Ist-Zustand vor der Änderung**: `reportlab` wurde ungeschützt auf Modulebene importiert in `topic_units_pdf_renderer.py`/`expected_horizon_pdf_renderer.py`, die wiederum ungeschützt in `wiring.py` importiert wurden → Absturz vor `main()`.

**Packaging-Modell verifiziert, bevor die Lösung feststand**: `pyproject.toml` hat keine `[project]`-Sektion (keine Möglichkeit für „optional-dependencies"-Extras), kein Build-/Freeze-Tooling im Repo — Installation läuft ausschließlich über `requirements.txt` + venv. Ein formaler Extras-Mechanismus wäre hier ungenutzt geblieben; der richtige Ansatz ist ein Code-seitiger Verfügbarkeits-Guard, kein Packaging-Umbau.

**Guard-Muster**: beide Renderer-Module kapseln ihren `reportlab`-Import in `try/except ImportError` und exportieren `REPORTLAB_AVAILABLE: bool`. Die jeweilige Renderer-*Klasse* bleibt dabei immer importierbar (auch ohne `reportlab`) — nur ihre *Instanziierung* würde ohne `reportlab` mit `NameError` fehlschlagen, was `wiring.py` durch den Guard aber nie versucht. Wichtiger Stolperstein dabei: `ExpectedHorizonPdfRenderer` hatte `_PAGE_WIDTH, _PAGE_HEIGHT = A4` als **Klassenattribut** — das wird schon beim Modul-Import ausgewertet (nicht erst bei Instanziierung) und hätte den Guard wirkungslos gemacht (Modul-Import selbst wäre mit `NameError: A4` gescheitert). Verschoben nach `__init__` (Instanzattribut), `_odd_frame`/`_even_frame` dafür von `@classmethod` auf Instanzmethoden umgestellt (einzige Aufrufer sind ohnehin `self._odd_frame()`/`self._even_frame()`, keine Test- oder sonstigen Aufrufer ohne Instanz gefunden).

**Composition Root bleibt einzige Stelle mit diesem Wissen**: `wiring.py` konstruiert `export_topic_units_pdf_usecase`, `export_expected_horizon_pdf_usecase` und `export_lzk_expected_horizon_usecase` (Letzterer braucht PDF zwingend, da er Markdown+PDF als eine kombinierte Aktion erzeugt) nur bei `REPORTLAB_AVAILABLE`, sonst `None` — kein `Optional[Renderer]` quer durch Usecase-Signaturen. Die drei `AppDependencies`-Felder sind entsprechend `| None` typisiert; die Markdown-Gegenstücke (`export_topic_units_markdown_usecase`, `export_expected_horizon_markdown_usecase`) bleiben immer verfügbar.

**GUI**: `action_controller.py` prüft an den drei Aufrufstellen (`export_selected_topic_as_pdf_action` für beide PDF-Varianten, `export_selected_lzk_expected_horizon_action`) auf `None` und zeigt `messagebox.showerror(...)` mit Hinweis auf das fehlende Paket, statt abzustürzen — Verb/Muster übernommen von bestehenden Fehlermeldungen in denselben Methoden, keine neue UI-Konvention.

**Bewusst nicht angetastet**: die Toolbar-Aktivierung von „LZK-Kompetenzhorizont" (`action_button_state_usecase.py::can_export_lzk_expected_horizon`) bleibt rein selektionsbasiert und weiß nichts von `reportlab`-Verfügbarkeit — das würde eine reine Selektions-Zustandsberechnung um eine Startup-Umgebungsabfrage erweitern, unverhältnismäßig für einen seltenen Ausnahmefall. Der Klick-Zeitpunkt-Guard fängt den Fall zuverlässig ab.

**Warum dieses Muster hier anders zu bewerten ist als ein früher entferntes** (`DEVELOPMENT_LOG.md`, „Theme-Sonderpfade entfernt"): dort war die Abhängigkeit strukturell verpflichtend (Kernfunktion), hier betrifft es ausschließlich den isolierten, optionalen PDF-Export.

**Tests**: `tests/test_wiring_reportlab_guard.py` (neue Datei — `wiring.py` hatte zuvor keine direkten Tests; `build_gui_dependencies()` läuft ohne Fixture-Aufwand durch und eignet sich daher für einen direkten Regressionstest). Zusätzlich manuell verifiziert: `builtins.__import__` simuliert fehlendes `reportlab` → beide Renderer-Module importieren weiterhin sauber, `build_gui_dependencies()` läuft vollständig durch, die drei PDF-Felder sind `None`, alles andere unverändert. 667/667 Tests grün.

### Added (2026-08-27) — Jahrgangsstufenabhängige Achievement-Struktur (Phase 2b, noch ohne Fach-Vorgaben)

**Kein Changelog-Eintrag**: diese Änderung ist reine Infrastruktur ohne aktuell sichtbaren Effekt — `resources/achievements/grade_requirements.json` enthält für alle vier Fächer bewusst leere Regel-Listen (keine erfundenen Platzhalterwerte), sodass sich am Achievement-Tab nichts ändert, solange keine echten Vorgaben eingetragen sind (durch `test_query_ub_achievements_without_grade_requirements_repo_adds_no_grade_items`/`..._with_empty_requirements_adds_no_grade_items` abgesichert).

**Architektur (Ports/Adapter, analog zu `KompetenzkatalogRepository`)**: neues Protokoll `AchievementGradeRequirementsRepository` (`core/ports/repositories.py`) mit `load_requirements() -> dict[str, tuple[GradeRequirement, ...]]`; konkrete Implementierung `FileSystemAchievementGradeRequirementsRepository` (`infrastructure/repositories/`) liest/parst die JSON-Ressource. Reine Rechenlogik liegt getrennt in `core/domain/achievement_grade_rules.py` (`GradeRequirement`, `GradeGroupProgress`, `parse_grade_requirements`, `compute_grade_group_progress`) — keine I/O im Domain-Layer.

**Zentrale Fachliste nicht dupliziert**: die JSON-Ressource verwendet als Top-Level-Schlüssel exakt die Strings aus `QueryUbAchievementsUseCase.DOMAIN_ORDER` (bereits bestehende, maßgebliche Fachliste) — `test_default_resource_file_keys_match_domain_order` verhindert stillen Drift zwischen beiden Stellen.

**Bestehende current/target-Semantik unverändert wiederverwendet, nicht neu erfunden**: jede konfigurierte Jahrgangsstufen-Gruppe wird zu einem zusätzlichen, ganz gewöhnlichen `AchievementProgress`-Item über die bestehende `_achievement()`-Methode (`current` = rohe, auf `target` gekappte Trefferzahl, `is_fulfilled = current>=target`, exakt wie bei den bestehenden half/full/ubplus/bub-Kategorien) — kein neues UI-Konzept, keine zweite Item-Liste. `_achievement()` bekommt dafür einen neuen optionalen Parameter `label_override`, da die Kachel-Beschriftung bislang aus einer domainübergreifend statischen `CATEGORY_LABELS`-Zuordnung kam, Jahrgangsstufen-Gruppenlabels aber pro Fach unterschiedlich sind (kein Verhaltensunterschied für bestehende Aufrufer, `label_override` ist überall sonst `None`).

**Ein Fach ohne konfigurierte Gruppen erzeugt keine zusätzlichen Items** (`_append_grade_group_items()` bricht bei leerem `requirements`-Tupel sofort ab) — kein `0/0`-Fake-Fortschritt, keine neue "nicht konfiguriert"-UI-Zustandsart nötig.

**Zeilenlimit**: `query_ub_achievements_usecase.py` lag bereits bei 263/300 Zeilen — die eigentliche Berechnung wurde deshalb bewusst nach `achievement_grade_rules.py` ausgelagert statt inline erweitert; die Datei liegt danach bei ~273 ausführbaren Zeilen.

**Tests**: `tests/test_achievement_grade_rules.py` (Parsing/Berechnung), `tests/test_achievement_grade_requirements_repository.py` (Laden, fehlende Datei, Fachlisten-Abgleich), `tests/test_query_ub_achievements_usecase.py` (kein Item ohne Repo/bei leeren Vorgaben, korrekte current/target/Label-Zuordnung bei konfigurierten Vorgaben, andere Fächer bleiben unberührt). 665/665 Tests grün.

**Nächster Schritt** (separat, Datenänderung statt Codearbeit): Rückfrage an den Nutzer nach den konkreten Grenzen/Mindestanzahlen je Fach, danach `grade_requirements.json` befüllen und diesen Changelog-Eintrag nachträglich um einen `CHANGELOG.md`-Eintrag ergänzen.

### Added (2026-08-27) — Jahrgangsstufe als UB-Datenfeld (Phase 2a der Achievement-Jahrgangsstufen-Vorbereitung)

**Neuer YAML-Key `Jahrgangsstufe`** auf UB-Dateien ([`unterrichtsbesuch_policy.py`](kursplaner/core/domain/unterrichtsbesuch_policy.py), analog zu `UB_YAML_KEY_BEREICH`). Neue reine Funktion `parse_jahrgangsstufe(value) -> int | None`: numerisch 5-13 (dieselbe Konvention wie `core/domain/grade_groups.py` und das Informatik-Kompetenzkatalog-Manifest), alles andere (fehlend, leer, nicht-numerisch, außerhalb 5-13) liefert `None` statt einer Exception — Altbestand ohne dieses Feld bleibt dadurch ladbar.

**Wichtig — `required_keys` bewusst NICHT erweitert**: `ub_repository.py::_UB_SCHEMA.required_keys` prüft beim Laden auf Vorhandensein der Keys und wirft sonst `RuntimeError` — `UB_YAML_KEY_JAHRGANGSSTUFE` wurde deshalb nur zu `_UB_ORDERED_KEYS` (Schreib-Reihenfolge beim Speichern) hinzugefügt, nicht zu `required_keys`, damit bestehende UB-Dateien ohne dieses Feld weiterhin ladbar bleiben (manuell verifiziert: Laden einer UB-Datei ohne den Key erzeugt keinen Fehler, `parse_jahrgangsstufe(None)` liefert `None`).

**GUI**: `ub_mark_dialog.py::UbMarkDialog` bekommt ein optionales Zahlenfeld „Jahrgangsstufe (5-13, optional)" neben Beobachtungsschwerpunkt; ungültige (nicht-leere, aber nicht parsebare) Eingabe wird wie die bestehende „mindestens eine UB-Art"-Prüfung mit `messagebox.showerror` abgelehnt, statt stillschweigend verworfen zu werden. `action_controller.py::_ub_dialog_defaults_for_day()` liest den Wert für bestehende UB-Verknüpfungen als Dialog-Default (zwei Aufrufstellen: Bearbeiten-Dialog und die Detail-Anzeige beim Löschen einer verlinkten Einheit).

**Tests**: `tests/test_course_subject_and_ub_policy.py` (`parse_jahrgangsstufe`-Wertebereich/Fehlerfälle), `tests/test_mark_unit_as_ub_usecase.py` (Schreiben eines Werts, sowie Regressionstest für den unveränderten Fall ohne Wert). 651/651 Tests grün.

### Added (2026-08-27) — Sonderziele + AFB-Hinweis im Erwartungshorizont

**Neues Feld `Sonderziele`**: Liste wie `Teilziele`, in `lesson_yaml_policy.py` (`LIST_FIELDS`, `_ALLOWED_BY_TYPE["Unterricht"]` direkt nach `Teilziele`, Default `[]`). Fachliche Abgrenzung zu `Teilziele`: Teilziele stecken den verpflichtenden Weg aller Lernenden zum Stundenziel ab (AFB I/II), Sonderziele sind zusätzliche, freiwillige Ziele für schnellere/interessierte Lernende — bewusst ein eigenständiges Feld statt einer Markierung bestehender Teilziele, u. a. weil sie im Erwartungshorizont-Export separat (kursiv) erscheinen sollen.

**GUI**: Sonderziele nutzen durchgehend dieselbe generische „Zeilenfelder"-Infrastruktur wie Teilziele (kein eigenes Dialog-Widget nötig) — ergänzt in `row_display_mode_usecase.py` (`UNTERRICHT_ROWS`, `list_like_fields()`), `lesson_edit_usecase.py::set_lesson_field()`, `lesson_context_controller.py` (Anzeigeformatierung), `grid_renderer.py::_field_help_text()`. Tooltip-Text in `help_catalog.py`, dort auch der AFB-Hinweis bei `stundenziel`/`teilziele` ergänzt: „Teilziele stecken AFB I/II ab, das Stundenziel sollte darüber liegen (AFB III: Transfer/Vertiefung)" — **reiner Hinweistext, keine Validierung, keine Speicher-Blockade, keine automatische Ableitung**.

**Erwartungshorizont-Export**: `ExpectedHorizonLine.is_main_goal: bool` durch `kind: GoalKind` (`STUNDENZIEL | TEILZIEL | SONDERZIEL`, neues Enum in `export_expected_horizon_usecase.py`) ersetzt — kein zusätzliches Bool-Feld, da genau zwei Konsumenten (Markdown- und PDF-Renderer) dieselbe Unterscheidung von zwei auf drei Zustände erweitern mussten (per Grep verifiziert, keine weiteren Verbraucher). `_goals_for_day()` hängt `Sonderziele` nach `Teilziele` an. `expected_horizon_markdown_renderer.py` bekommt `_italic()` neben `_bold()`, das interne Zeilen-Tupel führt `kind` statt `is_main_goal`; `_strip_markdown_wrappers()` erkennt jetzt zusätzlich einfache `*...*`-Kursivmarker (Reihenfolge `("**", "~~", "*")` wichtig, damit `**fett**` nicht fälschlich als „außen kursiv" erkannt wird), damit der AFB/Aufg/Pkte-Carry-Over beim erneuten Export weiterhin funktioniert. `expected_horizon_pdf_renderer.py` bekommt einen `_cell_italic_style` (Helvetica-Oblique) und denselben Drei-Wege-Stil-Entscheid.

**Nebeneffekt (bewusst, kein Bug)**: Ist `Stundenziel` leer, aber `Teilziele` gesetzt, wurde die erste Zeile bisher rein positionsbedingt fett dargestellt (`is_main_goal = index==0`). Mit `kind` wird nur noch die tatsächliche `Stundenziel`-Zeile fett markiert — kein bestehender Test deckte den alten, rein positionsbedingten Fall ab.

**Tests**: `tests/test_lesson_yaml_policy_ub_field.py` (Default/Erhalt von `Sonderziele`), `tests/test_export_expected_horizon_usecase.py` (Reihenfolge/`kind`-Zuordnung inkl. Sonderziele), `tests/test_expected_horizon_markdown_renderer.py` (kursive Markdown-Ausgabe), manueller PDF-Rendering-Smoketest mit allen drei `GoalKind`-Werten. 648/648 Tests grün.

**Nebenbei korrigiert**: `README.md`s Einheiten-Dateien-Feldliste war bereits vor dieser Änderung unvollständig (führte `Teilziele` nicht auf, obwohl seit längerem Schema-Feld) — beim Ergänzen von `Sonderziele` direkt mitkorrigiert, da dieselbe Liste betroffen war.

### Removed (2026-08-27) — Migrationsleichen der alten Stem-Semantik entfernt

**Kontext**: Bei der Planung einer Kopierfunktions-Anpassung stellte sich heraus, dass Einheiten-Dateinamen seit der Umstellung auf `generate_random_lesson_stem()` reine 6-stellige Zufallscodes ohne semantischen Inhalt sind — Lerngruppe/Datum/Thema werden nirgends mehr aus dem Dateistamm abgeleitet oder abgeleitet werden sollen. Eine repoweite Aufrufer-Analyse (alle Verwendungen von `build_lesson_stem`/`build_regular_stem`/`parse_*_token`) ergab sechs vollständig unerreichbare Symbole aus der Zeit vor dieser Migration, die entfernt wurden:

- `MainWindow._parse_group_token()`, `_parse_subject_token()`, `_parse_grade_token()`, `_build_regular_stem()` (`adapters/gui/main_window.py`): vier delegierende Wrapper-Methoden ohne jeden Aufrufer (repoweit geprüft) — der tatsächliche, weiterhin aktive Aufrufer der Funktion „Einheit umbenennen" (`action_controller.py::rename_selected_lesson`) geht direkt über `lesson_context_controller`, nicht über diese Wrapper.
- `LessonContextController.parse_subject_token()`, `.parse_grade_token()` (`adapters/gui/lesson_context_controller.py`): einzig von den nun entfernten `main_window`-Wrappern referenziert, sonst ohne Aufrufer.
- `PasteLessonUseCase._unit_title_from_lesson_stem()` und `MarkUnitAsUbUseCase._unit_title_from_lesson_stem()` (jeweils eigene, identische Kopie): leiteten einen „Einheitstitel" aus dem Dateistamm ab (Annahme: Schema „Gruppe mm-dd Inhalt") — das berechnete Ergebnis (`unit_title`) wurde an beiden Aufrufstellen nie gelesen, reine tote Berechnung, seit Zufallscode-Stems zusätzlich inhaltlich bedeutungslos.

**Bewusst nicht angefasst**: `build_lesson_stem`/`build_regular_stem`/`parse_group_token`/`parse_mmdd`/`row_mmdd` (`core/domain/lesson_naming.py`, `adapters/gui/lesson_context_controller.py`) bleiben unverändert — sie tragen weiterhin die aktive Funktion „Einheit umbenennen" (`action_controller.py:1752`). Deren Zukunft (behalten/auf `Stundenthema`-Update umstellen/entfernen) ist eine eigenständige, hier bewusst nicht getroffene Produktentscheidung.

**Tests**: keine Verhaltensänderung, da alle sechs Fundstellen nachweislich ohne Aufrufer waren — 644/644 Tests weiterhin grün, keine neuen Tests nötig.

### Changed (2026-08-25) — "Naechste Einheit" auf Startzeit umgestellt, persistente Markierung, nummerische Navigation

**Kernsemantik**: "Naechste Einheit" = die erste stattfindende Einheit, deren Startzeit noch nicht erreicht ist (statt bisher: reiner Datumsvergleich im Grid bzw. fester globaler 15:00-Cutoff in der Kursuebersicht). Einziger Wahrheitsort: `core/domain/next_unit_policy.py::unit_counts_as_upcoming()` (reines Domain-Modul, kein GUI/Tk) -- Grid-Markierung/-Auswahl (`overview_controller._next_lesson_column_index`), Kursuebersicht (`PlanOverviewQueryUseCase._is_row_upcoming`, betrifft `next_unit`/`next_topic`/`next_lzk`/`remaining_hours`/`next_ub`) und nummerische Spaltenauswahl nutzen ausnahmslos dieselbe Funktion. Fehlende Startzeit (kein Rhythmus-Eintrag) gilt bewusst konservativ als anstehend. Der `reference_day`-Determinismus-Bypass in `summarize_plan` bleibt unveraendert rein datumsbasiert (Docstring + Regressionstest halten das fest).

**Opt-in globaler Cutoff**: Neue Settings-Sektion "Naechste Einheit" (Dropdown "Startzeit der Einheit"/"Feste Uhrzeit", Default Startzeit; Stunde/Minute-Felder nur im Cutoff-Modus sichtbar). Eigene, von `ub_past_cutoff_time` unabhaengige Keys (`next_unit_mode`, `next_unit_cutoff_time`) in `ui_preferences_store.py` -- anderes Konzept ("Einheit noch anstehend" vs. "UB bereits abgehalten").

**bw_gui-Erweiterung** (`a:\Code\bw-gui`): `SettingsFieldSpec.visible_when: tuple[controlling_key, required_value] | None` fuer bedingte Feld-Sichtbarkeit im Tabbed-Settings-Dialog -- generisch, nicht kursplaner-spezifisch. Minimal-invasiv ueber das bestehende Section-Rebuild-Muster geloest (Trace auf dem steuernden Feld loest ein Re-Render der aktiven Sektion aus, `_render_field` wertet `visible_when` bei jedem Aufruf neu aus), kein separates Show/Hide-Widget-System.

**`PlanOverviewQueryUseCase`**: neuer `now_provider`-Parameter ersetzt einen direkten `datetime.now()`-Aufruf in `summarize_plan` (Testbarkeit, kein verstecktes Zeit-Coupling in der Query-Schicht). `next_ub`s Startzeit wird ueber `ub_date` aufgeloest (kann von `row_date` abweichen, z. B. wenn ein UB-Termin nicht mit dem Plan-Tag der Einheit zusammenfaellt) -- eigener Regressionstest deckt diesen Fall ab (haette mit `row_date` faelschlich das falsche Rhythmus-Segment gewaehlt).

**Persistente Header-Markierung**: `grid_renderer.py` berechnet den Next-Unit-Index NICHT selbst (`GridRenderer.set_next_unit_index()` ist ein reiner Setter, kein Controller-Aufruf) -- `main_window.py`s Grid-Render-Wrapper (`_rebuild_grid`, `_refresh_grid_content`, `_update_grid_column`, `_update_grid_header`) berechnen ihn einmal pro Aufruf und reichen ihn durch. Markierung nur am Spaltenkopf (kein Vollspalten-Rahmen) ueber zwei getrennte Kanaele: Hintergrund-`col_type` `"next_unit"` (Token `info_soft`) im Normalfall, angehaengtes `▶`-Glyph als Fallback wenn der Hintergrund bereits durch cancel/hospitation/lzk/unresolved belegt ist -- kollidiert dadurch nie mit dem unveraenderten UB-/Datumslos-Rahmen (`_apply_ub_border`).

**Nummerische Spaltenauswahl**: neue Zifferntasten `0`-`9` (`SHORTCUT_SELECT_UNIT_BY_OFFSET`), nur aktiv im Spaltenauswahlmodus der Detailansicht (`allow_when_text_input=False` + `SELECTION_LEVEL_COLUMN`-Guard im Intent-Handler, analog `SHORTCUT_DETAIL_LEFT_ALL`). `selection_controller.select_unit_at_offset_from_next(offset)`: `0` = aktuelle naechste Einheit, `1`-`9` = die N-te folgende stattfindende Spalte, Ausfall-Tage uebersprungen, kein Wrap-around, No-op wenn Anker oder Ziel-Offset fehlen. Existierte vorher nicht (Repo-weit auf Kollisionsfreiheit von `0`-`9` geprueft).

**Nebenfund, nicht mitgefixt**: `query_ub_plan_usecase.py` nutzt fuer die "kommende UBs"-Liste einen hartkodierten 15:00-Default statt des konfigurierten `ub_past_cutoff_time`-Werts -- unabhaengiges, bereits vorbestehendes Ungleichgewicht, separat zu klaeren.

**Tests**: neue `next_unit_policy`-Testmatrix (Vergangenheit/Zukunft/vor-bei-nach Startzeit/fehlende Startzeit/Cutoff-Modus), erweiterte `test_next_lesson_column_index.py`/`test_plan_overview_with_index.py` (Zeitfaelle, `now_provider`, `reference_day`-Bypass-Regressionstest, `next_ub`-Startzeit-Aufloesung), neue `test_grid_renderer_next_unit_header.py` (alle Marker-Kanal-Kombinationen), neue `select_unit_at_offset_from_next`-Tests und Shortcut-Gating-Tests. `bw_gui`: eigene `visible_when`-Tests.

### Fixed (2026-08-25) — Naechste-Einheit-Markierung: DayColumn-Migration unvollstaendig

**Bug**: `MainWindowOverviewController._next_lesson_column_index()` (`adapters/gui/overview_controller.py`) rief weiterhin `day_info.get("is_cancel", False)`/`day_info.get("datum", "")` auf — Rest des `dict`-basierten Zwischenstands vor der `DayColumn`-Objektkapselung (`c737e2c`, 2026-08-15). Diese Migration hat `overview_controller.py` selbst nur bei der Typannotation von `_project_visible_day_columns` beruehrt, den Koerper von `_next_lesson_column_index()` aber uebersehen (dessen `>=`-Datumsvergleich und Fallback-Logik sind seitdem unveraendert). `DayColumn` ist ein frozen Dataclass ohne `.get()` → `AttributeError` bei jedem Aufruf, sobald `day_columns` nicht leer war. Betraf: automatische Markierung der naechsten Einheit beim Oeffnen eines Kursplans (`load_selected_table`), Auto-Scroll dorthin (`_scroll_to_next_unit`), sowie den Pfeiltasten-Navigationsstart ohne aktive Auswahl (`selection_controller.move_selection_to_adjacent{,_occurring}`).

**Testluecke**: `test_selection_controller.py` und `test_row_filter_navigation.py` stubben `_next_lesson_column_index` komplett via `SimpleNamespace(_next_lesson_column_index=lambda: 0)` weg — die echte Implementierung lief in keinem bestehenden Test gegen echte `DayColumn`-Instanzen. Repo-weiter Grep ueber alle `DayColumn`-Feldnamen als String-Key bestaetigt, dass dies die einzigen zwei verbliebenen dict-artigen Zugriffe im gesamten Baum waren (der Migrationscommit selbst hatte drei aehnliche Bugs an anderer Stelle bereits behoben und korrekt umgestellt).

**Fix**: `day_info.get("is_cancel", False)` → `day_info.is_cancel()`, `day_info.get("datum", "")` → `day_info.datum`. Zusaetzlich den zuvor ungeschuetzten Aufruf in `load_selected_table` eng mit einem stillen `except Exception`-Guard umschlossen (bestehendes Pattern aus `new_course_window.py`/`screen_builder.py` fuer optionale UI-Anreicherungen), damit ein kuenftiger Fehler in der Next-Unit-Berechnung nur die Markierung verliert statt den gesamten Kursplan-Load abzubrechen.

**Tests**: Neue Datei `tests/test_next_lesson_column_index.py` fuehrt die echte Methode gegen echte `DayColumn`-Instanzen (via `tests/day_column_factory.py::make_day_column`) — leere Spaltenliste, zukuenftige/heutige Einheit, Ausfall-Spalten, Fallback bei ausschliesslich vergangenen Daten, unparsierbares Datum. 600/600 Tests gruen.

### Fixed/Changed (2026-08-19) — Inhalt/Thema-Ausfall-Spaltenindex-Bug + Dataview-Links + Spalten-Kapselung

**Bug**: `LessonTransferUseCase.relink_row_to_stem`/`.replace_or_append_first_link` schrieben hartkodiert auf `table.rows[row_index][2]` — Rest eines alten 4-Spalten-Schemas (`Datum|Stunden|Inhalt|Thema/Ausfall`), in dem `Inhalt` Index 2 hatte. Seit Entfernung der `Stunden`-Spalte (siehe CHANGELOG "Stunden-Spalte der Plantabelle entfällt") liegt `Inhalt` auf Index 1 — beide Methoden wurden dabei nicht mitgezogen. Effekt: `PlanRegularLessonUseCase.execute_write` ruft `sync_thema_ausfall_to_plan_row` (schreibt den korrekten Themenfolge-Link nach `Thema/Ausfall`) und direkt danach `relink_row_to_stem` auf, das denselben `Thema/Ausfall`-Zellwert über den `[2]`-Bug sofort wieder überschrieb.

**Feature**: `Inhalt`-Zellen verlinken Einheiten jetzt über eine Dataview-Inline-Query (`wiki_links.py::build_dataview_lesson_link`, Format `` `= link("stem", [[stem]].Stundenthema)` ``) statt eines rohen `[[stem]]`-Links — Obsidian zeigt dadurch das `Stundenthema`-YAML-Feld der Einheit live als Linktext an. `sync_thema_ausfall_to_plan_row`s Themenfolge-Link (`Thema/Ausfall`-Spalte) bleibt unverändert `build_wiki_link`-basiert. Manuelle Zell-Edits in der Haupttabelle (`SaveCellValueUseCase._compose_inhalt_value`) verwerfen jetzt getippten Text zugunsten des kanonischen Dataview-Links, sobald für die Zeile ein Link existiert — es gibt kein Alias-Konzept mehr, da die Anzeige live aus `Stundenthema` kommt (`_sanitize_link_alias`/`_alias_from_stem` entfernt, Root-Cause-Cleanup statt totem Code).

**Architektur**: `PlanTableData` (`core/domain/plan_table.py`) bekommt echte Spaltenzugriffs-Kapselung (`column_index`/`column_index_optional`/`inhalt`/`set_inhalt`/`thema_ausfall`/`set_thema_ausfall`) plus kanonische Spaltennamen-Konstanten (`COLUMN_DATUM`/`COLUMN_INHALT`/`COLUMN_THEMA_AUSFALL`), referenziert jetzt auch von `plan_table_markdown_io.py::_locate_plan_table_block`s Header-Validierung (vorher zwei unabhängige String-Listen). Löst 4 near-identische Duplikate ab (`plan_commands_usecase._header_map`/`_idx`, `convert_to_hospitation_usecase._header_index`, `mark_unit_as_ub_usecase._header_index`, `lesson_edit_usecase._header_map`) sowie mehrere weitere Inline-Vorkommen in `plan_table_file_repository.py` und `content_markers.py` (Letzteres nur String-Konstante statt Methodenaufruf, da die Funktionen dort mit rohen `headers`/`row`-Listen statt `PlanTableData` arbeiten). **Bewusst nicht migriert** (außerhalb des Aufgabenschnitts, reine Lesepfade unbeteiligter Spalten wie `Datum`/`Stunden`): `archive_past_lesson_files_usecase.py`, `lesson_naming.py`, `lesson_context_query_usecase.py`, `load_plan_detail_usecase.py`, `paste_lesson_usecase.py`, `plan_overview_query_usecase.py`, `query_ub_plan_usecase.py`, `rename_linked_file_for_row_usecase.py`, `editor_controller.py`, `course_lifecycle.py`.

**Aufräum-Runde (YAML/Markdown-Duplikate)**: `yaml_registry.py` bekommt `body_after_frontmatter(raw_text)` (löst 3 unabhängige Hand-Roll-Duplikate der Frontmatter-Grenzerkennung ab: `plan_table_file_repository.save_linked_lesson_yaml`/`.set_lesson_markdown_sections`, `ub_repository.load_ub_markdown`) und `render_yaml_frontmatter(ordered_keys, values)` (löst 2 Duplikate ab: `plan_table_file_repository._render_yaml_frontmatter`, `ub_repository._render_yaml_frontmatter`; inkl. der dort doppelt definierten `WIKI_LINK_VALUE_RE`/`MARKDOWN_LINK_VALUE_RE`, jetzt nur noch hier). Neues Modul `core/domain/markdown_lists.py::render_markdown_bullet_section(title, items)` löst die strukturell duplizierte "## Titel + Bullets"-Komposition zwischen `plan_table_file_repository.set_lesson_markdown_sections` (Wiki-Link-Items, Section nur bei nicht-leerer Liste) und `ub_repository._render_list_section` (Klartext-Items, Platzhalter-Bullet bei Leerheit) ab — beide Policy-Unterschiede bleiben Aufrufer-seitig (UB übergibt `[""]` statt `[]`, um den alten Platzhalter-Bullet zu reproduzieren).

**`preserve_alias`**: `LessonTransferUseCase.relink_row_to_stem`s `preserve_alias`-Parameter bleibt auf der öffentlichen Signatur (Aufrufer-Stabilität für `action_controller.py`/`lesson_context_controller.py`), Methodenkörper vereinfacht, da beide Zweige seit Umstellung auf Dataview-Links identische Ausgabe liefern (kein Alias-Konzept mehr) — Docstring hält das explizit fest.

**300-Zeilen-Limit**: `save_cell_value_usecase.py` fiel durch das Entfernen von `_sanitize_link_alias`/`_alias_from_stem` von ~346 auf ~292 ausführbare Zeilen — der Ausnahme-Eintrag in `docs/ARCHITEKTUR_KERN.md` §28 wurde entfernt, da die Datei jetzt unter dem Limit liegt.

**Tests**: 594/594 grün (32 neue). Fixture-Korrektur (nicht nur Assertion-Patch) in `test_convert_to_hospitation_usecase.py`, `test_rename_linked_file_for_row_usecase.py`, `test_wiki_links.py`, `test_paste_lesson_usecase_ub_copy.py`, `test_paste_lesson_conflict_delete_ub_cleanup.py`, `test_mark_unit_as_ub_usecase.py` — synthetisches `["Datum","Stunden","Inhalt"]`-Schema (verdeckte den `[2]`-Bug, weil `Inhalt` dort zufällig auf Index 2 lag) durch echtes `["Datum","Inhalt","Thema/Ausfall"]` ersetzt. Neue direkte Tests für `relink_row_to_stem`/`replace_or_append_first_link` (`test_lesson_transfer_usecase.py`, zuvor ungetestet). Neuer End-to-End-Regressionstest `test_plan_regular_lesson_usecase.py`, der beweist, dass `Thema/Ausfall` einen kompletten Anlage-/Update-Zyklus über `PlanRegularLessonUseCase.execute_write` übersteht (zuvor durch keinen Test abgedeckt) — sowohl für den "Link existiert bereits" als auch den "Link wird im selben Flow neu angelegt"-Pfad. Neue Unit-Tests für `PlanTableData`-Methoden (`test_plan_table.py`), `build_dataview_lesson_link` (`test_wiki_links.py`), `body_after_frontmatter`/`render_yaml_frontmatter` (`test_yaml_registry.py`, neue Datei), `render_markdown_bullet_section` (`test_markdown_lists.py`, neue Datei).

### Fixed/Added (2026-08-16) — Schulweite Ausfälle: Nacharbeiten aus erster Nutzung

Vier Nacharbeiten, nachdem der Nutzer das frisch committete Feature (`36b6b62`) erstmals mit echten Daten benutzt hat.

**A) Popup-Schließ-Glitch (bw-gui, `cec2f0a`)**: Gemeldet als "Widgets werden beim Schließen sichtbar abgesaugt". Wahrscheinliche, nicht vollständig bewiesene Ursache: `ScrollablePopupWindow._request_close()` rief `self.destroy()` direkt auf einem `Toplevel` mit verschachteltem `Panedwindow`/scrollbarer Canvas auf — das sequenzielle Zerstören der Kind-Widgets löst dabei sichtbares Reflow/Kollabieren aus, bevor der Toplevel selbst verschwindet. Fix: `self.withdraw()` vor `self.destroy()` — Standard-Tk-Pattern, macht das Teardown unsichtbar unabhängig von der genauen Ursache. Da `_request_close()` über mehrere Pfade erreichbar ist (WM-Protokoll, Escape), wurde ein `self._closing`-Guard ergänzt, der einen zweiten `destroy()`-Aufruf auf einem bereits zerstörten Widget verhindert (`TclError`). Zentral in `bw-gui` gefixt (betrifft alle Popups, nicht kursplaner-lokal).

**B) Datumsfelder in `school_wide_cancellation_dialog.py`**: Jahr ist jetzt optional — neue reine Hilfsfunktion `parse_flexible_date(text, *, today=None)` nutzt bei fehlendem Jahr `(today or date.today()).year`. Bewusst per Regex (`_DAY_MONTH_RE`) statt `strptime("%d.%m.")` implementiert: `strptime` ohne Jahr fällt intern auf ein nicht-Schaltjahr zurück, wodurch "29.02." im tatsächlichen Zieljahr fälschlich als ungültig abgelehnt worden wäre, selbst wenn dieses ein Schaltjahr ist (Tests: `test_parse_feb_29_without_year_in_leap_target_year`/`..._non_leap_target_year_is_none`). Neue reine Funktion `resolve_date_range(von_text, bis_text, *, today=None) -> tuple[date, date] | None`: leeres Bis-Feld → eintägiger Ausfall (`date_to = date_from`); `Bis < Von` → `None` (explizite Fehlermeldung statt stillem negativen/leeren Zeitraum). `_bis_var` startet bei neuen Einträgen jetzt leer statt mit dem heutigen Datum; beim Bearbeiten eines bestehenden Eintrags wird `entry.date_to` weiterhin immer explizit gesetzt.

**C) Neue/verlängerte Kurse übernehmen aktive schulweite Ausfälle automatisch**: `CreatePlanUseCase` bleibt bewusst unangetastet (keine Kopplung an schulweite Ausfälle) — stattdessen neuer Nachbearbeitungsschritt `core/usecases/apply_school_wide_cancellations_to_new_rows_usecase.py::ApplySchoolWideCancellationsToNewRowsUseCase`, aufgerufen nach erfolgreicher Planerzeugung aus `action_controller.py::create_new_lesson_tracked()`/`extend_plan_to_next_vacation()`. Neue reine Funktion `core/domain/school_wide_cancellation.py::claims_for_grade(entries, *, grade_level, date_from, date_to)`: pro Datum gewinnt der erste in Listenreihenfolge (= Erstellungsreihenfolge) passende Entry — explizit getestete Semantik, keine implizite Sortierung (`tests/test_claims_for_grade.py`). Der Usecase markiert ausschließlich Zeilen, die weder Ferien-/Feiertag- noch Ausfall-markiert sind UND leeren Inhalt haben (nie vorhandenen Inhalt überschreiben); erzeugt für jede markierte Zeile einen `UnitMove(reference=None, target=None)` — derselbe bestehende Ledger-Mechanismus wie bei inhaltslosen Zeilen im regulären Apply-Usecase, kein neues Ledger-Modell nötig. Dadurch greifen Revert/Edit/Delete/Diagnostics ohne Sonderbehandlung.
- **Schreibreihenfolge bewusst umgekehrt** gegenüber dem regulären Apply/Revert: hier zuerst Store, danach Plantabelle. Begründung: schlägt der Plantabellen-Schreibvorgang nach dem Store-Schreibvorgang fehl, ist der verwaiste Ledger-Eintrag über den bestehenden Diagnose-Usecase erkennbar (`resolve_move` → `ERROR`); in umgekehrter Reihenfolge wäre eine verwaiste Markierung ohne Ledger-Referenz dagegen unsichtbar. Kein neuer Transaktionsmechanismus, nur eine begründete Reihenfolge-Entscheidung (getestet in `tests/test_apply_school_wide_cancellations_to_new_rows_usecase.py`, Store-gelingt/Plan-schlägt-fehl-Fall).
- **Fehlerbehandlung**: `NewLessonUseCase`/`ExtendPlanToNextVacationUseCase` selbst sind bereits abgeschlossen, bevor der neue Schritt beginnt — ein Fehler dort wird an der Aufrufstelle (`action_controller.py`) separat per `messagebox.showwarning(...)` gemeldet, ohne den umgebenden `_run_tracked_write`-Schritt scheitern zu lassen und ohne den bereits erfolgreichen Kurs "teilweise" zurückzulassen. Läuft der Schritt erfolgreich, wird seine Plandatei-Änderung automatisch Teil desselben Undo-Schritts (bestehender `extra_after`-Mechanismus, keine neue Verdrahtung).

**D) Speicherort konfigurierbar + außerhalb des Repos**: `config/schulweite_ausfaelle.json` fehlte bisher (reines Versehen) in `.gitignore`, obwohl alle Schwesterdateien dort stehen — sofort nachgetragen. Neuer Default **`Path.home() / ".kursplaner" / "schulweite_ausfaelle.json"`** statt eines Pfads unter `SCRIPT_DIR`/`WORKSPACE_ROOT` (Letztere sind für Nutzdaten ungeeignet — `WORKSPACE_ROOT` zeigt nachweislich nicht auf das echte, per `paths.json` konfigurierte Vault dieses Nutzers, und ein `Path.home()`-Default hat kein Henne-Ei-Problem mit einer selbst noch nicht konfigurierten `paths.json`). Pfadauflösung/Migration liegt bewusst in der Config-/Store-Schicht, nicht in der GUI:
  - `core/config/ui_preferences_store.py`: `load_school_wide_cancellations_path_override()`/`save_school_wide_cancellations_path_override(value)` — rein technische String-Ablage, keine Pfadauflösung.
  - `core/config/school_wide_cancellations_store.py`: `_store_path()` löst Override → Default auf; `_migrate_legacy_default_if_needed()` migriert beim ersten Zugriff automatisch die alte `config/`-Datei; `set_store_path_override(new_value)` kapselt den manuellen Wechsel über die Einstellungen. Migration/Wechsel folgen beidemal demselben Muster: **zuerst kopieren (`_copy_verified`, prüft Existenz + Dateigröße der Kopie), erst bei verifiziertem Erfolg die alte Datei löschen** — nie verschieben, nie vor Verifikation löschen. Ist der neue Zielpfad nicht beschreibbar (`_probe_writable`), wird `RuntimeError` geworfen und der Override nicht gespeichert — der bisherige, funktionierende Pfad bleibt aktiv.
  - `adapters/gui/settings_window.py`/`path_settings_controller.py`: neue Settings-Section "Schulweite Ausfälle" (reines String-Feld); GUI kennt keine Pfadauflösung, ruft nur `set_store_path_override(...)` auf und zeigt bei `RuntimeError` einen `messagebox.showerror`, Dialog bleibt offen.
  - Alle bestehenden Konsumenten (`SchoolWideCancellationFlow`, Diagnostics, Overlap-Query, der neue Punkt-C-Usecase) rufen weiterhin ausschließlich `load_school_wide_cancellations()`/`save_school_wide_cancellations()` auf — unverändert gegenüber vorher, keine Pfad-Kenntnis in der Business-Logik.

**Tests**: 562/562 grün (33 neue: `test_school_wide_cancellations_store.py`, `test_school_wide_cancellation_dialog_dates.py`, `test_claims_for_grade.py`, `test_apply_school_wide_cancellations_to_new_rows_usecase.py`). `tools/ci/check_ai_guardrails.py`: bestanden (derselbe vorbestehende, nicht blockierende `open-settings`-Warnhinweis wie zuvor).

### Added (2026-08-16) — Schulweite Ausfälle

Neues Feature: ein Popup aus der Kursübersicht, um einen Ausfall (Grund, Zeitraum, betroffene Jahrgangsstufen) auf viele Kurse gleichzeitig anzuwenden — inkl. automatischer Verschiebung betroffener Einheiten und, falls kein Platz mehr im Plan ist, automatischem Anhängen datumsloser Einheiten (rot umrandet im Grid).

**Bewusst ausgeschlossen**: Das `Leiste`-Feld (`Do 2 07:50` etc.) aus Vault-Markdown-Dateien wird nicht geparst — im gesamten Bestandscode ungenutzt und für dieses Feature nicht erforderlich. Betroffene Einheiten werden ausschließlich aus den vorhandenen Datumszeilen der Kurspläne ermittelt (`plan_row_placement.find_stattfindend_rows_in_range`), dieselbe Selektionslogik für Preview und Apply.

**Ledger-Design — Position statt Content-Snapshot**: `core/domain/school_wide_cancellation.py` modelliert eine verschobene Einheit als `UnitMove(source, reference, target)`, nicht als aggregierte Datumslisten/Zählwerte. Identität = Datum + Position innerhalb des Datums (`RowLocation`) + Markdown-Referenz (`UnitReference`, Link-Ziel oder normalisierter Freitext) — der Inhalt der referenzierten Datei ist bewusst NICHT Teil der Identität. `reference`/`target` sind `None`, wenn eine stornierte Zeile keinen Inhalt trug (nichts zu verschieben). Kein `appended_row_count`, keine „letzte N Zeilen"-Logik: eine datumslose Zielzeile wird bei Revert über Referenz-Abgleich unter allen aktuell datumslosen Zeilen wiedergefunden, nie über Position/Zählung.

**Identitätsauflösung** (`core/domain/row_identity.py::resolve_move`): pure Funktion, löst einen `UnitMove` gegen die *aktuelle* Tabelle auf und liefert `MATCH`/`WARNING`/`ERROR`. `WARNING` nur, wenn Quelle und Position gefunden werden, aber die Referenz an der Zielposition abweicht (struktureller Konflikt, z. B. Zeile wurde inzwischen anders verlinkt) — ein reiner Inhaltswechsel der verlinkten Datei selbst bleibt `MATCH`. Wird sowohl von Revert (um zu handeln) als auch vom Diagnose-Usecase (um nur zu berichten) genutzt — ein Primitiv, keine doppelte Matching-Logik.

**Fehlerphilosophie zentral, nicht dupliziert**: `core/usecases/bulk_cancellation_coordinator.py::BulkCancellationCoordinator` ist die einzige Stelle mit Fehler-/Konflikt-/Rollback-Logik. Apply und Revert selbst (`school_wide_cancellation_{apply,revert}_usecase.py`) sind single-course und entscheidungsfrei. Bei Fehler/Konflikt ruft der Coordinator einen generalisierten Decision-Callback auf (`ConflictDecision`/`ConflictContext`/`ConflictResolution` in `core/ports/repositories.py`, Erweiterung des bestehenden `ConfirmChange`-Patterns um `RETRY | SKIP | ROLLBACK | PROCEED`; `PROCEED` nur bei Warnungen). Rollback = In-Memory-Undo-Stack des aktuellen Vorgangs in umgekehrter Reihenfolge abarbeiten — Apply-Schritte per Revert rückgängig, Revert-Schritte per erneutem Apply mit denselben Parametern rückgängig; reine Wiederverwendung von Apply/Revert, keine dritte Implementierung.

**Keine künstliche Reihenfolgepflicht zwischen Entries** (Top-of-stack-Modell verworfen): ein `(Kurs, Datum)` darf zu jedem Zeitpunkt von höchstens einem aktiven Entry als Ausfall beansprucht sein (`school_wide_cancellation.find_claiming_entry`), geprüft von Preview und Apply. Da Zielzeilen referenzbasiert statt positional identifiziert werden, bleibt Revert eines Entrys unabhängig davon sicher, was andere Entries in derselben Tabelle sonst getan haben.

**`edit()`-Zweiphasigkeit** (`core/flows/school_wide_cancellation_flow.py`): läuft NICHT als ein kombinierter Batch, sondern als zwei `coordinator.run()`-Aufrufe (erst alle bisher getrackten Kurse zurücknehmen, DANACH die Vorschau für die neuen Parameter frisch berechnen und anwenden). Grund, per Test (`test_edit_narrower_range_reverts_dropped_dates`) gefunden: solange ein Kurs noch die alte Ausfall-Markierung desselben Entrys trägt, gilt er für `find_stattfindend_rows_in_range` als nicht-stattfindend und wäre in einer vorab (vor dem Revert) berechneten Vorschau fälschlich als "nicht betroffen" erschienen — genau die Tage, die derselbe Entry weiterhin beanspruchen soll, wären verloren gegangen. Bricht die Apply-Phase ab, werden die in Phase 1 bereits zurückgenommenen Kurse per Kompensations-Apply mit den alten Parametern wiederhergestellt.

**Datumslose Zeilen — explizite Invariante statt implizitem Seiteneffekt**: `core/domain/plan_row_placement.py::strip_empty_dateless_rows` entfernt jede Zeile ohne Datum und ohne Inhalt, unabhängig von ihrer Herkunft (auch vorbestehende). Bewusst NICHT in `save_plan_table` versteckt, sondern explizit aufgerufen am Ende von Schulweite-Ausfall-Apply/-Revert und vom `TimetableChangeDialog`-Übernehmen-Pfad (`ApplyTimetableChangeUseCase.execute`). `plan_gap_placement` (dieselbe Datei) ist die gemeinsame "finde freie Slots, alles andere wird angehängt"-Suchlogik, geteilt zwischen dem neuen Feature und `TimetableChangeDialog._place_displaced_content` (ersetzt dessen bisheriges Verhalten, Inhalt bei fehlendem freien Slot zu verwerfen — jetzt wird analog ein `DraftSlot(datum=None, ...)` angehängt, `DraftSlot.datum` ist jetzt `date | None`).

**Rendering**: neue Methode `DayColumn.is_dateless()` (`core/domain/day_column.py`, Stil wie die übrigen Ableitungsmethoden: `_row_date() is None and bool(inhalt.strip())`). `grid_renderer.py::_apply_ub_border` bekommt einen vorrangigen Zweig (`color_token="danger"`, bereits in jedem Theme vorhanden) vor der bestehenden UB-Prüfung; ein neuer gemeinsamer Helper `_border_thickness()`/`_accent_border_active()` ersetzt die bisher dreifach duplizierte `2 if is_ub else 1`-Berechnung an allen Stellen, die die Rahmenbreite setzen.

**Kleine Konsolidierung nebenbei**: `_extract_primary_link_target`-artige Link-Extraktion war bereits 2× dupliziert (`load_plan_detail_usecase.py`, `query_ub_plan_usecase.py`); für die neue Referenz-Identität wurde eine dritte, gemeinsame Fassung `wiki_links.py::extract_wiki_link_target` ergänzt und beide Bestandsduplikate darauf umgestellt.

**bw-gui-Policy**: `GradeGroupSelector` (`adapters/gui/grade_group_selector.py`) komponiert einen `widgets.Frame` statt ihn zu erben (wie `WeekdayRhythmPicker`), mit `__getattr__`-Delegation an den Container — vermeidet eine neue lokale UI-Basisklasse (`tools/ci/check_ai_guardrails.py`-Guardrail `_check_repo_wide_gui_contracts` hat den ursprünglichen Vererbungs-Versuch zurecht abgelehnt).

**Tests**: 529/529 grün (74 neue: `test_grade_groups.py`, `test_plan_row_placement.py`, `test_row_identity.py`, `test_school_wide_cancellation_{preview,apply,revert,flow,diagnostics}_usecase.py`, `test_bulk_cancellation_coordinator.py`). `tools/ci/check_ai_guardrails.py`: bestanden (ein vorbestehender, nicht blockierender Warnhinweis zu `open-settings`, unverändert).

### Fixed (kritisch, 2026-08-16) — Stundenplanänderung verschluckte den Plan ab `Rhythmus`

Von Nutzer gemeldet anhand einer real beschädigten Datei: nach Übernahme einer Stundenplanänderung endete die Datei direkt nach dem `Rhythmus:`-Block der Frontmatter — schließendes `---`, komplette Plantabelle und alles danach fehlten.

**Ursache**: `plan_repository.py::update_plan_rhythm()` scannt die Datei zeilenweise, um den `Rhythmus:`-Block chirurgisch zu ersetzen (`start_idx`/`end_idx`). Die Schleife brach beim schließenden `---` sofort ab (`break`), **bevor** sie `end_idx` auf dessen Zeilenindex setzen konnte, falls `Rhythmus` das letzte Feld vor `---` war (kein weiteres Feld dazwischen, das `end_idx` schon gesetzt hätte). `end_idx` blieb dadurch `None` und fiel auf den Fallback `len(lines)` zurück — wodurch `lines[end_idx:]` (schließendes `---` + Tabelle + alles danach) beim Zusammenbau der neuen Datei komplett wegfiel. Betroffen war jede Datei, bei der `Rhythmus` das letzte Frontmatter-Feld ist — nach der Migration (Part A/F) der Normalfall, da `Rhythmus` immer zuletzt geschrieben wird und optionale Folgefelder (`Kompetenzen`, `Stundenziel`) meist fehlen.

Fix: beim Erreichen von `---` wird `end_idx` (falls noch offen) zuerst gesetzt, dann erst `break`. Reine Ein-Zeilen-Korrektur der Bedingungsreihenfolge. Neue Tests `tests/test_plan_repository_update_rhythm.py` (Rhythmus als letztes Feld inkl. Tabelle + Freitext-Abschnitt danach bleiben erhalten; Felder nach Rhythmus bleiben unverändert; fehlendes Rhythmus-Feld wirft weiterhin `RuntimeError`) — für diese Methode existierte zuvor kein einziger Test, was den Bug unentdeckt ließ.

**Zusätzlich vom Nutzer gemeldet und mitbehoben**: `apply_timetable_change_usecase.py::execute()` hängte ein neues Rhythmus-Segment über `add_segment()` immer als zusätzliches `ab <Datum> …`-Segment an die bestehenden Einträge an — auch wenn `date_from` faktisch der erste Plantag war (keine frühere Zeile existiert, die das alte Segment noch bräuchte). Ergebnis war ein sinnloses, nie greifendes altes Segment neben einem unnötig datierten neuen. Neue Prüfung `_has_row_before(table, date_from, idx_datum)`: existiert keine Planzeile vor `date_from`, wird der Rhythmus komplett ersetzt statt ergänzt, und die neuen Einträge verlieren ihr `valid_from` (sie gelten dann unconditioned seit Kursbeginn, kein `ab`-Präfix nötig). Tests in `test_apply_timetable_change_usecase.py`: ein Fall mit früherer Zeile (Segment bleibt erhalten, `add_segment`-Pfad), ein Fall ohne (vollständiger Ersatz, `valid_from` entfernt).

455/455 Tests grün, `ruff`/`mypy`/Guardrails ohne neue Findings gegenüber dem Stand vor dieser Änderung.

### Changed (technische Details, 2026-08-15) — `DayColumn`-Objektkapselung (Part K)

Letzte Phase des Rhythmus/Ferien/Archiv-Vorhabens: das bisherige lose `day: dict[str, object]` (bis zu 21 lose String-Keys, teils gespeicherter Rohwert, teils bei jedem Zugriff neu berechneter Wert — für Aufrufer nicht unterscheidbar) wird durch eine echte Domain-Klasse `core/domain/day_column.py::DayColumn` ersetzt. Ablauf laut Supervisor-Vorgabe: erst Callgraph-Analyse aller Leser/Schreiber (Explore-Agent, ~33 Quell- + 15 Testdateien), dann konkreter Modellvorschlag zur Rückfrage, erst danach Umsetzung — alle drei Design-Rückfragen (volle Methodenkapselung statt Minimalvariante, live aus mitgeführter Rhythmus-Referenz statt Precompute-Cache, vollständiges Durchziehen statt Teilmigration) vom Supervisor mit der jeweils gründlicheren Option beantwortet.

**Modell**: `DayColumn` ist ein frozen Dataclass mit rohen Feldern (`row_index`, `datum`, `inhalt`, `thema_ausfall`, `link`, `yaml`, `group_name`, `rhythm`, `hidden_kinds_before`) und ausschließlich parameterlosen Ableitungsmethoden ohne Setter (`is_ferien()`, `stunden()`, `startzeit()`, `is_cancel()`, `is_lzk()`, `is_hospitation()`, `is_unterricht()`, `is_ub()`, `stundentyp()`, `oberthema()`, `plan_oberthema()`, `header_content()`, `content_marker_text()`, `is_valid_unterricht_file()`, `is_link_header()`, `is_unresolved_link()`). Jede Ableitung wird live aus den Rohfeldern berechnet, nie zwischengespeichert — `stunden`/`startzeit`/`is_ferien` sind reine Projektionen aus `rhythm`+`datum` bzw. `thema_ausfall`, keine zweite Zustandsquelle. Einzige Mutation im System: `with_hidden_kinds_before()` (über `dataclasses.replace`) für die Sichtbarkeits-Projektion. Neue geteilte Test-Fabrik `tests/day_column_factory.py::make_day_column(**overrides)` — bewusst ohne synthetische Flag-Parameter (kein `is_cancel=True`); Tests setzen echte Rohfelder (`thema_ausfall="X Grund"` für Ausfall, ein real angelegtes File in `Einheiten/` für LZK/Hospitation, da `is_lzk()`/`is_hospitation()` über `is_valid_unterricht_file()` einen existierenden, in einem verwalteten Verzeichnis liegenden Link voraussetzen).

**Erzeugung**: `load_plan_detail_usecase.py::build_day_columns()` baut die `DayColumn`-Instanzen (einzige I/O-Stelle); `PlanDetailResult.day_columns: list[DayColumn]`.

**Migrierte Konsumenten** (Attributzugriff für Rohfelder, Methodenaufruf für Ableitungen): `topic_sequence_runs.py`, `grid_renderer.py`, `selection_controller.py`, `action_controller.py`, `ui_intent_controller.py`, `row_display_mode_usecase.py`, `save_cell_value_usecase.py`, `column_visibility_projection_usecase.py` (nutzt `with_hidden_kinds_before`), `daily_course_log_usecase.py`, `export_topic_units_pdf_usecase.py`, `sync_topic_sequence_plans_usecase.py`, `lesson_context_controller.py::field_value()` (der zentrale dynamische Feld-Dispatch — jetzt explizite Verzweigung pro Feld statt generischem `getattr`, wie vom Callgraph gefordert), `grid_cell_policy_usecase.py` (bestätigt toter Code, für Konsistenz trotzdem mitgezogen statt gelöscht — Löschen wäre eine größere, hier nicht angefragte Aufräumaktion), `column_reorder_controller.py`, `sequence_field_grid_renderer.py`, `timetable_change_dialog.py`/`timetable_change_usecase.py` (inkl. `column_is_ferien`/`column_is_manual_ausfall`/`column_is_stattfindend`), `toolbar_icon_styler.py`, `action_button_state_usecase.py`, `move_selected_columns_usecase.py`, `cleanup_lzk_expected_horizon_links_usecase.py`, `export_expected_horizon_usecase.py` (dortige lokale `_row_type`/`_row_oberthema`-Duplikate von `DayColumn.stundentyp()`/`.oberthema()` entfernt), `export_lzk_expected_horizon_usecase.py`, `tracked_write_usecase.py`, `editor_controller.py`, `lesson_conversion_controller.py`, `plan_regular_lesson_usecase.py::build_dialog_context()`, `plan_lesson_flow.py`, `main_window.py` (`day_columns`/`raw_day_columns`/`_field_value`), `overview_controller.py::_project_visible_day_columns()`.

**Beim Durchziehen gefundene, bereits vor dieser Umstellung real gewordene Bugs** (der vorherige Zwischenstand — DayColumn-Erzeugung bereits umgestellt, viele Konsumenten noch auf dem alten Dict-Zugriff — hätte beim nächsten produktiven Start dieser Codepfade zu Abstürzen bzw. stillen Fehlfunktionen geführt, unabhängig von dieser Migration selbst):

- `move_selected_columns_usecase.py::find_swap_partner()` rief `day.get("is_cancel", False)` auf einem inzwischen echten `DayColumn` auf → `AttributeError` bei jeder Spalten-Verschiebung/-Auswahl (dieser Pfad wird u. a. von `action_button_state_usecase.compute()` für `can_move_left`/`can_move_right` bei jeder Einzelspalten-Selektion durchlaufen).
- `action_button_state_usecase.py::compute()` und `toolbar_icon_styler.py` prüften defensiv `isinstance(selected_day, dict)`, bevor sie `is_cancel`/`is_lzk`/`is_hospitation`/`link` lasen — mit einem echten `DayColumn` immer `False`, wodurch der komplette Kontext-Button- und Toolbar-Icon-Zustand (LZK/Hospitation/Ausfall-Erkennung, "Fortsetzen"-Icon) still auf einen falschen Default zurückgefallen wäre, ohne Fehlermeldung.
- `tracked_write_usecase.py::capture_current_state()` hatte dieselbe `isinstance(day, dict)`-Guard-Klausel — hätte verlinkte Stunden-Dateien beim Undo/Redo-Tracking (`HistoryUseCase.capture`) still übersprungen.

Alle drei durch direkten Attribut-/Methodenzugriff ersetzt (kein `isinstance`-Guard mehr nötig, `DayColumn` ist der einzige erwartete Typ).

**Verifikation**: 450/450 Tests grün (Ausgangspunkt zu Beginn dieser Phase: 44 fehlgeschlagen/406 bestanden). `ruff check kursplaner tools`: 174 Findings — exakt der Stand vor dieser Änderung (Vergleich per `git stash`), keine neuen. `mypy kursplaner`: 21 Findings gegenüber 32 vorher (die Migration hat nebenbei mehrere vorbestehende dict-typisierte Fehlstellen mit aufgelöst, keine neuen hinzugekommen). `tools/ci/check_ai_guardrails.py`: bestanden (ein vorbestehender, nicht blockierender Warnhinweis zu `open-settings`, unverändert). Kein verbleibender `day.get(`/`day["…"]`/`isinstance(day, dict)`-Zugriff im gesamten `kursplaner/`/`tools/`-Baum (per Grep verifiziert).

### Fixed (technische Details, 2026-08-15) — "Wann"-Zeile bei leeren Einheiten (Part H)

`grid_renderer.py::_field_is_visible_for_day()` hatte eine fest codierte Positivliste `{"inhalt", "stunden", "Oberthema", "Ausfallgrund"}` für Felder, die bei einer noch nicht verlinkten (leeren) Tageszeile trotzdem sichtbar bleiben — geschrieben vor Einführung von `"startzeit"` (Part A) und nie erweitert. Der Wert selbst wurde in `build_day_columns()` bereits unbedingt für jede Zeile berechnet; das Problem lag rein in der Rendering-Sichtbarkeitsprüfung. `"startzeit"` zur Menge ergänzt (Einzeiler). Behebt zwei Symptome: fehlende Zelle in einzelnen unverlinkten Spalten, und das komplette Verschwinden der ganzen "Wann"-Zeile, wenn im Grid gerade keine Spalte verlinkt ist (`_visible_row_defs()` nutzt dieselbe Methode). Test `test_unlinked_day_only_shows_inhalt_stunden_and_oberthema` in `test_row_filter_grid_visibility.py` um `"startzeit"`-Assertion erweitert und umbenannt.

### Fixed (technische Details, 2026-08-15) — Oberthema-Anzeige entschlüsselt (Part I)

Ein Nutzer kann in der YAML einer Unterrichtseinheit `Oberthema:` bewusst als Wiki-Link speichern (Beispiel: `an7sd7.md` hat `Oberthema: "[[11.1 EFl1 Potenzfunktionen]]"`), damit es in Obsidian verlinkt — die YAML-Speicherung bleibt unverändert. Bisher gab der direkte YAML-Lesepfad (`yaml_data.get("Oberthema")`) diesen Rohwert überall unverändert zurück; nur der `plan_oberthema`-Fallback für Zeilen ohne verlinkte Datei war bereits entschlüsselt (via `extract_plan_oberthema`).

**Über reine Kosmetik hinaus gefundener Funktionsbug**: Die Themenfolgen-Erkennung (`topic_sequence_runs.py::compute_topic_sequence_runs`) verglich Oberthema-Werte exakt als String — trug eine Einheit den Klartext und die nächste (gleiches Thema) den Link, riss die Erkennung an der Stelle fälschlich ab. Derselbe Exact-Match-Fehler existierte unabhängig in `export_expected_horizon_usecase.py::_export_rows_for_oberthema` (Kompetenzhorizont-Export filterte Zeilen fälschlich heraus).

**Zentrale Dekodierung statt verstreuter Einzel-Patches**: `core/domain/wiki_links.py` bekommt `strip_group_prefixed_link(raw, group_name)` — die generische "Wiki-Link entfernen + optionalen führenden Gruppennamen-Präfix abschneiden"-Operation, extrahiert aus `plan_table.extract_plan_oberthema` (ruft sie jetzt auf, statt die Logik zu duplizieren). Neuer schmaler Accessor `plan_table.read_yaml_oberthema(yaml_data, group_name)` ist die eine Stelle, die jeder Lesepfad aufruft. `load_plan_detail_usecase.build_day_columns()` stellt dafür jedem `day`-Eintrag zusätzlich `group_name` bereit (bisher nur lokal berechnet, nie mitgeführt).

Umgestellte Lesestellen (nur Lesen/Anzeigen/Vergleichen — Schreibpfade unverändert, die YAML soll den Link behalten): `lesson_context_controller.py::field_value()` (neue Hilfsmethode `_raw_group_name()`, ungesanitized im Gegensatz zu `parse_group_token()`) und sein bytegleiches Duplikat `grid_cell_policy_usecase.py::field_value()` (bestätigt vollständig unbenutzter Code — nirgends in Produktion oder Tests aufgerufen, trotzdem korrigiert statt gelöscht, da das Löschen der ganzen Klasse eine größere, hier nicht angefragte Aufräumaktion wäre); `topic_sequence_runs.py::row_oberthema()` (höchste Priorität, speist Sequenz-Dateiname/-Frontmatter/Export-Untertitel automatisch mit); `lesson_context_query_usecase.py::last_oberthema_before_row()`; `plan_regular_lesson_usecase.py::build_dialog_context()`; `lesson_conversion_controller.py::_unterricht_prefill_values()` (zweite Oberthema-Stelle, die verlinkte-Datei-Override); `export_expected_horizon_usecase.py::_row_oberthema()`/`_export_rows_for_oberthema()`; `daily_course_log_usecase.py::_cells_for_unit()`.

`sequence_planning.py`/`sequence_plan_repository.py`/`export_topic_units_pdf_usecase.py` brauchten keine eigene Änderung — sie konsumieren ausschließlich `run.oberthema`, bereits stromabwärts von `row_oberthema()`.

Tests: `test_wiki_links.py` (`strip_group_prefixed_link`/`read_yaml_oberthema`, Rundtrip, Gruppenpräfix mit/ohne, Klartext unverändert), `test_topic_sequence_runs.py`/`test_export_expected_horizon_usecase.py` je um einen Fall mit gemischter Klartext-/Link-Schreibweise erweitert (muss als eine Sequenz/Export-Gruppe erkannt werden).

### Changed (technische Details, 2026-08-15) — Architektur-Review-Korrekturen (J1–J7)

Ein nachträglicher kritischer Architektur-Review des bereits implementierten Rhythmus/Ferien/Archiv-Features (siehe Eintrag darunter) ergab, dass Split/Merge entgegen der eigentlichen Modellsemantik ("ein Kurstag hat genau eine Einheit") ins neue Rhythmus-Modell integriert statt entfernt worden war. Korrektur (J1, erster Schritt der Review-Nacharbeit):

- **Split/Merge vollständig entfernt**: `core/domain/course_rhythm.py::distribute_hours_over_rows` (verteilte Wochentags-Gesamtstunden auf mehrere Zeilen desselben Datums) ersatzlos gestrichen — stellte technisch funktionierend, aber außerhalb des vorgesehenen Datenmodells, die Möglichkeit mehrerer Einheiten pro Kurstag wieder her. `load_plan_detail_usecase.build_day_columns()` berechnet `stunden`/`startzeit` jetzt direkt aus `hours_for_date`/`start_time_for_date` für das Zeilendatum, ohne Aufteilung auf gruppierte Zeilen.
- `core/usecases/plan_commands_usecase.py`: `split_hour_count`, `split_unit`, `_date_group_row_indices`, `can_merge_date_units`, `merge_units`, `merge_preview`, `MergeResult` sowie die dafür genutzten Hilfsmethoden `_row_date`/`_hours_for_row`/`_row_content` entfernt. Restliche Kommandos (`restore_from_cancel`, `clear_selected_lesson`, `convert_to_ausfall`, `shift_existing_lessons_forward`, `swap_contents`) bleiben unverändert — die Klasse ist ein Mehrzweck-Container, kein Split/Merge-exklusives Modul.
- `core/usecases/split_selected_unit_usecase.py`/`merge_selected_units_usecase.py` gelöscht. `action_button_state_usecase.py` verliert `can_split`/`can_merge` (inkl. der dadurch toten `_to_int`-Hilfsmethode und der `lesson_context_query`-Abhängigkeit, die nur noch für `can_split` gebraucht wurde) sowie die `merge_selected_units`-Abhängigkeit.
- GUI durchgängig bereinigt: `adapters/bootstrap/wiring.py` (Imports/Konstruktion), `action_controller.py` (`split_selected_unit_action`/`merge_selected_units_action` + Feld-Referenzen), `toolbar_viewmodel.py` (Slot-Reihenfolge, Mindestbreiten, `ToolbarActionDefinition`s, Sichtbarkeits-Mapping), `toolbar_icon_styler.py` (Icon-Zuordnung; `assets/toolbar/tb_split.png`/`tb_merge.png` gelöscht), `screen_builder.py` (Breiten-Gruppierung, Kontextmenü-Einträge), `ui_intents.py` (`TOOLBAR_SPLIT`/`TOOLBAR_MERGE`), `ui_intent_controller.py` (Dispatch + Action-Key-Mapping), `resources/shortcuts/shortcut_guide.json` (Strg+T/Strg+M), `help_catalog.py` (Hilfetexte).
- Tests angepasst statt neu geschrieben: `test_action_controller_paste_enablement.py`, `test_shortcut_policy_toolbar.py`, `test_toolbar_viewmodel.py` (Split/Merge-Assertions entfernt), `test_course_rhythm.py` (`test_distribute_hours_over_rows` entfernt). 433 Tests grün, `ruff`/`mypy` ohne neue Findings gegenüber dem Stand vor dieser Änderung.
- CHANGELOG.md: neuer `### Removed`-Eintrag für die entfernten Toolbar-Aktionen.

J2: `tools/migrate_plan_table_schema.py::_derive_rhythm` sammelte bisher je Wochentag alle historischen Nicht-Null-Stundenwerte in einem `Counter` und wählte den häufigsten (bei Gleichstand den größeren) — ein stiller Best-Effort-Fallback für den Fall, dass ein Wochentag über die Kurshistorie hinweg unterschiedliche Stundenwerte trug (z. B. durch eine frühere, nicht dokumentierte Rhythmusänderung). Widerspricht der fachlichen Vorgabe "keine stillschweigende Reparatur unbekannter Zustände" — historische Tabellen kennen noch keine Rhythmus-Segmente, ein Wochentag mit uneinheitlichen Werten ist daher ein echter Fehlerfall, kein zu erratender Normalzustand. Auf `set[int]` je Wochentag umgestellt; mehr als ein Wert löst `ValueError` mit Wochentag + den widersprüchlichen Werten aus, `migrate_plan()` fängt das ab und liefert `"ERROR: ..."` (Batch läuft mit den übrigen Dateien weiter). Bereits migrierte Kurse sind laut Supervisor-Bestätigung unbetroffen (keine bekannten historischen Rhythmuswechsel) — keine Nacharbeit an existierenden Dateien nötig, reine Härtung für künftige Läufe. Neue Tests: `tests/test_migrate_plan_table_schema.py` (konsistenter Rhythmus, widersprüchliche Werte → ERROR + Datei unverändert, Idempotenz, `--dry-run` schreibt nichts).

J3: `content_markers.py::resolve_cancel_state` überschritt die Modulgrenze — das Modul war vorher rein textbasiertes Marker-Parsing (nur `re`-Import), diese eine Funktion nahm aber zusätzlich `lesson_yaml: dict | None` entgegen und kannte `Stundentyp`. Verschoben nach `core/usecases/lesson_context_query_usecase.py::LessonContextQueryUseCase.resolve_cancel_state` (als `@staticmethod`, unverändertes Verhalten/Signatur) — die Klasse kombiniert an anderer Stelle (`last_oberthema_before_row`, `next_lzk_number`) bereits batchgeladene YAML-Daten mit Zeilendaten, dasselbe Muster gilt jetzt auch hier. `content_markers.py` bleibt strikt auf Text-Marker-Funktionen beschränkt; neuer Klassen-Docstring in `lesson_context_query_usecase.py` hält das als Architekturprinzip fest (nicht nur als Einzelfix), damit künftige YAML-bewusste Funktionen von vornherein hierher statt nach `content_markers.py` wandern. Aufrufer (`load_plan_detail_usecase.py`, `plan_overview_query_usecase.py`) auf den neuen Import umgestellt; Tests aus `test_content_markers_ferien.py` nach `test_lesson_context_query_usecase.py` verschoben.

J4: `coerce_lesson_hours(raw, *, default=2)` lieferte an fünf Aufrufstellen (`editor_controller.py::ensure_link_for_day`, `lesson_conversion_controller.py::convert_selected_to_lzk`/`convert_selected_to_hospitation`, `convert_to_lzk_usecase.py::build_dialog_context`, `plan_regular_lesson_usecase.py::build_dialog_context`) einen stillen Default von 2 Stunden, wenn `day["stunden"]`/`stunden_raw` leer oder ungültig war. Analyse: alle fünf Stellen lesen letztlich denselben Wert (`day.get("stunden")`), der seit `Rhythmus` als SSOT nur noch bei einem nicht parsbaren Zeilendatum leer sein kann (gültige Tage haben immer eine abgeleitete Stundenzahl, auch `0` für Ferien-/Nicht-Unterrichtstage — die sind über `text.isdigit()` bereits vom Default-Pfad ausgenommen). Kein Aufrufer hatte einen fachlich legitimen Rohwert-Fall für den Default; `default=2` hätte für eine kaputte Zeile eine erfundene Stundenzahl in eine neu erstellte Stunden-Datei geschrieben, statt den Fehler sichtbar zu machen.

Ersetzt durch `parse_lesson_hours(raw) -> int` (weiterhin eine konsolidierte Stelle für die Parsing-Logik, jetzt aber ohne Default) — wirft `ValueError` bei ungültigem Wert, statt still zu heilen. `DEFAULT_LESSON_HOURS`-Konstante entfernt (keine verbleibenden Aufrufer). Alle fünf Call-Sites umgestellt; keine zusätzliche Fehlerbehandlung an den Aufrufstellen ergänzt (konsistent mit dem bestehenden Muster in diesem Codebase, z. B. `plan_commands_usecase._idx()`, das ebenfalls unbehandelt `RuntimeError` wirft — Tkinters Default-`report_callback_exception` fängt das ab, ohne die App abstürzen zu lassen). Tests: `test_course_rhythm.py` von `test_coerce_lesson_hours_defaults_on_non_digit` auf `test_parse_lesson_hours_parses_valid_digit_string`/`test_parse_lesson_hours_raises_on_invalid_value` umgestellt.

J5: `course_lifecycle.py::last_plan_date` las `row[0]` positionsbasiert statt über `header_map.get("datum")` wie an allen anderen Datums-Zugriffsstellen im Code — im aktuellen 3-Spalten-Schema unschädlich (Datum ist immer Spalte 0), aber inkonsistent. Auf Header-Lookup umgestellt (liefert `None`, falls die Spalte fehlt).

J6: `overview_controller.py::refresh_overview()` löste die Archivierungs-Dateiverschiebung (`ArchiveFormerCoursesUseCase.execute(...)`) bisher als unbenannten Seiteneffekt mitten in der Methode aus — der Name suggeriert reines Rendering. Extrahiert in eine eigene, benannte Methode `sync_course_storage_lifecycle(unterricht_dir)`; `refresh_overview()` ruft sie als expliziten ersten Schritt auf (keine Verhaltensänderung, reine Verantwortungstrennung — Klärung mit Supervisor: die benannte Trennung zählt, nicht zwingend ein Aufruf außerhalb von `refresh_overview()`). Alle neun bestehenden Aufrufstellen von `refresh_overview()` wurden durchgegangen und entsprechen bereits fachlich relevanten Änderungen (Programmstart `main_window.py`, Kurs anlegen über `NewCourseWindow`s `on_success`-Callback, Pfadänderung/-speicherung in `path_settings_controller.py`, manueller Refresh-Button `TOOLBAR_REFRESH`, Undo/Redo in `_refresh_after_history_step`) statt jeder beliebigen UI-Aktion — insbesondere läuft der häufigste Schreibpfad (`lesson_conversion_controller._refresh_after_write`, nach jeder Zell-/Ausfall-/LZK-/Hospitations-Konvertierung) über `_collect_day_columns`/`_refresh_grid_content`, **nicht** über `refresh_overview()`, sodass der Lifecycle-Sync dort korrekt nicht bei jedem einzelnen Zellen-Edit feuert. `docs/ARCHITEKTUR_KERN.md`-Ausnahme-Eintrag für die Datei aktualisiert (Zeilenzahl, Grund).

### Added (technische Details, 2026-08-09) — Rhythmus/Startzeit, Stunden-Spalte entfernt, Ferien-Marker, Kurs-Archiv

Nutzeranfrage: zu jedem Kurs sollte analog zur bestehenden Stunden-Zeile auch eine Startzeit erfassbar/anzeigbar sein (Vorbild: die rein manuelle Obsidian-Eigenschaft `Leiste:`, die vom Code nie gelesen wurde). Daraus entwickelte sich nach Rücksprache ein deutlich größerer Umbau: das neue Startzeit-Feld wird zur einzigen persistenten Quelle für den Wochenrhythmus eines Kurses, wodurch die bisher redundante `Stunden`-Spalte der Plantabelle entfällt; das macht wiederum ein explizites Ferien-Markierungsformat nötig (bisher implizit über `Stunden==0`); dazu kam eine Umbenennung des irreführend benannten Kurs-Erstelldialogs, automatische Kurs-Archivierung und ein kleiner vorgefundener Oberthema-Prefill-Bug.

- **Neues Domain-Modul `core/domain/course_rhythm.py`**: `WeekdayRhythm`-Dataclass (`weekday`, `start_time`, `hours`, `valid_from: date | None`). YAML-Format je Zeile: `["ab" DD-MM-YY] Wochentag HH:MM Stunden` (z. B. `"Mo 12:15 2"`, `"ab 20-04-26 Mo 14:00 1"`), gespeichert als flache String-Liste im neuen Feld `Rhythmus` der Plan-Datei-Frontmatter (`yaml_registry.PLAN_METADATA_SCHEMA`, jetzt required). Flache Liste statt verschachtelter Mapping-Struktur, weil `parse_yaml_frontmatter` ein handgeschriebener Mini-Parser ist, der nur `Key: scalar` und `Key:` + `- item`-Listen kann. Das optionale `ab <Datum>`-Präfix erlaubt mehrere Segmente je Wochentag (z. B. nach einer Stundenplanänderung) — ohne Segmentierung hätte eine Änderung rückwirkend auch die Stunden vergangener Wochen umgeschrieben; `current_segment(entries, on)` löst je Wochentag das zum Datum `on` gültige Segment auf (spätestes `valid_from`, das nicht in der Zukunft liegt). Weitere zentrale Funktionen: `parse_rhythm`/`format_rhythm` (Roundtrip), `hours_for_date`/`start_time_for_date`, `active_weekdays`, `add_segment` (Segment ergänzen, alte Segmente bleiben für vergangene Zeilen erhalten), `distribute_hours_over_rows(total, row_count)` (verteilt Wochentags-Gesamtstunden gleichmäßig auf mehrere Zeilen desselben Datums — Split-Fall, s. u.), `coerce_lesson_hours` (konsolidiert sechs zuvor verstreute Kopien von `int(x) if x.isdigit() else 2`).
- **Stunden-Spalte der Plantabelle entfernt**: Tabelle ist jetzt `Datum | Inhalt | Thema/Ausfall` (3 statt 4 Spalten). `load_plan_detail_usecase.build_day_columns()` ist der zentrale Rewire-Punkt: `day["stunden"]`/`day["startzeit"]` werden nicht mehr aus einer Spalte gelesen, sondern pro Zeile aus dem geparsten `Rhythmus` + dem Wochentag des Zeilendatums berechnet (0/leer für Ferien-Zeilen, sonst `hours_for_date`/`start_time_for_date`; bei mehreren Zeilen desselben Datums — Split — über `distribute_hours_over_rows` aufgeteilt). Die Dict-Keys bleiben bestehen, wodurch alle nachgelagerten Konsumenten (Export, Reststunden-Summe, Tageslog) unverändert weiterlaufen.
  - `core/usecases/plan_commands_usecase.py` (Split/Merge): `split_hour_count`/`split_unit`/`merge_units`/`merge_preview` lesen/schreiben keine Stunden-Spalte mehr — die Stundenzahl einer Datumsgruppe ist durch den Rhythmus fix, unabhängig von der Zeilenanzahl; Löschen der überzähligen Merge-Zeilen gibt dem verbleibenden Keeper automatisch die volle Stundenzahl zurück.
  - Fünf unabhängige `header_map.get("stunden")`-Lookups bereinigt: `lesson_edit_usecase.py` (toter `set_hours_value`-Pfad entfernt, `is_editable` ließ "stunden" ohnehin nie zur Bearbeitung durch), `apply_timetable_change_usecase.py`, `lesson_context_query_usecase.py::selected_row_hours`, `editor_controller.py`, `plan_overview_query_usecase.py` (`remaining_hours`).
  - `save_cell_value_usecase.py`: kompletter `field_key == "stunden"`-Schreibpfad (Confirmation-Plan + Execute-Branch) entfernt, war seit der `is_editable`-Sperre bereits unerreichbar; `SaveCellConfirmationPlan.require_plan_hours_save`/`require_duration_save` mitentfernt (keine Aufrufer mehr).
  - Drei unabhängige "Rhythmus aus Tabellenzeilen ableiten"-Implementierungen (`timetable_change_dialog._infer_day_hours`, `extend_plan_to_next_vacation_usecase._infer_day_hours`, transiente Dialog-Werte) gelöscht — der Rhythmus wird jetzt direkt aus dem persistenten `Rhythmus`-Feld gelesen (`ExtendPlanToNextVacationUseCase` nutzt `current_segment` ab dem Tag nach dem letzten Plandatum).
  - `core/domain/planner.py`: `PlanRow` von `tuple[date, int, str]` auf `tuple[date, str]` verschlankt; `generate_rows`/`create_plan_result` nehmen `weekdays: set[int]`/`rhythm` statt `day_hours: dict[int, int]` entgegen und schreiben keine Stundenzahl mehr.
  - Fünf unabhängige DD-MM-YY-Parser (`timetable_change_usecase`, `apply_timetable_change_usecase`, `extend_plan_to_next_vacation_usecase`, `daily_course_log_usecase`, `timetable_change_dialog`) zu `plan_table.parse_plan_row_date` konsolidiert.
  - `plan_table_file_repository.py` (war mit ~350 Ausführzeilen bereits vor dieser Session über dem 300-Zeilen-Limit, ohne Ausnahme-Eintrag) in reine Markdown-Tabellen-IO (`plan_table_markdown_io.py`, neu: `_split_row`, `_locate_plan_table_block`, `load_last_plan_table`, `save_plan_table`, …) und verbleibende Lesson-YAML-/Link-Operationen gesplittet; re-exportiert alle bisherigen Namen, damit bestehende Importe (`plan_repository.py`, `lesson_repository.py`, `tools/migrate_group_filenames.py`, Tests) unverändert bleiben.
  - `_parse_plan_metadata`/`plan_repository.load_plan_metadata` stringifizierten bisher jeden Metadatenwert (`str(value)`), was das neue listwertige `Rhythmus`-Feld als Python-Listen-Repr-String statt echte Liste zurückgegeben hätte — auf `(value if isinstance(value, list) else str(value))` korrigiert; `PlanTableData.metadata`-Typ entsprechend auf `dict[str, object]` erweitert.
- **Ferien-Marker `X <Grund> X`**: Ferien sind jetzt eine Teilmenge von Ausfall, textuell über ein zusätzliches abschließendes `X`-Token erkennbar (`content_markers.is_ferien_marker`) — ersetzt den bisherigen impliziten `Stunden==0`-Sentinel, der mit der Stunden-Spalte wegfällt. Erkennung tokenisiert den normalisierten Text und verlangt ein *eigenständiges* letztes Token `X`, um Zufallstreffer zu vermeiden (`"X XLAB"` ist kein Ferien-Marker). `content_markers.py` ist die einzige autoritative Stelle: neue Funktionen `build_ferien_marker`, `marker_reason_text`, `resolve_row_ferien_state`, `classify_row_marker`, `resolve_cancel_state`; `build_ausfall_marker` entfernt jetzt zusätzlich ein eventuelles Schluss-X, damit ein zuvor als Ferien markierter Tag beim erneuten Markieren als normaler Ausfall nicht versehentlich `X … X` behält. Konsolidierte Aufrufstellen: `timetable_change_usecase.py` (`column_is_ferien`/`column_is_manual_ausfall`/`_new_row_is_ferien`, vorher 3 unabhängige Implementierungen, teils auf `day`-Dicts, teils auf rohen `PlanRow`-Tupeln), `lesson_conversion_controller.py::_prefill_ausfall_reason_from_content` (reimplementierte bisher die Präfix-Prüfung inline statt `content_markers` zu nutzen — jetzt entfernt), `daily_course_log_usecase.py::_status_for_unit` (3. unabhängiger Klassifizierungspfad, nutzte einen Inhalt-Text-Fallback, der seit der Migration auf `Thema/Ausfall`-Spalte nicht mehr greifen konnte). Der tote `upgrade_legacy_ausfall_marker` (0 Aufrufer im Produktivcode) wanderte ins Migrationsskript, wo er tatsächlich noch gebraucht wird.
  - **Nebenbei behobene, vorgefundene Inkonsistenz**: `load_plan_detail_usecase.py` überschrieb `is_cancel=True` bei YAML-`Stundentyp: Ausfall` auch ohne Text-Marker; `plan_overview_query_usecase.py` (Reststunden-Berechnung) berücksichtigte diesen Override bisher nicht und konnte dadurch von der Detailansicht abweichend zählen. Neue gemeinsame Funktion `content_markers.resolve_cancel_state(headers, row, lesson_yaml)`; `plan_overview_query_usecase.summarize_plan` musste dafür strukturell umgebaut werden (Ausfall-/Reststunden-Berechnung von der ersten Zeilen-Iteration in die zweite, bereits YAML-ladende Iteration verschoben).
  - **Tageslog** (`daily_course_log_usecase.py`): Ferientage tragen weiterhin Status `"ausfall"` (kompatibel zum bestehenden JSON-Format), zusätzlich ein neues Feld `is_ferien` je Einheit.
- **Kurs-Erstelldialog umbenannt**: `NewLessonWindow`/`new_lesson_window.py` → `NewCourseWindow`/`new_course_window.py`, Titel "Neuer Unterricht" → "Neuer Kurs" (legt einen ganzen Kurs an, keine einzelne Stunde). Neues gemeinsames Widget `adapters/gui/weekday_rhythm_picker.py` (`WeekdayRhythmPicker`: Checkbutton + Startzeit-Entry + Stunden-Spinbox je Wochentag) — sowohl `new_course_window.py` als auch `timetable_change_dialog.py` bauten zuvor dieselbe Checkbutton+Spinbox-Struktur unabhängig auf; die Erweiterung um eine Startzeit hätte diese Duplikation verdreifacht. `timetable_change_dialog.py` sammelt beim Übernehmen ein neues, ab dem gewählten Datum gültiges Rhythmus-Segment (`ApplyTimetableChangeUseCase.execute(rhythm_segment=...)` ergänzt es per `add_segment` und persistiert via neuer `PlanRepository.update_plan_rhythm()` — chirurgischer Ersatz nur des `Rhythmus`-Blocks, alle anderen Frontmatter-Felder bleiben unangetastet). Neue Grid-Zeile `("startzeit", "Wann")` in `RowDisplayModeUseCase.COMMON_ROWS`, direkt vor `("stunden", "Wie lange")` — erscheint automatisch in jedem Anzeige-Modus; nicht editierbar (analog zu `stunden`).
- **Kurs-Archiv**: Neues Domain-Modul `core/domain/course_lifecycle.py` mit der vom Nutzer explizit geforderten *einzigen* Definition von "ehemaliger Kurs": `is_former_course(table, today)` (spätestes Plantabellen-Datum liegt vor `today`) — ersetzt die bisherige, andersartige Heuristik `overview_controller._is_former_course` (`has_any_dated_unit ∧ ¬has_upcoming_unit`), die nur eine Anzeige-Filterung ohne physische Verschiebung war. `course_archive_root(unterricht_dir)` zeigt auf `unterricht_dir/-ALT` (**nicht** `_ALT/Kursordner`, wie ursprünglich vom Nutzer beschrieben — der real im Vault vorhandene Ordner heißt `-ALT` mit Bindestrich, Kurse liegen dort direkt ohne weitere Verschachtelung; während der Migration anhand des echten Vault-Inhalts korrigiert).
  - `plan_repository.py::list_plan_markdown_files` scannt jetzt sowohl `unterricht_dir` als auch `unterricht_dir/-ALT` (Cache-Freshness-Entry von `base_mtime_ns: int | None` auf `root_mtime_ns: dict[str, int]` erweitert, damit beide Wurzeln beobachtet werden). `LessonOverviewItem`/`ListLessonsUseCase` bekommen ein `is_archived: bool`-Feld (`course_lifecycle.is_archived_course_path`).
  - Neuer Port `LessonFileRepository.move_directory(source, target)` (verweigert das Zusammenführen zweier Ordner mit `FileExistsError`), neue Use-Case `core/usecases/archive_former_courses_usecase.py::ArchiveFormerCoursesUseCase` — iteriert alle gefundenen Kurse, verschiebt bei Abweichung zwischen `is_former_course` und aktuellem Ort, überspringt den aktuell geöffneten Kurs (`skip_paths`, verhindert Wegschieben der offenen Ansicht) und einen nicht ladbaren/unmigrierten Kurs (wird nie verschoben), invalidiert am Ende einmalig den Plan-Listen-Cache.
  - Trigger: `overview_controller.refresh_overview()` — läuft ohnehin bei jedem Start und nach jedem Schreibvorgang. Bestehender "Ehemalige anzeigen/ausblenden"-Toggle (Toolbar, Strg+Shift+E) bleibt UI-seitig unverändert, `_should_show_course` filtert jetzt aber nach `lesson.is_archived` statt der alten Heuristik.
- **Migrationsskript `tools/migrate_plan_table_schema.py`** (neu, folgt der `tools/migrate_*.py`-Konvention: `--dry-run`, idempotent): bringt einen eigenen, in sich geschlossenen Leser für das alte 4-Spalten-Format mit (produktive `plan_table_file_repository` akzeptiert nach dieser Migration nur noch 3 Spalten + `Rhythmus`-Pflichtfeld). Leitet je Wochentag die häufigste Stundenzahl aus den alten Zeilen ab (Gleichstand → größerer Wert), Startzeit immer `"00:00"` (Nutzerentscheidung — kein Versuch, die alte, rein manuelle `Leiste`-Eigenschaft zu parsen). Rewrite der Marker, solange die alte Stunden-Spalte noch lesbar ist: `Stunden==0` → Ferien-Marker, `Stunden>0` mit bestehendem Ausfall-Marker → auf das kanonische `X <Grund>` normalisiert. `--check` lädt anschließend jede Datei über den neuen strikten Loader gegen. Gegen synthetische Testdaten verifiziert (inkl. Idempotenz, Frontmatter-Feld-Erhalt für nicht betroffene Felder wie `KC-Profil`/`Kompetenzen`) und danach real gegen den Vault gefahren: 10/10 Dateien migriert (6 aktive + 4 archivierte Kurse unter `-ALT`), `--check` bestanden.
- **Oberthema-Prefill-Bugfix** (kleiner, isolierter Fund während der Recherche): `lesson_conversion_controller.py::_unterricht_prefill_values` suchte beim Umwandeln einer leeren Zeile in "Unterricht" das Oberthema ausschließlich rückwärts über bereits verlinkte Vorzeilen (`last_oberthema_before_row`) und ignorierte dabei ein direkt in die aktuelle, noch unverlinkte Zeile eingetragenes Oberthema (verfügbar über `day["plan_oberthema"]`, seit `is_editable()` "Oberthema" schon immer auch ohne Link editierbar macht). Fix: erst der aktuellen Zeile eigener Wert, dann die Rückwärtssuche. Identischer Bug in `plan_regular_lesson_usecase.py::build_dialog_context` im selben Zug mitbehoben (Dedup-Prinzip).
- **Tests**: `test_course_rhythm.py`, `test_content_markers_ferien.py`, `test_course_lifecycle.py`, `test_unterricht_prefill_oberthema.py` (neu). ~15 bestehende Testdateien auf 3-Spalten-Fixtures + `Rhythmus`-Metadaten aktualisiert (u. a. `test_timetable_change_usecase.py`, `test_apply_timetable_change_usecase.py`, `test_daily_course_log_usecase.py`, `test_wiki_links.py`, `test_create_plan_write_modes.py`, `test_plan_overview_with_index.py`, `test_plan_repository_append_rows.py`, `test_save_cell_value_usecase.py`, `test_save_plan_table_stale_file.py`, `test_new_lesson_competencies.py`, `test_new_lesson_form_horizon.py`). Alle 438 Tests grün.

### Added (technische Details, 2026-08-09)

- **Zeilenfelder pro Anzeige-Modus konfigurierbar + neue Ausfallgrund-Zeile** (Nutzeranfrage: der Ausfallgrund war früher Teil der Inhalt-Zeile, ging beim Umbau auf das 4-Spalten-Schema als eigene Sichtbarkeit verloren; zusätzlich wollte der Nutzer die bisherige Ein-Feld-Anzeigen-Checkbox im "Zeilenfelder…"-Dialog durch vier Modus-Checkboxen ersetzt haben):
  - **Datenmodell**: `RowFilterSettings` (`core/usecases/row_display_mode_usecase.py`) von `hidden_fields: frozenset[str]` (global ein/aus) auf `field_mode_overrides: dict[str, frozenset[str]]` umgestellt — ein `field_key` ohne Eintrag behält seine aus `RowDisplayModeDefinition.rows` abgeleitete Standard-Moduszugehörigkeit (`default_modes_for_field()`), ein vorhandener Eintrag ersetzt sie vollständig (`effective_modes_for_field()`) und erlaubt dadurch sowohl Abwählen einzelner Modi als auch Hinzufügen eines Feldes zu einem Modus, in dem es standardmäßig nicht vorkommt.
  - `row_defs_for_mode()`, `field_is_relevant_for_day()`, `is_editable()` bekommen einen optionalen `settings`-Parameter und prüfen Modus-Zugehörigkeit jetzt über `effective_modes_for_field()` statt über die fest verdrahtete `rows`-Liste des jeweiligen `RowDisplayModeDefinition`. Die Sonderregel für `Professionalisierungsschritte`/`Nutzbare Ressourcen` (nur bei Unterricht + vorhandenem UB-Link) bleibt bewusst hart codiert und nicht durch Overrides erweiterbar — beide Felder hängen technisch an UB-Daten, die nur für verlinkte Unterrichtsstunden geladen werden; ein Override auf einen anderen Modus hätte dort ohnehin nie einen Wert geliefert.
  - Aufrufer durchgereicht: `grid_renderer.py` (`_field_is_visible_for_day()`, Zellrendering), `selection_controller.py` (Tastaturnavigation, dort auch die bisher separate `row_filter_settings.is_visible()`-Prüfung entfernt — sie ist jetzt vollständig in `is_editable()`/`field_is_relevant_for_day()` integriert, keine doppelte Filterlogik mehr), `editor_controller.py`, `ui_intent_controller.py` (3 Stellen), `save_cell_value_usecase.py::build_runtime_context()` (neuer `row_filter_settings`-Parameter), `main_window.py` (`self.row_defs` wird jetzt auch bei `_set_row_filter_settings()` neu berechnet, nicht nur bei `_set_row_mode()` — notwendig, da ein Feld durch einen Override jetzt auch im aktiven Modus neu auftauchen kann).
  - `_field_is_visible_for_day()` in `grid_renderer.py`: Die bisherige Kommentar-Garantie ("Zeilenfilter vor Unlinked-Guard prüfen, sonst lässt sich Inhalt bei unverlinkten Tagen nicht ausblenden") wurde in die jetzt modus-bewusste Prüfung übernommen — der Unlinked-Guard-Fallback (`{"inhalt", "stunden", "Oberthema", "Ausfallgrund"}`) läuft weiterhin durch `field_is_relevant_for_day()`, statt sie zu umgehen.
  - **Neue Zeile "Ausfallgrund"**: `AUSFALL_ROWS` um `("Ausfallgrund", "Ausfallgrund")` ergänzt. `lesson_context_controller.py::field_value()` liefert den bereits beim Laden berechneten Grund (`day["header_content"]`, gleiche Quelle wie der Kopfzeilen-Text) nur auf Ausfall-Tagen, sonst leer. Read-only (Nutzerentscheidung): `"Ausfallgrund"` zur nicht-editierbaren Feldmenge in `is_editable()` hinzugefügt — Ändern weiterhin nur über "Als Ausfall markieren" (Markertext `X <Grund>` in der `Thema/Ausfall`-Zelle). In `grid_renderer.py` zusätzlich (wie `Vertretungsmaterial`) von der Ausfall-Grau-Einfärbung (`canceled_visual`) ausgenommen, da es der eigentliche Inhalt der Ausfall-Spalte ist, nicht eine ausgegraute Regelspalte.
  - **RowFilterDialog** (`adapters/gui/row_filter_dialog.py`): vier `Checkbutton`-Spalten (U/L/A/H) statt einer "Anzeigen"-Spalte, vorbelegt aus `effective_modes_for_field()`. Pfeiltasten-Navigation von 1D (hoch/runter) auf 2D (zusätzlich links/rechts zwischen den vier Modus-Spalten) erweitert. `_accept()` nimmt ein Feld nur in `field_mode_overrides` auf, wenn die gewählte Modus-Menge von `default_modes_for_field()` abweicht, um die Persistenzdatei schlank zu halten.
  - **Persistenz** (`core/config/ui_preferences_store.py`): neues JSON-Format `{"field_mode_overrides": {"<field>": ["<mode>", ...]}}`. `load_row_filter_settings()` migriert das alte `{"hidden_fields": [...]}`-Format automatisch (jedes global versteckte Feld → Override auf leere Modus-Menge), damit bestehende Nutzer-Einstellungen (Feature erst vom 2026-08-04) beim ersten Start nach dem Update nicht stillschweigend verloren gehen.
  - Tests: `test_row_filter_settings.py` (Datenmodell + Persistenz-Roundtrip + Migrationstest), `test_row_filter_grid_visibility.py` (u. a. neuer Test, dass ein Feld per Override zusätzlich in einem fremden Modus erscheinen kann, sowie Ausfallgrund-Sichtbarkeit), `test_row_filter_navigation.py`, `test_lesson_context_controller.py` (Ausfallgrund-`field_value()`), `test_main_window_intents.py`/`test_selection_controller.py` (Stub-Signaturen an den neuen `settings`-Parameter angepasst).

### Fixed (technische Details, 2026-08-08)

- **Externe Änderungen vor/nach der Einheitentabelle gingen beim nächsten Speichern aus Kursplaner verloren**: `self.app.current_table` wird beim Auswählen eines Kurses einmalig geladen (`overview_controller.load_selected_table` → `load_last_plan_table`), inklusive `source_lines`/`start_line`/`end_line` als Snapshot des kompletten Dateiinhalts. Jede Speicherung aus der App (`save_plan_table`) schrieb bisher `source_lines[:start_line] + neue_tabelle + source_lines[end_line+1:]` zurück — basierend auf diesem beim Laden eingefrorenen Snapshot, unabhängig davon, ob sich die Datei seitdem extern geändert hatte. Bearbeitete der Nutzer die `.md`-Datei direkt (z. B. in einem externen Editor), während Kursplaner den Kurs schon geladen hatte, überschrieb die nächste beliebige Zell-Speicherung (Inhalt, Stunden, Oberthema, …) die externe Änderung wieder — nicht spezifisch für eine Feld-Art, sondern jede Speicherung war betroffen.
  - Fix: `PlanTableData` bekommt zwei neue Felder `source_mtime_ns`/`source_size` (Datei-Signatur zum Ladezeitpunkt, ausschließlich für `plan_table_file_repository.py` gedacht, siehe Docstring dort). `load_last_plan_table()` setzt sie beim Laden. `save_plan_table()` vergleicht sie vor dem Schreiben billig gegen den aktuellen Datei-Stand (`_file_signature()` – nur `stat()`, kein Volleinlesen); weichen sie ab, liest sie die Datei frisch ein und übernimmt `source_lines`/`start_line`/`end_line`/`had_trailing_newline` neu (per `_locate_plan_table_block()`, aus `load_last_plan_table()` herausgezogen, um die Tabellen-Lokalisierung nicht zu duplizieren) – die im Speicher editierten `rows` bleiben dabei unangetastet, da sie die eigentliche Nutzeraktion sind. Nach dem Schreiben wird die Signatur auf den neuen Datei-Stand aktualisiert, damit die nächste Speicherung nicht fälschlich wieder als "extern geändert" gilt.
  - Kapselung: Nur `plan_table_file_repository.py` kennt das Signatur-Konzept; alle anderen Aufrufer (`FileSystemPlanRepository`, `SaveCellValueUseCase`, GUI-Controller) rufen `save_plan_table(table)` unverändert auf.
  - Tests: `tests/test_save_plan_table_stale_file.py` (neu) – Regressionstest für den gemeldeten Fall (externe Notiz vor der Tabelle bleibt nach Zell-Speicherung erhalten) sowie ein Test, der belegt, dass bei unveränderter Datei kein unnötiges Neu-Einlesen stattfindet (`source_lines`-Objektidentität).
  - `CHANGELOG.md`: Eintrag ergänzt, da nutzersichtbarer Datenverlust betroffen war.

- **Toolbar-Icon-GC-Bug (Tkinter `PhotoImage`-Referenz)**: `toolbar_icon_styler.py::apply_state_overrides()` erzeugte pro Aufruf ein neu eingefärbtes Icon in einer lokalen Variable und rief `button.configure(image=img, ...)` auf, ohne `img` dauerhaft zu referenzieren — Tkinter speichert bei `configure(image=...)` nur den internen Tcl-Bildnamen, sodass das Bild sofort nach GC verschwand, während der Button noch darauf zeigte. Regression aus Commit `3a4f58e` (Principle-D-Migration), die die vorherige Persistenz (`self.app.toolbar_button_images`) ersatzlos entfernt hatte.
  - Fix: neue Hilfsfunktion `bw_gui.theming.retain_icon_override(button, photo)` in `bw-gui/src/bw_gui/theming/_widget_utils.py` — sucht den passenden Eintrag in der bereits bestehenden `_icon_button_registry` (jeder über `icon_button()` erstellte Button ist dort schon erfasst) und hält `photo` dort als reinen GC-Keep-Alive-Slot (`override_photo`), bevor sie `button.configure(image=photo)` aufruft. Bewusst keine neue, separate Cache-Struktur (erwogen: `dict[int, PhotoImage]` keyed by `id(button)`) — hätte doppelte Zustandsverwaltung für dieselben Buttons bedeutet und wäre fehleranfällig gewesen, da eine von Python wiederverwendete `id()` eines zerstörten Widgets auf ein späteres, unabhängiges Objekt matchen könnte.
  - `toolbar_icon_styler.py::apply_state_overrides()` nutzt den neuen Helper an beiden bisherigen `configure(image=...)`-Stellen (Disabled-Färbung, State-Swap-Icons).
  - Betrifft die geteilte `bw_gui`-Lib (auch von blattwerk, namenfit, tools4school, korrektor genutzt) — additive Änderung, keine bestehende Signatur geändert.

- **Feiertags-/Ferien-Kalenderdaten**: Ursprünglicher Verdacht des Nutzers ("Feiertage werden nicht beachtet") per Testlauf gegen die echten ICS-Dateien widerlegt — `load_events_from_ics_files()`/`generate_rows()` markieren Feiertage korrekt, sobald sie im berechneten Datumsbereich liegen; der konkret beobachtete Fall lag an einem zu kurzen erzeugten Zeitraum, kein Code-Defekt. Die vom Nutzer unabhängig davon angeforderte Absicherung wurde trotzdem umgesetzt:
  - `new_lesson_window.py::_run()`: fehlende Kalenderjahre lösen jetzt vor dem Erfolgs-Popup ein eigenes `messagebox.showwarning(...)` mit Downloadhinweis (ferienwiki.de, Dateinamenskonvention) aus, statt nur als Anhängsel im Erfolgstext zu erscheinen.
  - `DEFAULT_CALENDAR_DIR` (zeigte auf den nicht mehr existierenden Ordner `Code/schulhelfer/...`) aus `core/config/settings.py` entfernt. Pfade sind reine lokale Konfiguration, kein Code-Fallback (Nutzervorgabe). `path_store.py::validate_paths()` bekommt einen neuen optionalen `raw_values`-Parameter und meldet einen leeren Rohwert jetzt explizit als "nicht konfiguriert"-`PathIssue`, statt dass ein leerer String über die Pfadauflösung ggf. zufällig auf einen existierenden Ordner (`WORKSPACE_ROOT`) auflöst und die Prüfung fälschlich besteht. Greift automatisch über den bereits vorhandenen Startup-Flow `ensure_paths_interactive()`.
  - `new_lesson_form_usecase.py::_ferien_starts()` lud bisher ein 4-Jahre-Fenster (`{start-1, start, start+1, start+2}`) für die Formular-Vorschau, während `create_plan_usecase.py` für die tatsächliche Planerstellung ein 3-Jahre-Fenster (`{start, start+1, start+2}`) nutzt. Das Jahr `start-1` wurde nachweislich nie ausgewertet (sowohl `find_next_halfyear_boundary_start` als auch der Ergebnisfilter berücksichtigen nur `start_date <= start`) — auf 3 Jahre angeglichen.
  - **Nebenbei entdeckt und mitkonsolidiert**: `core/config/path_store.py` lag mit ~308 ausführbaren Zeilen bereits vor dieser Session über dem 300-Zeilen-Limit, ohne in der Ausnahme-Tabelle (`ARCHITEKTUR_KERN.md` Abschnitt 28) zu stehen. Statt die Datei unreflektiert als weitere Ausnahme einzutragen, wurde geprüft, ob sich Logik von Daten trennen lässt — `PATH_FIELD_DEFINITIONS` (Dataclass `PathFieldDefinition` + Tupel mit Hilfetexten, ~90 Zeilen reine Daten) nach neuem, vollständig datenhaltigem Modul `core/config/path_field_definitions.py` ausgelagert. `path_store.py` re-exportiert alle bisherigen Namen (`*_KEY`-Konstanten, `PathFieldDefinition`, `PATH_FIELD_DEFINITIONS`, `PATH_FIELD_BY_KEY`) unverändert, sodass alle ~20 bestehenden Importstellen (`action_controller.py`, `new_lesson_window.py`, `subject_source_repository.py`, `tools/migrate_*.py`, u. a.) unangetastet bleiben. `path_store.py` liegt jetzt bei ~243 Zeilen, keine Ausnahme mehr nötig.

- **Oberthema ging beim Stundenplanwechsel verloren**: `TimetableChangeUseCase._build_draft_slots()` übertrug beim Umbauen des Stundenplans nur `day["inhalt"]` alter Einheiten; das `Thema/Ausfall`-Zellfeld (Oberthema-Kodierung für noch nicht angelegte Einheiten, siehe `plan_table.py::extract_plan_oberthema`) wurde nirgends mitgenommen. `DraftSlot` hatte dafür kein Feld; `ApplyTimetableChangeUseCase._build_row()` beschrieb für normale Slots nur `idx_inhalt`, sodass die alte `Thema/Ausfall`-Zelle beim Splicen (`_splice_rows`) ersatzlos verloren ging.
  - Erster Entwurf (ein isoliertes `thema_ausfall`-Feld an `DraftSlot`) verworfen: `_build_row()` schreibt die Thema/Ausfall-Spalte bereits für Ferien/Ausfall aus `slot.ausfall_reason` (transformiert über `format_outage_note`/`build_ausfall_marker`) — ein drittes, anders benanntes Feld hätte das Spalten-Mapping unübersichtlicher gemacht statt klarer. Stattdessen `DraftSlot.oberthema_cell: str` mit Docstring, der die vollständige Feld→Spalten-Zuordnung aller drei Felder dokumentiert.
  - Bewusst der **rohe** `day["thema_ausfall"]`-Zellwert übernommen (kein Re-Encoding über `sync_thema_ausfall_to_plan_row`, das ein bereits geladenes `yaml_data` mit `Stundentyp` einer real verlinkten Datei erwartet, die eine noch nicht angelegte Einheit per Definition nicht hat).
  - `timetable_change_usecase.py::_build_draft_slots()`: `pending_contents` von reinen `inhalt`-Strings auf Tupel `(inhalt, thema_ausfall)` umgestellt.
  - `apply_timetable_change_usecase.py::_build_row()`: schreibt `slot.oberthema_cell` zusätzlich in `idx_thema_ausfall`, wenn gesetzt.
  - `timetable_change_dialog.py::_refresh_right_tree()` zeigt ein gesetztes `oberthema_cell` jetzt im Vorschau-Treeview an (`extract_plan_oberthema`, analog zu `strip_wiki_link(slot.content)`) — vorher wäre der Wert für den Nutzer im Dialog unsichtbar geschrieben worden.
  - `_place_displaced_content()`/`_on_remove()`/`_on_swap()` berücksichtigen `oberthema_cell` jetzt konsistent bei "ist Slot leer/verschiebbar"-Prüfungen bzw. tauschen/leeren es zusammen mit `content`, damit die Kopplung (Inhalt+Oberthema stammen von derselben alten Einheit) nicht durch manuelle Dialog-Aktionen auseinandergerissen wird.
  - **Konsolidierung der "ist leer"-Heuristik**: `ColumnVisibilityProjectionUseCase._is_empty_day()` (steuert die "Leer"-Zeilenfilterung im Grid) prüfte bisher nur `inhalt`/`link`/`yaml`-Payload, nicht das Oberthema — nutzt jetzt zusätzlich die bereits existierende, an anderer Stelle mehrfach genutzte `row_oberthema()` (`core/domain/topic_sequence_runs.py`). Geprüft und bewusst **nicht** zu einer gemeinsamen Funktion mit den `DraftSlot`-Checks zusammengezogen (andere Datenform: `day`-Dict vs. `DraftSlot`, keine echte Dopplung). `ApplyTimetableChangeUseCase._collect_old_contents()` (Basis der "Schatteneinheiten"-Warnung) bewusst unverändert gelassen, da sie verwaiste verlinkte Dateien meldet, kein allgemeiner Leer-Check ist.
  - Tests: `tests/test_timetable_change_usecase.py::test_compute_carries_oberthema_of_not_yet_created_unit` (neu), `tests/test_apply_timetable_change_usecase.py::test_stattfindend_slot_with_oberthema_writes_thema_ausfall_cell` (neu), `tests/test_column_visibility_projection_usecase.py` (Helper um `plan_oberthema`-Parameter erweitert).

- **Vorbestehende Testausfälle behoben (auf Nutzeranfrage nach Meldung, separat von den drei Bugfixes)**: `tests/test_selection_controller.py` (4 Tests) und `tests/test_load_last_ub_insights_usecase.py::test_execute_ignores_same_day_ub_before_configured_cutoff` schlugen bereits auf `main` fehl.
  - `_SelectionAppStub` fehlten `grid_renderer` (`_apply_cell_selection_style`) und `_is_rebuilding_grid`, seit die Fast-Path-Erweiterung von Commit `4555a8f` (2026-08-04, Grid-Navigation) diese in `set_selected_cell()` liest; `_ActionControllerSpy` fehlte zusätzlich `schedule_action_controls_update()`. Reine Stub/Produktionscode-Drift, kein echter Bug.
  - Die beiden Cutoff-Tests in `test_load_last_ub_insights_usecase.py` nutzten noch das alte UB-Dateinamensformat (`"UB yy-mm-dd Titel.md"`), das seit `UbStem` (Commit `08c0d32`, "UB-Dateinamen vereinfacht") nicht mehr geparst wird — `parse_ub_date_from_stem` lieferte `None`, wodurch der Cutoff-Filter in `_latest_for_domain`/`_latest_sections` komplett übersprungen wurde (Guard `if ub_date is not None and not ...`). Der "nach Cutoff"-Test bestand dadurch nur zufällig, der "vor Cutoff"-Test schlug sichtbar fehl. Auf das neue Format (`"ub yy-mm-dd.md"`) umgestellt.
  - Beide Fixture-Lücken sind reine Testdrift, keine Produktionsbugs — Produktionscode unverändert.

- **Strg+Z reagierte nach Zell-Commit per Fremdklick nicht mehr, obwohl der Button ging**: `ui_intent_controller.py::intent_global_click_commit_cell()` (global an `<Button-1>` gebunden) committet eine aktive Zellbearbeitung beim Klick auf ein beliebiges anderes Widget, rief dafür aber unbedingt `_leave_edit_mode_to_cell(set_grid_focus=False)` auf — der Tk-Tastaturfokus blieb dadurch auf dem committeten (nicht mehr editierten) Zell-`ui.Text`-Widget hängen, sobald das Klickziel selbst nicht fokussierbar genug war (z. B. ein `ttk.Button`). Der generische Shortcut-Pfad (`screen_builder.py::_build_shortcut_handler`) blockte Strg+Z danach fälschlich als "Fokus in Textfeld" (`allow_when_text_input=False`, bewusst so für echtes Zell-Editieren). Der Toolbar-Button war nicht betroffen, da sein `command`-Callback `_emit_intent` direkt ohne Fokus-Prüfung aufruft — eine Divergenz von Button- und Shortcut-Ausführbarkeitsquelle, die Architektur-Abschnitt 5 (Adapter) eigentlich ausschließt.
  - Fix: `set_grid_focus` wird jetzt aus `not self._is_editable_widget(clicked_widget)` abgeleitet — Klick auf ein anderes Eingabefeld lässt dessen eigene Fokussierung unangetastet (unverändertes Verhalten), Klick auf alles andere holt den Fokus zurück aufs Grid.
  - Test: `tests/test_ui_intent_controller_global_click_commit.py` (neu, 2 Tests: nicht-editierbares Klickziel setzt Grid-Fokus zurück, editierbares Klickziel lässt Fokus unangetastet — Regressionsschutz für beide Richtungen).

- **Escape schloss mehrere Popups nicht bei fokussiertem Textfeld, und leakte bei einem simplen Textprompt-Popup zusätzlich ins Hauptfenster**: Zwei getrennte Ursachen, beide an der Wurzel (nicht nur an den gemeldeten Stellen) behoben, da beide in geteilter Infrastruktur lagen, die von mehreren Stellen/Projekten dupliziert bzw. mitgenutzt wird:
  - **bw-gui** (`bw-gui/src/bw_gui/dialogs/scrollable_popup.py::ScrollablePopupWindow._handle_escape_request()`): rief bei fokussiertem Entry/Text/Spinbox/Combobox nur `self.focus_force()` auf das ohnehin schon fokussierte Popup-Fenster auf — nachweislich (per echtem Tk-Testlauf verifiziert) wirkungslos, kein Widget-Fokuswechsel, Escape schien beim Tippen nichts zu tun. Vereinfacht auf ein unbedingtes `return self._request_close()`. Kursplaners eigene `ScrollablePopupWindow`-Subklasse (`kursplaner/adapters/gui/popup_window.py`, Basis für praktisch alle Kursplaner-Dialoge inkl. `LessonBuilderDialog`/Unterrichtseinheitcreator) hatte dieselbe Logik lokal dupliziert ("Keep class-hook resolution ... for test/runtime parity") — Override komplett entfernt, erbt jetzt direkt das reparierte Basisverhalten. Zwei weitere Kursplaner-Dialoge (`LessonKompetenzenSelectionDialog`, `LessonStundenzielSelectionDialog` in `lesson_builder_dialog.py`) hatten das Problem bereits einzeln über eigene `_on_escape`-Overrides umgangen — diese Overrides sind jetzt ebenfalls redundant und wurden entfernt (inkl. der zugehörigen `self.bind("<Escape>", ...)`-Aufrufe), statt als totes Duplikat liegen zu bleiben.
  - **bw-gui** (`bw-gui/src/bw_gui/dialogs/service.py::TextPromptDialogService.askstring()`): rief den nackten `tkinter.simpledialog.askstring()` auf; dessen `Dialog.cancel()` gibt `None` statt `"break"` zurück, wodurch ein Escape-Tastendruck im Popup nicht dort stoppte, sondern bis zum globalen `bind_all("<Escape>")`-Handler der aufrufenden App weiterlief (in Kursplaner: normale Zell→Spalte→Kurs-Eskalation auf dem Hauptfenster, bzw. bei einem im Stundenplanänderung-Dialog verschachtelten Aufruf sogar Schließen dieses übergeordneten Dialogs). Neue Klasse `_EscapeSafeQueryString(tkinter.simpledialog._QueryString)` überschreibt nur `cancel()` um zusätzlich `"break"` zurückzugeben; alle bisherigen Kwargs (`initialvalue`, `parent`, …) bleiben unverändert unterstützt. Betrifft alle 7 `simpledialog.askstring`-Aufrufstellen in Kursplaner (u. a. "Einheit umbenennen", Ausfallgrund-Eingabe) sowie alle anderen bw-gui-Projekte (blattwerk, korrektor, tools4school, namenfit).
  - `docs/ARCHITEKTUR_KERN.md` Abschnitt 28: `lesson_builder_dialog.py` (~785 Zeilen, lag schon vorher über dem Limit) als neue Ausnahme nachgetragen; `ui_intent_controller.py`-Zeilenzahl aktualisiert.
  - Nicht gefixt: Escape tat in der UB-Übersicht ("UB-Ansicht", Strg+Shift+U) ebenfalls nichts, obwohl Code-Analyse und mehrere echte Tk-Testläufe (auch mit der echten `ScrollablePopupWindow`-Klasse) dort ein korrekt funktionierendes Escape-Handling zeigen. Kein Kursplaner-seitiges Pflaster eingebaut (Nutzerentscheidung); wird nach diesem Fix live nachgetestet, ob sich das Problem mit der bw-gui-Basisklassen-Reparatur miterledigt hat.
  - Tests: `bw-gui/tests/test_scrollable_popup.py`, `bw-gui/tests/test_dialog_services.py` (neuer Test für `_EscapeSafeQueryString.cancel()`, alter Test auf neue Implementierung umgestellt), `tests/test_popup_window_escape_focus.py` (Kursplaner) angepasst; `tests/test_lesson_selection_dialog_escape.py` entfernt (testete ausschließlich die jetzt entfernten `_on_escape`-Overrides).

### Fixed (technische Details, 2026-08-07)

- **6 vorbestehende, unabhängige Lint-/Architektur-Befunde behoben** (aufgefallen bei der Verifikation des safe_read-Refactorings vom Vortag, jeweils eigener Commit):
  - Ruff I001: unsortierter Import-Block in `plan_table_file_repository.py` (zwei separate `lesson_directory`-Imports zusammengeführt).
  - mypy: `expected_horizon_markdown_renderer.py::_merge_with_existing()` nutzte `dict[str, object]` für heterogene Zeilen-Einträge, wodurch jeder Feldzugriff auf `object` widened wurde (4 Fehler). Neues `TypedDict` `_PlannedRow` behält die Subscript-Syntax bei.
  - mypy: fehlende Typannotation für `initial` in `plan_table_file_repository.py` ergänzt (`dict[str, object]`, passend zu `LessonYamlData.data`).
  - mypy: `subject_source_repository._subject_roots()` – `fachinhalte_root`/`fachdidaktik_root` explizit als `Path | None` annotiert. Kein Laufzeit-Bug (beide Aufrufer behandeln `None` bereits korrekt), reines Typinferenz-Artefakt, das nur im Full-Package-mypy-Lauf sichtbar wird, nicht pro Einzeldatei.
  - **`tools/ci/check_infra_imports.py`-Layering-Verstöße behoben (3 Dateien)**: `timetable_change_usecase.py` typisierte `calendar_repo` auf die konkrete Infra-Klasse statt auf das bereits passende `CalendarRepository`-Port-Protocol (reiner Typ-Fix). `save_cell_value_usecase.py` importierte die freie Funktion `sync_thema_ausfall_to_plan_row` direkt aus `infrastructure` – neue Methode gleichen Namens auf `PlanRepository`-Port/`FileSystemPlanRepository` (reiner Delegat, analog zum bestehenden `save_plan_table`-Muster). `archive_past_lesson_files_usecase.py` importierte `get_row_link_path` direkt – Konstruktor-Injection von `LessonRepository` nachgerüstet (Port-Methode `resolve_row_link_path` existierte bereits), `wiring.py`/`GuiDependencies` um ein Feld erweitert, `main_window.py` nutzt jetzt `dependencies.archive_past_lesson_files_usecase` statt Selbst-Instanziierung. `tools/ci/check_infra_imports.py` liefert wieder exit 0.
  - **`tools/ci/check_ai_guardrails.py`-Drift korrigiert**: `_check_shared_ui_contract_hardening()` verlangte seit Commit `73d4f8f` `self._shared_menu_bar = SharedCustomMenuBar(...)` in `screen_builder.py` – dieser Code wurde jedoch am 26.07. in Commit `75db01d` bewusst als toter Code entfernt (`KursplanerApp` liefert Menüdefinitionen seitdem über `build_menu()`/`section_spec` an `BwBaseWindow`, das `CustomMenuBar` intern selbst aufbaut), ohne das CI-Gate anzupassen. Seit Juli prüfte das Gate also eine absichtlich nicht mehr existierende Stelle. Korrektur: Die Prüfung verifiziert jetzt `main_window.py` (`class KursplanerApp(BwBaseWindow)`, `def build_menu(self)`, `from bw_gui.menu import section_spec`) statt der entfernten Stelle in `screen_builder.py`; zusätzlich `_forbid_substring` ergänzt, das eine künftige zweite, mit `BwBaseWindow` konkurrierende Menü-Instanz in `screen_builder.py` verhindert.
  - Kein `CHANGELOG.md`-Eintrag, da alle 6 Punkte rein interne Tooling-/Architektur-Korrekturen ohne Nutzersicht sind.

### Fixed (technische Details, 2026-08-06)

- **Duplizierte `except Exception:`-Fehlerbehandlung beim Datei-Lesen im Repository-Layer konsolidiert**: `except Exception: return <default>` rund um `read_text()`/`json.loads()` war unabhängig an 8 Stellen in 8 Dateien dupliziert (`file_relation_registry_repository.py`, `lesson_index_repository.py` (2x), `plan_table_file_repository.py`, `subject_source_repository.py`, `expected_horizon_markdown_renderer.py`, `app_state_store.py`, `ui_preferences_store.py`, `path_store.py`) — jeweils leicht anders geformt, ohne gemeinsame Basis. Neues Modul `bw_libs/safe_read.py` (Read-Pendant zu den bestehenden `atomic_write_text`/`atomic_write_json`-Helfern in `bw_libs/app_paths.py`) bündelt das Muster in einer einzigen Stelle: `read_or_default(read_fn, default)` ist der generische Kern (ersetzt alle bisherigen `except Exception:`-Blöcke), `read_text_or_default`/`read_json_or_default` sind Convenience-Wrapper für die häufigsten Fälle. Zusätzlich neue typisierte Exception-Hierarchie (`RepositoryReadError` → `FileReadError`, `FileParseError`) für `read_text()`/`read_json()`, falls zukünftige Aufrufer zwischen "Datei fehlt" und "Datei ist korrupt" unterscheiden wollen — aktuell nutzt das niemand, aber die default-liefernden Wrapper bauen darauf auf.
  - **Bugfix nebenbei**: `subject_source_repository._write_manifest()` verschluckte bisher auch Schreibfehler von `atomic_write_json()` (widersprach der sonst überall geltenden Konvention "Writes propagieren Fehler", die restlichen Write-Pfade im Projekt fangen nie ab). Der try/except wurde entfernt; Schreibfehler propagieren jetzt wie überall sonst.
  - Bewusst nicht angefasst: `path_store._contains_markdown_files()` (nutzt `rglob`+`StopIteration`, kein Text/JSON-Read, strukturell anderes Muster), `adapters/gui/action_controller.py:273-278` (GUI liest eine Datei direkt statt über ein Repository — eigener Layering-Verstoß, kein Duplikations-Bug), sowie die ca. 40 übrigen `except Exception`-Stellen in `adapters/gui/*.py`/`core/usecases/*.py` (legitimes anderes Muster: Exception-Boundary an der GUI, übersetzt Use-Case-Fehler in `messagebox.showerror`).
  - Tests: `tests/test_safe_read.py` (neu, deckt `read_text`/`read_json`/`read_or_default`/Convenience-Wrapper ab), `tests/test_subject_source_repository.py` (neu, Regressionstest für den Write-Bugfix).
- **Einheiten blieben nach Löschen/Ändern ihres Oberthemas in der Sequenz-Export-Tabelle stehen**: `SyncTopicSequencePlansUseCase.execute()` iterierte bisher ausschließlich über die *aktuell* erkannten Läufe (`compute_topic_sequence_runs()`) und übersprang jeden mit `member_count < MIN_SEQUENCE_MEMBER_COUNT` — verschwand der Oberthema-Text einer Einheit (gelöscht oder geändert) und fiel der zugehörige Lauf dadurch weg oder unter die Mindestgröße, wurde die zugehörige Sequenzdatei nie wieder besucht, ihre `## Export`-Tabelle blieb veraltet. Die Verknüpfung Einheit↔Sequenzdatei ist reiner Text-Abgleich (kein persistentes Link-Feld), sodass sich "die alte Datei" nach dem Löschen des Texts nicht mehr aus dem aktuellen Zustand rekonstruieren lässt.
  - Lösung ist bewusst zustandslos statt gecacht: `SyncTopicSequencePlansUseCase._prune_stale_sequence_documents()` prüft bei jedem Durchlauf die *tatsächlich* im `Sequenzen/`-Ordner vorhandenen Dateien (`FileSystemSequencePlanRepository.list_sequence_documents()`) gegen die aktuell qualifizierenden Oberthema-Texte — kein gemerkter "letzter Zustand", der von der Realität abweichen könnte. Jede Datei, deren `Sequenzname`-Frontmatter (`read_sequence_name()`) nicht mehr unter den aktuell qualifizierenden Läufen ist, wird geleert (`SyncSequenceExportTableUseCase.execute(..., rows=[])`) und via `delete_if_trivial()` gelöscht, falls sie danach auch sonst keinen Inhalt mehr trägt.
  - Deckt jede Änderungsart automatisch ab (Zell-Edit, Merge, Split, Ausfall-Konvertierung, Undo/Redo, Stundenplanänderung, …), da praktisch jede schreibende Aktion vor dem nächsten Grid-Rebuild durch `overview_controller.collect_day_columns()` läuft (direkt oder über `action_controller._refresh_after_write()`), ohne dass ein einzelner Aufrufer etwas von der Bereinigung wissen muss.
  - `FileSystemSequencePlanRepository`: neue Methoden `list_sequence_documents()`, `read_sequence_name()` (wirft wie die übrigen Lesemethoden dieser Klasse bei kaputtem Frontmatter durch, kein abweichendes Fehlerverhalten), `is_trivial()` (kein Brainstorming, kein Sequenzziel/Leitkompetenz, keine Export-Zeilen), `delete_if_trivial()`. Alle vier zusätzlich im `SequencePlanRepository`-Protocol deklariert.
  - **Konsolidierung**: Die "welche Sequenz-Dateien gehören zu diesem Kursplan"-Enumeration existierte bereits unabhängig als private `RebuildFileRelationRegistryUseCase._sequence_paths_for_plan()` (anderer Zweck: manuelles "Index neu aufbauen", kennt nur Dateiexistenz, keine Oberthema-Mitgliedschaft). Glob-Logik nach `core/domain/sequence_planning.py::list_sequence_document_paths()` extrahiert, von beiden Stellen genutzt statt dupliziert.
  - Tests: `tests/test_sync_topic_sequence_plans_usecase.py` (3 neue: Bereinigung bei Schrumpfen unter Mindestgröße mit erhaltener nicht-trivialer Datei, komplette Löschung bei voller Leere, Nicht-Anfassen weiterhin qualifizierender Läufe), `tests/test_sequence_plan_repository.py` (8 neue: Enumeration, Namens-Lesen, Trivialitäts-Fälle, Lösch-Verhalten).
- **Sequenzziel-/Leitkompetenz-Zeile wurde durch ausgeblendete Spaltenarten unterbrochen**: `SequenceFieldGridRenderer._render_one_row()` gruppierte die Tk-Grid-Spalten eines Sequenzlaufs bisher über `compute_contiguous_spans()` (aus dem Geschwisterprojekt `bw_gui`), das nur numerisch lückenlose Spaltennummern zusammenfasst — eine Marker-Spalte (ausgeblendete Spaltenart über "Spaltenarten…") zwischen zwei Tagen desselben Laufs erzeugte dort eine Lücke und zerriss die Zeile in zwei Zellen. Neue Methode `_run_span()` (staticmethod, pure) nutzt stattdessen direkt die Invariante, dass `grid_col` in `GridRenderer._rebuild_grid()` streng monoton in `row_index`-Reihenfolge vergeben wird: für eine zusammenhängende `row_index`-Spanne deckt `[min(grid_cols), max(grid_cols)]` immer die volle Spanne ab, Marker-Spalten und übersprungene Ausfall-Zeilen eingeschlossen — kein Fall für `compute_contiguous_spans()` (das bleibt unverändert, andere Konsumenten in `bw_gui` möglich). Tests: `tests/test_sequence_field_grid_renderer.py` (4 Tests: Marker-Lücke, Ausfall-Lücke, Einzelspalte, keine sichtbare Spalte).
- **"Inhalt" ließ sich bei Einheiten ohne verlinkte Stunden-Datei nicht über "Zeilenfelder…" ausblenden**: `GridRenderer._field_is_visible_for_day()` prüfte für unverlinkte Tage nur `field_key in {"inhalt", "stunden"}` und überging dabei `row_filter_settings` komplett — der Zeilenfilter griff also nur für verlinkte Tage. Reihenfolge korrigiert: Zeilenfilter wird jetzt zuerst geprüft, universell für verlinkte wie unverlinkte Tage; der Unlinked-Guard schränkt danach nur noch zusätzlich ein.
- **Oberthema bei leeren (unverlinkten) Einheiten war weder sichtbar noch editierbar** im normalen Grid (nur die Sequenz-Kopfzeile nutzte den vorhandenen `plan_oberthema`-Fallback). Jetzt: `_field_is_visible_for_day()` erlaubt `"Oberthema"` zusätzlich zu `"inhalt"`/`"stunden"` für unverlinkte Tage; `RowDisplayModeUseCase.is_editable()` erlaubt Oberthema-Bearbeitung auch ohne Link; `MainWindowLessonContextController.field_value()` fällt für Oberthema jetzt auf `day["plan_oberthema"]` zurück, wenn `yaml["Oberthema"]` leer ist; `SaveCellValueUseCase.build_runtime_context()`/`execute()` haben einen neuen Zweig für `field_key == "Oberthema"` ohne `lesson_path`, der den Wert direkt über `sync_thema_ausfall_to_plan_row()` in die `Thema/Ausfall`-Zelle der Plantabelle schreibt (kein Datei-Anlegen nötig); `MainWindowEditorController.apply_value()`-Guard entsprechend erweitert.
- **Konsolidierung**: Die "hat diese Spalte eine verlinkte Stunden-Datei?"-Prüfung war unabhängig dreifach implementiert (`GridRenderer._is_linked_day`, inline in `RowDisplayModeUseCase.is_editable`, inline als `has_known_lesson` in `SaveCellValueUseCase.build_runtime_context`) — eine der Kopien war die Ursache des ersten Bugs oben. Jetzt einzige Quelle der Wahrheit: `RowDisplayModeUseCase.is_linked_day()` (staticmethod), von allen drei Stellen genutzt. `GridRenderer._is_linked_day` entfernt.
- Tests: `tests/test_row_filter_grid_visibility.py` — `test_unlinked_day_ignores_row_filter` umbenannt zu `test_unlinked_day_respects_row_filter` (Assertion gedreht, testete vorher explizit das jetzt korrigierte Fehlverhalten), `test_unlinked_day_only_shows_inhalt_and_stunden` umbenannt/erweitert um Oberthema-Assertion, 2 neue Tests für `is_editable("Oberthema", …)` (unverlinkter Unterricht-Tag vs. unverlinkter Ausfall-Tag).
- `docs/ARCHITEKTUR_KERN.md` Abschnitt 28: `grid_renderer.py`-Zeilenzahl aktualisiert (Entfernen von `_is_linked_day`), neue Ausnahme für `save_cell_value_usecase.py` (~346 Zeilen, lag mit ~327 schon vorher über dem Limit, hier durch die Oberthema-Zweige weiter erhöht) dokumentiert.
- Nicht behoben, unabhängig von diesen Änderungen: `tests/test_load_last_ub_insights_usecase.py::test_execute_ignores_same_day_ub_before_configured_cutoff` schlägt bereits auf unverändertem `main` fehl (per `git stash`-Vergleich verifiziert) — zusätzlich zu den bereits dokumentierten 4 `test_selection_controller.py`-Fehlschlägen (siehe unten).
- **Strg+Enter verließ den Bearbeitungsmodus einer Grid-Zelle nicht**: `screen_builder.py::_bind_shortcuts()` registrierte `<Control-Return>`/`<Control-KP_Enter>` nur für `modes=(UI_MODE_PREVIEW,)`. Fokussiert eine Zelle (ein `ui.Text`-Widget), berechnet `_build_runtime_context()` aber `active_mode = UI_MODE_EDITOR` (Fokus-Text-Check hat Vorrang vor `is_detail_view`) — `evaluate_runtime()` lehnte den Shortcut dadurch allein wegen des Mode-Mismatches ab, noch bevor das gesetzte `allow_when_text_input=True` geprüft wurde; `_on_ctrl_enter()` (korrekt implementiert) wurde nie erreicht. Fix: `UI_MODE_EDITOR` zu `modes` beider Bindings hinzugefügt. Test: `tests/test_screen_builder_ctrl_enter.py::test_ctrl_enter_binding_is_active_while_editing_a_cell`.
- **Escape wurde beim Laden eines Kurses verschluckt**: `overview_controller.py::_show_loading_dialog()` erzeugte ein rohes `ui.Toplevel(self.app)` für den Lade-Hinweis, ohne es über `_track_popup_window()` zu registrieren. `ScreenBuilder._sync_popup_sessions_from_windows()` erkannte es dadurch nur generisch als sichtbares Toplevel-Kind des Hauptfensters und klassifizierte es automatisch als blockierendes `dialog.modal` — `_on_escape()` versuchte es daraufhin über `ScrollablePopupWindow.close_active_popup()` zu schließen, das aber nur echte `ScrollablePopupWindow`-Instanzen kennt (No-Op); jeder Escape-Tastendruck während des Ladens wurde so mit `"break"` verschluckt, ohne dass die Zelle→Spalte→Kurs-Eskalation je erreicht wurde. Fix: `_show_loading_dialog()` registriert das Fenster jetzt direkt nach Erzeugung via `self.app.screen_builder._track_popup_window(dialog, policy_id="dialog.non_blocking")` (analog zum bereits korrekten Debug-Fenster in `screen_builder.py`). Test: `tests/test_overview_controller_loading_dialog.py::test_loading_dialog_is_tracked_as_non_blocking`.
- **Aufräumen**: `ui_intent_controller.py::intent_escape()` berechnete `has_inline_editor` bisher als `detail_active or isinstance(focused, ui.Text)` — praktisch identisch mit `has_parent_state = detail_active`, wodurch `HsmContract.resolve_escape_action()` nie zwischen "Zelle wird gerade editiert" und "Detailansicht ist nur offen" unterscheiden konnte (die tatsächliche Verzweigung lief ohnehin direkt über `ui_state.selection_level`, daher kein sichtbarer Bug). `has_inline_editor` präzisiert auf `ui_state.selection_level == SELECTION_LEVEL_EDIT or isinstance(focused, ui.Text)`, sodass der HSM-Kontrakt-Aufruf jetzt tatsächlich das misst, was sein Name verspricht. Verhalten unverändert.
- **Neuer Guard-Test** gegen ein Wiederauftreten der Escape-Swallow-Klasse: `tests/test_popup_tracking_guard.py::test_every_main_window_toplevel_is_tracked_as_a_popup` scannt `kursplaner/adapters/gui/*.py` per `ast` und schlägt fehl, sobald eine Funktion `ui.Toplevel(self.app)` erzeugt, ohne im selben Funktionskörper `_track_popup_window(...)` aufzurufen.
- `docs/ARCHITEKTUR_KERN.md` Abschnitt 28: `screen_builder.py` (~969 Zeilen) und `ui_intent_controller.py` (~834 Zeilen) waren bereits vor dieser Session über dem 300-Zeilen-Limit, standen aber noch nicht in der Ausnahme-Tabelle — nachgetragen mit Begründung.

### Changed

- **UB-Dateinamen-Format vereinfacht** (2026-08-06): Unterrichtsbesuch-Dateien verwenden jetzt das Format ``ub yy-mm-dd`` (ohne Titel, Kleinbuchstaben). Motivation: Titeländerungen einer Unterrichtseinheit führten bisher zur Namens-Drift zwischen dem Einheitenstamm und dem zugehörigen UB-Stamm.
  - `kursplaner/core/domain/unterrichtsbesuch_policy.py`: Neuer `UbStem`-Dataclass als Value Object (Single Source of Truth für das UB-Stemformat). `build_ub_stem(date_text)` ist nun einparametrig (ohne Titel). `parse_ub_date_from_stem` delegiert an `UbStem.parse()` und akzeptiert nur noch das neue Kleinbuchstaben-Format.
  - `kursplaner/core/usecases/mark_unit_as_ub_usecase.py`, `paste_lesson_usecase.py`, `rename_linked_file_for_row_usecase.py`: `build_ub_stem`-Aufrufe um den Titelparameter bereinigt. `_topic_from_lesson_stem` in `RenameLinkedFileForRowUseCase` entfernt (war nur für den UB-Titelextrakt nötig).
  - `kursplaner/infrastructure/repositories/ub_repository.py`: Fallback-Stem in `unique_ub_markdown_path` auf `"ub 00-00-00"` angepasst.
  - `tools/migrate_ub_filenames.py` (neu): Einmaliges Migrationsskript, das 10 bestehende UB-Dateien umbenennt, alle ``Unterrichtsbesuch``-YAML-Links in Einheitendateien mit Pflicht-Anführungszeichen aktualisiert und die UB-Übersicht neu generiert. Idempotent (zweiter Lauf findet nichts mehr).
  - Tests: Alle betroffenen Testdateien (`test_course_subject_and_ub_policy.py`, `test_mark_unit_as_ub_usecase.py`, `test_paste_lesson_usecase_ub_copy.py`, `test_rename_linked_file_for_row_usecase.py`, `test_query_ub_achievements_usecase.py`, `test_query_ub_plan_usecase.py`) auf neues Format angepasst; 14 neue Tests für `UbStem`-Verhalten.

### Added

- **Stundenplanänderung-Feature** (2026-08-06): Neue Aktion im Aktion-Menü ("Stundenplanänderung…") zum Umverteilender Unterrichtseinheiten auf einen veränderten Stundenplan.
  - `kursplaner/core/usecases/timetable_change_usecase.py`: `TimetableChangeUseCase.compute()` filtert alte Einheiten nach Datumsbereich, ruft `generate_rows()` mit neuem Stundenplan auf und verteilt Inhalte in Reihenfolge auf `DraftSlot`-Objekte. Exportiert benannte Prädikat-Wrapper `column_is_ferien`, `column_is_manual_ausfall`, `column_is_stattfindend` (Pflicht laut Architektur — keine Inline-Heuristiken). `was_recovered_week`-Flag kennzeichnet neue stattfindende Slots in Kalenderwochen mit manuellem Ausfall im alten Plan.
  - `kursplaner/core/usecases/apply_timetable_change_usecase.py`: `ApplyTimetableChangeUseCase.execute()` ersetzt den Datumsblock in `table.rows` durch die finalen `DraftSlot`-Zeilen und ruft `plan_repo.save_plan_table()` auf. Meldet verdrängte Wiki-Links (`dropped_contents`) zurück an den Adapter.
  - `kursplaner/adapters/gui/timetable_change_dialog.py`: `TimetableChangeDialog(ScrollablePopupWindow)` — Split-View (alter Plan links, neuer Plan rechts), Von/Bis-Datumsfelder, Wochentag/Stunden-Eingabe, Berechnen-Button, Ausfall/Stattfinden/↑/↓/Entfernen-Aktionen, Strg+Z für internen Dialog-Undo-Stack (`list[list[DraftSlot]]`, `copy.deepcopy`). Übernehmen ruft `on_accept`-Callback auf; Hauptfenster-Undo wird über `_run_tracked_write` als ein Batch-Eintrag erzeugt.
  - Intent-Verdrahtung: `OPEN_TIMETABLE_CHANGE` in `ui_intents.py`, Separator + Menüpunkt in `screen_builder.py`, Dispatch in `ui_intent_controller.py`, `open_timetable_change()`-Methode in `action_controller.py`.
  - Bootstrap: `TimetableChangeUseCase` und `ApplyTimetableChangeUseCase` in `wiring.py` als `GuiDependencies`-Felder verdrahtet.
  - Tests: 15 Tests in `tests/test_timetable_change_usecase.py` (Prädikat-Wrapper, compute-Logik inkl. Ferien/Ausfall/truncate/empty-Slots) und 7 Tests in `tests/test_apply_timetable_change_usecase.py` (Splice, Ferien/Ausfall/leer/dropped). Alle 22 Tests grün; vorbestehende 4 Failures in `test_selection_controller.py` unverändert.

### Fixed (technische Details, 2026-08-04)
- Ausfall-Erkennung ("Thema/Ausfall"-Spalte vs. Legacy-"Inhalt"-Spalte) war seit der 4-Spalten-Plantabellen-Migration an drei Stellen auseinandergedriftet: `PlanOverviewQueryUseCase.summarize_plan()` (falsches "Nächste Einheit"/Reststunden), `PlanCommandsUseCase.convert_to_ausfall()`/`restore_from_cancel()` (Schreib-/Lesepfad der "Als Ausfall markieren"-Aktion zielte auf die falsche Spalte) und `shift_existing_lessons_forward()` (konnte eine Einheit in eine Ferien-/Ausfallzeile verschieben). Neue zentrale Helper-Funktion `resolve_row_cancel_state(headers, row)` in `kursplaner/core/domain/content_markers.py` bündelt die schema-übergreifende Erkennung (bevorzugt `Thema/Ausfall`, Fallback auf Legacy-Inhalt-Marker nur bei fehlender Spalte); alle vier Stellen nutzen jetzt diese eine Implementierung. `load_plan_detail_usecase.py::build_day_columns()` (bereits korrekt) wurde ebenfalls auf den gemeinsamen Helper umgestellt.
- Oberthema für Einheiten ohne verlinkte Stunden-Datei: neue Funktion `extract_plan_oberthema()` in `kursplaner/core/domain/plan_table.py` liest das Oberthema als Fallback direkt aus der rohen `Thema/Ausfall`-Zelle (Umkehrung von `sync_thema_ausfall_to_plan_row`). `build_day_columns()` befüllt `day["plan_oberthema"]`; `GridCellPolicyUseCase.field_value()` und `topic_sequence_runs.row_oberthema()` fallen darauf zurück, wenn `yaml["Oberthema"]` (noch) leer ist. Dadurch erkennt `compute_topic_sequence_runs()` auch leere-aber-bereits-getaggte Einheiten korrekt als Kettenmitglied.
- Sequenz-Export-Tabelle wird jetzt auch vom automatischen Sync geschrieben: `SyncTopicSequencePlansUseCase` bekommt eine neue Abhängigkeit `sequence_export_sync: SyncSequenceExportTableUseCase` und ruft sie pro erkanntem Sequenz-Lauf mit ≥2 Mitgliedern auf. Die Zeilen-Aufbereitung (`TopicUnitExportRow`, `build_export_rows_for_run`, `EXPORT_TABLE_HEADERS`, `EXPORTABLE_LESSON_TYPES`) wurde aus `ExportTopicUnitsPdfUseCase` nach `kursplaner/core/domain/topic_sequence_runs.py` verschoben, damit manueller Export und Auto-Sync dieselbe Implementierung teilen. `wiring.py` reicht `sync_sequence_export_table_usecase` jetzt auch an `sync_topic_sequence_plans_usecase` durch.

### Performance
- Zoom-Debounce für `_on_grid_mousewheel()` (2026-08-04): Ctrl+Mausrad löste bisher pro Wheel-Event synchron einen vollen `_rebuild_grid()` aus, was schnelles Rauszoomen faktisch blockierte (jeder Tick wartete auf den vollen Rebuild des vorherigen). Neue Methoden `_schedule_zoom_rebuild()`/`_run_scheduled_zoom_rebuild()` in `grid_renderer.py` debouncen den Rebuild nach demselben `after`/`after_cancel`-Muster wie `ActionController.schedule_action_controls_update()` (120 ms); `day_column_width` aktualisiert weiterhin sofort.
- `grid_renderer.py` von ~823 auf ~709 Code-Zeilen reduziert: Sequenzfeld-Zeilenrendering (`_render_sequence_field_rows`/`_render_one_sequence_field_row`/`_bind_sequence_field_events`) nach `kursplaner/adapters/gui/sequence_field_grid_renderer.py` (`SequenceFieldGridRenderer`) ausgelagert — eigenständige Parameter statt freien Zugriffs auf den gesamten Grid-Rebuild-Zustand. `_rebuild_grid()` (234 Zeilen als eine Methode) mit `# deliberate exception: long by necessity` markiert. `docs/ARCHITEKTUR_KERN.md`-Ausnahmetabelle entsprechend aktualisiert; `wiring.py`s bereits vorher bestehende Zeilenzahl-Ausnahme dabei nachträglich dokumentiert (durch diese Session berührt, war aber vorher schon >300 Zeilen).
- Grid-Navigation per Fast Path beschleunigt (2026-08-04): `selection_controller.py:set_selected_cell()` aktualisiert jetzt bei normaler Navigation nur die 2 betroffenen Zell-Borders und max. 2 Spalten-Header statt das gesamte Grid — konform mit Architektur-Abschnitt 25c (partielle Updates statt Full-Rebuild). Neue Methode `_apply_single_header_style()` für Einzelspalten-Header-Styling. Row-Layout-Cache in `grid_renderer.py:_row_layout()` eingeführt (Invalidierung bei `_rebuild_grid()` und `collect_day_columns()`). Debounce für `update_action_controls()` in `action_controller.py` (80 ms, nur im Nav-Fast-Path). `parse_group_token()` in `lesson_context_controller.py` cacht per `id(current_table)`.
- Dateigrößen-Ausnahmen in `docs/ARCHITEKTUR_KERN.md` Abschnitt 28 dokumentiert (2026-08-04): vier Adapter-Dateien mit strukturell bedingter Überschreitung des 300-Zeilen-Limits benannt.

### Bekannte, nicht in dieser Session behobene Testbreakage
- `tests/test_selection_controller.py` (4 Tests) schlägt bereits vor dieser Session fehl: `_SelectionAppStub` hat kein `_is_rebuilding_grid`-Attribut, das `selection_controller.py::set_selected_cell()` seit dem Fast-Path-Commit (`4555a8f`, 2026-08-04) voraussetzt. Der Test-Stub wurde beim Hinzufügen dieses Attributs nicht mitgepflegt. Nicht behoben, da unabhängig von den vier hier bearbeiteten Bugs (Nächste-Einheit, Sequenz-Export-Sync, Zoom-Debounce, Oberthema-Fallback) — separates Ticket empfohlen.

### Changed
- Sequenzplanung-Foundation gestartet: neue Domain-/Infra-Module fuer Sequenzdateien (`kursplaner/core/domain/sequence_planning.py`, `kursplaner/infrastructure/repositories/sequence_plan_repository.py`) mit kanonischer Dateinamenbildung (`<Sequenz> <Lerngruppe> <26-2>`), `Kursplan`-YAML-Link und strikt teilweiser Update-Strategie (nur Brainstorming-Bereich editierbar, trailing Export-Tabelle ersetzbar).
- Persistente Datei-Relations-Registry eingefuehrt (`kursplaner/core/domain/file_relation_registry.py`, `kursplaner/infrastructure/repositories/file_relation_registry_repository.py`) und als Rebuild-Use-Case verdrahtet (`kursplaner/core/usecases/rebuild_file_relation_registry_usecase.py`, Composition Root in `kursplaner/adapters/bootstrap/wiring.py`).
- Registry-Rebuild in Runtime-Flows integriert: einmal beim App-Start (`kursplaner/adapters/gui/main_window.py`) sowie nach erfolgreichen getrackten Schreibvorgaengen (`kursplaner/adapters/gui/action_controller.py`), damit Plan-/Einheiten-/UB-/Sequenz-Beziehungen kontinuierlich aktualisiert bleiben.
- Kursübersicht erweitert: neue Spalte `Nächste Einheit` mit derselben Cutoff-Uhrzeitregel wie bei UB-Auswertungen; heutige Einheiten gelten ab konfigurierter Uhrzeit als vergangen.
- Kursübersicht-Filter ergänzt: ehemalige Kurse (nur vergangene Einheiten) sind standardmäßig ausgeblendet und können per neuer Übersichtsaktion/Shortcut (`Strg+Shift+E`) ein- oder ausgeblendet werden; Sonderfälle mit Ladefehlern/unklarer Datumsbasis bleiben sichtbar.
- Hervorhebung in der Kursübersicht konfigurierbar gemacht: Einträge mit naher nächster Einheit werden im einstellbaren Zeitfenster (Default 5 Tage) fett markiert.
- Toolbar-Aufbau entkoppelt: die bisherige Einheiten-Toolbar ist nicht mehr in der Kursübersicht sichtbar; stattdessen besitzt die Kursübersicht eine eigene Toolbar mit `Neuer Kurs` und `Ehemalige ein/aus`.
- Allgemeiner Soft-Guardrail fuer Shortcut-Abdeckung ergaenzt: `tools/ci/check_ai_guardrails.py` meldet lokal (non-blocking) Warnungen, wenn konfigurierte Kern-Intents (u. a. New/Export/Undo/Redo/Copy/Cut/Paste/Escape/Settings) ohne passenden Keyboard-Binding-Marker in Runtime-/Shortcut-Quellen gefunden werden.
- Phase-I-Decommission abgeschlossen: die zentralen UI-Contract-Bridges (`bw_libs/ui_contract/keybinding.py`, `bw_libs/ui_contract/popup.py`, `bw_libs/ui_contract/hsm.py`, `bw_libs/ui_contract/laufkern.py`) wurden auf schlanke Shared-Re-Exports reduziert; tote lokale Duplikat-Implementierungen sind entfernt.
- Guardrail-Decommission-Gate aktiviert: `tools/ci/check_ai_guardrails.py` erzwingt jetzt in allen vier Bridge-Modulen `ensure_bw_gui_on_path` + Shared-Import und blockiert lokale Re-Implementierungsmarker der Contract-Klassen/Funktionen.
- Wave-3-Sunset abgeschlossen: lokale `ModuleNotFoundError`-Fallback-Zweige wurden aus den zentralen UI-Contract-Bridges (`bw_libs/ui_contract/keybinding.py`, `bw_libs/ui_contract/popup.py`, `bw_libs/ui_contract/hsm.py`, `bw_libs/ui_contract/laufkern.py`) entfernt; Shared-Imports sind jetzt verpflichtend.
- Guardrail-Sunset auf Wave-3 umgestellt: `tools/ci/check_ai_guardrails.py` blockiert `except ModuleNotFoundError` jetzt repo-weit in den Scan-Scopes (`kursplaner`, `bw_libs`) ohne Bridge-Allowlist.
- Wave-2-Sunset-Gate aktiviert: `tools/ci/check_ai_guardrails.py` erlaubt `except ModuleNotFoundError` nur noch in den zentralen UI-Contract-Bridges (`bw_libs/ui_contract/keybinding.py`, `bw_libs/ui_contract/popup.py`, `bw_libs/ui_contract/hsm.py`, `bw_libs/ui_contract/laufkern.py`) und blockiert neue lokale Fallback-Zweige ausserhalb dieser Baseline.
- LaufKern-Bridge eingefuehrt: neues zentrales Modul `bw_libs/ui_contract/laufkern.py` (Shared-`bw_gui.laufkern`-Bridge mit lokalem Fallback) und Export ueber `bw_libs/ui_contract/__init__.py`; zusaetzlicher Regressionstest `tests/test_laufkern_bridge.py` fuer Manifestaufbau und Shortcut-basierte Reachability.
- LaufKern-Runtime-Auswertung in den produktiven Shortcut-Debug-Flow integriert: `kursplaner/adapters/gui/screen_builder.py` baut jetzt ein Manifest aus der Runtime-Shortcut-Registry, validiert es zentral und zeigt die aktuelle Intent-Reachability im Debug-Summary.
- LaufKern-Manifestaufbau aus dem Screen-Builder in einen dedizierten Provider ausgelagert: `kursplaner/adapters/gui/laufkern_manifest_provider.py` erzeugt jetzt den deklarativen Runtime-Manifestzustand aus der Shortcut-Registry.
- LaufKern-Tracking an produktiven Intent-Dispatch angebunden: `kursplaner/adapters/gui/main_window.py` protokolliert verarbeitete UI-Intents jetzt als LaufKern-Tracking-Artefakte (done/failed), und `screen_builder.py` zeigt zusaetzlich den Completion-Status aus der Artefaktaggregation im Runtime-Debug.
- Step-6-Guardrail-Hardening umgesetzt: `tools/ci/check_ai_guardrails.py` blockiert jetzt zusaetzlich repo-weit lokale Neudefinitionen der reservierten Shared-Primitives `TkRootHost`, `ScrollablePopupWindow` und `WrappedTextField`; der verbleibende Adapter `kursplaner/adapters/gui/popup_window.py:ScrollablePopupWindow` bleibt explizit als Kompatibilitaets-Allowlist markiert.
- Step-5-Rollout gestartet: `kursplaner/adapters/gui/main_window.py` nutzt jetzt den zentralen Runtime-Host `bw_gui.runtime.TkRootHost`; `kursplaner/adapters/gui/popup_window.py` und `kursplaner/adapters/gui/wrapped_text_field.py` binden die neuen Shared-Bausteine `bw_gui.dialogs.ScrollablePopupWindow` und `bw_gui.widgets.WrappedTextField` statt lokaler Eigenimplementierungen ein.
- Step-2-Guardrail-Scope abgeschlossen: die repo-weite GUI-Vertragspruefung in `tools/ci/check_ai_guardrails.py` umfasst jetzt zusaetzlich `bw_libs/`, sodass direkte `tkinter`/`ttk`-Imports und neue lokale `ui`/`widgets`/`tui`-Basisklassen auch in Shared-Library-Pfaden blockiert werden.
- Step-3-Exemption-Abbau abgeschlossen: verbleibende Klassen-Exemptions fuer `kursplaner/adapters/gui/main_window.py:KursplanerApp`, `kursplaner/adapters/gui/popup_window.py:ScrollablePopupWindow` und `kursplaner/adapters/gui/wrapped_text_field.py:WrappedTextField` durch Kompositionsmigration auf shared runtime-root/widgets entfernt.
- Step-3-Exemption-Abbau fortgesetzt: Future-Entrypoint-Baselines fuer `kursplaner/adapters/gui/main_window.py` und `kursplaner/adapters/gui/screen_builder.py` entfernt; aktiver Exemption-Backlog enthaelt nur noch die verbleibenden Klassenmigrationen.
- Step-3-Exemption-Governance aktiviert: `docs/GUI_MIGRATION_BACKLOG.md` ist jetzt verbindliche Referenz fuer aktive GUI-Baselines/Exemptions inkl. `remove_by`-Datum; Guardrails validieren die Backlog-Referenzen explizit.
- Governance-Policy geschaerft: `AGENTS.md` und `.github/copilot-instructions.md` enthalten jetzt explizit die Strict-bw-gui-only-Regel (keine lokale tkinter/ttk-Widgetimplementierung in Repos; wiederverwendbare GUI-Bausteine zuerst in bw-gui).
- Repo-weite Strict-bw-gui-Guardrails eingefuehrt: `tools/ci/check_ai_guardrails.py` scannt jetzt alle GUI-Pythondateien unter `kursplaner/adapters/gui/` per AST, blockiert direkte `tkinter`/`ttk`-Imports und verhindert neue lokale Basisklassen auf `ui`/`widgets`/`tui` (mit expliziter Legacy-Allowlist fuer bestehende Klassen).
- Future-App-Guardrails erweitert: `tools/ci/check_ai_guardrails.py` prueft jetzt zusaetzlich neue GUI-Entrypoint-Dateien unter `kursplaner/adapters/gui/` auf verpflichtenden Shared-GUI-Bootstrap (`ensure_bw_gui_on_path`, `bw_gui.runtime`, Shared-Menu/Dialog/Shortcut/Hover) und blockiert direkte `tkinter`-Imports.
- Guardrails gehaertet: `tools/ci/check_ai_guardrails.py` erzwingt Shared-UI-Vertraege in `kursplaner/adapters/gui/screen_builder.py` und `kursplaner/adapters/gui/hover_tooltip.py` und blockiert Legacy-Fallbackzweige (native Menuepfade, lokale Tooltip-Fallbackklasse).
- Nicht-Theme-Sonderpfade entfernt: `kursplaner/adapters/gui/screen_builder.py` und `kursplaner/adapters/gui/hover_tooltip.py` nutzen Shared-Menueleiste, Shared-Shortcut-Formatter und Shared-HoverTooltip jetzt verpflichtend; native Menue- und No-op-Tooltip-Fallbacks wurden geloescht.
- Theme-Sonderpfade entfernt: `kursplaner/adapters/gui/ui_theme.py` importiert Shared-Themeregister und Baseline-ttk-Setup jetzt verpflichtend; optionale Fallback-Branches (`ModuleNotFoundError`/`None`-Guards) wurden geloescht.
- Shared-Settings-Migration umgesetzt: `kursplaner/adapters/gui/settings_window.py` rendert die Einstellungen jetzt ueber `bw_gui.dialogs.open_tabbed_settings_dialog` (Sektionen fuer Pfade, UB-Cutoff und Lesson-Builder-Felder), inklusive bestehender Pfadvalidierung/Speicherflow aus dem Adapter.
- `kursplaner/adapters/gui/path_settings_controller.py` oeffnet den Settings-Flow jetzt direkt ueber den neuen Shared-Dialog-Entry-Point statt ueber ein lokales Popup-Window.
- Hover-Overlay-Formatierung harmonisiert: `kursplaner/adapters/gui/screen_builder.py` nutzt jetzt intent-basierte Hover-Text-Aufloesung ueber `bw_gui.shortcuts.compose_hover_text_for_intent(...)`, sodass Shortcut-Hinweise aus der zentralen Runtime-Registry stammen.
- Shared-Tooltip-Polish uebernommen: `bw_gui.widgets.HoverTooltip` nutzt jetzt verzogertes Anzeigen, Theme-Ableitung aus dem aktiven Fensterkontext sowie Bildschirm-Clamping/Cancel-Handling fuer stabilere Hover-Overlays.
- Shared-Theme-Feinschliff uebernommen: gemeinsame ttk-Styles fuer Settings-Panels/Hint-Labels und verfeinerte Scrollbar-Kontraste kommen jetzt aus dem aktualisierten `bw-gui`-Submodule-Stand.
- Shared-Themeregister vereinheitlicht: `kursplaner/adapters/gui/ui_theme.py` mischt jetzt die zentrale `bw_gui`-Theme-Registry ein, sodass Kursplaner- und Blattwerk-Themefamilien gemeinsam verfuegbar sind.
- Alt-Navigation im Shared-Hauptmenue visuell wiederhergestellt: Top-Level-Menuebuttons zeigen die Mnemonic-Unterstreichung wieder konsistent im CustomMenuBar-Pfad.
- Shared-Menueleiste integriert: `kursplaner/adapters/gui/screen_builder.py` baut das Hauptmenue jetzt primaer ueber `bw_gui.menu.CustomMenuBar` mit zentralen `MenuDefinition`/`MenuItem`-Providern (inkl. Theme-/Undo-Untermenues) und behaelt einen nativen `ui.Menu`-Fallback fuer fehlende Shared-Menu-Module.
- Tk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/window_identity.py` nutzt jetzt `bw_gui.runtime.ui`-Typen/Exceptions statt direktem `tkinter`-Import.
- Tk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/path_bootstrap.py` nutzt jetzt `bw_gui.runtime.ui` fuer den Root-Window-Start statt direktem `tkinter`-Import.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/column_visibility_dialog.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/wrapped_text_field.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/export_selection_dialog.py` und `kursplaner/adapters/gui/ub_mark_dialog.py` nutzen jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/lzk_column_dialog.py` und `kursplaner/adapters/gui/shortcut_overview_dialog.py` nutzen jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/settings_window.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/new_lesson_window.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/popup_window.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/lesson_builder_dialog.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/overview_controller.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/selection_overlay_controller.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/toolbar_icon_styler.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`) statt direktem `tkinter`-Import.
- Tk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/hover_tooltip.py` nutzt jetzt die Shared-Core-Bridge ohne direkten `tkinter`-Import.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/ui_intent_controller.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/grid_renderer.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`) statt direktem `tkinter`-Import.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/ui_theme.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/main_window.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`) statt direktem `tkinter`-Import.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/screen_builder.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk/ttk-Runtime-Pilotmigration erweitert: `kursplaner/adapters/gui/action_controller.py` nutzt jetzt zentrale Runtime-Aliases aus `bw_gui.runtime` (`ui`/`widgets`) statt direkter `tkinter`-/`ttk`-Imports.
- Tk-Runtime-Pilotmigration erweitert: `bw_libs/app_shell.py` nutzt jetzt `bw_gui.runtime.ui` statt direktem `tkinter`-Import.
- Shared-Dialogmigration gestartet: zentrale Bridge `kursplaner/adapters/gui/dialog_services.py` auf `bw_gui.dialogs` eingefuehrt und mehrere Controller (`action_controller.py`, `lesson_conversion_controller.py`, `overview_controller.py`, `path_settings_controller.py`, `editor_controller.py`, `selection_controller.py`, `column_reorder_controller.py`) von direkten `tkinter`-Dialogimports auf Shared-Services umgestellt.
- Shared-Dialogmigration erweitert: auch `new_lesson_window.py`, `lesson_builder_dialog.py`, `settings_window.py`, `ub_mark_dialog.py`, `popup_window.py` und `path_bootstrap.py` nutzen jetzt die zentrale Dialog-Bridge statt direkter `tkinter`-Dialogimports.
- Pilotmigration zum gemeinsamen GUI-Core gestartet: `bw-gui` als Git-Submodule eingebunden und `bw_libs/ui_contract/*` via Bridge auf `bw_gui.contracts.*` umgestellt, sodass Keybinding-/Popup-/HSM-Vertraege aus der gemeinsamen Quelle geladen werden.
- Erste UI-Flow-Uebernahme aktiv: `kursplaner/adapters/gui/hover_tooltip.py` nutzt jetzt die gemeinsame `bw_gui.widgets.HoverTooltip`-Implementierung, und `ui_theme.py` wendet eine gemeinsame Theme-Baseline vor kursplanerspezifischen Style-Overlays an.
- Shortcut-Hinweis aus dem Button-Label entfernt: `Zur Kursliste` zeigt kein `(Esc)` mehr; Shortcut-Hinweise bleiben im Hover-Overlay (`_add_help`).
- Runtime-Workspace-Root-Aufloesung fuer UB-/Plan-Use-Cases entkoppelt: statt eines festen Cloud-Ordnernamens nutzt die GUI-/Use-Case-Schicht jetzt eine zentrale, generische Root-Inferenz (`infer_workspace_root_from_path`) im Pfadmodul.
- G5 abgeschlossen: AppIdentity-Manifest `kursplaner/app_info.py` eingefuehrt und im Composition-Root als `app_info`/`shell_config`-Single-Source fuer Startup-Metadaten verdrahtet.
- G3/G4 gestartet: `build_gui_dependencies()` liefert jetzt auch eine zentrale Shell-Konfiguration; `KursplanerApp` verwendet injizierte `AppDependencies` und initialisiert das Hauptfenster ueber `bw_libs/app_shell.py`.
- G2.3 erweitert: weitere Repository-Write-Pfade nutzen jetzt zentrale Atomic-APIs (`plan_table_file_repository.py`, `plan_repository.py`, `ub_repository.py`, `lesson_file_repository.py`, `subject_source_repository.py`).
- G2.2 erweitert: `kursplaner/core/config/app_state_store.py` und `kursplaner/core/usecases/daily_course_log_usecase.py` nutzen jetzt die zentrale `atomic_write_json`-API.
- G2.1 gestartet: Shared-Modul `bw_libs/app_paths.py` eingefuehrt (AppPaths-Discovery sowie atomische JSON/Text-Write-Helfer).
- Persistenz-Pilot: `kursplaner/core/config/path_store.py` und `kursplaner/core/config/ui_preferences_store.py` nutzen jetzt die zentrale `atomic_write_json`-API.
- Guardrails beruecksichtigen `bw_libs/app_paths.py` als relevanten Shared-Pfad.
- UI-Contracts fuer Keybindings, Popup-Lifecycle und HSM wurden auf das Shared-Paket `bw_libs/ui_contract/` umgestellt; GUI und Tests importieren die Vertraege jetzt zentral statt aus lokalen Duplikatmodulen.
- Guardrails/Governance wurden auf `bw_libs/ui_contract`-Pfade umgestellt; `bw_libs/` wird bei Changelog-/Development-Log-Relevanz mitgeprueft.
- `kursplaner/adapters/gui/ui_intent_controller.py` validiert Intents jetzt gegen einen zentralen HSM-Contract vor der Intent-Delegation.
- Escape-Handling im Intent-Controller folgt jetzt zentraler Prioritaet: aktives Popup schliessen, dann Detail-Child-Zustaende abbauen, danach Rueckkehr in den Parent-State.
- Runtime-Debug-Popup wurde als nicht mode-blockierendes Parallel-Popup (`dialog.non_blocking`) verdrahtet; der Shortcut-Resolver behandelt nur noch mode-blockierende Popups als Dialog-Prioritaet.
- Wave-1-Hardening fuer Popup-Lifecycle: `kursplaner/adapters/gui/screen_builder.py` synchronisiert Laufzeit-Popups jetzt ueber `PopupPolicyRegistry` und nutzt die Registry im Runtime-Kontext als primaere Dialogquelle.
- Runtime-Dispatch konsolidiert: popup-sensitive Shortcut-Pfade pruefen zentral `_has_active_popup()` statt verteilter Einzelabfragen.
- Guardrails erweitert: `tools/ci/check_ai_guardrails.py` validiert jetzt zusaetzlich die tatsaechliche Runtime-Integration (`evaluate_runtime`, PopupPolicy-Nutzung) in `screen_builder.py`.
- Wave-1-Start fuer den Hybrid-Resolver: `kursplaner/adapters/gui/keybinding_registry.py` enthaelt jetzt einen zentralen Runtime-Kontextvertrag (`KeybindingRuntimeContext`) und eine einheitliche `evaluate_runtime`-API fuer mode-/offline-/textfokus-/dialogbasierte Aktivierungspruefung.
- Wave-1 konkret verdrahtet: globale Shortcuts in `kursplaner/adapters/gui/screen_builder.py` laufen jetzt ueber den zentralen Runtime-Resolver statt direkter Bind-Dispatches.

### Added
- HSM-Contract-Modul `kursplaner/adapters/gui/hsm_contract.py` eingefuehrt (Intent-/Payload-Validierung, Transition-Regeln, Escape-Resolver).
- Neue Tests `tests/test_hsm_contract.py` fuer Intent-Contract, Transition-Gates und Escape-Prioritaetskette.
- Tests fuer zentrale Runtime-Module: `tests/test_keybinding_runtime_registry.py` (Mode-/Reason-Matrix) und `tests/test_popup_policy_registry.py` (Stack-/Manifest-Lifecycle).
- Tabellarische Runtime-Debug-Ansicht fuer Shortcuts in der Hauptansicht (Menuepunkt `Ansicht -> Shortcut-Runtime-Debug`, Shortcut `Strg+Shift+D`) inkl. Offline-Simulation (`Strg+Shift+O`) und Aktiv/Disabled-Gruenden pro Modus.
- Guardrails praezisiert: `CHANGELOG.md` wird nun bei nutzer- oder coentwicklerrelevanten Aenderungen erzwungen; Prozesswarnungen (Commit-/Push-Guidance) werden nur noch lokal und nicht in CI ausgegeben.
- Zentrale UI-Governance gestartet: `kursplaner/adapters/gui/keybinding_registry.py` und `kursplaner/adapters/gui/popup_policy.py` als gemeinsame API-Basis fuer Shortcut- und Popup-Steuerung eingefuehrt.
- Guardrails erweitert: AGENTS/Copilot/PR-Template verlangen zentrale Shortcut-/Popup-Registrierung sowie Feature-Commit-Disziplin bei manuellem Push.
- `tools/ci/check_ai_guardrails.py` prueft die Existenz der neuen Zentralmodule und meldet Commit-/Push-Prozessdrift als non-blocking Warnung.
- Paste-Konfliktfall `delete` bereinigt jetzt auch UB-Artefakte der ersetzten Zieleinheit: verknuepfte UB-Datei wird entfernt und UB-Uebersicht im selben Writeflow aktualisiert; alle betroffenen Pfade sind fuer Undo/Redo im Ergebnismodell markiert.
- Guardrail-Absicherung durch dedizierte Tests erweitert: Negativfall (direkter `apply_value`-Deletepfad) und Positivfall (getrackter Writeflow) sind als Unit-Tests fuer die AST-Guardrail-Regel abgedeckt.
- Spaltenmodus `Strg+X` ist jetzt als echter Einheit-Cut verdrahtet: statt Zelltext-Cut wird eine verlinkte Einheit zum Verschieben vorgemerkt.
- Cut+Paste fuer Einheiten mit UB als Move-Flow umgesetzt: beim Einfuegen wird die Ziel-Einheit geschrieben, danach die Quell-Einheit samt alter UB-Datei aufgeraeumt; Ergebnis ist eine verschobene Einheit mit UB-Update statt Duplikat.
- Einheits-Loeschen fuer Unterricht mit UB auf transaktionalen Writeflow umgestellt: Einheit-Datei wird beim Loeschen entfernt, optional verknuepfte UB-Datei mitgeloescht, UB-Uebersicht im selben Zyklus synchronisiert.
- Delete-Shortcut im Grid (`Inhalt`) routed jetzt auf denselben Action-Writeflow wie Toolbar-Loeschen statt direktem Zell-Write, damit Undo/Redo alle beteiligten Dateien konsistent rueckspielen kann.
- Paste-Flow erweitert um Pflichtauswahl bei Quellen mit UB-Verknuepfung: vor Einfuegen muss entschieden werden `UB mitkopieren` / `ohne UB` / `abbrechen`; bei Mitkopieren wird eine neue UB-Datei fuer das Ziel erzeugt und die Uebersicht aktualisiert.
- AI-Guardrails um AST-Pruefungen fuer Undo-kritische Writeflows erweitert (Delete/Paste muessen getrackt laufen; UB-Kopierdialog im Paste-Flow verpflichtend).
- Strg+Enter fuer Spaltenmodus ausgebaut: im Spaltenauswahlmodus oeffnet jetzt ein typabhaengiger Bestaetigungsdialog (Unterricht, LZK, Ausfall, Hospitation) statt des reinen Edit-Commits.
- Unterricht-Dialog bei Strg+Enter nutzt denselben Builder wie bei neuer Planung, aber mit Voll-Prefill aus bestehender Stunde (YAML + Inhalte/Methodik-Abschnitte aus Markdown), sodass bestehende Spaltenwerte direkt bearbeitbar sind.
- Ausfall/Hospitation auf bestehendem Dialogmuster belassen und um Vorbelegung erweitert (Ausfallgrund aus Markertext, Beobachtungsschwerpunkt aus YAML).
- Neues separates LZK-MVP-Fenster fuer Strg+Enter hinzugefuegt; optionaler Titel-Override, anschliessend bestehender LZK-Write-Flow.
- Escape-Verhalten in Popup-Basisklasse verfeinert: Esc schliesst nur sofort bei Popup-Fokus; bei Fokus in editierbaren Eingabefeldern wird zunaechst auf Popup-Ebene fokussiert.
- Popup-Modalfokus gehaertet: `_activate_modal_focus` bricht jetzt ab, wenn das Fenster nicht das aktive Top-Popup ist, um Fokus-Rueckspruenge in verschachtelten Popup-Flows zu vermeiden.
- UI-Persistenz erweitert: neue Preferences `lesson_builder_fields.show_kompetenzen` und `lesson_builder_fields.show_stundenziel` steuern die Sichtbarkeit optionaler Builder-Felder.
- Settings-Dialog um Feldsichtbarkeit fuer `Einheit planen` erweitert; Speicherung erfolgt zentral ueber `ui_preferences_store`.
- Lesson-Builder flexibilisiert: `Kompetenzen`/`Stundenziel` koennen ausgeblendet werden; `Stundenziel` ist nicht mehr als Pflichtauswahl erzwungen.
- LZK-Erkennung im Kern entheuristisiert: Detail-Projection, Daily-Log, Plan-Overview und LZK-Nummerierung nutzen jetzt YAML-`Stundentyp` statt String-Treffer auf Titel/Inhalt.
- Lesson-Index-Metadaten fuer Overview erweitert um `Stundentyp`, damit indexbasierte Abfragen ohne Topic-Heuristik auskommen.
- UB-Fokus in der GUI ausgebaut: Kursuebersicht zeigt jetzt `Naechster UB` im Format `D.M. Initialen+` (leer ohne zukuenftigen UB), Einheiten mit UB erhalten eine theme-abhaengige Vollspalten-Umrandung.
- UB-Interaktion umgestellt: erneuter Klick auf UB oeffnet den UB-Dialog zur Bearbeitung (mit Vorbelegung) statt sofortigem Entfernen; Loeschen erfolgt jetzt explizit ueber eigene Dialogaktion.
- UB-Ansicht als Tab-UI neu strukturiert: `Achievements`, `UB-Plan` (kommende/absolvierte Listen mit Spalten `Datum`, `Faecher`, `+`, `Kurs`) und `Entwicklungsimpulse`; Tabwechsel per Maus und Pfeiltasten.
- HO/LZK-Erzeugung vereinheitlicht: neue Hospitationen speichern in der Kurstabelle nur noch den Markdown-Link, HO-Dateithemen werden ohne doppelte Lerngruppen-Nennung gesetzt, und LZK-Titel werden mit Fachkuerzel statt Vollfach erzeugt.
- Hospitations-Detailmodus erweitert: `Stundenthema` ist jetzt im Hospitationsmodus sichtbar, analog zur Themenanzeige bei Unterrichtseinheiten.
- Dokumentrollen formal getrennt: Architektur-Referenz (`docs/ARCHITEKTUR_KERN.md`) vs offene Arbeit (`docs/ARCHITEKTUR_UMSETZUNGSPLAN.md`) vs Verlauf (`docs/DEVELOPMENT_LOG.md`).
- Guardrail-Regeln erweitert um verpflichtendes Development-Log-Update fuer relevante Aenderungen.
- Repo-Path-Guardrails repariert: CI verwendet jetzt wieder ein vorhandenes Pruefskript (`tools/repo_ci/check_no_absolute_paths.py`) fuer absolute JSON-Pfade.
- AI-Guardrails erweitert, damit Workflow-/Script-Drift fuer Repo-Path-Checks frueh erkannt und lokal blockiert wird.
- ttk-Themekonfiguration erweitert: `TScrollbar`, `Horizontal.TScrollbar` und `Vertical.TScrollbar` werden zentral modern gestylt, damit Scrollbereiche in allen GUI-Teilen konsistent zur Theme-Sprache passen.

### Added
- `CHANGELOG.md` fuer oeffentliche, nutzerorientierte Kommunikation.
- `.github/pull_request_template.md` mit Pflichtfeldern fuer Doku- und Release-Kommunikation.

## [History]

### 2026-04-12
- Development-Log-Governance eingefuehrt und in Guardrails verankert.
