# Kursplaner (Code/kursplaner)

## Überblick

## Vor der ersten Nutzung (Pflicht)

Im Ordner `kursplaner` einmal ausfuehren:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Der Kursplaner hat zwei Hauptbereiche:

1. **Manager-Hauptfenster**: Übersicht aller Kurspläne
2. **Neu-Fenster**: Neuen Kurs direkt anlegen

Zusätzlich gibt es den **Terminplaner-CLI-Einstiegspunkt**.

---

## Upgrade auf mehrere Leitkompetenzen (Pflicht, einmalig)

Sequenzdateien speichern die vorrangig geförderten Kompetenzen als YAML-Liste `Leitkompetenzen`. Das frühere Einzelfeld `Leitkompetenz` wird von der App **nicht mehr unterstützt**.

- **Erledigt (2026-10-06):** Der Vault-Bestand ist migriert. Das einmalige Werkzeug `tools/migrate_sequence_focus_competencies.py` wurde danach entfernt; bei Bedarf (z. B. für eine alte Vault-Kopie) ist es in der Git-Historie abrufbar (`git show 8df8f2f:tools/migrate_sequence_focus_competencies.py`).
- **Weiterhin nutzbar:** `python -m tools.check_list_field_entries` (nur lesend, im Ordner `kursplaner` mit aktivierter `.venv`) meldet Listeneinträge, die den Listenvertrag verletzen (z. B. mit `;`), sowie nicht lesbare Stunden-/Sequenzdateien. Solche Dateien lehnt die App mit einer Fehlermeldung ab.

---

## Begriffe

- **Kurs**: ein Fach in einer Lerngruppe für ein Halbjahr
- **Einheit**: eine Spalte im Kursplan

Hinweis zur Kompatibilität: interne YAML-/Tabellenschlüssel wie `Lerngruppe`, `Fach`, `Stunden`, `Stundenthema` bleiben aktuell technisch unverändert.

---

## Neu an der Struktur

### Architektur (Code)

Die Python-Pakete sind jetzt tiefer verschachtelt für mehr Übersicht:

- `kursplaner/adapters/gui` (GUI)
- `kursplaner/adapters/cli` (CLI)
- `kursplaner/core/services` (Anwendungslogik)
- `kursplaner/core/domain` (Fachlogik)
- `kursplaner/core/storage` (Dateioperationen)
- `kursplaner/core/config` (Defaults + persistente Pfad-Settings)

### Plan-Datei (pro Kurs)

Plan-Dateien tragen am Anfang YAML-Metadaten:

- `Lerngruppe` (Wiki-Link, z. B. `"[[GK blau-1]]"`)
- `Kursfach`
- `Stufe` (1–13)
- `Rhythmus`: der Stundenplan des Kurses, also Wochentage, Startzeit und Stundenzahl, optional nur in geraden/ungeraden Kalenderwochen (`gKW`/`uKW`) und mit Stundenplanwechseln (`ab <Datum>`), z. B. `"Mo 08:00 2"` oder `"Do 07:50 2 gKW"`
- optional `Bundesland` und `Schulform` (z. B. `"Niedersachsen"`, `"IGS"`): bestimmen, welche Kerncurriculum-Einträge des Kompetenznetzes für den Kurs gelten (Startfilter des Kompetenznetzes). Neue Kurse übernehmen sie aus den Einstellungen („Neue Kurse“); bestehende Kurse ergänzt `python -m tools.set_course_kc_context` (erst mit `--dry-run`, vorher den Vault sichern).
- optional `KC-Profil`, `Kompetenzen`, `Stundenziel`

**Ausführliche Anleitung zum Stundenplan-Format, zu zweiwöchigem Unterricht und zu Stundenplanänderungen: [docs/STUNDENPLAN_RHYTHMUS.md](docs/STUNDENPLAN_RHYTHMUS.md).**

### Plan-Tabelle in der Kursdatei

Die Planungstabelle hat diese 3 Spalten:

- `Datum` (`TT-MM-JJ`)
- `Inhalt`: Link auf eine Einheit (z. B. `[[ab12cd]]`) oder leer
- `Thema/Ausfall`: Oberthema einer noch nicht angelegten Einheit, ein Ausfall (`X <Grund>`) oder Ferien/Feiertag (`X <Grund> X`)

Startzeit und Stundenzahl stehen nicht in der Tabelle. Sie werden für jedes Datum aus `Rhythmus` berechnet; Ferien- und Ausfallzeilen zählen mit 0 Stunden.

### Einheiten-Dateien (Ordner `Einheiten`)

Die verlinkten Einheiten-Dateien tragen die inhaltlichen Daten in YAML, z. B.:

- `Oberthema`
- `Stundenthema`
- `Stundenziel`
- `Teilziele` (Liste)
- `Sonderziele` (Liste, zusätzliche freiwillige Ziele über das Stundenziel hinaus)
- `Kompetenzen` (Liste)
- `Material` (Liste)

Einheiten-Dateien enden auf `.md` oder – als Blattwerk-Kurzentwurf – auf `.ebw`. Beide werden gleich behandelt; ein Link `[[ab12cd]]` findet zuerst `ab12cd.md`, sonst `ab12cd.ebw`. Das Blattwerk-Feld `document_type` bleibt beim Speichern erhalten.

---

## Manager-Hauptfenster

### Funktionsübersicht (grundsätzlich verfügbar)

Die Aktionen sind immer über das Menü erreichbar; in der Toolbar werden sie je nach Auswahlkontext ein-/ausgeblendet.

- **Datei**
	- Neu
	- Lesson-Index neu aufbauen
	- Einstellungen
- **Bearbeiten**
	- Undo
	- Redo
- **Aktion**
	- Einheit kopieren
	- Einheit einfügen
	- Markdown finden
	- Einheit leeren
	- Einheit aufsplitten
	- Einheiten zusammenführen
	- Ausfall zurücknehmen
- **Toolbar-Kontextaktionen**
	- Als Unterricht
	- Als Ausfall
	- Als Hospitation
	- Als LZK
	- ← / → (Spalten verschieben)
- **Shortcuts**
	- `Strg+N`, `Strg+C`, `Strg+V`, `Strg+Z`, `Strg+Y`

### Start-Prüfung für Pfade

Beim Programmstart werden alle konfigurierten Pfade geprüft (Unterrichtsordner, Kalenderordner).

Wenn ein Pfad fehlt/ungültig ist:

- wird der Benutzer informiert,
- danach wird direkt ein System-Ordnerdialog geöffnet,
- erst mit gültigen Pfaden startet das Hauptfenster.

Die Pfade werden persistent gespeichert.

Speicherort der Konfiguration:

- `Code/kursplaner/config/paths.json`

Es wird **nichts** mehr in AppData oder anderen systemweiten Nutzerverzeichnissen gespeichert.

### Strikte YAML-Prüfung

Der Manager prüft beim Laden **alle in den Planungstabellen verlinkten Stunden-Markdowns** sofort auf gültige YAML-Daten.

- fehlendes YAML-Frontmatter wird sofort als Fehler gemeldet,
- fehlende Pflichtfelder werden sofort als Fehler gemeldet,
- es wird nichts „stillschweigend“ mit leeren Defaults weitergeführt.

Wenn bei einer Einheit das YAML-Frontmatter fehlt, fragt die GUI beim Laden,
ob das YAML ergänzt werden soll. Dabei kann die Art gewählt werden:

- Unterricht
- LZK
- Hospitation

### Linke Übersichtstabelle

Zeigt pro Unterricht:

- `Unterricht`
- `Nächstes Thema`
- `Reststunden`
- `Nächste LZK`

`LZK` wird aus dem Inhalt (insb. Stundenthema/Kommentar mit „LZK") erkannt.

Wenn beim initialen Laden/Aktualisieren einzelne Unterrichte nicht vollständig
berechnet werden können, bleiben sie trotzdem in der Übersicht sichtbar und
werden mit `⚠` markiert (statt aus der Liste zu verschwinden).

### Rechte Detailtabelle (dynamisch)

Die rechte Tabelle basiert auf der Plan-Tabelle plus den verlinkten Stunden-YAML-Daten und zeigt:

- Datum / Stunden / Inhalt
- Oberthema / Stundenthema / Stundenziel / Kompetenzen / Material

Zusätzlich gibt es fachbezogene Anzeigemodi mit automatischer Umschaltung je Spaltentyp:

- **Unterricht**: Stundenthema, Oberthema, Stundenziel, Teilziele, Sonderziele, Kompetenzen, Material; bei verknüpftem UB zusätzlich Beobachtungsschwerpunkte (Text), Baustellen und Ressourcen (Listen), alle drei im Frontmatter der UB-Datei
- **LZK**: zu schreibende LZK (Stundenthema), Oberthema, Kompetenzhorizont, Inhaltsübersicht
- **Ausfall**: Ausfallgrund, Vertretungsmaterial
- **Hospitation**: Stundenthema, Oberthema, Beobachtungsschwerpunkte

Die Moduswahl ist manuell per Buttons möglich; mit **Auto je Spalte** wird bei Auswahl einer Spalte automatisch auf deren Art umgeschaltet.

Über den Zeilenfilter lässt sich je Feld festlegen, in welchen Ansichten seine Zeile erscheint. Zellen gibt es dabei nur bei Stunden, die das Feld tatsächlich haben – eine Unterrichtsstunde bekommt also nie ein Feld einer Hospitation. Einzige Doppelrolle: „Beobachtungsschwerpunkte“ zeigt bei Hospitationen das Feld der Stunde und bei Unterricht mit UB den Beobachtungsschwerpunkt der UB-Datei.

#### Bearbeitung

- Doppelklick auf Zelle: editieren
- Speichern beim Verlassen der Zelle (nur wenn eine gültige verlinkte Stunden-Markdown vorhanden ist)
- Bei Ausfall-Zeilen (Inhalt vorhanden, aber kein Link) wird die Zeile ausgegraut
- Spalten ohne bekannte Stunden-Markdown sind schreibgeschützt
- Für fehlende/verlorene Links steht die Aktion **Markdown finden** zur Verfügung (Datei wählen, zurück an passenden Ort verschieben, Link aktualisieren)

Beim Erstellen einer neuen Stunde über **Stunde erstellen** öffnet sich ein Bau-Dialog:

- Stundenthema
- Oberthema (aus vorherigen Stunden vorbefüllt, aber editierbar)
- Inhalte (Mehrfachauswahl aus `30 Baukasten/34 Fachinhalte/<Fach>`)
- Methodik (Mehrfachauswahl aus `30 Baukasten/33 Fachdidaktik/<Fach>`)

Ausgewählte Inhalte/Methodiken werden als Wiki-Links unter `## Inhalte` und `## Methodik` in die neue Stunden-Datei geschrieben.

Dateiname für neue Stunde: ein **6-stelliger Zufallscode** aus `[a-z0-9]` (z. B. `ab12cd.md`). Das gilt auch für eingefügte Kopien; das Stundenthema steht nur im YAML und wird im Plan per Dataview-Link live angezeigt.

Pflichtfelder im Stunden-YAML: `Stundentyp` mit einem der Werte `Unterricht`, `LZK`, `Ausfall`, `Hospitation` und `Dauer`. Das `Stundenthema` ist optional und darf leer bleiben – es wird nie durch einen Platzhalter oder den Dateinamen ersetzt.

Zwei weitere Felder darf jeder Stundentyp tragen:

- `warnung`: Liste von Warnungen zur Einheit. Steht nur in der Datei, wenn sie nicht leer ist.
- `fehler`: aktuelle Beschreibung, warum die Datei nicht geladen werden kann. Der Kursplaner schreibt und entfernt dieses Feld beim Laden selbst; von Hand pflegen ist nicht nötig.

### Governance fuer Schema/Naming

Verbindliche Dokumentation und Aenderungs-Checkliste:

- `docs/EINHEITENDATEIEN_SCHEMA_GOVERNANCE.md`
- `docs/ARCHITEKTUR_KERN.md` (stabiler Ist-Zustand der Architektur)
- `docs/ARCHITEKTUR_UMSETZUNGSPLAN.md` (nur offene Architekturarbeit)
- `docs/DEVELOPMENT_LOG.md` (Verlauf von Feature-/Architekturaenderungen)
- `CHANGELOG.md` (oeffentliche, nutzerorientierte Aenderungen)
- `docs/COPILOT_WORKFLOW.md` (Prompt- und Review-Standard fuer Copilot)

Single Source of Truth im Code:

- YAML pro `Stundentyp`: `kursplaner/core/domain/lesson_yaml_policy.py`
- Dateiname (Zufallscode `[a-z0-9]{6}`): `kursplaner/core/domain/lesson_naming.py`
- Mindestvalidierung: `kursplaner/core/domain/yaml_registry.py`

Empfohlener Pre-Commit-Check:

- `python tools/ci/check_einheiten_schema.py` (Regeln kommen aus dem Code; ohne Argument wird `10 Unterricht` im Vault geprüft)

### Maussteuerung in der Detailtabelle

- Mausrad: vertikal scrollen
- `Shift` + Mausrad: horizontal scrollen
- `Strg` + Mausrad: Zoom

### Themes

Unter **Ansicht → Theme** sind die gleichen Theme-Optionen verfügbar wie in Blattwerk/NamenFit.

### Einstellungen

Unter **Datei → Einstellungen…** können die zentral verwalteten Pfade jederzeit geändert werden.

- Unterrichtsordner
- Kalenderordner

Zusätzlich ist dort die **UB-Vergangenheitsregel** konfigurierbar:

- Uhrzeit im Format `HH:MM` (24h), ab der UBs am aktuellen Datum als Vergangenheit zählen
- Standard ist `15:00`
- Die Einstellung wirkt sowohl auf die UB-Achievements als auch auf die "letzten UB-Punkte" im Dialog **Einheit planen**

Persistenz:

- `config/ui_preferences.json` unter dem Schlüssel `ub_past_cutoff_time`

---

## Neu-Fenster

Eingaben:

- Fach
- Lerngruppe
- Stufe (1–13)
- Halbjahr **oder** Startdatum
- Unterrichtsrhythmus Mo–Fr: je Tag Häkchen, Woche (`jede Woche`, `gKW`, `uKW` oder `gKW + uKW` für A/B-Wochen mit zweiter Eingabezeile), Startzeit und Stunden (1–4)

Beim Anlegen:

- Unterrichtsordner wird angelegt
- Plan-Datei wird neu erstellt
- YAML-Metadaten inkl. `Rhythmus` werden vorangestellt
- Terminplan wird angehängt (zweiwöchige Tage nur in den passenden Kalenderwochen)
- Feiertage/Ferien werden als `X <Grund> X` markiert und zählen mit 0 Stunden

Stundenplanwechsel im laufenden Kurs: Menü **Aktion → Stundenplanänderung…**. Details zu beidem stehen in [docs/STUNDENPLAN_RHYTHMUS.md](docs/STUNDENPLAN_RHYTHMUS.md).

---

## UB-Ansicht

Die UB-Ansicht zeigt Fortschrittskacheln mit Ringdarstellung je Ziel.

- Jede Kachel zeigt den numerischen Stand direkt im Symbol (`current/target`, z. B. `1/4`)
- Nicht erfüllte Kacheln verwenden ein abgedunkeltes Symbol, um den offenen Zustand klarer erkennbar zu machen
- Die Datumsfilterung nutzt die konfigurierbare UB-Vergangenheitsregel aus den Einstellungen

---

## Start

### GUI

- `start-kursplaner.bat`
- oder `py -3 app.py`

### Terminplaner CLI

- `start-terminplaner.bat`
- oder `py -3 planer_cli.py`

---

## Lokale Quality-Gates (pre-commit)

Einmalig einrichten:

```powershell
py -3 -m pip install -r requirements-dev.txt
py -3 -m pre_commit install
py -3 -m pre_commit install -t pre-push
```

Manueller Lauf:

```powershell
py -3 -m pre_commit run --all-files
```

