# Einheitendateien: Schema und Governance

## Zweck

Dieses Dokument definiert verbindlich,

- wo die Regeln fuer Einheitendateien liegen,
- welche Datei die jeweilige Single Source of Truth ist,
- und welche Schritte bei Aenderungen immer gemeinsam ausgefuehrt werden muessen.

Ziel: Verhindern, dass nur ein Teil (z. B. nur README oder nur Code) geaendert wird.

## Single Source of Truth

1. YAML-Feldmenge pro Typ:
`kursplaner/core/domain/lesson_yaml_policy.py`

1a. Typübergreifende Status-Felder `warnung` (Liste, nur mit Inhalt geschrieben) und
`fehler` (Ladefehler, nur vom Laden gepflegt, beim regulären Speichern verworfen):
`kursplaner/core/domain/unit_status.py` → `UNIT_WARNING_KEY`, `UNIT_ERROR_KEY`;
Einzel-Key-Schreiber ohne Umbau der übrigen Datei: `kursplaner/core/domain/frontmatter_entry.py`

2. Erforderliche YAML-Mindestvalidierung beim Parsen (Pflicht: `Stundentyp`, `Dauer`;
`Stundenthema` ist optional und darf leer sein, es gibt keinen Platzhalter):
`kursplaner/core/domain/yaml_registry.py` → `LESSON_SCHEMA`

3. Dateibenennung (6-stelliger Zufallscode `[a-z0-9]{6}`, z. B. `ab12cd`):
`kursplaner/core/domain/lesson_naming.py` → `generate_random_lesson_stem()`, Formatpruefung `is_random_lesson_stem()`;
Pfadvergabe fuer neue Einheiten (Anlegen **und** Einfuegen) nur ueber
`plan_table_file_repository.new_lesson_path()` (Port `LessonRepository.new_lesson_path`)

3b. Dateiendungen von Stundendateien (`.md`, Blattwerk-Kurzentwurf `.ebw`) und durchgereichter Blattwerk-Marker `document_type`:
`kursplaner/core/domain/lesson_files.py`

3a. Archivordner für vergangene Einheiten: `Alteinheiten/` (zweiter Suchpfad):
`kursplaner/core/domain/lesson_directory.py` → `LESSON_DIR_ARCHIVE`, `managed_lesson_dir_names()`,
Regel „Ordner folgt Datum“ `lesson_dir_name_for_date()` (Abgleich in beide Richtungen beim Start:
`core/usecases/sync_lesson_folders_by_date_usecase.py`)

4. Persistenz/Kanonisierung beim Lesen/Schreiben:
`kursplaner/infrastructure/repositories/plan_table_file_repository.py`

5. Benutzernahe Beschreibung:
`README.md`

6. Vault-Bestandsaufnahme (Ist-Dateien):
`<Unterrichtsordner>/YAML-Tags Einheitendateien.md` (eigene Notiz im Vault, nicht im Repo)

## Verbindliche Regel

Aenderungen an YAML-Schema oder Dateinamen gelten nur dann als fertig, wenn alle betroffenen Ebenen synchronisiert wurden.

## Pflicht-Checkliste bei Aenderungen

1. Domain-Regel anpassen:
`lesson_yaml_policy.py` und/oder `lesson_naming.py`
2. Parser-/Schema-Regel anpassen:
`yaml_registry.py`
3. Repository-Kanonisierung pruefen/anpassen:
`plan_table_file_repository.py`
4. Schreib-UseCases pruefen/anpassen (Typsetzung, Rename):
`core/usecases/*.py`
5. Tests/Fixures anpassen:
`tests/*.py`
6. README aktualisieren:
`README.md`
7. Vault-Uebersicht aktualisieren:
`<Unterrichtsordner>/YAML-Tags Einheitendateien.md` (eigene Notiz im Vault, nicht im Repo)
8. Migration planen/ausfuehren fuer bestehende Dateien (falls notwendig):
einmaliges Migrationsskript im jeweiligen Branch (nicht als dauerhafte Projektabhaengigkeit)
9. Validieren:
- `get_errors` ohne Fehler
- Tabellenlinks aufloesbar
- YAML in Einheitendateien enthaelt nur erlaubte Felder

## Review-Regel (Pull Request / Selbstcheck)

Ein Review muss explizit bestaetigen:

- Rule-Code aktualisiert (`lesson_yaml_policy.py`, `lesson_naming.py`)
- Enforcement aktualisiert (`yaml_registry.py`, Repository)
- Doku aktualisiert (`README.md`, dieses Dokument, Vault-Uebersicht)
- Tests/Fixures angepasst

Wenn einer dieser Punkte fehlt, ist die Aenderung nicht done.

## Automatischer Guardrail

Vor Commit ausfuehren:

```powershell
python tools/ci/check_einheiten_schema.py <Unterrichtsordner>
```

Der Check bricht mit Exit-Code 1 ab, wenn eine Einheitendatei gegen Naming- oder YAML-Regeln verstoesst.
Er fuehrt **keine eigenen Regeln**: Namensformat (`lesson_naming.is_random_lesson_stem`), Endungen,
Pflichtfelder (`yaml_registry.LESSON_SCHEMA`) und erlaubte Felder (`lesson_yaml_policy`) werden
importiert. Eine Schema-Aenderung im Code gilt damit automatisch auch fuer den Check.
`fehler` gilt dort als bekanntes Feld (`unit_status.UNIT_ERROR_KEY`), weil der Kursplaner es selbst schreibt.

