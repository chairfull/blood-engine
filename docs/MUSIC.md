# Dynamic music

Music composed from what is happening, not a playlist.
One composition, stem layers (pad/bass/arp/perc/lead),
state + intensity set stem gains; transitions land on bar
lines, motifs on beats — never mid-phrase cuts.

States: explore / stealth / combat / quest / social.
Intensity 0..1 within state (threat, health, crowd).
Tempo follows state (stealth 72, social 76, explore 84,
combat 132 bpm). Crossfade ~1 bar.

Harmony: key root + mode, 4-bar progression generated
(minor i-VI-III-VII default), scale-degree notes so
motifs/stems transpose with key. Leitmotifs: quest,
danger, home, triumph — short degree phrases, beat-
quantised, over current harmony.

Events: `music_on_event` maps bus events (spotted ->
combat+danger, suspicious -> stealth, quest done ->
triumph, greeted -> social, area -> home). Games add
their own mapping; engine owns clock/stems/harmony.

Assets: stem recordings replace synth stem-for-stem,
same gains/clock. No assets = procedural synth fallback
(pad chord, bass root, arp chord tones, noise perc) on
music bus, dialogue ducking already in mixer.

Verb: `music-test`. Wiring owed: play loop tick + host
intensity feed (threat/health), stem asset loading.
