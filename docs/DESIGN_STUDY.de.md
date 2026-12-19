# Designstudie: vier Rechner aus dem MCS-4-Satz

MCS4-Twin · P1V3R51 | Magic MCS4TWIN-P1V3R51-20261219 · (C) 2026 Thomas Walloschke, secon trust consult

Erzeugt aus `py/mcs4/content.py` und `py/mcs4/content_de.py`; dieselben Abschnitte zeigt der Reiter Designstudie im Zwilling.

## Die Aufgabe

Ein Taschenrechner aus dem MCS-4-Satz: Zahlen anzeigen, Tasten lesen, die vier Grundrechenarten ausführen. Das 4004 hat keinen Zeitgeber, keinen eigenen Ein-/Ausgabebaustein und keinen Interrupt. Ports gibt es nur auf den Speicherbausteinen.

Die Studie spielt in drei Akten, jeder Akt ist eine Firmware im Zwilling und lässt sich unten umschalten. CALC8 eröffnet mit den schönen Punktmatrixanzeigen, so wie man es 1972 naheliegend gebaut hätte. CALC8S ist ein Gedankenexperiment mit denselben Bausteinen: schlauer programmiert, ohne ein einziges Zusatzgatter. CALC7 ist die Lösung für den Markt: billige rote Siebensegmentanzeigen im Multiplex, dazu echtes Gleitkomma.

## Akt 1 · CALC8: eine Schleife statt Interrupts

Der einzige Eingang, den das 4004 ohne Umweg abfragen kann, ist der TEST-Anschluss. Eine Taste kann das Programm also nicht unterbrechen; das Programm muss immer wieder nachsehen. Deshalb läuft jede der drei Firmwares in einer Dauerschleife, solange Spannung anliegt.

Während einer Rechnung wird nicht abgetastet. Die längste Rechnung in CALC8, 99999999 durch 1, dauert 145 ms. Eine Taste, die in dieser Zeit gedrückt und wieder losgelassen wird, geht verloren. Das gilt für alle drei Rechner.

## Akt 1 · Ein Schieberegister, zwei Aufgaben

Der 4003 ist ein Schieberegister mit zehn Stufen, seriell hinein, parallel heraus, mit einer gemeinsamen Freigabe E. Drei Leitungen des ROM-0-Ports steuern ihn: Takt CP, Daten DATA und Freigabe E.

CALC8 schiebt eine einzelne 1 durch das Register. Q0 bis Q7 öffnen je eine Anzeige, Q0 bis Q3 treiben zugleich je eine Spalte der Tastenmatrix. Drei Portleitungen ergeben so zwölf Auswahlleitungen.

Die Ziffer kommt über den Port des 4002 (RDM holt sie aus Register X, WMP legt sie an alle acht Anzeigen), die Tastenzeilen liest ROM 1 (RDR), ROM 2 schaltet die Minus-Lampe.

## Akt 1 · Anzeigen, die sich selbst merken, und der Inverter

Die Hex-Anzeigen der Reihe 5082-7300 haben Speicher, Decoder und Treiber im Baustein. Sie übernehmen vier Bit, solange ihr Übernahmeeingang auf 0 liegt, und zeigen das Zeichen danach von selbst weiter an. Eine Rechnung von 145 ms stört das Bild nicht.

Die Q-Ausgänge des 4003 sind aber bei 1 aktiv. CALC8 braucht deshalb je Stelle einen Inverter, zwei 7404 für acht Stellen. In früheren Fassungen des Schaltbilds fehlten sie; ab P1V1R5 sind sie eingezeichnet.

Der Preis war hoch: 55 bis 75 Dollar je Stelle in der ersten Generation, acht Stellen also 440 bis 600 Dollar (Reiter Anzeige).

Quellen: [HP 5082-7300/-7302/-7304/-7340, Datenblatt](https://www.electro-tech-online.com/custompdfs/2007/08/HP_led_display.pdf); [Industrial Alchemy: HP 5082-7000 LED Display](https://www.industrialalchemy.org/articleview.php?item=1052); [Hackaday.io: Vintage LED Display HP 5082-7002](https://hackaday.io/project/167058-vintage-led-display-hp-5082-7002/details)

## Akt 1 · Warum CALC8 in jedem Durchlauf schreibt

Obwohl die Anzeigen sich ihren Inhalt merken, schreibt CALC8 gut 400-mal in der Sekunde alle acht Stellen neu, 3 304 Übernahmen je Sekunde. Der Grund ist die Verdrahtung: Wer Q0 bis Q3 freigibt, um die Tastatur zu lesen, öffnet zugleich die Anzeigen 0 bis 3. Die einzig sichere Wahl ist, bei jeder Spalte die richtige Ziffer auf den Bus zu legen.

Tastatur und Anzeige sind in CALC8 untrennbar gekoppelt. Eine schlauere Firmware hilft erst, wenn die Kopplung auf der Platine aufgehoben ist.

## Akt 2 · CALC8S: die Kopplung lösen ohne Gatter

Naheliegend wäre ein UND-Gatter je Stelle: Anzeige übernimmt nur, wenn ihre Q-Leitung und ein zusätzlicher Strobe aktiv sind. Das kostet zwei Bausteine und eine Leitung, und es geht ohne. CALC8S rechnet die Entkopplung in Software und nutzt dafür den Port von ROM 2.

Erstens: Die Tastenspalten hängen nicht mehr am 4003, sondern an den vier Ausgängen von ROM 2. Die Tastaturabfrage berührt das Schieberegister überhaupt nicht mehr. Die Minus-Lampe wandert auf das freie Bit 3 von ROM 0.

Zweitens: Statt einer 1 wandert eine 0 durch das 4003. Die Anzeigen übernehmen bei 0, also gehen die Q-Leitungen direkt an die Übernahmeeingänge. Die Inverter aus Akt 1 entfallen. In Ruhe steht die Null auf Q8, das an nichts angeschlossen ist; keine Anzeige ist offen. E bleibt dauernd an.

Ergebnis: dieselben sechs MCS-4-Bausteine, zwei 7404 weniger, keine Leitung mehr.

## Akt 2 · Nur die Tastatur abfragen, die Anzeige nur nach einer Taste

Die Hauptschleife von CALC8S legt eine Spalte an ROM 2, liest die Zeilen über ROM 1 und geht zur nächsten. Kein RDM, kein WMP, kein Takt am 4003. Ein Durchlauf schrumpft von 224 auf 85 Zyklen, von 2,4 auf 0,9 ms. Die Entprellung braucht dafür mehr Durchläufe: 12 statt 4, rund 11 ms.

Nach einer Taste schreibt die Routine DUPD die Anzeige: Die Null tritt bei Q0 ein und wandert bis Q8. Jede Anzeige, an der sie vorbeikommt, ist einen Schritt lang offen und übernimmt, was auf dem Bus liegt. DUPD braucht 120 Zyklen, 1,3 ms. Ohne Taste gibt es keine einzige Übernahme.

Nur die geänderte Stelle zu schreiben geht ohne Gatter nicht: Auf ihrem Weg öffnet die Null jede Anzeige, an der sie vorbeiläuft, also muss überall die richtige Ziffer anliegen. Unveränderte Stellen bekommen denselben Wert noch einmal; sehen kann man das nicht. Wer wirklich einzelne Stellen wählen will, braucht das Gatter je Stelle - der Preis dafür wäre die gesparte Hardware.

## Akt 2 · Was CALC8S bringt

Ruhe auf den Anzeigeleitungen: 8 Übernahmen je Taste statt 3 304 je Sekunde. Jede Übernahme ist ein Moment, in dem eine Störung ein falsches Zeichen erzeugen kann.

Eine schnellere Tastaturabfrage, alle 0,9 statt alle 2,4 ms. Weniger Bauteile.

Strom spart es beim 4004 nicht: Der Prozessor hat keinen Haltbefehl und arbeitet in jedem Zyklus. 1972 hätte man so kaum gedacht. Bausteine wurden nach Funktionen verdrahtet, nicht nach Programmtricks - deshalb ist CALC8S ein Gedankenexperiment, kein historisches Gerät.

## Akt 3 · CALC7: die Lösung für den Markt

Die Diskussion um Akt 2 zeigt eines: Die ganze Mühe gilt Anzeigen, die zu teuer sind. Rote Siebensegment-LEDs ohne Speicher und Decoder kosteten einen Bruchteil. Rechner dieser Jahre wie der HP-35 von 1972 zeigten ihre Zahlen mit roten LED-Ziffern im Multiplex. CALC7 macht genau das mit dem MCS-4-Satz.

Neun Stellen: acht Ziffern und links eine Stelle für das Minuszeichen. Alle Stellen teilen sich die acht Segmentleitungen a bis g und den Punkt. Die Segmente a bis d kommen vom Port des RAM 0, e, f, g und der Punkt vom Port des ROM 2. Das 4003 wählt mit Q0 bis Q8 die Stelle, die gerade leuchten darf; Q0 bis Q4 treiben zugleich die fünf Spalten der Tastatur mit 18 Tasten (Ziffern, Punkt, vier Rechenarten, =, C und CE).

Hier ist die Kopplung von Tastatur und Anzeige kein Nachteil: Die Anzeige muss ohnehin ständig aufgefrischt werden, und dieselbe Schleife liest dabei die Tasten.

## Akt 3 · Multiplex in Software, dunkel beim Rechnen

Eine Siebensegmentstelle ohne Speicher leuchtet nur, solange sie angesteuert wird. Je Durchlauf legt SCAN7 das Muster einer Stelle aus einer Tabelle im ROM an beide Ports, schiebt das 4003 einen Schritt weiter, gibt mit E frei und liest die Tastenzeilen. Ein Durchlauf über neun Stellen dauert 346 Zyklen, 3,7 ms; das sind rund 270 Bilder je Sekunde, weit über der Flimmergrenze.

Jede Stelle leuchtet dabei 2,9 % der Zeit. Im Multiplex gleicht man kurze Leuchtzeiten üblicherweise mit höherem Spitzenstrom aus; der Zwilling zeigt die Stellen mit Nachleuchten, so wie das Auge sie wahrnimmt.

Am Ende jedes Durchlaufs schaltet E alle Stellen ab. Während einer Rechnung bleibt die Anzeige deshalb dunkel, bis zu 0,26 s bei der längsten Division. Die Alternative wäre, die Abtastung in jede Rechenschleife einzubauen; das kostet ROM und macht jede Rechnung langsamer.

## Akt 3 · Echtes Gleitkomma ohne Exponentenanzeige

Rechnet man mit ganzen Zahlen, ergibt 12345678 / 1000000 × 1000000 nur 12000000, weil die Nachkommastellen verloren gehen. CALC7 rechnet deshalb mit Gleitkomma, ohne den Exponenten anzuzeigen: Jede Zahl ist eine Mantisse aus 12 BCD-Ziffern und eine Zahl p von 0 bis 15, die angibt, wie viele davon hinter dem Komma stehen.

Gerechnet wird mit 12 Stellen, angezeigt werden 8, kaufmännisch gerundet. Damit ergibt 12345678 / 1000000 × 1000000 wieder 12345678, und 1 / 3 × 3 ergibt 1, weil 0,333333333333 × 3 = 0,999999999999 auf acht Stellen gerundet 1 ist. 2 / 3 zeigt 0,6666667.

Addition und Subtraktion bringen die Kommas auf gleiche Höhe. Die Multiplikation arbeitet mit Schieben und Addieren, die Division mit Rückstellen auf 14 Stellen; beide normalisieren die Mantisse vorher ganz. Mehr als acht Stellen vor dem Komma zeigen Error, ebenso die Division durch 0. Zu kleine Werte werden 0.

Geprüft wird gegen ein Referenzmodell mit Pythons Decimal (12 Stellen, ROUND_HALF_UP): feste Fälle, 60 zufällige Rechnungen und 20 Ketten bei jedem Bau, ohne Abweichung.

## Akt 3 · Was CALC7 kostet

Das Programm belegt 1 386 Bytes in sieben 4001. Dazu kommen ein zweiter 4002 für Rechenregister und Anzeigepuffer, acht Segment- und neun Stellentreiber. Die Treiber ersetzen, was in den teuren Anzeigen eingebaut war.

Eine Zifferntaste ist nach 8 bis 10 ms verarbeitet, die Multiplikation braucht bis 148 ms, die Division bis 258 ms. Die Entprellung zählt 4 Durchläufe, rund 15 ms.

## Akt 4 · CALC7-10E: der CALC7, gewachsen

CALC7-10E ist kein neuer Entwurf, sondern die Evolution des CALC7 auf denselben Chips und nach derselben Methode: Die Anzeige wird in Software gemultiplext, das Segmentmuster einer Stelle liegt an den Ports von RAM 0 (a b c d) und ROM 2 (e f g Punkt), ein einzelnes wanderndes Bit im 4003 wählt die Stelle und zugleich eine Tastenspalte.

Es wächst nur alles: vierzehn Stellen statt neun (Vorzeichen, zehn Mantissenstellen, Exponentenvorzeichen und zwei Exponentenstellen), zwei 4003 in Kette statt einem, eine Tastenmatrix 8 × 4 an Q0–Q7, ein Rundungsschalter am Port von ROM 3, vier 4002 statt zwei und fünfzehn 4001 für ein Programm von 2 503 Bytes.

|  | CALC7 | CALC7-10E |
|---|---|---|
| Programm | 1 386 Bytes, 7 × 4001 | 2 503 Bytes, 15 × 4001 |
| Stellen | 9 (Vorzeichen + 8) | 14 (Vorzeichen, 10, Exponent) |
| Schieberegister | 1 × 4003 | 2 × 4003 in Kette |
| Tasten | 18, Matrix 5 × 4 | 31, Matrix 8 × 4 |
| RAM | 2 × 4002 | 4 × 4002 |
| Arithmetik | 12 Stellen, 8 angezeigt | 13 Stellen, 10 angezeigt, Exponent ±99 |

## Akt 4 · Zehn Stellen, drei Schutzstellen

Jede Zahl ist ein Register eines 4002: dreizehn Stellen, das Vorzeichen im Statuszeichen 0, der Exponent plus 128 in den Statuszeichen 1 und 2. Zehn Stellen werden angezeigt, drei weitere mitgeführt und kaufmännisch gerundet - so ergibt 1 ÷ 3 × 3 genau 1.

Ein Schalter am Port von ROM 3 schaltet die Schutzstellen ab: Dann wird jedes Ergebnis einmal, direkt auf zehn Stellen gerundet, wie bei den Taschenrechnern der 70er, und 1 ÷ 3 × 3 zeigt .9999999999. Einmal runden ist wichtig: erst auf dreizehn und dann auf zehn Stellen zu runden, würde manche Ergebnisse doppelt und anders runden.

## Akt 4 · Umgekehrte polnische Notation: sofort rechnen

Bei UPN kommen zuerst die Operanden - 12 ENTER 34 - und der Operator rechnet sofort. Stapel X Y Z T, LAST X und vier Speicher liegen in den 4002. Anders als beim CALC7 gehört die Arbeit einer Taste zu eben dieser Taste; so zählt sie auch die Auslastung.

Zeiten bei 740 kHz, gemessen mit der Auslastung: 12 + 34 etwa 35 ms, 12 × 34 etwa 70 ms, 99 ÷ 7 etwa 0,3 s, die Wurzel aus 2 etwa 0,43 s, Stelle für Stelle mit ungeraden Zahlen. Der Busicom 141-PF braucht für dieselbe Wurzel etwa 1,8 s, weil er im Takt seiner Druckwalze rechnet. Drei Ebenen des Rücksprungstapels reichen für die ganze Firmware.

## Was 1972 Geld kostete: Anzeige gegen ROM

Zwei Posten bestimmen den Preis dieser Rechner: die Anzeige und das ROM. Die Hex-Anzeigen der Reihe 5082-7300 mit Speicher, Decoder und Punktmatrix kosteten 55 bis 75 Dollar je Stelle. Selbst die erste Siebensegment-LED, Monsantos MAN-1 von 1969, war anfangs teuer; Sammler nennen rund 300 Dollar einzeln und 175 Dollar ab 1000 Stück. Billig wurden Siebensegmentstellen erst, als Taschenrechner sie in großen Stückzahlen brauchten.

Ein 4004 kostete im September 1972 60 Dollar bei Mengen bis 24 Stück. Teuer war das ROM auf andere Weise: Der 4001 wird mit einer Metallmaske nach Kundenvorgabe gefertigt. Jede Programmänderung heißt neue Maske, und jede Seite Programm heißt ein weiterer Baustein auf der Platine. CALC8 kommt mit drei 4001 aus, CALC7 braucht für Gleitkomma sieben.

Gleitkomma ist damit vor allem ein ROM-Posten. Die multiplexte Siebensegmentanzeige spart an der Anzeige, was das Gleitkomma am ROM wieder kostet. CALC7 ist deshalb eher ein Rechner der Mittelklasse als ein Billiggerät.

Für Entwicklung und Kleinserie gab es ab 1971 den löschbaren 1702 von Intel: Programme ließen sich ohne neue Maske ausprobieren. Am MCS-4 hing er über die Schnittstellen 4008/4009, wie im Hardware-Simulator SIM4-02; für die Serie blieb die Maske billiger.

Quellen: [HP 5082-7300/-7302/-7304/-7340, Datenblatt](https://www.electro-tech-online.com/custompdfs/2007/08/HP_led_display.pdf); [NeoNixie-Forum: First LED displays (Preisangabe MAN-1, Sammlerwissen)](https://groups.google.com/g/neonixie-l/c/R-SNqvnKV1I/m/DdAq49EsBQAJ); [Hackaday: Inventing the Microprocessor, the Intel 4004 (Preis 1972)](https://hackaday.com/2018/01/29/inventing-the-microprocessor-the-intel-4004); [Intel MCS-4 Datenblatt (IEEE Milestones): 4001 mit Metallmaske nach Kundenvorgabe](https://ieeemilestones.ethw.org/w/images/2/2d/Ref2-Intel_MCS-4_DataSheet.pdf); [Computer History Museum: 1971, Reusable semiconductor ROM introduced (Intel 1702)](https://www.computerhistory.org/storageengine/reusable-semiconductor-rom-introduced/); [SIM4-02 Hardware Simulator, Dezember 1972](https://bitsavers.org/components/intel/MCS4/SIM4-02_Hardware_Simulator_Dec72.pdf)

## Wo sich so viel ROM lohnte

Wenn ROM der teure Posten ist, lohnt sich ein Rechner aus vielen 4001 nur dort, wo der Kunde für Rechenleistung bezahlt: Tischrechner mit mehr als acht Stellen, wissenschaftliche Rechner mit langer Mantisse, Exponent und Winkelfunktionen, später programmierbare Rechner mit gespeicherten Programmschritten.

Der Markt zeigt die Größenordnung. Der HP-35 kam am 4. Januar 1972 als erster wissenschaftlicher Taschenrechner für 395 Dollar. Der programmierbare HP-65 folgte 1974 für 795 Dollar, Texas Instruments bot im selben Jahr wissenschaftliche Rechner für 170 Dollar an. Beide Hersteller setzten dafür eigene Bausteine ein, nicht den MCS-4.

Für einen einfachen Vier-Spezies-Rechner mit acht Stellen dagegen waren sieben Maskenbausteine zu viel. Dort setzten sich Rechnerbausteine durch, die alles auf einem Chip vereinten; das 4004 fand seinen Platz eher in Steuerungen und Geräten, in denen die Programmierbarkeit selbst der Wert war.

Quellen: [Computer History Museum: HP-35, 4. Januar 1972](https://www.computerhistory.org/tdih/january/4/); [HP Virtual Museum: HP-65, 1974](https://www.hp.com/hpinfo/abouthp/histnfacts/museum/personalsystems/0024); [Smithsonian: Electronic Calculators, Handheld](https://si.edu/spotlight/handheld-electronic-calculators/introduction?page=9)

## Entprellen mit einem Zähler

Mechanische Tasten prellen: Beim Drücken und Loslassen schließt und öffnet der Kontakt mehrmals. Alle drei Firmwares entprellen mit einem Zähler im Statuszeichen 3 des vierten RAM-Registers.

Liegt eine Taste an, wird der Zähler neu gesetzt. Angenommen wird die Taste nur, wenn der Zähler vorher 0 war. Jeder Durchlauf ohne Taste zählt um eins herunter. Eine gehaltene Taste zählt also nur einmal.

Liegen in einer Spalte zwei Tasten an, liefert KBP den Wert 15 und die Spalte wird verworfen. Zwei Tasten in verschiedenen Spalten erkennt keine der Firmwares; es gilt die spätere Spalte.

## Zahlen auf einen Blick

Gemessen im Zwilling bei 740 kHz; ein Maschinenzyklus Z dauert 10,8 Mikrosekunden.

| Vorgang | CALC8 | CALC8S | CALC7 |
|---|---|---|---|
| Anzeige | 8 Hex, mit Speicher | 8 Hex, mit Speicher | 9 x Siebensegment, Multiplex |
| Durchlauf der Hauptschleife | 224 Z = 2,4 ms | 85 Z = 0,9 ms | 346 Z = 3,7 ms |
| Übernahmen ohne Taste | 3 304 je Sekunde | 0 | ständig (Multiplex) |
| Anzeige nach einer Taste | im nächsten Durchlauf | 120 Z = 1,3 ms | 8 bis 10 ms |
| Anzeige während der Rechnung | steht | steht | dunkel |
| Entprellung | 4 Durchläufe = 9,7 ms | 12 Durchläufe = 11 ms | 4 Durchläufe = 15 ms |
| Zahlen | ganz, 8 Stellen | ganz, 8 Stellen | Gleitkomma, 12 innen, 8 sichtbar |
| längste Rechnung | 145 ms | 145 ms | 258 ms |
| ROM | 533 Bytes, 3 x 4001 | 574 Bytes, 3 x 4001 | 1 386 Bytes, 7 x 4001 |
| RAM | 1 x 4002 | 1 x 4002 | 2 x 4002 |
| zusätzliche Logik | 2 x 7404 | keine | Segment- und Stellentreiber |

## Ausblick: der 4040

1974 folgte der 4040 mit dem Bausteinsatz MCS-40. Er adressiert 8 K Byte ROM ohne Zusatzlogik, hat 60 statt 46 Befehle, 24 Indexregister, sieben Rücksprungebenen, einen Interrupt sowie Halt und Einzelschritt. Dazu kamen der 4308 (1 K Byte ROM mit vier Ports, so viel wie vier 4001), der 4316 mit 2 K Byte, der löschbare 4702 und die Speicherschnittstelle 4289.

Für die Rechner dieser Studie hieße das: Mit dem Interrupt gehen keine Tasten mehr verloren, die Abtastung läuft neben der Rechnung, und Halt stellt den Prozessor ab, bis etwas zu tun ist. Im größeren Adressraum finden Winkelfunktionen und Programmschritte überhaupt erst Platz.

Das Kostenproblem löst der 4040 aber nicht. Jede zusätzliche Funktion bleibt ROM, und ROM bleibt Maske. Ein wissenschaftlicher oder programmierbarer Rechner auf dem 4040 wäre technisch elegant, im Preis aber gegen die eigenen Rechnerbausteine von HP und TI kaum zu halten. Genau diese Abwägung soll ein späterer Akt im Zwilling durchspielen.

Ausgezahlt hat sich der 4040 im Messgerät. 1975 setzte John Fluke Mfg. Co. einen 4040 in den synthetisierten Signalgenerator 6010A, nach der Fachpresse die erste Verbindung eines Allzweck-Signalgenerators mit einem kleinen, aber leistungsfähigen Mikrocomputer. Der Mikrocomputer dient dem Bediener: Frequenz per Tastatur in Hz, kHz oder MHz, automatischer Bereich, die Zahl für die beste Auflösung ausgerichtet, zehn gespeicherte Einstellungen, der Ausgang beginnt mit voller Dämpfung zum Schutz des Prüflings. Ein Jahr später lief das Multimeter Fluke 8500A mit einem 8080A. Mikroprozessoren wurden zu guten Helfern der Bedienung; im MCS-4-Universum ist das der Ausblick.

Quellen: [MCS-40 Advance Specifications, September 1974](https://bitsavers.org/components/intel/MCS40/MCS_40_Microcomputer_Set_Advance_Specifications_Sep74.pdf); [Trinity College Dublin, Sammlung zur 4004-Familie](https://treasures.scss.tcd.ie/hardware/TCD-SCSS-T.20250916.001/TCD-SCSS-T.20250916.001.pdf); [Microcomputer Digest Bd. 2 Nr. 2, August 1975: Fluke 6010A mit Intel 4040](https://bitsavers.org/magazines/Microcomputer_Digest/Microcomputer_Digest_v02n02_Aug75.pdf); [Radiomuseum: Digitalmultimeter Fluke 8500A mit 8080A, 1976](https://www.radiomuseum.org/r/fluke_digital_multimeter_8500a.html)

## Epilog: 55 Jahre danach

Gemessen an einem Mikrocontroller von heute ist der 4004 ein Waisenknabe: rund 2 300 Transistoren, 46 Befehle, kein eigener Speicher, ROM und RAM in getrennten Bausteinen, ein Schieberegister als Begleiter, höchstens 740 kHz. Sein Befehlssatz ist klein, aber kein RISC im späteren Sinn; KBP, DAA und FIN sind auf einen Rechner zugeschnitten.

Verändert hat er nicht die Geschwindigkeit, sondern die Methode. Software hatte Verdrahtung schon vorher ersetzt, in Minirechnern und Großrechnern; neu war, dass der ganze Prozessor auf einem Chip saß, den jeder kaufen konnte. Damit wurde der Tausch von Logik gegen Code selbst in einem Tischrechner bezahlbar: Busicom hatte einen Satz Logikchips nach Maß bestellt und bekam einen programmierbaren Prozessor.

Das Labor zeigt diesen Tausch im Kleinen. Von CALC8 zu CALC8S verschwinden zwei Inverterbausteine 7404 von der Platine, die Firmware wächst um 41 Bytes, von 533 auf 574.

Wer das Labor auf 0,01 % herunterfährt oder Befehl für Befehl durchschreitet, sieht die Dynamik schon dieses winzigen Systems: acht Bustakte je Maschinenzyklus, ein wanderndes Bit im Schieberegister, jeden Zugriff auf jeden Baustein. Und dann ahnt man, was es heißt, dass eine Rechenzentrums-GPU des Jahres 2026, NVIDIA Rubin, 336 Milliarden Transistoren auf zwei Chips trägt, rund 146 Millionen Mal so viele wie der 4004, 55 Jahre danach.

Quellen: [Hackaday: Inventing the Microprocessor, the Intel 4004 (Preis 1972)](https://hackaday.com/2018/01/29/inventing-the-microprocessor-the-intel-4004); [TechPowerUp, 21. Juli 2026: NVIDIA Rubin GPU im Detail (336 Milliarden Transistoren)](https://www.techpowerup.com/350947/nvidia-shares-rubin-gpu-deep-dive-and-die-annotation)
