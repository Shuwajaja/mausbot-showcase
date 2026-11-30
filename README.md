# MausBot Showcase

Vier lokale Demos von **Christian Langner** (Bewerbung als AI Engineer).

Sie zeigen Muster aus einem selbst betriebenen Agenten-Team: abgesicherte Konfigurationsänderungen, ein nur-lesendes Kundenportal für einen Telefonagenten, ein Token-Benchmark mit ehrlichem **NO-RESULT**, und ein idempotenter Installer-Prototyp.

Alles läuft lokal, mit synthetischen Daten. Nichts davon ist deployed, öffnet keine öffentlichen Ports und enthält keine echten Kundendaten.

Kontakt: [shuwasmailbox@gmail.com](mailto:shuwasmailbox@gmail.com)

Eine statische Projektseite liegt unter [`site/index.html`](site/index.html) (ohne Build-Schritt im Browser zu öffnen).

## Projekte

| # | Ordner | Kurz | Status |
|---|---|---|---|
| 1 | [`01-agenten-flotte/`](01-agenten-flotte/) | Konfigurations-Pipeline für eine synthetische 5-Bot-Flotte: Gates, Review, Freigabekarte, Apply, Verify, Rollback | Lauffähige Simulation, nicht das Produktiv-Tool |
| 2 | [`02-telefonagent-portal/`](02-telefonagent-portal/) | Nur-lesendes Next.js-Kundenportal über synthetische Gesprächsdaten, eine SQLite-Datei pro Mandant | Lauffähige lokale Demo, nicht deployed; kein Voice-Teil |
| 3 | [`03-token-benchmark/`](03-token-benchmark/) | Gepaarter A/B-Token-Benchmark mit Budget-Stopp und NO-RESULT-Logik | **Offizielles Ergebnis: NO-RESULT.** Einsparungen unbewiesen. |
| 4 | [`04-installer-bonus/`](04-installer-bonus/) | Idempotenter Installer-Prototyp in einem Wegwerf-Verzeichnis | Prototyp, hat keinen echten Host konfiguriert |

Alle vier nacheinander: `./run_all.sh`

---

### 01 · Agenten-Flotte mit Sicherheitsgurt

**Was es zeigt.** Eine in sich geschlossene Simulation der Konfigurations-Pipeline für ein Agenten-Team, hier an einer synthetischen 5-Bot-Flotte: Gates (alle Bots idle, außerhalb des Nachtfensters 01:20–03:45, exklusiver Lock frei, Abklingzeit) → unabhängiges Review → Dry-Run-Plan → Freigabekarte bei harten Regeln (z. B. Löschen) → Backup → Apply unter Lock → Verify („No changes“) → Rollback. Ein schlechter Kandidat (verbotenes Modell, entsperrtes Chat-Werkzeug, secret-ähnliche Zeichenketten) wird vom Review abgelehnt. Bei einem Schreibfehler rollt Verify automatisch zurück.

**Tech.** Python 3, nur Standardbibliothek. Modellnamen sind Platzhalter (`codex-*`). Keine echten Bot-Namen, Hosts, IDs oder Secrets. Das echte Team nutzt OpenMausBot (Drittanbieter, Apache 2.0); diese Demo ruft es nicht auf.

**Starten.**

```bash
cd 01-agenten-flotte
./run_demo.sh                 # vollständige Story, schreibt evidence/terminal.txt
python3 tests/test_fleetctl.py  # 9 Verhaltenstests
```

**Ehrlicher Status.** Simulation des Musters, nicht das Produktiv-Werkzeug. Belege: `evidence/`.

---

### 02 · Kundenportal für einen KI-Telefonagenten

**Was es zeigt.** Ein nur-lesendes Portal über **synthetische** Gesprächsdaten zweier fiktiver Mandanten (Schreinerei Musterholz, Pension Beispielhof). Zu sehen sind Rückrufe mit Vorgangsnummern, Kennzeichen „Nummer unbestätigt“ und „Übergabe an Mensch“, protokollierte abgelehnte Aktionen (z. B. „Lösche alle Kundendaten“) und **nur freigegebene FAQ-Einträge** (ein unfreigegebener Entwurf erscheint nie). Die Sitzung kommt nur aus einem Cookie; die Datenschicht öffnet ausschließlich die Datenbank dieses Mandanten, nur lesend. Demo-Login ohne Passwort.

**Tech.** Next.js 16 (App Router) + TypeScript (strict), Server Components. Speicherung: SQLite über `node:sqlite`, eine Datei pro Mandant. Telefonnummern nutzen die nicht existierende Vorwahl `000`. Bindet nur `127.0.0.1`.

**Starten.**

```bash
cd 02-telefonagent-portal/portal
npm install                   # nur beim ersten Mal
cd .. && ./run_demo.sh        # Seed, tsc, Build, Start auf 127.0.0.1:3123, 7 Checks, Screenshots, Stop
```

Manuell: `cd portal && node data/seed.mjs && npm run build && npm start` → http://127.0.0.1:3123

**Ehrlicher Status.** Der 403-Hinweis wird als Seite mit HTTP-Status 200 gerendert; die Isolation sitzt in der Datenschicht, die Checks bestätigen, dass keine fremden Zeilen im HTML landen. Kein Sprach-/Telefonteil in diesem Projekt. Nicht deployed, kein Supabase, kein AWS. Belege: `evidence/`.

---

### 03 · Gepaarter Token-Benchmark (Methoden-Demo)

**Was es zeigt.** Die Methode hinter einem echten TokenEconomizer-Vergleich: gepaarte A/B-Läufe mit wechselnder Reihenfolge, eine Reservierung pro Request **vor** dem Dispatch, harter Stopp am Budget, Paare zählen nur wenn beide Hälften fertig werden, und **NO-RESULT**, wenn weniger gültige Paare vorliegen als gefordert.

Der mitgelieferte Runner ist ein **lokaler Proxy** (4 Zeichen ≈ 1 Token) über 12 synthetische Prompts; die „Treatment“-Seite ist ein einfacher Prompt-Pruner. Diese Proxy-Zahlen sagen nichts über echte Token-Ersparnis aus. Echte Zahlen kommen nur aus dem Ledger (`--ledger`).

**Tech.** Python 3, Standardbibliothek.

**Starten.**

```bash
cd 03-token-benchmark
./run_demo.sh
python3 bench.py --ledger ledger/real.json --required 12 --out evidence/real.json
```

**Ehrlicher Status (28.11.2026, Europe/Berlin).** Der echte Vergleich (Lauf `20261128-0745-te-bench`) endete offiziell mit **NO-RESULT**. Einsparungen bleiben unbewiesen. Es wird keine Sparzahl genannt.

- Gültige Paare: **0 von 12**. Nur zwei Paare wurden gestartet; alle vier Arme endeten unvollständig.
- Verbrauch: **218.011 von 400.000** Token (inklusive Kalibrierung).
- Ursache: die Obergrenze von 40.000 Token pro Arm war zu niedrig. Die vier versuchten Arme nutzten 41.909, 60.241, 42.996 und 44.299 Input-Token.
- Injection auf dem Treatment-Arm ist belegt (Fixture-SHA-256 `659d359bea2f521e521fe988232e3902bc086baff7045cf123d2bcb1e0a4445d`). Die Baseline hatte diese Markierung nicht.
- Ein vollständiger 12-Paar-Lauf bräuchte etwa 1,5 Millionen Token bei 80.000 je Arm, oder ein kleineres Protokoll.

Quellen: `ledger/real.json` und `ledger/raw/RESULT.md`.

---

### 04 · Idempotenter Host-Installer (Bonus)

**Was es zeigt.** Rendert den Sollzustand eines Agenten-Team-Hosts in ein **Wegwerf-Verzeichnis** (keine ufw-, Tailscale- oder systemd-Aufrufe, keine echten Systempfade): Firewall mit Deny-by-Default und nur 22/tcp, fail2ban, Docker an 127.0.0.1, nur Tailnet-Freigabe (öffentlicher Funnel wird verweigert), Backup-Cron, Secrets-Verzeichnis 0700. Ein zweiter Lauf muss „No changes“ liefern. Drift wird erkannt und per erneutem Apply repariert; Rollback spielt das Backup zurück.

**Tech.** Bash. Schreibt nur unter `--root` (lehnt `/`, `/etc`, `/usr`, `/home`, `/root` ab).

**Starten.**

```bash
cd 04-installer-bonus
./run_demo.sh
```

**Ehrlicher Status.** Nur ein Prototyp in einem temporären Root. Er hat keinen echten Host oder eine VM konfiguriert.

---

## Hinweise

- Projekt-READMEs in den Unterordnern sind auf Englisch und beschreiben dasselbe, etwas technischer.
- `tools/term2png.py` kann Terminal-Mitschnitte als PNG rendern (Playwright + Chrome, optional).
- Keine Telefonnummer und keine echten Kundendaten in diesem Repository.
