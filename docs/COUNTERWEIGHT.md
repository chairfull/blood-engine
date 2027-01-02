# Counterweight pulley/platform — STUB

`src/counterweight.blood`. **Prototype stub, labelled as
such everywhere.** A 1D vertical deck hung from a rope over
one pulley, counterweight on the other end, brake, end
stops. Enough to judge balance point / travel / stop feel.

Verbs: `counterweight-test`, `shot-counterweight [path]`
(deck mid-lift, software render). Also in `systems-test`.

Model: `accel = g·(mc − mp)/(mc + mp) − damping·v`,
mp = platform + load. Counterweight height is derived from
deck height (rope conserved by construction, tested).
Substepped at 240 Hz so frame dt cannot tunnel a stop;
velocity zeroed at stops; brake holds any imbalance.

Missing on purpose: rider/pawn coupling + boarding,
collision, rope sway, multi-pulley reeving, play wiring,
sound, save. Do not build on this shape without promoting
it out of stub status first.
