# MCS4-Twin

**251 Bytes: ein kompletter Tischrechner. 31 Bytes: eine Quadratwurzel.**

[![Alle 282 Bytes von Busicoms Pseudocode von 1971, nach Aufgabe gefärbt; der Weg der Wurzel aus 2 leuchtet Byte für Byte auf](assets/dna.gif)](https://artkeller.github.io/MCS4-Twin/?lang=de)

▶ **[In Aktion sehen, Schritt für Schritt](https://artkeller.github.io/MCS4-Twin/demo.html?lang=de)** – ohne Installation · ⚡ **[ESP32-Touch-Board flashen](https://artkeller.github.io/MCS4-Twin/demo.html?lang=de#flash)** – aus dem Browser · ★ ein Stern, wenn es dir gefällt

Das ist das Erbgut des Busicom 141-PF von 1971 – des Rechners, für den die Intel 4004 gebaut wurde. Busicom schrieb seinen Rechner als 282 Bytes Pseudocode; die 4004 interpretiert sie nur. Die 4004 war das Pferd. Wir haben den Code beim Bau von MCS4-Twin gefunden, einem digitalen Zwilling der 4004, ihn isoliert, unter die Lupe genommen und neu gezüchtet: unverändert, ohne die 4004 – in JavaScript, in C++ auf einem ESP32 und in Python –, mit demselben Zustand wie die 4004 vor jedem von 9.100 Pseudobefehlen. Wie: [docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md#busicoms-pseudo-code-without-the-4004) (englisch). Vorarbeiten, auf denen wir aufbauen: das kommentierte Listing von 2009 ([4004.com](https://www.4004.com/2009/Busicom-141PF-Calculator_asm_rel-1-0-1.txt)) und The Chip Letter, [Bytecode and the Busicom](https://thechipletter.substack.com/p/bytecode-and-the-busicom) (2022).

![Das Labor von MCS4-Twin in Aktion: CALC7-10E zieht die Wurzel aus 2 – Ablaufprotokoll in Grün wie 1972, Register, Multiplexdiagramm](assets/lab.gif)

Ein 4004/4040-System in drei Erscheinungsformen: als Original-Assemblercode, als digitaler Zwilling in Python und als C++-Kern für ESP32 und ESP8266. Alle drei führen dasselbe ROM-Abbild aus.

**Neu: Der Busicom 141-PF druckt wieder.** Für diesen druckenden Rechner wurde der 4004 gebaut, und sein Programm von 1971 ist erhalten. Der Zwilling lässt es unverändert auf einem Modell der Platine laufen – Tastatur mit Schaltern, Druckwalze mit 18 Hämmern und rotem Farbband, Lampen –, im Browser unter `/141pf` und auf einem ESP32-S3-Touch-Board. Der Papierstreifen stimmt Zeile für Zeile mit den Rechenbeispielen der Originalanleitung überein. Einzelheiten (englisch): [docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md).

Was wir beim Tauchen gefunden haben – vierzehn kurze Geschichten, jede als gemessen, abgeleitet oder offen markiert (englisch): [docs/FINDINGS.md](docs/FINDINGS.md).

**Das Flaggschiff der CALC7-Linie: CALC7-10SC** – ln, eˣ, log, 10ˣ, yˣ, ˣ√y und π auf der 4004, mit UPN (englisch): [docs/CALC7_10SC.md](docs/CALC7_10SC.md).

| Im Zwilling (`/141pf`) | Auf dem ESP32-S3-Touch-Board |
|---|---|
| <img src="docs/images/twin_141pf.png" width="520" alt="Die 141-PF-Seite des Zwillings"> | <img src="docs/images/touch_141pf.png" width="240" alt="Der 141-PF auf dem Touch-Board"> |

Version **P1V3R67** · Magic `MCS4TWIN-P1V3R67-20261220` · (C) 2026 Thomas Walloschke, secon trust consult · Apache License 2.0 · [English](README.md) · [日本語](README.ja.md)

> Das Repository ist englisch; diese Datei ist die deutsche Fassung der Kurzbeschreibung. Maßgeblich ist bei Abweichungen `README.md`.

**Der Einstieg: eine Designstudie.** Vor dem Original erklärt das Projekt die Maschine an einem eigenen Rechner aus dem MCS-4-Satz, in drei Akten, jeder Akt eine von uns geschriebene Firmware:

- **CALC8** – 4004, drei 4001, ein 4002, ein 4003 und acht Hex-Punktmatrixanzeigen mit eigenem Speicher. Frischt alle acht Anzeigen in jedem Durchlauf auf, so wie es die Verdrahtung von 1972 erzwingt.
- **CALC8S** – dieselben Bausteine, ohne jedes Zusatzgatter: Tastenspalten aus dem Port von ROM 2, eine Null wandert durch das 4003, die Inverter entfallen. Die Hauptschleife fragt nur die Tastatur ab, die Anzeige wird nur nach einer Taste geschrieben. Ein Gedankenexperiment, das 1972 so niemand gebaut hätte.
- **CALC7** – die Lösung für den Markt: neun rote Siebensegmentstellen im Multiplex, 18 Tasten, sieben 4001 und zwei 4002. Rechnet in Gleitkomma mit 12 Stellen und zeigt 8, kaufmännisch gerundet: `12345678 / 1000000 × 1000000` ergibt `12345678`, `1 / 3 × 3` ergibt `1`.

Im Zwilling schaltet man unten zwischen den drei Firmwares um. Warum es drei sind, erklärt die Designstudie; ihr Epilog fragt, was der 4004 verändert hat: nicht die Geschwindigkeit, sondern die Methode – die Logik eines Rechners wurde nicht mehr verdrahtet, sondern geschrieben.

Projektseite: https://artkeller.github.io/MCS4-Twin/ · Schwesterprojekt für den 4040, aufbauend auf diesem: [MCS40-Twin](https://github.com/artkeller/MCS40-Twin)

## Schnellstart

```sh
./build.sh                    # alten Zwilling beenden, assemblieren, prüfen, SBOM schreiben, neuen Zwilling starten
./service.sh status           # läuft er?   (stop, restart, log)
./service.sh install          # als Benutzerdienst bei jeder Anmeldung, ohne sudo
python3 py/twin_calc8.py --keys "12*34="     # Rechner im Skriptlauf
python3 py/twin_calc8.py --fw calc7 --keys "12345678/1000000*1000000="   # CALC7, Gleitkomma
```

Windows: `build.cmd`, danach `service.cmd status|stop|restart|install|uninstall`.

Danach im Browser: Landingpage unter http://127.0.0.1:4004/landing/, Zwilling unter http://127.0.0.1:4004/.

Gebraucht wird nur Python 3.8 oder neuer ohne Zusatzpakete, für den C++-Vergleich zusätzlich g++ oder clang++. Ohne Angabe läuft `--serve` auf Port 4004, `--serve PORT` wählt einen anderen; mit `--bind` lässt sich die Oberfläche im Netz freigeben.

Bauoptionen (für `build.sh` und `build.cmd` gleich): `--no-start` beendet und startet den Zwilling nicht, `--no-report` lässt den SBOM-Bericht weg, `--offline` baut den Bericht nur aus dem lokalen Zwischenspeicher, `--relock` holt die Webbibliotheken des Berichts neu.

Tasten: `0`–`9`, `+`, `-`, `*`, `/`, `=`, `C`, bei CALC7 dazu `.` und `E` (CE). In der Oberfläche auch per Tastatur (Enter für `=`, Esc für `C`, Komma oder Punkt, Rücktaste für CE).

## Sprachen und Bildschirmgröße

Englisch ist die Sprache des Repositorys und die Voreinstellung des Zwillings. Deutsch und Japanisch sind Alternativen für die Landingpage, die ganze Oberfläche des Zwillings – Reiter, Blockschaltbild, Datenbus, CPU-Ansicht, Ablaufprotokoll, Designstudie, Geschichte, Anzeigen und Dokumente – und die erzeugte Designstudie (`docs/DESIGN_STUDY.md`, `.de.md`, `.ja.md`). Umschalten oben rechts; `?lang=en|de|ja` wählt die Sprache direkt, die Wahl gilt für Landingpage und Zwilling gemeinsam. Ohne Wahl entscheidet die Sprache des Browsers, sonst Englisch.

Eine weitere Sprache braucht drei Ergänzungen derselben Form: einen Block in `py/mcs4/ui_text.py`, ein Modul `py/mcs4/content_<code>.py` und je Meldung einen Eintrag in `py/mcs4/trace_calc8.py`, dazu den Eintrag in `content.LANGS`. Die Tests im Bau prüfen, dass jede Sprache jeden Schlüssel hat.

Die Oberfläche passt sich dem Fenster an: Das Labor zeigt ab 1600 px Fensterbreite drei Spalten, ab 900 px zwei (das Ablaufprotokoll rückt nach unten), darunter eine. Die volle Ansicht klappt damit ab einem 14-Zoll-Notebook; die Bedienleiste bleibt auf niedrigen Bildschirmen sichtbar.

## Die Oberfläche des Zwillings

| Reiter | Inhalt |
|---|---|
| Rechner | Die Anzeige der gewählten Firmware (Punktmatrix oder Siebensegment mit Nachleuchten) und ihr Tastenfeld |
| Labor | Ablaufprotokoll, Rechner, Blockschaltbild, Register und Listing auf einem Tisch |
| Blockschaltbild | Alle Bausteine mit ihren Leitungen, live und je Firmware: das wandernde Bit im 4003, die Übernahme der Anzeigen bzw. der Multiplex, Tastenspalten und -zeilen, Portpins, Register; türkis fließender Anzeigebus, solange gültige Daten anliegen; Pillen MEM, PORT, RD, WR für jeden Zugriff der 4004 auf einen Baustein; bei CALC7 alle sieben 4001, in der Zeitlupe aufgeklappt; in der Zeitlupe läuft jeder der acht Takte eines Maschinenzyklus über den Datenbus D0–D3, mit Richtung, Beteiligten und Logikanalysator |
| Designstudie | Drei Akte: CALC8 (Dauerschleife, Schieberegister, Anzeigen mit Speicher), CALC8S (Entkopplung ohne Gatter), CALC7 (Multiplex, Gleitkomma), Kosten 1972 und Ausblick auf den 4040 |
| CPU | Akkumulator, Carry, Befehlszähler, Indexregister, Adressregister, RAM und Merker (bei CALC7 die Gleitkommaregister mit Wert); daneben das Listing mit dem aktuellen Befehl |
| Anzeige | Die Leuchtdiodenanzeigen um 1972 im Vergleich, mit Preisen, Quellen und der Einordnung für CALC8 |
| Geschichte | Zeitleiste 1969 bis 1974, jede Aussage mit Quelle |
| Quelltext ↗ | Öffnet die Quelltextseite in einem eigenen Browser-Tab: jede Firmware als Unterreiter – CALC8, CALC8S, CALC7, die vier ROMs von CALC7-10E und der 141-PF – jede Zeile mit ROM-Adresse und Bytes, Syntaxhervorhebung – oder für Puristen grün, bernsteinfarben oder weiß auf schwarz wie 1972 –, Suche, Sprung zur Definition, Download |
| Dokumente | Verweise auf die Originalscans bei Bitsavers (MCS-4 und MCS-40), auf Datenblätter und Application Notes der Anzeigen, sortierbar |

Unten wählt man die Firmware (CALC8, CALC8S, CALC7 oder CALC7-10E, dessen Taste FIRMWARE durch seine vier ROMs 10E, /S, /S+ und SC schaltet; der 141-PF hat eine eigene Seite) und das Tempo: 100 % oder 10 %, dazu eine Zeitlupe von 1 % bis 0,01 % der Originalgeschwindigkeit, Pause und Einzelschritt. Der Knopf Matrix schaltet die Schrift der Hex-Anzeigen zwischen 5 × 7, 4 × 7 und HP 1969 um (nicht bei CALC7): die Ziffern der HP 5082-7000, der ersten Festkörper-Zifferanzeige von HP, nach Bild 2 im Hewlett-Packard Journal vom Februar 1969 – im 5×7-Feld leuchten nur die Umrisse, wie Segmente aus Punkten. Buchstaben hatte diese Anzeige nicht; A–F sind ein eigener Entwurf in ihrem Stil.

**Tastenpuffer:** Unter 100 % und in der Pause genügt ein Klick. Der Zwilling merkt sich die Taste (gelb), drückt sie, sobald die Tastatur frei und entprellt ist, und hält sie (rot), bis die Abtastung sie gelesen hat. Bis zu 32 Tasten werden der Reihe nach abgearbeitet. Der Puffer sitzt im Zwilling, nicht in der nachgebildeten Platine; er spielt den Finger, nicht die Schaltung.

**Auslastung der 4004:** im Reiter Rechner und im Labor. Die 4004 hat keinen Leerlauf: Ohne Taste dreht sie ihre Abfrageschleife, die Grundlinie. Eine Taste löst einen Auftrag außerhalb der Schleife aus, einen Ausschlag im Streifen der letzten 3,2 Sekunden. Darunter die Zeit je Rechenart, letzte und längste: Ein Rechner rechnet eine Operation erst, wenn die nächste oder = kommt; der lange Auftrag von = gehört deshalb zur offenen Operation (12 × 34 = bei CALC8: 12 ms; 99 ÷ 7 =: 39 ms; bei CALC7 274 ms). Die Schleife steht in jedem Board-Manifest (`idle_loop`); Python- und C++-Kern zählen gleich, auch auf dem Touch-Board im Querformat.

**Ablaufprotokoll:** Im Labor links neben dem Rechner, mit Programmblöcken, Tastenerkennung, Entprellung und Rechnungen samt Dauer in Originalzeit. Ringpuffer mit 1000 Zeilen, Einfrieren, Speichern als Text, Leeren. Im Skriptbetrieb: `python3 py/twin_calc8.py --keys "12*34=" --trace` (englisch).

Schaltbilder: [CALC8](docs/calc8_schematic.svg), [CALC8S](docs/calc8s_schematic.svg), [CALC7](docs/calc7_schematic.svg) (englisch beschriftet). Speicher, Ports und Zeiten in [docs/HARDWARE.de.md](docs/HARDWARE.de.md).

## Platinenbeschreibungen und KI-Designer

Eine Platine lässt sich als Daten beschreiben: Ein Manifest in `boards/` nennt Firmware, Bausteine, die Verdrahtung jedes Portbits, die Peripherie und Testfälle. Der Analyzer (`py/mcs4_analyze.py --all`) prüft das Manifest gegen das, was die Firmware wirklich tut. **Stand:** Die KI-Generierung ist in diesem Projekt nicht zu Ende geführt. Designer, Benchmark und Manifeste arbeiten wie beschrieben; die KI-Generierung selbst geht im Schwesterprojekt [MCS40-Twin](https://github.com/artkeller/MCS40-Twin) weiter, auf dem 4040. Darauf setzt der Designer auf (`py/mcs4_design.py`): Du sagst, was gebaut werden soll, ein Modell deiner Wahl schreibt Firmware und Manifest, der Zwilling prüft, und jeder Befund geht zurück an das Modell, bis der Entwurf besteht. Eigene Abnahmetests (`--acceptance`) laufen zusätzlich und werden dem Modell nie gezeigt. `py/mcs4_bench.py` lässt eine Leiter aus vier Aufgaben, vom Kopieren eines Rechners bis zur Stoppuhr, für mehrere Modelle laufen, lokal oder online, und bewertet das Nettoergebnis. Einzelheiten (englisch): [docs/BOARD_MANIFEST.md](docs/BOARD_MANIFEST.md), [docs/DESIGNER.md](docs/DESIGNER.md), [docs/BENCH.md](docs/BENCH.md).

## Busicom 141-PF: das Programm von 1971 druckt sein eigenes Handbuch

Für den Busicom 141-PF wurde der 4004 gebaut: ein druckender Tischrechner ohne Anzeige. Der Zwilling lässt dessen Originalprogramm unverändert auf einem Modell der Platine laufen. Dazu gehören die Tastatur mit Komma- und Rundungsschalter, die Druckwalze mit 18 Hämmern und rotem Farbband sowie drei Lampen. Der Papierstreifen wird Zeile für Zeile mit den Rechenbeispielen der originalen Bedienungsanleitung verglichen. Sie stimmen überein, die roten Summen eingeschlossen.

```sh
python3 py/mcs4_141pf.py --dp 2 --round 5/4 "12.3*4.56="
```

Im Zwilling hat er eine eigene Seite, `/141pf`. Sie zeigt die Tastatur nach dem originalen Tastaturbild, die Schalter, die Lampen und den Papierstreifen, der sich Zeile für Zeile füllt. Walze und Hämmer lassen sich bei 1 % Tempo beobachten, und jeder Hammerschlag klickt. Wie die CALC-Platinen hat er ein Labor (Logikanalysator für Walze, Takte und Hämmer), ein aus dem Manifest gezeichnetes Blockschaltbild, einen CPU-Reiter mit beiden Maschinen – dem 4004 und dem Pseudocode-Interpreter, den er ausführt – und den Quelltext mit dem laufenden PC.

+ und − sind Addiermaschinen-Tasten wie beim echten Gerät: `2+3-4+=` bedeutet 2 − 3 + 4. Einzelheiten, Quellen und eine bekannte Abweichung (englisch): [docs/BUSICOM_141PF.md](docs/BUSICOM_141PF.md).

## Originalgeschwindigkeit

Gezählt werden Maschinenzyklen zu je acht Taktperioden. Bei 740 kHz sind das 10,8 µs je Zyklus, also 92 500 Zyklen je Sekunde. Bedienoberfläche und ESP-Sketch führen den Kern gegen die Uhr nach; der Python-Kern erreicht auf einem PC die Originalgeschwindigkeit.

## Für KI-Agenten

```sh
python3 py/mcs4_run.py mein_programm.asm --cycles 20000 --trace 50
python3 py/twin_calc8.py --asm mein_rechner.asm --keys "7*6=" --json
```

## ESP32 und ESP8266

**Touch-Version** für das Waveshare ESP32-S3-Touch-LCD-2.8B (480 × 640): CALC8, CALC8S, CALC7, der wissenschaftliche RPN-Rechner CALC7-10E mit seinen vier ROMs – darunter CALC7-10SC – und der Busicom 141-PF in Originalgeschwindigkeit – die Rechner mit Anzeigen und Tastenfeldern des Zwillings, der 141-PF mit Papierstreifen, Bedienfeld und Tastatur nach dem Originalbild, jeder Hammerschlag ein Klick auf dem Summer. Dazu ein Startbild im Stil eines Datenblatts von 1971, ein Reiter zum Prüfen der Hardware mit Textgröße A− und A+ und einem QR-Code zur Projektseite, Zoomen mit zwei Fingern, ein Hallo beim Einschalten und ein Gähnen beim Aufwachen, Dimmen und Schlafen (etwa 0 mA) und – quer gehalten – die Auslastung der 4004 neben dem Tastenfeld.

<img src="docs/images/touch_splash.png" width="200" alt="Startbild der Touch-Version"> <img src="docs/images/touch_calc8.png" width="200" alt="CALC8 auf der Touch-Version"> <img src="docs/images/touch_141pf.png" width="200" alt="Busicom 141-PF auf der Touch-Version"> <img src="docs/images/touch_landscape.png" width="267" alt="Quer gehalten: die Auslastung der 4004">

 Sicherung der Werks-Firmware, Flashen, Bauen und der PC-Test der Oberfläche (englisch): [docs/ESP32_S3_TOUCH_28B.md](docs/ESP32_S3_TOUCH_28B.md).

`esp32/mcs4_twin_serial/` enthält alle drei Rechner ohne Display, umschaltbar mit `#8`, `#s`, `#7` über die serielle Konsole (115200 Baud); `esp32/mcs4_calc8_serial/` nur CALC8. Beide sind auf dem PC mit simulierter Uhr geprüft, auf einem Board noch nicht.

## Was geprüft ist und was nicht

Python- und C++-Kern liefern über alle Testfolgen der drei Firmwares zeichengleiche Zustände (312 Läufe); CALC8 und CALC8S stimmen in je 91 Fällen mit der Ganzzahlrechnung überein, CALC7 in festen Fällen, 60 Zufallsrechnungen und 20 Ketten mit dem Referenzmodell auf Decimal-Basis. Python- und C++-Modell des 141-PF drucken in 26 weiteren Läufen dieselben Streifen mit gleichen Lampen, Zyklen und Lastwerten; das Originalprogramm druckt 13 Rechenbeispiele seiner Anleitung von 1971 und seine sechs dokumentierten Eigenheiten exakt, eine Abweichung (40 ÷ 6, 13 statt 14 Stellen) ist offen und dokumentiert. Die Touch-Version läuft auf dem Board, vom Nutzer auf der Hardware getestet, der 141-PF eingeschlossen. Nicht geprüft sind die seriellen ESP-Sketches auf echter Hardware und die 4040-Zusatzbefehle gegen einen echten Baustein. Einzelheiten in `VERSION.md`.

## SBOM und Sicherheit

Jeder Bau schreibt eine Stückliste nach CycloneDX 1.6 mit den Feldern der BSI TR-03183-2 nach `build/sbom/mcs4-twin.cdx.json` und einen eigenständigen HTML-Bericht dazu, erzeugt mit [CycloneDX Sunshine](https://github.com/CycloneDX/Sunshine), nach `build/sbom/mcs4-twin.sbom.html`. Der Zwilling hat keine Laufzeitabhängigkeiten von Dritten. Einzelheiten und Meldung von Schwachstellen: [SECURITY.md](SECURITY.md).

## Ausblick: vom Rechner zum Messgerät

Designstudie und 141-PF sind der Einstieg. Die Idee des 4004 – Logik als Programm statt als Verdrahtung – kam dort zur Geltung, wo Menschen Geräte bedienen: in Messgeräten. 1975 stellte John Fluke Mfg. Co. den synthetisierten Signalgenerator 6010A mit einem Intel 4040 im Inneren vor; die Fachpresse nannte ihn die erste Verbindung eines Allzweck-Signalgenerators mit einem kleinen, aber leistungsfähigen Mikrocomputer. Was der Mikrocomputer dort tut, ist Bedienoberfläche: Frequenz per Tastatur in Hz, kHz oder MHz, automatischer Bereich, die Zahl für die beste Auflösung ausgerichtet, zehn gespeicherte Einstellungen, der Ausgang beginnt mit voller Dämpfung zum Schutz des Prüflings, die Anbindung an automatische Prüfsysteme. Ein Jahr später lief das Multimeter Fluke 8500A mit einem 8080A. Mikroprozessoren wurden zu guten Helfern der Bedienung; im MCS-4-Universum ist das der Ausblick, der nächste Akt ist der 4040 ([MCS40-Twin](https://github.com/artkeller/MCS40-Twin)). Quellen: [Microcomputer Digest Bd. 2 Nr. 2, August 1975, Fluke 6010A mit Intel 4040](https://bitsavers.org/magazines/Microcomputer_Digest/Microcomputer_Digest_v02n02_Aug75.pdf); [Radiomuseum: Fluke 8500A mit 8080A, 1976](https://www.radiomuseum.org/r/fluke_digital_multimeter_8500a.html).

## Lizenz und Marken

Apache License 2.0, siehe [LICENSE](LICENSE) und [NOTICE.md](NOTICE.md): Der Copyright-Hinweis auf dem Bildschirm bleibt in jeder Fassung erhalten, veränderte Fassungen tragen einen eigenen Namen und eine eigene Version. Releases bis einschließlich Release 66 von P1V3 sind unter der MIT-Lizenz erschienen und behalten sie. Kontakt: contact@secon-tc.eu. Unabhängiges Projekt ohne Verbindung zu den genannten Herstellern; Markenhinweise in [NOTICE.md](NOTICE.md), keine Logos Dritter.

**Firmware für die Boards:** Installation und Betrieb der .bin-Dateien auf eigene Gefahr; oder selbst aus dem Quelltext bauen. Die Touch-Firmware prüft beim Start, ob sie auf ihrem Board läuft, und treibt sonst keinen Pin ([docs/BOARD_DETECTION.md](docs/BOARD_DETECTION.md), englisch). MCS4-Twin brennt keine eFuses: Secure Boot und Flash-Verschlüsselung entscheidet der Betreiber, mit eigenem Schlüssel. Für von Dritten veränderte Images sind wir nicht verantwortlich.
