# CALC8, CALC8S, CALC7 – Speicherbedarf, Bausteine, Zeitverhalten

MCS4-Twin · P1V1R42 · Magic `MCS4TWIN-P1V1R42-20261210` · (C) 2026 Thomas Walloschke, secon trust consult · [English](HARDWARE.md)

Alle Zahlen stammen aus dem Assemblerlauf und aus Messungen im Zwilling (`./build.sh`).

## Bausteine

| Anzahl | Baustein | Aufgabe |
|---|---|---|
| 1 | 4004 | CPU |
| 3 | 4001 | Programm (je 256 Bytes) und je ein 4-Bit-Port |
| 1 | 4002 | Arbeitsspeicher (80 Zeichen zu 4 Bit) und Ausgabeport für die Anzeigedaten |
| 1 | 4003 | Schieberegister: wählt Anzeige und Tastenspalte, 8 von 10 Stufen benutzt |
| 8 | Hex-Anzeige mit Speicher und Decoder | Stellen 7 bis 0 |
| 2 | 7404 | Inverter vor den Übernahmeeingängen (8 von 12 benutzt) |
| 16 | Tasten | Matrix 4 × 4 |
| 1 | Lampe | Minus |

Schaltbild: `docs/calc8_schematic.svg`. Dazu Zweiphasentakt 740 kHz, Reset, Versorgung und Pegelanpassung (siehe Grenzen).

## ROM

| Seite | Baustein | belegt | frei | Inhalt |
|---|---|---|---|---|
| 0 (000–0FF) | ROM 0 | 228 | 28 | Start, Hauptschleife, Abtastung, Tasten, Löschen, Kopieren |
| 1 (100–1FF) | ROM 1 | 162 | 94 | Verteiler, Addition, Subtraktion, Fehler, Dezimalroutinen |
| 2 (200–2FF) | ROM 2 | 143 | 113 | Multiplikation, Division |
| Summe | | **533** | 235 | von 768 Bytes |

Das Programm allein passt nicht in zwei 4001 (512 Bytes). Der dritte Baustein liefert außerdem den Port für die Minus-Lampe.

## RAM (ein 4002)

| Register | Inhalt | Zeichen | Status |
|---|---|---|---|
| 0 | X: Eingabe und Anzeige | 8 Ziffern (Zeichen 8 muss 0 bleiben) | 0: Vorzeichen |
| 1 | Y: erster Operand, bei Division der Quotient | 8 Ziffern (Zeichen 8 muss 0 bleiben) | 0: Vorzeichen |
| 2 | T: Produkt bzw. Teilrest | 16 Ziffern | 0: Vorzeichen des Ergebnisses |
| 3 | Konstante Null für die Negation, Zeichen 15: Tastencode während EXEC | 8 Zeichen gelesen, 1 geschrieben | 0: Rechenart, 1: neue Zahl, 2: Fehler, 3: Entprellzähler |

Benutzt werden 43 der 64 Datenzeichen und 7 der 16 Statuszeichen.

## Ports

| Port | Richtung | Belegung |
|---|---|---|
| ROM 0 | aus | Bit 0 CP, Bit 1 DATA, Bit 2 E des 4003 |
| ROM 1 | ein | Tastenzeilen 0–3 |
| ROM 2 | aus | Bit 0 Minus-Lampe |
| RAM 0 | aus | Anzeigedaten, parallel an alle acht Anzeigen |

Tastencode = 4 × Spalte + Zeile: 0–9 Ziffern, 10 `+`, 11 `−`, 12 `×`, 13 `÷`, 14 `=`, 15 `C`.

## Zeitverhalten bei 740 kHz

| Vorgang | Maschinenzyklen | Zeit |
|---|---|---|
| ein Spaltenschritt ohne Taste | 24 | 0,26 ms |
| ein Durchlauf Anzeige und Tastatur (8 Spalten) | 224 | 2,4 ms |
| Entprellung (4 Durchläufe ohne Taste) | 896 | 9,7 ms |
| 99999999 + 99999999 | 739 | 8,0 ms |
| 9999 × 9999 | 4 398 | 47,5 ms |
| 99999999 ÷ 1 (längste Division) | 13 418 | 144,9 ms |

Während einer Rechnung wird nicht abgetastet. Die Anzeigen halten ihren Inhalt im eigenen Speicher, das Bild bleibt also stehen.

Die größte Unterprogrammtiefe ist 3. Mehr Rücksprungadressen hat das 4004 nicht.

## Funktionsumfang

- Ganzzahlen bis 8 Stellen, vier Grundrechenarten, Kettenrechnung von links nach rechts (`2 + 3 × 4 =` ergibt 20).
- Negative Ergebnisse mit Minus-Lampe. Division liefert den ganzzahligen Quotienten.
- Überlauf und Division durch null zeigen `EEEEEEEE`; danach wirkt nur `C`.
- Führende Nullen werden angezeigt. Kein Dezimalpunkt.

## Grenzen des Schaltbilds und des Modells

- Das Schaltbild ist ein Prinzipschaltbild ohne Pin-Nummern, Versorgung (pMOS: VSS = +5 V, VDD = −10 V), Pegelanpassung und Entkoppeldioden der Tastenmatrix.
- Die Polarität der Freigabe E am 4003 ist logisch modelliert (1 = Ausgänge aktiv) und vor einem Hardware-Aufbau gegen das Datenblatt zu prüfen.
- Der Zwilling rechnet in Maschinenzyklen, nicht in den acht Busphasen. Die Takt-für-Takt-Ansicht des Datenbusses (ab P1V1R7) rekonstruiert die Belegung aus dem Befehl nach dem MCS-4-Handbuch; sie ist eine Darstellung, keine taktgenaue Nachbildung. Für den Betrieb echter 4001/4002 am ESP32 reicht das nicht.
- Bei den Anzeigen ist ein Baustein mit vier Dateneingängen und Übernahmeeingang angenommen. Typ und Matrix (5 × 7 oder 4 × 7) sind nicht gegen ein Datenblatt geprüft.

## Variante CALC8S (ohne Zusatzgatter)

Firmware `asm/calc8s.asm`, Schaltbild `docs/calc8s_schematic.svg`, Begründung in `DESIGN_STUDY.de.md` (Akt 2).

| Punkt | CALC8 | CALC8S |
|---|---|---|
| ROM | 533 Bytes | 574 Bytes (Seite 0: 235, Seite 1: 162, Seite 2: 177) |
| ROM 0, Bit 3 | frei | Minus-Lampe |
| ROM 2, Port | Bit 0 Minus-Lampe | Tastenspalten 0–3 |
| 4003 | eine 1 wandert, Q0–Q7 Anzeigen, Q0–Q3 Tastenspalten | eine 0 wandert, Q0–Q7 Anzeigen, Q8 Parkstellung |
| Übernahme einer Anzeige | Q-Leitung über Inverter (zwei 7404) | Q-Leitung direkt, kein Zusatzbaustein |
| Durchlauf der Hauptschleife | 224 Zyklen, 8 Spalten mit Anzeige | 85 Zyklen, 4 Tastenspalten |
| Entprellzähler | 4 | 12 |
| Übernahmen ohne Taste | 3 304 je Sekunde | 0 |
| Anzeige nach einer Taste | im nächsten Durchlauf | DUPD: 120 Zyklen, alle acht Stellen einmal |

Einzelne Stellen gezielt zu schreiben ginge nur mit einem Gatter je Stelle: Die wandernde Null öffnet jede Anzeige, an der sie vorbeikommt.

## Variante CALC7 (Siebensegment im Multiplex, Gleitkomma)

Firmware `asm/calc7.asm`, Schaltbild `docs/calc7_schematic.svg`, Begründung in `DESIGN_STUDY.de.md` (Akt 3).

### Bausteine

| Anzahl | Baustein | Aufgabe |
|---|---|---|
| 1 | 4004 | CPU |
| 7 | 4001 | Programm 1 386 Bytes; Ports von ROM 0, 1 und 2 benutzt |
| 2 | 4002 | RAM 0: Register X, Y, T, Merker, Segmente a–d am Port; RAM 1: U, Anzeigepuffer, W, Eingabemerker |
| 1 | 4003 | Stellenwahl Q0–Q8, zugleich Tastenspalten Q0–Q4 |
| 9 | rote LED-Siebensegmentstelle mit Punkt | VZ (Vorzeichen), Stellen 7 bis 0 |
| 8 + 9 | Treiber | Segmente a–g und Punkt, Stellen |
| 18 | Tasten | Matrix 5 × 4 |

### Ports

| Port | Richtung | Belegung |
|---|---|---|
| ROM 0 | aus | Bit 0 CP, Bit 1 DATA, Bit 2 E des 4003 |
| ROM 1 | ein | Tastenzeilen 0–3 |
| ROM 2 | aus | Segmente e, f, g, Punkt |
| RAM 0 | aus | Segmente a, b, c, d |

Tastencode = 4 × Spalte + Zeile: 0–15 wie CALC8, 16 Punkt, 17 CE.

### Zahlen

Mantisse aus 12 BCD-Ziffern (Zeichen 0–11), Vorzeichen in Status 0, Dezimalstellen p (0–15) in Status 1; Wert = Mantisse / 10^p. Angezeigt werden 8 Ziffern, kaufmännisch gerundet, Nullen am Ende des Ergebnisses entfallen. Mehr als 8 Stellen vor dem Komma und Division durch 0 zeigen `Error`.

### Zeitverhalten bei 740 kHz

| Vorgang | Maschinenzyklen | Zeit |
|---|---|---|
| ein Durchlauf, neun Stellen und fünf Tastenspalten | 346 | 3,7 ms |
| Leuchtdauer je Stelle | rund 10 je Durchlauf | 2,9 % der Zeit |
| Entprellung (4 Durchläufe) | 1 384 | 15 ms |
| Zifferntaste bis zur neuen Anzeige | 790–910 | 8,5–9,8 ms |
| längste Multiplikation | bis 13 700 | bis 148 ms |
| längste Division | bis 23 900 | bis 258 ms |

Während einer Rechnung ist die Anzeige dunkel (E aus).

## Das Original: Busicom 141-PF

Die drei Platinen oben sind unsere Designstudie. Die Platine, für die der 4004 gebaut wurde – der Busicom 141-PF mit fünf 4001, zwei 4002, drei 4003, einer Druckwalze und ohne Anzeige –, ist in [BUSICOM_141PF.md](BUSICOM_141PF.md) beschrieben (englisch): Ports, Tastenmatrix, Zeitverhalten der Walze, Hammerkette, Manifest und Abnahmetests.
