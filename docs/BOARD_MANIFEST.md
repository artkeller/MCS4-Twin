# Board manifests

MCS4-Twin · P1V3R67 · Magic `MCS4TWIN-P1V3R67-20261220` · (C) 2026 Thomas Walloschke, secon trust consult

A board manifest describes an MCS-4 board as data: which firmware it runs, which chips it has, how their ports are wired, which peripherals hang on them, and a few test cases. The three calculators ship with one each in `boards/`.

The manifest is the first step from a twin with three built-in boards to a twin that can show any board. Today the analyzer checks a manifest against its firmware. Building the board, the block diagram and the lab from a manifest, and the AI designer that writes manifest and firmware together (`docs/DESIGNER.md`), are not finished here; they continue in the sister project [MCS40-Twin](https://github.com/artkeller/MCS40-Twin), on the 4040.

## Format `mcs4-board/1`

```json
{
  "format": "mcs4-board/1",
  "name": "CALC8",
  "title": "Calculator with eight hex dot-matrix displays",
  "firmware": "asm/calc8.asm",
  "model": "calc8",
  "cpu": "4004",
  "clock_khz": 740,
  "chips": [
    {"id": "ROM0", "type": "4001", "index": 0, "port": {"dir": "out", "bits": ["SR.CP", "SR.DATA", "SR.E", null]}},
    {"id": "ROM1", "type": "4001", "index": 1, "port": {"dir": "in",  "bits": ["KEYS.R0", "KEYS.R1", "KEYS.R2", "KEYS.R3"]}},
    {"id": "RAM0", "type": "4002", "bank": 0, "index": 0, "port": {"dir": "out", "bits": ["DISP.D0", "DISP.D1", "DISP.D2", "DISP.D3"]}},
    {"id": "SR",   "type": "4003", "stages": 10, "outputs": {"Q0": ["INV.A0", "KEYS.C0"]}}
  ],
  "peripherals": [
    {"id": "KEYS", "type": "key_matrix", "columns": 4, "rows": 4, "layout": ["0123", "4567", "89+-", "*/=C"]}
  ],
  "tests": [
    {"keys": "C12*34=", "expect": "00000408"}
  ]
}
```

| Field | Meaning |
|---|---|
| `format` | Always `mcs4-board/1` for this version of the format |
| `name`, `title` | Short name and one-line description |
| `firmware` | Assembler source, relative to the repository root |
| `defines` | Optional. EQU constants of the source overridden before assembling, e.g. `{"SCI": 1}` - the same as `-D SCI=1` of the assembler |
| `model` | Board model in the twin that can run it: `calc8`, `calc8s`, `calc7`, `calc10e`, `calc10sc` or `busicom141pf` today. Any other value is checked in neutral mode (below) |
| `cpu` | `4004` or `4040`; must match the `CPU` directive of the firmware |
| `chips` | 4001 (`index` = ROM page and chip number), 4002 (`bank`, `index`), 4003 (`stages`, `outputs`) |
| `port` | `dir` `in` or `out`, `bits` = four wiring targets from bit 0 to bit 3, `null` for an unused bit; `null` instead of a port object if the chip's port is not used |
| `outputs` | 4003 outputs `Q0`–`Q9`, each with a list of wiring targets |
| `peripherals` | Displays, key matrices, lamps, gates; `type` names the part. Types are descriptive today and become a part library later |
| `idle_loop` | Optional. The firmware's scan loop as label ranges, e.g. `[["MAIN", "KEY"], ["SCAN7", "SHL"]]` – each from the first label up to, not including, the second. The 4004 never idles: without a key it runs this loop for ever. The load meter counts every cycle outside it as work set off by a key (busy cycles per millisecond, one job per key), shown in the twin's lab and in landscape on the touch board. The assembler writes the address ranges into the C header (`<NAME>_IDLE`) when given `--board` |
| `test_pin` | Optional. Wiring target of the CPU's TEST input, e.g. `DRUM.SECTOR` |
| `stack` | Optional. `circular` if the firmware leaves subroutines by jumping and relies on the address stack wrapping around (the 141-PF does). The depth check is then skipped and reported as such |
| `writes_ignored` | Optional, in a `port` with `dir` `in`: the firmware writes this input port and the 4001 ignores it (input by mask option). Reported as a note instead of an error |
| `inputs` | Optional, in a peripheral: its input pins and the wiring source of each, e.g. `{"FIRE": "RAM0.1"}` |
| `tests` | Key sequences and the expected display text after them. In a sequence `~N` lets N milliseconds pass without a key (at most 60,000). `expect` may also be a list of texts of which any one passes, for results that depend on the exact moment of a key |

A wiring target is `ID.PIN`, for example `KEYS.R0` or `SR.CP`. Every `ID` must exist as a chip or peripheral.

**Model `busicom141pf`.** The original 141-PF program on the printer model (see [BUSICOM_141PF.md](BUSICOM_141PF.md)). Keys with names of more than one letter are written in brackets: `8[SQRT]`, `5[M+][RM]`, `10/3=[EX][DIAMOND]`. A test may set the two switches, `"switches": {"dp": 2, "rounding": "5/4"}` (dp 0–6 or 8, rounding `FL`, `5/4` or `IN`), and may require `"red": true` or `false` for the last printed line. The reading compared with `expect` is the last printed line with runs of blanks reduced to one, e.g. `56.09 ^ *`. Each test starts with two drum revolutions after power-on, and ends when the program is back in its main loop with the lamps written.

## What the analyzer checks

```sh
python3 py/mcs4_analyze.py --all                    # every manifest in boards/
python3 py/mcs4_analyze.py boards/calc7.board.json --json
```

1. **Structure:** format, unique ids, known chip types, four bits per port, every wiring target exists.
2. **Static:** the firmware assembles for the declared CPU; every ROM page in use has a declared 4001 with that index; 4001 chips without program are reported.
3. **Dynamic:** the firmware runs the test cases in the twin. Every port it writes (WRR, WMP) or reads (RDR) and every 4002 it uses must be declared, with the right direction. Declared ports that are never used are warnings. The subroutine depth must stay within the stack of the CPU (3 levels on the 4004, 7 on the 4040).
4. **Tests:** after each key sequence the display must show the expected text.
5. **Scan loop** (if `idle_loop` is declared): the labels exist in the firmware, and after power-on, without a key, not one cycle is spent outside the declared loop – otherwise the loop calls a routine that lies outside it.

The analyzer does not guess hardware from code. A comment can say "minus lamp"; only the manifest says where it is wired, and only the run shows whether the code agrees.

**How the tests run:** each test case starts on a freshly powered-on board, so nothing carries over from one test to the next. Each key is held for about 43 ms (4,000 machine cycles), far longer than one keyboard scan, so a firmware must act once per press and wait for the release. Designs that depend on time, such as a stopwatch, use waits: `0~1000 0` starts, lets one second pass, stops. The exact procedure is generated from the code (`board_manifest.test_procedure()`) and is part of the designer's system prompt.

**Acceptance tests:** a person's own test cases, kept in a file of their own and apart from the manifest, so that whoever wrote the design did not write the tests (format `mcs4-accept/1`, examples in `acceptance/`):

```json
{
  "format": "mcs4-accept/1",
  "title": "Stopwatch: key 0 starts and stops, C resets, tenths of a second",
  "model": "calc8",
  "tests": [
    {"keys": "0~5000 0", "expect": ["00000049", "00000050", "00000051"], "note": "5 s"},
    {"keys": "0~3000 0 C", "expect": "00000000", "note": "stop, then reset"}
  ]
}
```

`model` is optional; if given, it must match the design's. Each test runs from power-on like the manifest's own. `python3 py/mcs4_analyze.py designs/x/x.board.json --accept acceptance/stopwatch.accept.json` checks a design against them.

**Neutral mode:** a manifest with a model the twin does not have yet still gets steps 1 to 3. The firmware runs 50,000 machine cycles without peripherals: port and RAM use cover the start-up path only, and the display tests are skipped and reported as skipped.

The first run of the analyzer found an error, in a manifest: `2+3*4=` was expected to give 14, but the calculators work left to right and correctly show 20.
