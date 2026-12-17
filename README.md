# WoltLab Plugin Recovery Tool

> Notfall-Wiederherstellung für WoltLab Suite 6.0+ — repariert das ACP, deinstalliert defekte Plugins, stellt fehlende Plugin-Dateien wieder her und löscht Caches, auch wenn das Admin-Panel nicht erreichbar ist.

**Sprache / Language:** [Deutsch](README.md) | [English](README.en.md)

[![Release](https://img.shields.io/github/v/release/benjarogit/sc-woltlab-plugin-recovery)](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases)
![WoltLab Suite](https://img.shields.io/badge/WoltLab%20Suite-6.0+-blue.svg)
![PHP](https://img.shields.io/badge/PHP-8.1+-purple.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

<p align="center">
  <img src="https://github.com/user-attachments/assets/387d02cb-4d84-47e9-8d2b-aac2cebccf8a" width="100%">
</p>

## Installation

Alles Nötige liegt unter **[Releases](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases)** — nicht „Code herunterladen“.

1. **[`plugin-recovery-tool.php` herunterladen](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases/latest/download/plugin-recovery-tool.php)** und ins **WoltLab-Hauptverzeichnis** legen (neben `global.php`).
2. Im Browser aufrufen: `https://ihre-domain.de/plugin-recovery-tool.php`
3. Auth durchführen (siehe unten) — danach lädt das Tool das passende Paket **`recovery-X.Y.Z.tar.gz`** vom [aktuellen Release](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases/latest) und entpackt es nach `recovery-tool/`.
4. Schlägt der automatische Download fehl: auf der Seite im Tool den Link zum Archiv nutzen und manuell nach `recovery-tool/` entpacken.

```
ihr-woltlab-root/
├── global.php
├── plugin-recovery-tool.php
├── plugin-recovery-auth.php      ← nach Auth-Upload
└── recovery-tool/                ← wird vom Tool angelegt
```

**Upgrade von 1.x:** Alte `plugin-recovery-tool.php` durch die neue Version aus dem Release ersetzen. Auth-Ablauf bleibt gleich.

### Anmeldung (Auth-Datei)

Beim ersten Aufruf erzeugt das Tool auf **Ihrem Server** die Datei `plugin-recovery-auth.php` (wie bei WoltLabs [Recovery-Tool](https://manual.woltlab.com/de/recovery-tool/)):

1. Tool-URL im Browser öffnen  
2. `plugin-recovery-auth.php` vom Server herunterladen und wieder ins gleiche Verzeichnis hochladen  
3. **„Recovery Tool starten“** — gültig für **24 Stunden**

### Nach der Nutzung entfernen

Button **„Recovery Tool vollständig entfernen“** im Tool verwenden. Es löscht sich selbst, die Auth-Datei, den Ordner `recovery-tool/`, `uploads/` und Recovery-Logs unter `log/`. **Nicht dauerhaft auf dem Server lassen.**

---

## Wann hilft das Tool?

- ACP zeigt Fehler wie „Call to a member function toHtml() on null“
- Plugin-Installation ist fehlgeschlagen, Admin-Panel defekt
- `ClassNotFoundException` nach partiellem Löschen von Plugin-Dateien
- Plugin soll entfernt werden, ACP ist nicht erreichbar
- Caches müssen geleert werden, nichts anderes funktioniert
- Admin-Passwort ohne ACP zurücksetzen

## Modi

| Modus | Funktion |
|--------|----------|
| **ACP Repair** | Defekte ACP-Menüeinträge per Package-ID oder Archiv entfernen |
| **Plugin Uninstall** | Plugin vollständig aus Datenbank und Dateisystem entfernen (Assistent mit Backup) |
| **User Management** | Benutzer suchen, Passwort, Gruppen, E-Mail, 2FA |
| **Cache Clear** | Templates und Cache-Verzeichnisse leeren |
| **Package List Repair** | Verwaiste Paket-Einträge in der Datenbank bereinigen |
| **Plugin-Dateien reparieren** | Fehlende `.class.php` aus Paket-Archiv wiederherstellen |
| **Recovery-Wizard** | Geführte Reparatur: Diagnose → Auswahl → Ausführung |

<p align="center">
  <img src="https://github.com/user-attachments/assets/0278a36b-419b-45be-8b60-971c1ff1d3d0" width="100%">
</p>

---

## Funktionen im Überblick

### ACP Repair

Defekte ACP-Menüeinträge entfernen (per Identifier oder hochgeladenem `.tar`/`.tar.gz`), mit Vorschau vor dem Löschen. Cache wird danach geleert.

### Plugin Uninstall

Gib für eine neue Analyse die Paketkennung ein oder lade das Paketarchiv hoch. Prüfe vor dem Entfernen, ob die angezeigte Kennung zum betroffenen Paket gehört.

3-Schritt-Assistent: Analyse aller PIP-Ressourcen → optionales SQL-Backup → Ausführung. Dry-Run möglich. **Unwiderruflich** — vorher Datenbank sichern.

### User Management

Benutzer suchen, Passwort setzen, Gruppen, E-Mail, Konto aktivieren, 2FA deaktivieren.

### Cache Clear

Löscht `tmp/`, `cache/`, `templates/compiled/`, `acp/templates/compiled/` direkt auf dem Dateisystem.

### Package List Repair

Bereinigt verwaiste `wcf_package_installation_queue`- und `wcf_application`-Einträge.

### Plugin-Dateien reparieren & Recovery-Wizard

In der Entwicklungsversion zeigt „Plugin-Dateien reparieren“ fehlende und geänderte Klassen aus dem Dateiprotokoll des Pakets an. Das gilt auch für Klassen, die der Bootstrap nicht direkt lädt. Fehlende Dateien sind vorausgewählt. Vorhandene Dateien müssen Sie ausdrücklich auswählen. Den Paket-Bootstrap können Sie separat auswählen. Bei leerer oder veralteter Auswahl wird nichts kopiert. Verwenden Sie ein vertrauenswürdiges Archiv der gewünschten Version. Die Optionsdatei bleibt bei dieser Dateireparatur unverändert.

Bei einer erneuten Analyse prüft das Werkzeug auch registrierte PHP-Klassen, die bereits mit dem Archiv übereinstimmen. Eine Warnung kann deshalb auch ohne auswählbare Datei erscheinen. Vergleichen Sie in diesem Fall das Dateiprotokoll mit Ihrer Sicherung. Lassen sich keine registrierten Pfade ermitteln, bleibt der Vergleich offen. Der Vergleich berücksichtigt auch Unterverzeichnisse mit Großbuchstaben wie `lib/system/gridView/`. Die Schreibweise muss mit dem Paket übereinstimmen.

Die Vorschau nennt auch registrierte PHP-Skripte im Ordner `acp/`, die im gewählten Dateiarchiv derselben Anwendung fehlen. Ein Eintrag belegt nur die Registrierung. Prüfen Sie die Paketversion und die Sicherung, bevor Sie daraus auf eine übrig gebliebene Datei schließen. Die Vorschau löscht nichts. Auch nach einer erfolgreichen Einzelreparatur zeigt das Ergebnis weiterhin Warnungen zu registrierten ACP-Skripten, die im Archiv fehlen, und zu abweichenden Prüfsummen bereits passender Klassen. Prüfen Sie diese Einträge anhand Ihrer Sicherung.

Nach dem Kopieren prüft „Plugin-Dateien reparieren“ jede kopierte PHP-Klasse gegen die SHA-256-Prüfsumme im Dateiprotokoll des Pakets. Eine Warnung nennt die betroffene Datei, wenn die Prüfsumme abweicht oder sich nicht eindeutig prüfen lässt. Das kann nach einem abgebrochenen Update passieren. Vergleichen Sie dann Paketstand, Dateiprotokoll und zusätzliche Dateien mit Ihrer Sicherung. Die Einzelreparatur lässt das Protokoll und zusätzliche Dateien unverändert. Für den separat auswählbaren Bootstrap erfolgt dieser Vergleich nicht.

Laden Sie das Paketarchiv hoch. In der Entwicklungsversion prüft die Dateivorschau des Assistenten die ausgewählten Klassen in den deklarierten Dateiarchiven. Sie zeigt fehlende Quelldateien an und nennt auch den Paket-Bootstrap, wenn dieser synchronisiert wird. Die Vorschau verändert keine Dateien der Installation. Prüfen Sie vor der Ausführung die Auswahl und sichern Sie die betroffenen Dateien. Die Ausführung kann vorhandene Dateien überschreiben.

Die Übersicht zählt Klassen und den Paket-Bootstrap getrennt. Fehlt eine angeforderte Klasse oder scheitert eine Kopie, bleibt die Warnung bis zur Zusammenfassung sichtbar. Die Vorschau prüft die Quelldateien. Ob das Ziel beschreibbar ist, zeigt erst die Ausführung.

**Optionen ergänzen (Entwicklungsversion).** Bei fehlenden Konstanten können Sie Schritt 5a gezielt aktivieren. Verwenden Sie nur ein vertrauenswürdiges Paket. Prüfen Sie in der Vorschau, ob eine eindeutige Quelle für die globale `options.inc.php` vorliegt. Bei mehreren möglichen Quellen bleibt die Datei unverändert. Der Assistent akzeptiert nur durch `defined` geschützte Definitionen mit einfachen Zeichenketten, Ganzzahlen oder Wahrheitswerten. Vor dem Ersetzen legt er eine Sicherung neben der Zieldatei an. Ein bereits übernommener identischer Abschnitt wird übersprungen. Dieser Schritt stellt keine Einstellungen aus der Datenbank wieder her.

---

### Dateiprotokoll nach einem abgebrochenen Update (Entwicklungsversion)

Dieser optionale Schritt benötigt lokalen Shell-Zugriff im Suite-Verzeichnis. Halten Sie die Website während der Reparatur im Wartungsmodus und verhindern Sie parallele Schreibzugriffe. Sichern Sie vor dem Update und nach einem Abbruch jeweils Datenbank und Dateien vollständig. Setzen Sie `PRIVATE` auf ein neues privates Verzeichnis mit absolutem Pfad außerhalb des Webroots, Modus 0700 und auf demselben Dateisystem. Ersetzen Sie die Paketkennung im Beispiel.

Erfassen Sie den funktionierenden Stand vor dem Update. Bewahren Sie jede Ausgabe getrennt auf. Verwenden Sie nur eigene, unveränderte Bestände derselben Installation aus vertrauenswürdigen Sicherungen.

```sh
umask 077
php recovery-tool/file-log.php capture com.example.demo > "$PRIVATE/before.json"
```

Bei einem Abbruch erfassen Sie den Fehlerstand vor jeder Reparatur. Wenn Dateien und Protokoll schon zu diesem Zeitpunkt voneinander abweichen, brechen Sie den Vorgang ab.

```sh
php recovery-tool/file-log.php capture com.example.demo > "$PRIVATE/failed.json"
```

Stellen Sie die ursprünglichen Paketdateien wieder her. Lassen Sie ein neu hinzugekommenes ACP-Skript zunächst unverändert. Prüfen Sie die Paketversion und klären Sie die Installationswarteschlange separat. Die Vorschau verlangt eine leere Warteschlange und ein InnoDB-Dateiprotokoll.

```sh
php recovery-tool/file-log.php preview "$PRIVATE/before.json" "$PRIVATE/failed.json" "$PRIVATE"
```

Kontrollieren Sie alle angebotenen Pfade und das Quarantäneziel. Bei Übereinstimmung setzen Sie `CONFIRMATION` auf den Wert von `confirmation` aus dieser Vorschau. Die Bestätigung bindet die Eingaben, bestätigt aber nicht deren Herkunft.

```sh
php recovery-tool/file-log.php restore "$PRIVATE/before.json" "$PRIVATE/failed.json" "$PRIVATE" "$CONFIRMATION"
```

Das Werkzeug stellt Prüfsummen und Zeitstempel in einer Transaktion wieder her. Es kann höchstens ein zusätzliches, unverändertes PHP-Skript unmittelbar unter `acp/` einer Anwendung in Quarantäne verschieben. Die Dateiverschiebung liegt außerhalb der Datenbanktransaktion. Nach einem Prozessabbruch oder unklarem Commit prüfen Sie die Quarantäne und die Datenbank vor jedem weiteren Versuch. Vergleichen Sie danach Paketstand, Nutzdaten und Funktionen mit der Sicherung. Nummernfolgen bleiben unverändert.

## Sicherheit

- **Sofort nach Gebrauch löschen** — voller Datenbankzugriff
- Auth-Token läuft nach 24 Stunden ab
- Geschützte Systemverzeichnisse können nicht versehentlich gelöscht werden
- Für normale Deinstallationen das WoltLab-ACP verwenden

## Voraussetzungen

- WoltLab Suite 6.0+
- PHP 8.1+
- Schreibrechte im WoltLab-Verzeichnis (inkl. `log/` für Debug bei Fehlern)

## Version & Änderungen

Aktuelle Version und Release Notes: [Releases](https://github.com/benjarogit/sc-woltlab-plugin-recovery/releases)

## Lizenz

MIT — Copyright (c) 2025 Sunny C.

## Quellcode und Entwicklung

Dieses Repository enthält auf dem Entwicklungsbranch nun auch `stub/`, `recovery-src/`, `dev/` und Offline-Regressionen. Einstieg: [Entwicklerdokumentation](dev/README.md), [Arbeitsregeln](AGENTS.md) und [Quellenherkunft](docs/source-import/manifest.json). Die frühere öffentliche Geschichte bleibt erhalten. Lokaler Build und tatsächliche Veröffentlichung sind getrennte Schritte; der Publisher zeigt standardmäßig nur eine Vorschau. Dies ist keine neue Versions- oder Wiederherstellungsfreigabe.
