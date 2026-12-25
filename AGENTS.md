# Agent Guardrails (kursplaner)

Dieses Repository hat verbindliche Leitplanken fuer KI-Programmierer.

Ziel in einfachen Worten:
- Architektur stabil halten.
- Keine stillen Abkuerzungen im GUI/Infrastructure-Schnitt.
- Nur offene Arbeit im Umsetzungsplan dokumentieren.

Verbindliche Regeln:

1. GUI-Intents
- `main_window.py` bleibt Orchestrator.
- Intent-Dispatch bleibt in `ui_intent_controller.py`.

2. Index-Wartung
- Rebuild/Invalidate des Lesson-Index bleiben zentral im Lesson-Index-Repository.
- Diese Wartungsschritte muessen zentrale Logs schreiben.

3. Doku-Pflicht
- Bei Architektur-Schnitten muss `docs/ARCHITEKTUR_KERN.md` angepasst werden.
- `docs/ARCHITEKTUR_UMSETZUNGSPLAN.md` enthaelt nur offene Arbeit.
- Feature- und Architektur-Aenderungen muessen im selben Zyklus in `docs/DEVELOPMENT_LOG.md` protokolliert werden.
- Nutzerrelevante Aenderungen werden in `CHANGELOG.md` gepflegt.
- Rein interne Aenderungen (Refactor, Tooling, Tests) bekommen keinen Changelog-Eintrag; ihr Eintrag in `docs/DEVELOPMENT_LOG.md` enthaelt dann den Satz `Kein CHANGELOG-Eintrag` (vom Guardrail geprueft, gleiche Regel in allen Programmen).

4. Automatische Gates
- Lokaler Hook und CI pruefen die Guardrails ueber `tools/ci/check_ai_guardrails.py`.
- Ein Verstoß blockiert Commit/PR.

5. Zentrale UI-Steuerung
- KeyBindings laufen über den bw-gui-Keyboard-Contract (`bw_gui.contracts.keybinding`); die Zuordnung steht zentral in `kursplaner/resources/shortcuts/shortcut_guide.json`.
- Pop-up-Regeln kommen aus bw-gui (`bw_gui.contracts.popup`, Overlay-Stack).
- Neue Shortcuts und neue Pop-ups werden zuerst an diesen zentralen Stellen definiert und erst danach in konkrete Views eingebunden.

6. Strict bw-gui-only-Policy
- Keine lokale tkinter/ttk-Widgetimplementierung in Repos.
- Neue wiederverwendbare GUI-Bausteine zuerst in bw-gui implementieren und erst danach in Repos anbinden.

7. Feature-Commit und Push-Disziplin
- Feature-Aenderungen werden in eigenstaendigen Commits gebuendelt.
- Push erfolgt manuell durch den Nutzer; kein Auto-Push.

Hinweis:
- Details der Architektur stehen in `docs/ARCHITEKTUR_KERN.md`.