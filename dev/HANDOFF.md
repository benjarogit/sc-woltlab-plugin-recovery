# Übergabe: Plugin Recovery

## 17. Dezember 2026 · Dateiprotokoll über die Kommandozeile (#11)

Der Test file-log-474 startet für jeden CLI-Aufruf einen eigenen PHP-Prozess. Er erfasst den Ausgangsstand vor der simulierten Dateiänderung und danach den abgebrochenen Stand. Eine verfrühte Vorschau, die Reparatur ohne gültige Bestätigung und eine Erfassung bei abweichenden Dateien müssen scheitern. Nach Rückgabe der ursprünglichen Klasse stellt die CLI zwei Registrierungen wieder her und verschiebt das zusätzliche Skript in Quarantäne. Die abschließende Erfassung entspricht dem Ausgangsstand.

PHP 8.5.13, echte temporäre Dateien und ein Testadapter für die Datenbank. Die übergreifende Prüfung mit echter Installation und der Webassistent bleiben offen.

The offline test captures the baseline before simulating an interrupted update. Separate CLI processes verify rejection of inconsistent files and missing confirmation, restore two registrations and quarantine the extra script. The final inventory matches the baseline. This uses a database fixture. A complete live workflow and the web wizard still need verification.

## 17. Dezember 2026 · Abbruch und Folgeupdates (#11, PR #10)

Geprüfter Werkzeugstand 25259c9, WoltLab 6.3.0 dev 1, PHP 8.6.0 und MariaDB 10.11.19. Zwei getrennte Nachweise liegen vor.

- Beim isolierten Nachstellen des Abbruchs aus einer Sicherung wurden die Reparaturfunktionen und die Dateiprotokoll-CLI verwendet. Der Vorherbestand wurde aus dem geprüften Export rekonstruiert. 168 Registrierungen wurden zurückgeführt und ein zusätzliches Skript kam in Quarantäne. Die 256 Paketdateien und 195 Dateiregistrierungen stimmten anschließend mit dem Ausgangsstand überein.
- Auf der ursprünglichen Testinstallation wurde das Dateiprotokoll separat wiederhergestellt. Der direkte Vergleich mit der Ausgangssicherung vor dem Abbruch bestätigt nach zwei Folgeupdates jeweils 258 Paketdateien und 197 Registrierungen. Fremde Registrierungen blieben unverändert. Links, Rabatte und Berechtigungen blieben erhalten. Bei 246 Optionen änderten sich nur der Aktualisierungszeitpunkt und zwei vorgesehene Abhängigkeiten.

Der strenge Rohvergleich nach der Wiederherstellung bleibt fehlgeschlagen. Die Inhalte aller 19 betrachteten Tabellen stimmen überein, der nächste Warteschlangenwert stieg von 3 auf 4. Die Folgeupdates nutzten die Nummern 4 und 5. Den Zähler nicht zurücksetzen. Der Webassistent und ein durchgehender Ablauf mit vorab per CLI erfasstem Ausgangsbestand bleiben offen. Unabhängiges Review und CI am jeweiligen PR-Stand vor einer Freigabe prüfen.

## 15. Dezember 2026 · Dateiprotokoll nach Updateabbruch (#11)

Der lokale Einstieg file-log.php nutzt den gemeinsamen Datenbankstart. Vorher- und Fehlerbestand getrennt mit capture erfassen. Nach der Klassenreparatur und separater Klärung der Warteschlange preview und erst nach Kontrolle restore verwenden. Aufruf und Grenzen stehen in beiden READMEs. Im Webdialog bleibt es bei der Warnung.

qa63-recovery228 · Die erste Gegenprobe erkannte ein schon vorher vorhandenes unregistriertes Skript. Die Vorschau lehnt den Fall jetzt ab. PHP-Syntax und 32 lokale Tests einschließlich temporärem Paketbau bestanden. PHP 8.6.0 mit dem nativen Datenbankadapter und isolierten MariaDB-10.11.19-Tabellen bestätigte den Weg von 195 auf 196 und zurück auf 195 Einträge. Eine Klasse aus dem Archiv korrigiert, 168 Registrierungen wiederhergestellt, ein zusätzliches Skript in Quarantäne. Fremde Zeile und Nummernfolge unverändert. Ein absichtlich fehlgeschlagenes DELETE führte zum Rollback. Ein simulierter Fehler nach der Verschiebung stellte das Skript zurück.

Offen bleiben ein vollständiger Live-Durchgang einschließlich Paketverwaltung und Nutzdaten, unabhängiges Review und die Prüfungen am jeweiligen PR-Stand. Bei Prozessabbruch oder unklarem Commit Quarantäne getrennt prüfen. Kein Release.

## 15. Dezember 2026 · Fehlende registrierte Klassen (#13)

Die Vorschau erfasst registrierte Klassen auch ohne Verweis im Bootstrap, wenn die Datei im Paketarchiv vorhanden ist und lokal fehlt. Vor der Bestätigung wird die Auswahl erneut berechnet. Eine inzwischen angelegte Datei bleibt erhalten.

qa63-class215 · Der Test zur expliziten Auswahl scheiterte auf 2d9832f. Nach der Korrektur bestanden die PHP-Syntaxprüfung und 30 Offline-Tests unter PHP 8.5.13 einschließlich temporärem Build. Die isolierte Gegenprobe unter PHP 8.6.0 mit einer archivierten Klasse lieferte vorher keine Auswahl, danach eine bytegenau wiederhergestellte Datei und anschließend keine offene Auswahl. Keine Live-Reparatur. Die Prüfung des Dateiprotokolls nach einem Updateabbruch bleibt unter #11 offen.

## 15. Dezember 2026 · HTML der Dateireparatur (#11)

Der bestehende Auswahltest verwendet die echten Funktionen für Hinweise, Symbole und Aktionsleiste. Er liest die Statusmeldungen aus dem erzeugten HTML. Bei einem zusätzlichen ACP-Skript muss die Warnung im ACP-Stil und in der eigenständigen Ansicht sichtbar bleiben, sowohl mit passender als auch mit abweichender Klassenprüfsumme. Der Rückweg zur Startseite muss angeboten werden.

qa63-recovery117-1 · PHP 8.5.13 · 30 Offline-Tests bestanden. Zwei Gegenproben mit einer falschen Erfolgsklasse wurden erkannt. Datenbank, Upload und Cache bleiben simuliert. Kein Produktcode geändert. Browserprüfung, vollständige Wiederherstellung und unabhängiges Review stehen aus.

## 13. Dezember 2026 · Warnungen nach der Kopierauswahl (#11)

Die Bestätigung konnte trotz eines zusätzlich registrierten ACP-Skripts Erfolg melden. Bei einer gleichzeitigen Prüfsummenabweichung fehlte der Skripthinweis. Auch eine abweichende Protokollzeile einer anderen, bereits zum Archiv passenden Klasse blieb ungenannt. Drei Fehler im bestehenden Dialogtest vor der Korrektur reproduziert. Die Bestätigung ermittelt beide Arten von Hinweisen erneut. Die Kopierauswahl bleibt unverändert.

PHP-Syntax und 30 Offline-Tests bestanden. qa63-recovery11-confirm1 prüfte den Bestätigungszweig unter PHP 8.6.0 und WCF 6.3.0 dev 1 mit dem ursprünglichen Archiv, einer temporären Tabelle mit 196 Protokolleinträgen und zwei Dateien aus der Abbruchsicherung in einem temporären Verzeichnis. Genau eine Klasse kopiert, Skript unverändert, je ein Hinweis für Skript und Prüfsumme. Upload, Darstellung und Cachebereinigung simuliert. Kein vollständiger Rollback. Webdialog, Review und Freigabe offen.

## 13. Dezember 2026 · Klassennamen mit gemischter Schreibweise (#12)

Bei bda80a8 fehlten zwei Klassen unter lib/system/gridView im Dateivergleich. Die Vorschau und die Erkennung von Bootstrap-Referenzen behalten jetzt die Schreibweise der Namespace-Segmente bei. Vorhandene Klassen ohne Eintrag im Dateiprotokoll bleiben von der Auswahl ausgeschlossen.

Regression mit neutraler Beispielklasse vor der Änderung fehlgeschlagen. Danach bestanden PHP-Syntaxprüfung und 30 Offline-Tests. Der PHP-8.6-Dialogtest mit gesicherten Protokollzeilen erfasste in drei Zuständen jeweils 153 von 153 Klassen statt 151. Nur der Zwischenstand zeigte die beiden erwarteten Hinweise auf eine geänderte Prüfsumme und ein zusätzliches Skript. Keine Kopieroption für identische Dateien. Browserprüfung, vollständige Rückführung und Review bleiben offen.

## 13. Dezember 2026 · Zusätzliche ACP-Skripte (#11)

Die Vorschau gleicht registrierte ACP-Skripte mit den deklarierten Dateiarchiven ab. Zwei fehlende Hinweise vor der Änderung reproduziert, anschließend mit und ohne gleichzeitige Klassenwarnung bestanden. Doppelte Pfade, fremde Anwendungen, ungültige Pfade und wieder vorhandene Skripte berücksichtigt. PHP-Syntax, 29 Offline-Tests und Prüfbuild bestanden. PHP 8.6.0 mit drei gesicherten Protokollständen gegen den wiederhergestellten Anwendungsordner ergab null, einen und wieder null Hinweise. Nur die Vergleichsfunktion lief dabei. Die Browserabnahme des Assistenten und die vollständige Rückführung bleiben offen. Keine Änderung der Kopierauswahl, Löschung oder Protokollkorrektur.

## 13. Dezember 2026 · Erneute Analyse nach Einzelreparatur (#11)

Die Vorschau prüft auch registrierte, mit dem Archiv übereinstimmende Klassen gegen das Dateiprotokoll. Die Prüfsummen stammen aus dem bestehenden Vergleich. Bei fehlender Pfadliste erscheint ein eigener Hinweis. Keine zusätzliche Auswahl, keine Datenbankänderung, kein vollständiger Rollback.

Sechs vorher fehlende Warnungen im Dialogtest mit lokalen Testdaten reproduziert. PHP-Syntax und 29 Offline-Tests einschließlich Prüfbuild bestanden. Auf PHP 8.6.0 ergab der Vergleich für eine bereits reparierte Klasse mit gesicherten Protokollzeilen über einen Testadapter vor der Aktualisierung Übereinstimmung, nach Abbruch eine Abweichung und nach Rückführung wieder Übereinstimmung. Die direkte Leseabfrage auf WCF 6.3.0 dev 1 erkannte eine passende Klasse und einen fehlenden Paketinhaber. Vollständige Browserabnahme, Rückführung des Protokolls, unabhängiges Review und Veröffentlichung bleiben offen.

## Dateiprotokoll nach einer Einzelreparatur – 13. Dezember 2026

[Issue #11](https://github.com/benjarogit/sc-woltlab-plugin-recovery/issues/11) ergänzt die Einzelauswahl in [PR #10](https://github.com/benjarogit/sc-woltlab-plugin-recovery/pull/10). Kopierte Klassen werden anhand von Paket, Anwendung und Dateiname geprüft. Eine abweichende binäre SHA-256-Prüfsumme oder ein fehlender, mehrdeutiger oder unlesbarer Nachweis erzeugt eine Warnung. Keine Änderungen an Dateiprotokoll, Nummernfolgen oder zusätzlichen Dateien.

Vier zuvor grüne Fehlersituationen im Einzelmodus reproduziert, anschließend auch Doppelteinträge geprüft. PHP 8.5.13, Syntax und 29 Offline-Tests einschließlich Prüfbuild bestanden. PHP 8.6.0 und WCF 6.3.0 dev 1 im isolierten Versuch. Vergleich der wiederhergestellten Klasse mit den gesicherten Protokollzeilen über einen Testadapter ergab Übereinstimmung vor dem Update, Abweichung nach Abbruch und Übereinstimmung nach Wiederherstellung. Die native Datenbankabfrage bestätigte die reparierte Klasse und warnte bei fehlendem Paket. Offen bleiben die vollständige Rückführung, die Webabnahme, CI und Review. Kein Release.

## Einzelauswahl der Dateireparatur – 12. Dezember 2026

[Issue #9](https://github.com/benjarogit/sc-woltlab-plugin-recovery/issues/9) baut auf PR #8 auf. Vorher löste eine leere Auswahl Reparaturschritte aus. Der Einzelmodus vergleicht jetzt auch vorhandene Klassen mit dem Dateiprotokoll des passenden Pakets. Abweichende Dateien benötigen eine bewusste Auswahl. Paket, Pfad und beide Dateistände werden beim Bestätigen erneut geprüft. Die Nachprüfung hat den automatischen Eingriff in die Optionsdatei aufgedeckt. Er entfällt im Einzelmodus. Der Test prüft die verbleibenden Folgeschritte.

Syntaxprüfung, 29 lokale Tests einschließlich simulierter Kopierfehler und temporärer Prüfbuild 2.7.48 erfolgreich. Im isolierten Dateivergleich auf PHP 8.6.0 wurde genau eine von 154 Dateien geändert und ihr ursprünglicher Hash wiederhergestellt. Das belegt keine vollständige Wiederherstellung von Datenbank, Paketstatus oder Warteschlange. Offen bleiben der isolierte Live-Versuch, CI und PR-Freigabe. Keine Veröffentlichung.

## Optionsquelle im Assistenten – 12. Dezember 2026

[Issue #3](https://github.com/benjarogit/sc-woltlab-plugin-recovery/issues/3) aufbauend auf PR #5 und #2. Schritt 5a ist abwählbar und standardmäßig aus. Vor der Korrektur meldete die Vorschau eine Zusammenführung. Jetzt bleiben Vorschau, identische Abschnitte und tatsächlicher Dateiersatz getrennt. Nur eine eindeutige Quelle im Paketstamm, im deklarierten Core-Dateiarchiv oder bei alten Verzeichnissen ohne Deskriptor unter `files/` kommt infrage. Die Auswahl durchsucht keine anderen Anwendungen.

PHP 8.5.13, Syntaxprüfung und 28 lokale Tests bestanden. Prüfbuild 2.7.48 im temporären Verzeichnis erfolgreich. Die Nachprüfung der drei Reviewbefunde bestätigt die Korrekturen bei widersprüchlichen Quellen, PHP-Schlusszeichen und mehreren Importen. Der simulierte Fehler beim Ersetzen lässt das Original unverändert. Offen bleiben CI, PR-Review und der vollständige Wiederherstellungsversuch auf einer isolierten Installation. Keine Auslieferung.

## Teilreparaturen im Assistenten – 12. Dezember 2026

[Issue #7](https://github.com/benjarogit/sc-woltlab-plugin-recovery/issues/7) ergänzt #6. Auf 4b211f5 meldete der Dateischritt bei einer von drei Klassen und kopiertem Bootstrap Erfolg. Der Assistent trennt nun verfügbare und kopierte Klassen vom Bootstrap. Ein unvollständiges Ergebnis warnt auch bei unauffälligem Konstantenprotokoll. Die Dateiauswahl bleibt unverändert.

Der Offline-Test in tests/test_file_pip_repair.py deckt Vorschau, Teilerfolg, allein kopierten Bootstrap, vollständige Kopie, gescheiterte Bootstrap-Kopie und fehlendes Archiv ab. Offen bleiben die Browserprüfung des gesamten Assistenten und die Wiederherstellung nach einer unterbrochenen Aktualisierung einschließlich Datenbank. PR #5 baut auf #2 auf.

## Dateivorschau im Assistenten – 12. Dezember 2026

[Issue #6](https://github.com/benjarogit/sc-woltlab-plugin-recovery/issues/6) wurde auf `d5e4399` mit einem neutralen Testpaket reproduziert. Die Vorschau kündigte eine im Archiv fehlende Klasse an und verschwieg die Synchronisierung des Paket-Bootstraps. Vorschau und Ausführung verwenden jetzt dieselbe Quellprüfung. Der direkte Reparaturaufruf behält sein bisheriges Verhalten.

Die Offline-Regression berücksichtigt eine fehlende Datei, eine unbekannte Anwendung und einen vorhandenen Bootstrap. Ein isolierter Dateitest mit dem lokalen Prüfbuild unter PHP 8.6.0 bestätigte drei angekündigte und drei bytegenau wiederhergestellte Dateien. Die Vorschau ließ das Ziel unverändert. Schreibrechte bei der tatsächlichen Ausführung, eine unterbrochene Aktualisierung in einer Suite und die Rückkehr des Datenbankstands bleiben separat zu prüfen.

## Archivwahl im Assistenten

Im Entwicklungsstand fehlte die vom Assistenten aufgerufene Funktion für die Paketmetadaten. Die Funktion verwendet jetzt den gemeinsamen XML-Parser. Eine neue Offline-Regression prüft fehlende Metadaten, das deklarierte Anwendungsverzeichnis und das Paketkürzel als Ersatz bei fehlender Angabe. Zusatzpakete verwenden das eindeutige Anwendungsziel der Datei-Anweisungen oder WCF. Mehrere verschiedene Anwendungsziele stoppen die Auswahl. Die Option zum Überspringen eines Anwendungs-Bootstraps setzt eine im Archiv ausgewiesene Anwendung voraus. Der Assistent wurde dabei nicht auf einer laufenden Website ausgeführt.

## Paketauswahl nach einer ACP-Reparatur – 12. Dezember 2026

[Issue #4](https://github.com/benjarogit/sc-woltlab-plugin-recovery/issues/4) betrifft drei Stellen. Die Einstiegsliste filterte auf ein einzelnes Produkt. Die ACP-Hilfe verlinkte eine vorgegebene Kennung. Der Notfallhinweis im Assistenten leitete aus einem Klassennamen eine herstellerspezifische Kennung ab. Der letzte Fall ließ sich mit einer synthetischen Log-Klasse reproduzieren.

Beide Hinweise öffnen jetzt die vorhandene Paketwahl. Eine neue Analyse beginnt ohne Vorauswahl. Ein ausdrücklich ausgewähltes Paket kann weiterhin über die Analyse an die Folgeschritte übergeben werden. Die automatische Wiederverwendung des zuletzt entpackten Sitzungsarchivs setzt dieselbe Paketkennung voraus. Die frühere Abfrage, beide Listenansichten und deren unbenutzte CSS-Regeln entfallen.

Ein vollständiger Serverscan übernimmt keine frühere Paketauswahl. Plan und Abschluss beziehen ihre Kennung aus der aktuellen Diagnose. Nachgereichte Archive müssen zum Paket und zum Anwendungsziel passen. Bei einer Abweichung stoppt der Assistent vor der Ausführung und verlangt eine neue Diagnose.

Das Archivfeld gehört in beiden Darstellungen zum abgesendeten Planformular und kommt je Seite nur einmal vor. Fehlgeschlagene Uploads stoppen die Ausführung. Die Offline-Tests prüfen die beiden Darstellungen, beide Hinweise, die Paketeingabe und die Wiederverwendung des Sitzungsarchivs. Eine Live-Deinstallation oder Wiederherstellung wurde dabei nicht durchgeführt. Der Entwurf setzt den Datei-PIP-Stand aus PR #2 voraus.

Lokal bestanden 26 Offline-Tests auf PHP 8.5.13, die PHP-Syntaxprüfung sowie Bash-Syntax und ShellCheck für den Deploymenthelfer. Der unabhängige Review bestätigte die Korrekturen an Formular und Uploadfehlern. CI und Live-Prüfung getrennt bewerten. Die nächste reguläre Version sollte die geänderte Auswahl enthalten. Es wurde kein Release erstellt.

## GitHub-Prüfung für Recovery

Der Datei-PIP-Fix aus PR #2 erhält eine GitHub-Prüfung auf PHP 8.1 und 8.6. Sie verwendet die bestehenden Syntax- und Offline-Regressionsprüfungen einschließlich des Assistenten mit synthetischen Testdateien. Ergebnisse für den jeweiligen Commit stehen in den Checks des PRs. Die Wiederherstellung nach einem Updateabbruch bleibt ein eigener Live-Nachweis in einer isolierten Testinstallation. [Recovery-PR #2](https://github.com/benjarogit/sc-woltlab-plugin-recovery/pull/2)

## Datei-PIPs aus dem WoltLab-Manifest für den Reparaturassistenten

PR #1 ist im Remote-Branch `master` als `2ac2d6c` zusammengeführt. Sein Git-Baum stimmt mit dem früheren Offline-Prüfstand `b24cf17` überein. Das veröffentlichte Release `v2.7.48` ist separat zu betrachten.

Der Paketparser liest die Installationsanweisungen im WoltLab-Namensraum und verwendet deklarierte Archivnamen aus dem Inhalt des Datei-PIPs. Ohne Dateinamen gilt wie im Core `files.tar`. Ohne Zielangabe gilt für Nicht-Apps WCF und für Apps deren Paketkürzel. Derselbe Archivname kann in mehreren Zielanweisungen vorkommen. Der Dateischritt entpackt deklarierte Archive getrennt nach Ziel. Der Pfadattribut-Fallback bleibt für ältere Deskriptoren verfügbar.

Der neue Offline-Regressionstest führte Vorschau und Dateischritt mit einem neutralen Paket aus. Der alte Parser scheiterte erwartungsgemäß an der Auswahl der deklarierten Nutzlast. Mit der Korrektur bestanden alle 15 Tests und die PHP-Syntaxprüfung. Auf PHP 8.6.0 lieferte derselbe Dateischritt drei Datei-Prüfsummen aus dem exakten Testarchiv. Die Vorschau ließ die simulierte Site unverändert. Der private Nachweis `goal-recovery-declared-file-wizard-run2-20261211.json` hat die SHA-256 `e76d9babde6d003866608fd07ba8395bd9e25c8c2240a6f6f356ce8a21b1e585`. Paketregistrierung, Prüfdaten und Wiederanlauf nach einem echten Updateabbruch stehen in einer isolierten Testinstallation noch aus. [Quellen-PR #1](https://github.com/benjarogit/sc-woltlab-plugin-recovery/pull/1)

## Quellenhistorie und eigenständiger Build – 22. November 2026

Der Import hat beide Git-Historien erhalten. Die drei Commit-Zuordnungen und 53 Datei-Prüfsummen stehen in `docs/source-import/manifest.json`. Der eigenständige Build und die 13 damaligen Offline-Regressionen bestanden auch nach der Archivierung der früheren Quellenkopie. Der historische Root-Stub bleibt unverändert. Änderungen erfolgen in `stub/` und `recovery-src/`.

- Lokaler Build ist vollständig eigenständig und verwendet standardmäßig die vorhandene Paketversion 2.7.48. Keine Quellversionsnummer geändert. Alte unterschiedliche Stub-/Manifestangaben bleiben als bekannte historische Inkonsistenz erhalten; nur erzeugte Metadaten werden wie zuvor auf die explizit gewählte Buildversion normalisiert. Gleiche Quellen/Version erzeugen bytegleiche normalisierte Archive und Stub; neues Buildmanifest enthält Artefakt-Hashes, Quell- und Builderfingerprint.
- Publisher führt im Standardpfad ausschließlich lokale Artefakt-/Quellprüfung und Plan aus. Nur ausdrückliches `--publish VERSION` nach eigener Freigabe darf GitHub ansprechen. Kein automatischer Build, Commit, Tag, Push oder `--clobber`; sauberes Repo und zuvor separat vorbereiteter exakter Tag erforderlich. Keine Veröffentlichung oder Anmeldung für diese Runde.
- Deploymenthelfer hat keine Kopplung an eine externe `.env`, keinen impliziten Target oder Build und unterdrückt keine Syntaxfehler. Nur `--apply /absolutes/ziel VERSION`, vorhandene geprüfte Artefakte und zuvor abgeschlossener/autorisiert zugeordneter Snapshot der Testinstallation. Er überschreibt keine vorhandene Installation; Paket landet im eigenen Unterverzeichnis statt an der Suitewurzel.
- Fehlendes PHP ist jetzt BLOCKED mit Fehlerstatus, kein übersprungener Syntax-PASS. `tests/test_standalone.py` enthält Offline-Regressionen für Quellen-/Historienerhalt, isolierten Build, unveränderte Quellversionen, reproduzierbare Artefakte/Stub-Integrität, Publisher ohne Git/GitHub-Aufruf im Standardpfad, Ablehnung geänderter Quellen/Artefakte, unzulässige Versionen/Secret-Dateien/Ausgabepfade, fehlendes PHP und synthetischen Deploymentzielschutz.
- Abschließender eigener Lauf: **13 Offline-Regressionen PASS**, Bash-Syntax/Shellcheck der vier angepassten Shell-Helfer PASS, eigenständiger Build unverändert 2.7.48 PASS, Quell-/erzeugter Stub-PHP-Syntaxgate PASS auf PHP 8.5.13, Publisher-Standardpfad nur Plan PASS. Dauerhafter Nachweis `~/.local/share/woltlab-dev/test-results/recovery-extraction-20261122T063528Z/summary.json` mit sechs einzelnen Prozess-Exitcodes, Loghashes und Artefakthashes. Orchestrator hat zusätzlich die 13 Tests und beide Geschichten/53 Quellblobs unabhängig geprüft. Ein lokaler Prüfbuild 2.7.48 ist kein neues Release. Keine WoltLab-Instanz geladen, repariert oder absichtlich beschädigt; Offline-Deploymenttest nutzt nur einen temporären synthetischen `global.php`-Marker.

Nach PHP-Änderungen lokale Regel `.cursor/rules/php-recovery-tool.mdc` und Syntaxgate beachten. Vor produktiver Reparatur erst Diagnose/Vorschau und Daten-/Dateisicherung. Reparatur und Deinstallation nur auf einem bewusst gewählten Ziel.

## Offene Punkte

- Noch keine Wiederherstellungsabnahme mit WoltLab 6.3/PHP 8.5. Gegen einen protokollierten Snapshot einer wegwerfbaren Testinstallation testen.
- Versionsquellen sind uneinheitlich: Quellmanifest 2.7.12; Quell-`version.php` Paket 2.7.48/Stub 2.7.15; Quellstub Paket 2.7.48/Stub 2.7.42. Der Build überschreibt Ausgabemetadaten. Das erklärt mögliche Unterschiede, ersetzt aber keinen Artefaktcheck.
- Regressionstests fehlen als klarer gemeinsamer Einstieg für Auth, Diagnose, Vorschau, Paketabhängigkeiten, Dateireparatur, Cache/ACP-Reparatur und vollständige Tool-Entfernung. Keine absichtlichen Beschädigungen an der normalen Entwicklerinstanz.

Nächster Schritt: Versionsvertrag und reproduzierbare Build-Prüfung definieren, anschließend isolierte 6.3-Recovery-Szenarien. Die bloße Angabe „6.0+“ in der README belegt keine geprüfte 6.3-Wiederherstellung.
