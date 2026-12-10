// MCS4-Twin - sounds the 1972 calculators never made: a click per key and a game-style error signal
// Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Not part of any firmware (the ROMs know nothing of it): the emulation adds it, the way a modern
// replica may. The buzzer on EXIO8 can only be switched on and off, so the signals are rhythms.
#pragma once

namespace sound {

void start();
void click();                 // a short, cheeky click for a key press
void error();                 // "game over": da-da-da-daaa, when a calculator shows its error
void hammer();                // Busicom 141-PF: the hammers strike (called from the emulation, never blocks)
void enable(bool on);
bool enabled();

}  // namespace sound
