// MCS4-Twin - Busicom 141-PF in the browser: the 4004 with the original ROM, and Busicom's pseudo code as a native VM
// Version: P1V3R50 | Magic: MCS4TWIN-P1V3R50-20261219 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Three parts, each following its proven C++ twin line by line (tests/test_demo141.py runs them in node
// against the Python models):
//   Cpu4004       cpp/mcs4.hpp, 4004 part                     - the chip of 1971
//   Board141      cpp/busicom141_board.hpp                    - keyboard, drum, hammer chain, lamps
//   VM141         cpp/busicom141_vm.hpp                       - the 282 bytes of pseudo code, no 4004
// No dependencies; works as an ES module in every browser and in node.

export const SECTORS = 13, SECTOR_U = 70000, PULSE_U = 12500;   // 28 ms sector, 5 ms pulse, in 0.4 us units
export const CYCLES_PER_SECOND = 92500;                          // 740 kHz / 8
export const HOLD_CYCLES = 5556, GAP_CYCLES = 5556, IDLE_PC = 0x01E;
export const DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", ".", "-"];
export const COL17 = ["◇", "+", "-", "×", "÷", "M+", "M-", "^", "=", "√", "%", "C", "R"];
export const COL18 = ["#", "*", "I", "II", "III", "M+", "M-", "T", "K", "E", "Ex", "C", "M"];
export const KEYS = [
  ["CM", 0, 0], ["RM", 0, 1], ["M-", 0, 2], ["M+", 0, 3], ["SQRT", 1, 0], ["%", 1, 1], ["M=-", 1, 2], ["M=+", 1, 3],
  ["DIAMOND", 2, 0], ["/", 2, 1], ["*", 2, 2], ["=", 2, 3], ["-", 3, 0], ["+", 3, 1], ["DIAMOND2", 3, 2], ["000", 3, 3],
  ["9", 4, 0], ["6", 4, 1], ["3", 4, 2], [".", 4, 3], ["8", 5, 0], ["5", 5, 1], ["2", 5, 2], ["00", 5, 3],
  ["7", 6, 0], ["4", 6, 1], ["1", 6, 2], ["0", 6, 3], ["S", 7, 0], ["EX", 7, 1], ["CE", 7, 2], ["C", 7, 3]];
export function keyIndex(name) {
  if (name === "x" || name === "×") name = "*";
  if (name === ":" || name === "÷") name = "/";
  if (name === "√" || name === "R") name = "SQRT";
  return KEYS.findIndex(k => k[0] === name);
}
export const ROUNDING = { FL: 0, "5/4": 1, IN: 8 };

// ---- a printed line: per column 0 = nothing, else drum row + 1; red marks per column ----
export class Line {
  constructor() { this.cell = new Uint8Array(18); this.red = 0; }
  clear() { this.cell.fill(0); this.red = 0; }
  copy() { const l = new Line(); l.cell.set(this.cell); l.red = this.red; return l; }
  empty() { return this.cell.every(c => !c); }
  anyRed() { return this.red !== 0; }
  char(col) {
    const c = this.cell[col];
    if (!c) return "";
    return col < 15 ? DIGITS[c - 1] : col === 16 ? COL17[c - 1] : col === 17 ? COL18[c - 1] : "";
  }
  // columns 1-15, a blank for column 16, columns 17 and 18 two wide each (as Line.text() in Python)
  text() {
    let s = "";
    for (let c = 0; c < 15; c++) s += this.char(c) || " ";
    return s + " " + this.char(16).padEnd(2) + this.char(17).padEnd(2);
  }
}

// ---- the 4004 ----
export class Cpu4004 {
  constructor(rom, bus) { this.rom = new Uint8Array(4096); this.rom.set(rom.subarray ? rom.subarray(0, 4096) : rom); this.bus = bus; this.reset(); }
  reset() {
    this.acc = 0; this.cy = 0; this.r = new Uint8Array(16); this.addr = new Uint16Array(4); this.sp = 0;
    this.src = 0; this.cm = 0; this.ram = new Uint8Array(8 * 256); this.stat = new Uint8Array(8 * 16 * 4);
    this.test = 1; this.cycles = 0;
  }
  get pc() { return this.addr[this.sp]; }
  fetch() { const pc = this.addr[this.sp]; const b = this.rom[pc]; this.addr[this.sp] = (pc + 1) & 0xFFF; this.cycles++; return b; }
  step() {
    const start = this.cycles, op = this.fetch(), opr = op >> 4, opa = op & 15, r = this.r;
    switch (opr) {
      case 0x0: break;
      case 0x1: {                                                      // JCN
        const a = this.fetch();
        let c = ((opa & 4) && this.acc === 0) || ((opa & 2) && this.cy) || ((opa & 1) && this.test === 0);
        if (opa & 8) c = !c;
        if (c) this.addr[this.sp] = (this.addr[this.sp] & 0xF00) | a;
        break;
      }
      case 0x2:
        if (opa & 1) this.src = (r[opa & 14] << 4) | r[opa];           // SRC
        else { const d = this.fetch(); r[opa] = d >> 4; r[opa + 1] = d & 15; }   // FIM
        break;
      case 0x3: {
        const p = opa & 14;
        if (opa & 1) this.addr[this.sp] = (this.addr[this.sp] & 0xF00) | (r[p] << 4) | r[p + 1];   // JIN
        else {                                                         // FIN
          const d = this.rom[(this.addr[this.sp] & 0xF00) | (r[0] << 4) | r[1]];
          r[p] = d >> 4; r[p + 1] = d & 15; this.cycles++;
        }
        break;
      }
      case 0x4: { const a = this.fetch(); this.addr[this.sp] = (opa << 8) | a; break; }       // JUN
      case 0x5: { const a = this.fetch(); this.sp = (this.sp + 1) & 3; this.addr[this.sp] = (opa << 8) | a; break; }   // JMS
      case 0x6: r[opa] = (r[opa] + 1) & 15; break;                                             // INC
      case 0x7: { const a = this.fetch(); r[opa] = (r[opa] + 1) & 15; if (r[opa]) this.addr[this.sp] = (this.addr[this.sp] & 0xF00) | a; break; }   // ISZ
      case 0x8: { const t = this.acc + r[opa] + this.cy; this.acc = t & 15; this.cy = t >> 4; break; }               // ADD
      case 0x9: { const t = this.acc + (r[opa] ^ 15) + (this.cy ^ 1); this.acc = t & 15; this.cy = t >> 4; break; } // SUB
      case 0xA: this.acc = r[opa]; break;                                                      // LD
      case 0xB: { const t = r[opa]; r[opa] = this.acc; this.acc = t; break; }                // XCH
      case 0xC: this.sp = (this.sp + 3) & 3; this.acc = opa; break;                            // BBL
      case 0xD: this.acc = opa; break;                                                         // LDM
      case 0xE: this.io(opa); break;
      case 0xF: this.accgroup(opa); break;
    }
    return this.cycles - start;
  }
  io(opa) {
    const mi = (this.cm << 8) | this.src, si = ((this.cm << 4) | (this.src >> 4)) << 2;
    switch (opa) {
      case 0x0: this.ram[mi] = this.acc; break;                                                // WRM
      case 0x1: this.bus.ramPort(this.cm, this.src >> 6, this.acc); break;                     // WMP
      case 0x2: this.bus.romWrite(this.src >> 4, this.acc); break;                             // WRR
      case 0x3: break;                                                                         // WPM
      case 0x4: case 0x5: case 0x6: case 0x7: this.stat[si + (opa & 3)] = this.acc; break;    // WR0-3
      case 0x8: { const t = this.acc + (this.ram[mi] ^ 15) + (this.cy ^ 1); this.acc = t & 15; this.cy = t >> 4; break; }   // SBM
      case 0x9: this.acc = this.ram[mi]; break;                                                // RDM
      case 0xA: this.acc = this.bus.romRead(this.src >> 4) & 15; break;                        // RDR
      case 0xB: { const t = this.acc + this.ram[mi] + this.cy; this.acc = t & 15; this.cy = t >> 4; break; }   // ADM
      default: this.acc = this.stat[si + (opa & 3)];                                           // RD0-3
    }
  }
  accgroup(opa) {
    switch (opa) {
      case 0x0: this.acc = 0; this.cy = 0; break;                                              // CLB
      case 0x1: this.cy = 0; break;                                                            // CLC
      case 0x2: { const t = this.acc + 1; this.acc = t & 15; this.cy = t >> 4; break; }       // IAC
      case 0x3: this.cy ^= 1; break;                                                           // CMC
      case 0x4: this.acc ^= 15; break;                                                         // CMA
      case 0x5: { const t = (this.acc << 1) | this.cy; this.acc = t & 15; this.cy = t >> 4; break; }   // RAL
      case 0x6: { const c = this.acc & 1; this.acc = (this.acc >> 1) | (this.cy << 3); this.cy = c; break; }   // RAR
      case 0x7: this.acc = this.cy; this.cy = 0; break;                                        // TCC
      case 0x8: { const t = this.acc + 15; this.acc = t & 15; this.cy = t >> 4; break; }      // DAC
      case 0x9: this.acc = this.cy ? 10 : 9; this.cy = 0; break;                              // TCS
      case 0xA: this.cy = 1; break;                                                            // STC
      case 0xB: if (this.acc > 9 || this.cy) { const t = this.acc + 6; this.acc = t & 15; if (t > 15) this.cy = 1; } break;   // DAA
      case 0xC: this.acc = ({ 0: 0, 1: 1, 2: 2, 4: 3, 8: 4 })[this.acc] ?? 15; break;          // KBP
      case 0xD: this.cm = this.acc & 7; break;                                                 // DCL
    }
  }
}

// ---- the board of 1971: keyboard 4003, drum, two printer 4003, lamps ----
export class Board141 {
  constructor(rom) { this.cpu = new Cpu4004(rom, this); this.onFire = null; this.onAdvance = null; this.reset(); }
  reset() {
    this.cpu.reset();
    this.kbSr = 0x3FF; this.prSr = 0; this.kbCp = 0; this.prCp = 0; this.keys = new Uint8Array(10);
    this.dp = 0; this.rounding = 0; this.feedButton = 0; this.ram0 = 0; this.redLatch = 0; this.lamps = 0;
    this.line = new Line(); this.paper = []; this.fires = 0; this.updateDrum();
  }
  timeU() { return this.cpu.cycles * 27; }
  sector() { return Math.floor(this.timeU() / SECTOR_U) % SECTORS; }
  rowUnderHammers() { return (this.sector() + SECTORS - 1) % SECTORS; }
  updateDrum() { this.cpu.test = (this.timeU() % SECTOR_U) < PULSE_U ? 0 : 1; }
  romWrite(chip, v) {
    if (chip !== 0) return;
    const data = (v >> 1) & 1, kb = v & 1, pr = (v >> 2) & 1;
    if (kb && !this.kbCp) this.kbSr = ((this.kbSr << 1) | data) & 0x3FF;
    this.kbCp = kb;
    if (pr && !this.prCp) this.prSr = ((this.prSr << 1) | data) & 0xFFFFF;
    this.prCp = pr;
  }
  romRead(chip) {
    if (chip === 1) return this.rows();
    if (chip === 2) return (this.sector() === 0 ? 1 : 0) | (this.feedButton << 3);
    return 0;
  }
  ramPort(bank, chip, v) {
    if (bank !== 0) return;
    if (chip === 1) { this.lamps = v & 7; return; }
    if (chip !== 0) return;
    const old = this.ram0;
    this.ram0 = v;
    if (v & 1) this.redLatch = 1;
    if ((v & 2) && !(old & 2)) this.fire();
    if ((v & 8) && !(old & 8)) this.advance();
  }
  fire() {
    this.fires++;
    const row = this.rowUnderHammers();
    let hit = 0;
    for (let stage = 0; stage < 20; stage++) {
      if (!((this.prSr >> stage) & 1)) continue;
      const col = stage === 0 ? 16 : stage === 1 ? 17 : (stage >= 3 && stage <= 17) ? stage - 3 : -1;
      if (col < 0 || col === 15) continue;
      this.line.cell[col] = row + 1;
      if (this.redLatch) this.line.red |= 1 << col; else this.line.red &= ~(1 << col);
      hit |= 1 << col;
    }
    if (this.onFire) this.onFire(hit);
  }
  advance() {
    this.paper.push(this.line.copy());
    this.line.clear();
    this.redLatch = 0;
    if (this.onAdvance) this.onAdvance();
  }
  selectedColumn() {
    let low = ~this.kbSr & 0x3FF;
    if (!low || (low & (low - 1))) return -1;
    let c = 0;
    while (!(low & 1)) { low >>= 1; c++; }
    return c;
  }
  rows() {
    const col = this.selectedColumn();
    if (col < 0) return 0;
    if (col === 8) return this.dp;
    if (col === 9) return this.rounding;
    return this.keys[col];
  }
  keyDown(k) { if (k >= 0) this.keys[KEYS[k][1]] |= 1 << KEYS[k][2]; }
  keyUp(k) { if (k >= 0) this.keys[KEYS[k][1]] &= ~(1 << KEYS[k][2]); }
  step() { this.updateDrum(); return this.cpu.step(); }
  runUntil(target) { while (this.cpu.cycles < target) this.step(); }
  settle(limit = 2778000) {
    const end = this.cpu.cycles + limit;
    while (this.cpu.cycles < end) { this.step(); if (this.cpu.pc === IDLE_PC) return true; }
    return false;
  }
  powerOn() { this.runUntil(this.cpu.cycles + Math.floor(SECTOR_U * SECTORS * 2 / 27)); this.settle(); }
  press(k) {
    this.keyDown(k); this.runUntil(this.cpu.cycles + HOLD_CYCLES);
    this.keyUp(k); this.runUntil(this.cpu.cycles + GAP_CYCLES);
    return this.settle();
  }
  // for the tests: "12.3*4.56=", multi-letter keys in brackets
  type(s) { for (const name of splitKeys(s)) if (!this.press(keyIndex(name))) return false; return true; }
}

export function splitKeys(s) {
  const out = [];
  for (let i = 0; i < s.length;) {
    if (s[i] === " ") { i++; continue; }
    if (s[i] === "[") { const j = s.indexOf("]", i); out.push(s.slice(i + 1, j)); i = j + 1; }
    else out.push(s[i++]);
  }
  return out;
}

// ---- Busicom's pseudo code without the 4004 ----
const WORK = 1, DIVD = 2, RESULT = 3, CONST = 4, SUBTOT = 5, TOTAL = 6, MEMORY = 7;
// The comparison of the proof: the VM's state before a pseudo instruction - the seven number registers, their
// status nibbles 0-2, P Q CNT R13 R14 R15 - as one string. The same is read out of the 4004 at its fetch points
// (300H: FIN of PSFETCH, 40AH: the root's engine), with the pseudo IP from R0R1 (as tests/test_141pf.py does).
export function vmState(vm) {
  let s = "";
  for (let r = 1; r < 8; r++) s += vm.dig[r].join("") + ":" + vm.st[r][0] + vm.st[r][1] + vm.st[r][2] + " ";
  const R = vm.R;
  return s + [R[4], R[5], R[10], R[11], R[13], R[14], R[15]].join(",");
}
export function cpuState(cpu) {
  let s = "";
  for (let r = 1; r < 8; r++) s += Array.from(cpu.ram.subarray(r * 16, r * 16 + 16)).join("") + ":" + cpu.stat[r * 4] + cpu.stat[r * 4 + 1] + cpu.stat[r * 4 + 2] + " ";
  const R = cpu.r;
  return s + [R[4], R[5], R[10], R[11], R[13], R[14], R[15]].join(",");
}
export function cpuFetch(cpu) {                 // the pseudo IP the 4004 is about to fetch, or -1
  const pc = cpu.pc;
  return pc === 0x300 ? 0x300 | (cpu.r[0] << 4) | cpu.r[1] : pc === 0x40A ? 0x400 | (cpu.r[0] << 4) | cpu.r[1] : -1;
}

export class VM141 {
  constructor(rom) { this.rom = rom; this.onStep = null; this.onFetch = null; this.powerOn(); }
  powerOn() {
    this.dig = Array.from({ length: 8 }, () => new Uint8Array(16));
    this.st = Array.from({ length: 8 }, () => new Uint8Array(4));
    this.R = new Uint8Array(16); this.C = 0; this.dp = 0; this.rounding = 0; this.lamps = 0;
    this.paper = []; this.steps = 0;
  }
  add4(a, b) { const t = a + b + this.C; this.C = t >> 4; return t & 15; }
  sub4(a, b) { const t = a + (b ^ 15) + (this.C ^ 1); this.C = t >> 4; return t & 15; }
  daa(a) { if (a > 9 || this.C) { const t = a + 6; if (t > 15) this.C = 1; return t & 15; } return a; }
  dac(a) { const t = a + 15; this.C = t >> 4; return t & 15; }
  iac(a) { const t = a + 1; this.C = t >> 4; return t & 15; }
  copy(src, dst) { this.dig[dst].set(this.dig[src]); this.st[dst][0] = this.st[src][0]; this.st[dst][1] = this.st[src][1]; }
  clear(r, v = 0) { this.dig[r].fill(v); this.st[r][0] = this.st[r][1] = v; }
  addInto(dst, src) { for (let i = 0; i < 16; i++) this.dig[dst][i] = this.daa(this.add4(this.dig[src][i], this.dig[dst][i])); this.C = 0; }
  subInto(dst, src) {
    this.C = 1;
    for (let i = 0; i < 16; i++) {
      let a = this.C ? 10 : 9; this.C = 0;
      a = this.sub4(a, this.dig[src][i]); this.C = 0;
      a = this.add4(a, this.dig[dst][i]);
      this.dig[dst][i] = this.daa(a);
    }
    if (this.C) this.R[13] = (this.R[13] + 1) & 15;
    return 1;
  }
  shl(r) { const d = this.dig[r], out = d[15]; d.copyWithin(1, 0, 15); d[0] = this.R[13]; this.R[13] = out; }
  shr(r, top, insert) {
    const d = this.dig[r]; let cur = insert;
    for (let i = top - 1; i >= 0; i--) { const x = d[i]; d[i] = cur; cur = x; }
    this.R[13] = cur; this.C = 0;
  }
  numempty(r, start) { for (let i = start; i < 16; i++) this.add4(15, this.dig[r][i]); this.C ^= 1; return 1; }
  l2c2(acc, r3) { const r11 = this.sub4(acc, r3); this.C ^= 1; this.R[11] = r11; this.R[10] = this.sub4(this.R[10], 0); this.C = 0; }
  any(r, from) { for (let i = from; i < 16; i++) if (this.dig[r][i]) return true; return false; }
  feedRegs() { const R = this.R; R[10] = R[11] = R[14] = R[15] = 0; this.C = 0; }
  print(k) {
    const R = this.R, v = (R[15] + k) & 15;
    let r10;
    if (v === 0) { this.clear(WORK, 10); this.dig[WORK][15] = 0; R[14] = R[15] = 15; R[10] = 0; r10 = 0; }
    else {
      const two = v >= 2 && ((1 + ((17 - v) & 15) + this.C) >> 4);
      let r14;
      if (v === 1) { R[15] = 15; r14 = R[5]; }
      else if (two) { const old14 = R[14]; R[15] = R[4]; r14 = (old14 & 1) ? 7 : 15; }
      else { R[15] = (17 - v) & 15; r14 = R[4]; }
      R[14] = r14; R[10] = R[11] = this.st[WORK][1]; r10 = R[10];
    }
    const red = this.st[WORK][0] & 1;
    let r11 = R[11];
    for (;;) { r11 = (r11 + 1) & 15; if (!this.any(WORK, r11) || r11 === 0) break; }
    const push = [], blank = R[15] === 13;
    if (blank) r10 = 0;
    let r7 = 0, val = blank ? 15 : this.dig[WORK][0];
    for (;;) {
      r7 = (r7 + 1) & 15;
      if (!r7) break;
      push.push(val);
      if (r10 && r10 === r7) push.push(10);
      val = (r7 < r11 && !blank) ? this.dig[WORK][r7] : 15;
    }
    if (!r10) push.push(15);
    push.push(R[15], R[14]);
    const l = new Line();
    for (let stage = 0; stage < 18; stage++) {
      const value = push[17 - stage];
      const col = stage === 0 ? 16 : stage === 1 ? 17 : (stage >= 3 ? stage - 3 : -1);
      if (col < 0 || value >= SECTORS) continue;
      l.cell[col] = value + 1;
      if (red) l.red |= 1 << col;
    }
    this.paper.push(l);
    R[13] = 0;
    this.feedRegs();
  }
  feedLine() { this.paper.push(new Line()); this.feedRegs(); }
  exec3(op) {
    const R = this.R, st = this.st;
    switch (op) {
      case 0x01: case 0x02: case 0x03: case 0x04: {
        let a = op === 0x01 ? R[5] : 0;
        const n = op <= 0x02 ? 2 : op === 0x03 ? 1 : 0;
        for (let i = 0; i < n; i++) a = this.iac(a);
        this.copy(WORK, this.add4(a, 2)); return 0;
      }
      case 0x09: case 0x0A: case 0x0B: case 0x0C: case 0x0D: case 0x0E: this.copy(2 + (0x0E - op), WORK); return 0;
      case 0x1E: { const d = this.add4(4, R[5]); this.addInto(d, WORK); return 0; }
      case 0x21: this.addInto(DIVD, WORK); return 0;
      case 0x2C: { const rp = this.add4(4, R[5]); return this.subInto(WORK, rp); }
      case 0x31: { const rp = this.add4(4, R[5]); return this.subInto(rp, WORK); }
      case 0x34: return this.subInto(DIVD, WORK);
      case 0x44: case 0x45: case 0x46: case 0x47: case 0x48: case 0x49: case 0x4A: this.clear(1 + (0x4A - op)); return 0;
      case 0x51: case 0x52: case 0x53: this.shl(1 + (0x53 - op)); return 0;
      case 0x5A: this.shr(RESULT, 14, R[13]); return 0;
      case 0x5D: case 0x5E: case 0x5F: this.shr(1 + (0x5F - op), 16, 0); return 0;
      case 0x6C: case 0x6D: case 0x6E: this.dac(st[1 + (0x6E - op)][2]); this.C ^= 1; return 1;
      case 0x73: case 0x74: case 0x75: case 0x76: case 0x77: this.C = st[1 + (0x77 - op)][2] & 1; return 1;
      case 0x7B: this.C = st[DIVD][2] >> 3; return 1;
      case 0x7F: case 0x80: case 0x81: case 0x82: st[2 + (0x82 - op)][2] = 0; return 0;
      case 0x85: st[SUBTOT][2] = 1; return 0;
      case 0x86: st[CONST][2] = 1; return 0;
      case 0x87: st[RESULT][2] = 1; return 0;
      case 0x8A: st[RESULT][2] = 8; return 0;
      case 0x8D: st[DIVD][2] = R[4]; return 0;
      case 0x90: st[DIVD][2] |= 8; return 0;
      case 0x97: { const rp = this.add4(4, R[5]); return this.numempty(rp, 14); }
      case 0x9A: return this.numempty(WORK, 14);
      case 0x9E: R[13] = 0; return this.numempty(DIVD, 14);
      case 0xA0: R[13] = 0; return this.numempty(DIVD, 0);
      case 0xA2: return this.numempty(WORK, 0);
      case 0xA7: this.C ^= 1; return 1;
      case 0xA9: this.daa(R[13]); return 1;
      case 0xAC: R[13] = this.dac(R[13]); this.C ^= 1; return 1;
      case 0xAE: R[13] = 0; this.C ^= 1; return 1;
      case 0xB1: this.sub4(7, R[5]); return 1;
      case 0xB4: this.add4(12, R[4]); return 1;
      case 0xB7: { const c = R[5] & 1; R[5] = (R[5] >> 1) | (this.C << 3); this.C = c ^ 1; return 1; }
      case 0xBC: this.C = R[4] & 1; return 1;
      case 0xBF: { const rp = this.add4(4, R[5]); st[rp][1] = R[11]; return 0; }
      case 0xC2: st[WORK][1] = R[11]; return 0;
      case 0xC6: R[11] = st[WORK][1]; return 0;
      case 0xCA: R[11] = (R[11] + 1) & 15; if (!R[11]) R[10] = (R[10] + 1) & 15; return 0;
      case 0xCE: case 0xCF: this.sub4(op === 0xCE ? 13 : 0, R[11]); this.C ^= 1; this.sub4(0, R[10]); return 1;
      case 0xD4: { const rp = this.add4(4, R[5]); this.C = ((st[WORK][0] + st[rp][0] + this.C) & 15) & 1; return 1; }
      case 0xD7:
        R[13] = R[4];
        if (!st[CONST][2]) { st[CONST][2] = 8; this.C = 0; this.clear(WORK); }
        R[11] = st[WORK][1]; return 0;
      case 0xD9: this.copy(TOTAL, WORK); this.clear(SUBTOT); this.clear(TOTAL); return 0;
      case 0xDB: R[5] = 3; this.C = 1; return 1;
      case 0xDD: this.l2c2(R[11], 1); return 0;
      case 0xDF: { const r3 = st[WORK][1]; st[WORK][1] = st[WORK][3]; this.l2c2(st[WORK][3], r3); return 0; }
      case 0xE1: {
        const r2 = st[DIVD][1], r3 = st[WORK][1];
        let a = this.sub4(13, R[11]); this.C = 0; a = this.add4(a, r2); R[10] = this.C; this.C = 0;
        this.l2c2(a, r3); return 0;
      }
      case 0xE3: {
        const r2 = st[DIVD][1], r3 = st[WORK][1];
        let a = this.add4(r3, R[11]); a = this.add4(a, r2); R[11] = a; R[10] = this.C; this.C = 0; return 0;
      }
      case 0xE5: { const t = st[WORK][0] + st[DIVD][0] + this.C; this.C = 0; st[RESULT][0] = (t & 15) & 1; R[13] = 15; return 0; }
      case 0xE7: st[WORK][0] ^= 15; return 0;
      case 0xE9: {
        const t = 11 + R[13] + this.C; this.C = t >> 4;
        if (this.C) R[14] = (R[14] + 1) & 15;
        for (let i = 0; i < 16; i++) this.dig[WORK][i] = this.daa(this.add4(0, this.dig[WORK][i]));
        return 0;
      }
      case 0xEB: this.feedLine(); return 0;
      case 0xED: return 3;
      case 0xEF: st[CONST][2] = st[SUBTOT][2] = st[TOTAL][2] = 0; R[10] = R[11] = 0; return 2;
      case 0xF1: st[RESULT][2] = st[CONST][2] = 0; R[10] = R[11] = 0; return 2;
      case 0xF3: st[RESULT][2] = 0; R[10] = R[11] = 0; return 2;
      case 0xF9: case 0xFA: case 0xFB: case 0xFC: case 0xFD: case 0xFE: case 0xFF: this.print(0xFF - op); return 0;
    }
    return -1;
  }
  exec4(op) {
    const R = this.R;
    this.C = 0;
    switch (op) {
      case 0x51: this.print(1); return 0;
      case 0x53: this.clear(RESULT); return 0;
      case 0x55: this.clear(WORK); return 0;
      case 0x57: case 0x58: case 0x59: this.shl(1 + (0x59 - op)); return 0;
      case 0x5B: case 0xA9: this.copy(WORK, DIVD); return 0;
      case 0xA7: this.copy(WORK, CONST); return 0;
      case 0x5D: return this.subInto(DIVD, WORK);
      case 0x5F: this.addInto(DIVD, WORK); return 0;
      case 0x61: return this.numempty(WORK, 0);
      case 0x63: return this.numempty(WORK, 14);
      case 0x65: R[13] = 0; R[11] = this.st[WORK][1]; return 0;
      case 0x6A: {
        R[14] = 6; R[15] = 13;
        const r7 = R[11], r10 = R[10];
        R[10] = 0;
        this.C = r10 & 1;
        let a = R[11]; const c = a & 1; a = (a >> 1) | (this.C << 3); this.C = c;
        a = this.add4(a, R[14]); R[11] = a;
        a = this.C; this.C = 0; R[10] = a;
        this.C = (r7 & 1) ^ 1;
        return 1;
      }
      case 0x7A: this.C = 1; for (let i = R[15]; i < 16; i++) this.dig[WORK][i] = this.daa(this.add4(0, this.dig[WORK][i])); return 0;
      case 0x85:
        for (let i = R[15]; i < 16; i++) { this.C ^= 1; let a = this.sub4(this.dig[WORK][i], 0); if (!this.C) a = 9; this.dig[WORK][i] = a; }
        this.C = 0; return 0;
      case 0x93: R[11] = (R[11] + 1) & 15; if (!R[11]) R[10] = (R[10] + 1) & 15; this.C = 1; return 1;
      case 0x96: this.C = 1; return 1;
      case 0x98: R[15] = this.dac(R[15]); return 1;
      case 0x9C: this.shr(WORK, 16, 0); return 0;
      case 0x9F: this.st[DIVD][2] = 0; return 4;
    }
    return -1;
  }
  updateLamps() { this.lamps = (this.any(MEMORY, 0) ? 1 : 0) | ((this.st[SUBTOT][2] & 1) << 1) | ((this.st[WORK][0] & 1) << 2); }
  // one key from the main loop through its pseudo program to END; onStep(ip, op, outcome, target) sees every step
  key(k) {
    if (k < 0) return false;
    const scan = 0x81 + KEYS[k][1] * 4 + KEYS[k][2], code = this.rom[scan], q = code >> 4, p = code & 15;
    const ovf = this.st[SUBTOT][2] & 1;
    if (!(ovf ? p >= 14 : p >= 1)) { this.updateLamps(); return false; }
    this.st[WORK][3] = this.dp; this.st[WORK][2] = this.rounding;
    this.R[4] = q; this.R[5] = p; this.R[13] = scan >> 4; this.C = 0;
    let pc = 0x300 | this.rom[0xA0 + p], page4 = false;
    for (let guard = 0; guard < 100000; guard++) {
      this.steps++;
      if (this.onFetch) this.onFetch(pc, vmState(this));
      const op = this.rom[pc];
      const r = page4 ? this.exec4(op) : this.exec3(op);
      const base = pc & 0xF00, nxt = base | ((pc + 1) & 0xFF);
      let out = "n", tgt = -1, ip = pc;
      if (r === 2 || r < 0) { if (this.onStep) this.onStep(ip, op, "x", -1); break; }
      if (r === 3) { if (this.onStep) this.onStep(ip, op, "x", 0x428); page4 = true; pc = 0x428; continue; }
      if (r === 4) { if (this.onStep) this.onStep(ip, op, "x", 0x340); page4 = false; pc = 0x340; continue; }
      if (r === 0) pc = nxt;
      else {
        tgt = base | this.rom[nxt];
        if (this.C) { pc = tgt; out = "j"; } else { pc = base | ((nxt + 1) & 0xFF); out = "s"; }
        if (!page4) this.C = 0;
      }
      if (this.onStep) this.onStep(ip, op, out, tgt);
    }
    this.updateLamps();
    return true;
  }
  feed() { this.feedLine(); }
  type(s) { for (const name of splitKeys(s)) { const k = keyIndex(name); if (k < 0) return false; this.key(k); } return true; }
}
