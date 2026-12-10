// MCS4-Twin - Arduino stand-in for testing the ESP sketch on the PC
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string>
#define F(x) x

extern uint32_t mockMicros;
inline uint32_t micros() { return mockMicros; }

struct MockSerial {
    std::string in, out;
    size_t pos = 0;
    void begin(long) {}
    int available() { return (int)(in.size() - pos); }
    int read() { return pos < in.size() ? (unsigned char)in[pos++] : -1; }
    void print(const char* s) { out += s; }
    void print(char c) { out += c; }
    void println(const char* s) { out += s; out += '\n'; }
    void println(char c) { out += c; out += '\n'; }
    void println() { out += '\n'; }
    void print(unsigned long v) { out += std::to_string(v); }
    void println(unsigned long v) { out += std::to_string(v); out += '\n'; }
};
extern MockSerial Serial;
