// MCS4-Twin - CPU core 4004/4040 with ROM ports (4001) and RAM (4002), C++11
// Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Follows py/mcs4/cpu.py instruction by instruction. No heap, no STL,
// no exceptions: runs on the PC as well as on ESP32 and ESP8266.
// Timing model: machine cycles of 8 clock periods each (10.8 us at 740 kHz).
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define MCS4_VERSION "P1V3R70"
#define MCS4_MAGIC "MCS4TWIN-P1V3R70-20261220"

namespace mcs4 {

static const uint32_t CLOCK_HZ = 740000;
static const uint32_t CYCLES_PER_SECOND = CLOCK_HZ / 8;

// Peripheral hookup; the board derives from this.
struct Bus {
    virtual void romWrite(uint8_t chip, uint8_t value) { (void)chip; (void)value; }
    virtual uint8_t romRead(uint8_t chip) { (void)chip; return 0xFF; }  // 0xFF: read the port latch
    virtual void ramPort(uint8_t bank, uint8_t chip, uint8_t value) { (void)bank; (void)chip; (void)value; }
    virtual void wpm(uint8_t value) { (void)value; }
    virtual uint8_t rpm() { return 0; }
    virtual ~Bus() {}
};

class Cpu {
public:
    uint16_t model;             // 4004 or 4040
    uint8_t acc, cy;
    uint8_t r[16], ralt[8], rb;
    uint16_t addr[8];
    uint8_t nstack, sp;
    uint8_t src, cm, rombank, dbPending, dbDelay;
    uint8_t ram[8 * 256];
    uint8_t stat[8 * 16 * 4];
    uint8_t ramPort[32], romPort[16];
    uint8_t test, ie, inta, irq, halted, srcSave, rbSave;
    uint64_t cycles;
    int depth, maxDepth;

    Cpu(const uint8_t* romImage, uint16_t romSize, Bus* bus, uint16_t cpuModel = 4004)
        : model(cpuModel), rom_(romImage), romSize_(romSize), bus_(bus) {
        nstack = (model == 4040) ? 8 : 4;
        romMask_ = (model == 4040) ? 0x1FFF : 0x0FFF;
        reset();
    }

    void reset() {
        acc = cy = rb = sp = src = cm = rombank = dbPending = dbDelay = 0;
        memset(r, 0, sizeof r);
        memset(ralt, 0, sizeof ralt);
        memset(addr, 0, sizeof addr);
        memset(ram, 0, sizeof ram);
        memset(stat, 0, sizeof stat);
        memset(ramPort, 0, sizeof ramPort);
        memset(romPort, 0, sizeof romPort);
        test = 1;
        ie = inta = irq = halted = srcSave = rbSave = 0;
        cycles = 0;
        depth = maxDepth = 0;
    }

    uint16_t pc() const { return addr[sp]; }

    // Another ROM image on the same board (CALC7-10E and CALC7-10E/S); the caller resets as at power-on.
    void setRom(const uint8_t* romImage, uint16_t romSize) {
        rom_ = romImage;
        romSize_ = romSize;
    }

    // Optional observer of every instruction (the load meter, cpp/load.hpp): address it was fetched
    // from, cycles it took, cycle counter after it. Not called when null.
    void (*onStep)(void* ctx, uint16_t pc, uint8_t n, uint64_t end) = nullptr;
    void* onStepCtx = nullptr;

    // Executes one instruction and returns the cycles used.
    uint8_t step() {
        if (!onStep) return exec();
        uint16_t p = pc();
        uint8_t n = exec();
        onStep(onStepCtx, p, n, cycles);
        return n;
    }

private:
    uint8_t exec() {
        uint64_t start = cycles;
        if (model == 4040 && irq && ie && !inta) {
            halted = 0;
            inta = 1;
            srcSave = src;
            rbSave = rb;
            push(0x003);
            cycle();
            return (uint8_t)(cycles - start);
        }
        if (halted) {
            cycle();
            return 1;
        }
        uint8_t op = fetch();
        uint8_t opr = op >> 4, opa = op & 15;
        switch (opr) {
        case 0x0:
            if (opa && model == 4040) ext4040(opa);
            break;
        case 0x1: {                                         // JCN
            uint8_t a = fetch();
            bool c = ((opa & 4) && acc == 0) || ((opa & 2) && cy) || ((opa & 1) && test == 0);
            if (opa & 8) c = !c;
            if (c) addr[sp] = (addr[sp] & 0xF00) | a;
            break;
        }
        case 0x2:
            if (opa & 1) {                                  // SRC
                src = (uint8_t)((rg(opa & 14) << 4) | rg(opa));
            } else {                                        // FIM
                uint8_t d = fetch();
                rs(opa, d >> 4);
                rs(opa + 1, d & 15);
            }
            break;
        case 0x3: {
            uint8_t p = opa & 14;
            if (opa & 1) {                                  // JIN
                addr[sp] = (addr[sp] & 0xF00) | (uint16_t)(rg(p) << 4) | rg(p + 1);
            } else {                                        // FIN
                uint16_t a = (addr[sp] & 0xF00) | (uint16_t)(rg(0) << 4) | rg(1);
                uint8_t d = romAt(a);
                rs(p, d >> 4);
                rs(p + 1, d & 15);
                cycle();
            }
            break;
        }
        case 0x4: {                                         // JUN
            uint8_t a = fetch();
            addr[sp] = (uint16_t)(opa << 8) | a;
            break;
        }
        case 0x5: {                                         // JMS
            uint8_t a = fetch();
            push((uint16_t)(opa << 8) | a);
            break;
        }
        case 0x6:                                           // INC
            rs(opa, rg(opa) + 1);
            break;
        case 0x7: {                                         // ISZ
            uint8_t a = fetch();
            uint8_t v = (rg(opa) + 1) & 15;
            rs(opa, v);
            if (v) addr[sp] = (addr[sp] & 0xF00) | a;
            break;
        }
        case 0x8: {                                         // ADD
            uint8_t t = acc + rg(opa) + cy;
            acc = t & 15;
            cy = t >> 4;
            break;
        }
        case 0x9: {                                         // SUB
            uint8_t t = acc + (rg(opa) ^ 15) + (cy ^ 1);
            acc = t & 15;
            cy = t >> 4;
            break;
        }
        case 0xA:                                           // LD
            acc = rg(opa);
            break;
        case 0xB: {                                         // XCH
            uint8_t t = rg(opa);
            rs(opa, acc);
            acc = t;
            break;
        }
        case 0xC:                                           // BBL
            pop();
            acc = opa;
            break;
        case 0xD:                                           // LDM
            acc = opa;
            break;
        case 0xE:
            io(opa);
            break;
        default:
            accGroup(opa);
            break;
        }
        return (uint8_t)(cycles - start);
    }

public:
    // Runs at least n machine cycles (instructions are never split).
    void runCycles(uint32_t n) {
        uint64_t end = cycles + n;
        while (cycles < end) step();
    }

    // Runs until the cycle counter reaches the target (real-time mode).
    void runUntil(uint64_t targetCycles) {
        while (cycles < targetCycles) step();
    }

    uint32_t fingerprint() const {
        uint32_t h = 0x811C9DC5u;
        for (size_t i = 0; i < sizeof ram; i++) h = (h ^ ram[i]) * 0x01000193u;
        for (size_t i = 0; i < sizeof stat; i++) h = (h ^ stat[i]) * 0x01000193u;
        return h;
    }

    // State snapshot, character-identical to MCS4.dump() of the Python core.
    void dump(char* out, size_t size) const {
        char regs[17], alt[9], stack[40];
        for (int i = 0; i < 16; i++) regs[i] = "0123456789ABCDEF"[r[i]];
        regs[16] = 0;
        for (int i = 0; i < 8; i++) alt[i] = "0123456789ABCDEF"[ralt[i]];
        alt[8] = 0;
        size_t n = 0;
        for (int i = 0; i < nstack; i++)
            n += (size_t)snprintf(stack + n, sizeof stack - n, i ? ",%03X" : "%03X", addr[i]);
        snprintf(out, size,
                 "model=%u acc=%X cy=%u r=%s ralt=%s rb=%u sp=%u addr=%s src=%02X "
                 "cm=%u rombank=%u cycles=%llu mem=%08lX",
                 (unsigned)model, acc, cy, regs, alt, rb, sp, stack, src, cm, rombank,
                 (unsigned long long)cycles, (unsigned long)fingerprint());
    }

private:
    const uint8_t* rom_;
    uint16_t romSize_;
    uint16_t romMask_;
    Bus* bus_;

    uint8_t romAt(uint16_t a) const {
        uint16_t i = (uint16_t)(((uint16_t)rombank << 12) | a) & romMask_;
        return i < romSize_ ? rom_[i] : 0;
    }
    void cycle() {
        cycles++;
        if (dbDelay && --dbDelay == 0) rombank = dbPending;
    }
    uint8_t fetch() {
        uint16_t p = addr[sp];
        uint8_t b = romAt(p);
        addr[sp] = (p + 1) & 0xFFF;
        cycle();
        return b;
    }
    uint8_t rg(uint8_t n) const { return (rb && n < 8) ? ralt[n] : r[n]; }
    void rs(uint8_t n, uint8_t v) {
        if (rb && n < 8) ralt[n] = v & 15;
        else r[n] = v & 15;
    }
    void push(uint16_t target) {
        sp = (uint8_t)((sp + 1) % nstack);
        addr[sp] = target;
        if (++depth > maxDepth) maxDepth = depth;
    }
    void pop() {
        sp = (uint8_t)((sp + nstack - 1) % nstack);
        depth--;
    }

    void io(uint8_t opa) {
        uint16_t mi = (uint16_t)((cm << 8) | src);
        uint16_t si = (uint16_t)(((cm << 4) | (src >> 4)) << 2);
        switch (opa) {
        case 0x0: ram[mi] = acc; break;                     // WRM
        case 0x1: {                                         // WMP
            uint8_t chip = src >> 6;
            ramPort[(cm << 2) | chip] = acc;
            if (bus_) bus_->ramPort(cm, chip, acc);
            break;
        }
        case 0x2: {                                         // WRR
            uint8_t chip = src >> 4;
            romPort[chip] = acc;
            if (bus_) bus_->romWrite(chip, acc);
            break;
        }
        case 0x3: if (bus_) bus_->wpm(acc); break;          // WPM
        case 0x4: case 0x5: case 0x6: case 0x7:             // WR0-WR3
            stat[si + (opa & 3)] = acc;
            break;
        case 0x8: {                                         // SBM
            uint8_t t = acc + (ram[mi] ^ 15) + (cy ^ 1);
            acc = t & 15;
            cy = t >> 4;
            break;
        }
        case 0x9: acc = ram[mi]; break;                     // RDM
        case 0xA: {                                         // RDR
            uint8_t chip = src >> 4;
            uint8_t v = bus_ ? bus_->romRead(chip) : 0xFF;
            if (v == 0xFF) v = romPort[chip];
            acc = v & 15;
            break;
        }
        case 0xB: {                                         // ADM
            uint8_t t = acc + ram[mi] + cy;
            acc = t & 15;
            cy = t >> 4;
            break;
        }
        default: acc = stat[si + (opa & 3)]; break;         // RD0-RD3
        }
    }

    void accGroup(uint8_t opa) {
        uint8_t t;
        switch (opa) {
        case 0x0: acc = 0; cy = 0; break;                   // CLB
        case 0x1: cy = 0; break;                            // CLC
        case 0x2: t = acc + 1; acc = t & 15; cy = t >> 4; break;        // IAC
        case 0x3: cy ^= 1; break;                           // CMC
        case 0x4: acc ^= 15; break;                         // CMA
        case 0x5: t = (uint8_t)((acc << 1) | cy); acc = t & 15; cy = t >> 4; break;  // RAL
        case 0x6: t = acc & 1; acc = (uint8_t)((acc >> 1) | (cy << 3)); cy = t; break;  // RAR
        case 0x7: acc = cy; cy = 0; break;                  // TCC
        case 0x8: t = acc + 15; acc = t & 15; cy = t >> 4; break;       // DAC
        case 0x9: acc = cy ? 10 : 9; cy = 0; break;         // TCS
        case 0xA: cy = 1; break;                            // STC
        case 0xB:                                           // DAA
            if (acc > 9 || cy) {
                t = acc + 6;
                acc = t & 15;
                if (t > 15) cy = 1;
            }
            break;
        case 0xC: {                                         // KBP
            static const uint8_t kbp[16] = {0, 1, 2, 15, 3, 15, 15, 15, 4, 15, 15, 15, 15, 15, 15, 15};
            acc = kbp[acc];
            break;
        }
        case 0xD: cm = acc & 7; break;                      // DCL
        default: break;                                     // unassigned
        }
    }

    void ext4040(uint8_t opa) {
        switch (opa) {
        case 0x1: halted = 1; break;                        // HLT
        case 0x2: pop(); src = srcSave; rb = rbSave; inta = 0; break;   // BBS
        case 0x3: acc = (uint8_t)((rombank << 3) | cm); break;          // LCR
        case 0x4: acc |= rg(4); break;                      // OR4
        case 0x5: acc |= rg(5); break;                      // OR5
        case 0x6: acc &= rg(6); break;                      // AN6
        case 0x7: acc &= rg(7); break;                      // AN7
        case 0x8: case 0x9: dbPending = opa & 1; dbDelay = 2; break;    // DB0, DB1
        case 0xA: rb = 0; break;                            // SB0
        case 0xB: rb = 1; break;                            // SB1
        case 0xC: ie = 1; break;                            // EIN
        case 0xD: ie = 0; break;                            // DIN
        case 0xE: acc = (bus_ ? bus_->rpm() : 0) & 15; break;           // RPM
        default: break;
        }
    }
};

}  // namespace mcs4
