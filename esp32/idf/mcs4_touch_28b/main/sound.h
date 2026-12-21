// MCS4-Twin - sounds the 1972 calculators never made: a click per key and a game-style error signal
// Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
//
// Not part of any firmware (the ROMs know nothing of it): the emulation adds it, the way a modern
// replica may. The buzzer on EXIO8 can only be switched on and off - it has one pitch of its own - so the
// signals are rhythms; switching it on and off a few milliseconds apart while it sounds ("flutter") gives a
// rougher, lower-seeming buzz, the one colour it has besides on and off.
#pragma once

namespace sound {

void start();
void click();                 // a short, cheeky click for a key press
void error();                 // "game over": da-da-da-daaa, when a calculator shows its error
void hammer();                // Busicom 141-PF: the hammers strike (called from the emulation, never blocks)
void hello();                 // at power-on: a short game-style hello - ta-ta-ta-taaa and a little sparkle
void yawn();                  // waking from sleep: a long buzz that sags as it flutters slower, then a small "mm"
void enable(bool on);
bool enabled();

}  // namespace sound
