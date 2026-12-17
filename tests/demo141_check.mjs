// MCS4-Twin - runs the browser engines (web/mcs4_141.js) in node for tests/test_demo141.py
// Version: P1V3R17 | Magic: MCS4TWIN-P1V3R17-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
import { Board141, VM141, ROUNDING, cpuState, cpuFetch } from "../web/mcs4_141.js";
import { ROM } from "../web/demo141_data.js";
const cases = JSON.parse(process.argv[2]);
const out = [];
for (const [dp, rnd, keys] of cases) {
  const b = new Board141(ROM); b.dp = dp; b.rounding = ROUNDING[rnd]; b.powerOn();
  const A = [], B = [], step = b.step.bind(b);           // the proof of demo.html: state before every pseudo instruction
  b.step = () => { const ip = cpuFetch(b.cpu); if (ip >= 0) A.push(ip + " " + cpuState(b.cpu)); return step(); };
  b.type(keys);
  const v = new VM141(ROM); v.dp = dp; v.rounding = ROUNDING[rnd]; v.onFetch = (ip, st) => B.push(ip + " " + st); v.type(keys);
  const same = A.length === B.length && A.every((x, i) => x === B[i]);
  const t = p => p.filter(l => l.text().trim()).map(l => [l.text(), l.anyRed()]);
  out.push({ board: t(b.paper), lamps: b.lamps, vm: t(v.paper), vmlamps: v.lamps, steps: v.steps, fetches: A.length, same });
}
console.log(JSON.stringify(out));
