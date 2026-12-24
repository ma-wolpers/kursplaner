# Sichtbarer GUI-Test (Kursplaner)

Ein echtes Kursplaner-Fenster mit einem synthetischen Testkurs, ohne echte Kurse und ohne die eigene Konfiguration.

```powershell
.venv\Scripts\python.exe tools\gui_e2e\run.py            # automatischer Lauf, Exit-Code 0 = bestanden
.venv\Scripts\python.exe tools\gui_e2e\run.py --manual   # App mit Testkurs starten und selbst klicken
```

## Warum eine Code-Kopie

`config/paths.json` liegt neben dem Code und zeigt im Arbeits-Repo auf echte Kurse. Der Start verschiebt außerdem vergangene Einheiten ins Archiv. Ein Fenstertest läuft deshalb nie aus dem Repo, sondern aus einer Kopie unter `<Temp>/kursplaner_gui_e2e`, die jeder Aufruf frisch aus dem aktuellen Stand baut (wenige Sekunden). Die Kopie gehört nicht ins Git: Sie wäre doppelter Code und nach dem nächsten Commit veraltet.

## Inhalt

| Datei | Zweck |
|---|---|
| `fixture/` | Testkurs „Testkurs 26-2“ (Termine im Jahr 2027, damit der Start nichts archiviert) |
| `build_env.py` | baut die Umgebung: Code-Kopie (bw-gui aus der installierten Version), Fixture, UB-Datei und UB-Übersicht, eigene `paths.json` |
| `drive_gui.py` | automatischer Lauf: ersetzt nur die Dialoge durch vorgegebene Antworten, löst die Aktionen über die echten Intents aus und prüft Zustand und Dateien |
| `run.py` | Einstieg: bauen, dann Treiber oder App mit umgelenktem `APPDATA` starten |

## Testkurs

| Termin | Einheit | Zweck |
|---|---|---|
| 04-01-27 | `aa0001` | normale Einheit (wird gelöscht, Nachrücken) |
| 07-01-27 | `aa0002` | Einheit mit Warnung |
| 11-01-27 | `aa0003` | Datei ohne YAML-Kopf (reparierbar) |
| 14-01-27 | `aa0004` | ungültiger Listeneintrag (Fehler, nicht reparierbar) |
| 18-01-27 | `aa0005` | LZK |
| 21-01-27 | `aa0006` | Einheit mit Unterrichtsbesuch (`ub 27-01-21`) |
| 25-01-27 | `aa0007` | normale Einheit |
| 28-01-27 | `fehlt00` | Link ohne Datei |
| 01-02-27 | `aa0008` | normale Einheit |
| 04-02-27 | – | Lücke |
| 08-02-27 | `aa0009` | normale Einheit hinter der Lücke |

Neue Prüfungen kommen als weiterer Schritt in `drive_gui.py` (`STEPS`); neue Testdaten als Dateien in `fixture/`.
