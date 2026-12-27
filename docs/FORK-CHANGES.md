# Fork changes (EvheniiS/SpidyVR, branch `dev`)

What this fork adds on top of IlyaMez/SpidyVR. `docs/CHANGELOG.md` stays
exactly upstream's. Newest first.

- **Base:** upstream `main` at `cf0b279` (Release Spidy 0.8.8). `dev` was
  started again from it on Dec 25 2026.
- **The fork before that** (0.4.1 with the dive, Swing 2.0, the gentle reel,
  the two-hand pull, the landing roll and the diagnostics) is the branch
  `backup/dev-before-0.8.8`, with its own version of this file.

| Change | Default | Tried in the headset |
|---|---|---|
| Grip strength for Index controllers (launcher) | 65%, as upstream | yes, 40%: "much better" |
| Web pull: the hand that takes your web hauls you up it | with BETTER CLIMBING | yes: subtle alone, liked with the trigger |
| Charged leap twice as high | always on | not on 0.8.8 |

**Grip strength (Index).** On Valve Index controllers the grip is a force
(`squeeze/force`), and a web took 65% of the full one. "Grip strength
(Index)" in the launcher's options (`grip_strength` in launcher.ini,
`--grip-strength`, 20 to 65) says how much it takes. The force is scaled once
where it is read (`gripSqueeze`, `XrRuntime::input`), so every other limit moves
with it: at 40% a web shoots at 40% and lets go at 21.5%, and walls, fists,
the shoulder buttons and the phone get lighter too. Other controllers are
never changed. Set by a call of its own (`SpidyGripStrength`), so upstream's
`XrConfig` keeps its version and size. Launcher only: no row in the headset,
and not in profiles.

**Web pull.** The old fork's two-hand pull (`b79cc46`), now what BETTER
CLIMBING does here: no row, key or protocol of its own, so upstream's
releases merge without it in the way. Take your web with the other hand too
and draw that hand down it: it winds the web in at 3 x the hand's speed past
0.5 m/s, no faster than the reel (16 m/s), 1.5 m of web at most a pull;
moving the hand back up starts the next. Where the pull winds in less (a slow
draw, or past its 1.5 m) upstream's hand-over-hand stroke goes on as it was;
the two never add up. From the ground it takes off as a stroke does.
`SwingConfig::twoHandPull` (on in `physicsConfig`), `haulGain`,
`haulDeadzone`, `haulLength`. Test: hanging at rest at 150% weight, a 0.37 m
draw at 2.25 m/s, then letting go, rises (stroke / pull) 0.92 / 3.11 m with
ELASTIC WEB off, 0.50 / 2.81 low, 0.31 / 2.28 medium, 0.15 / 1.69 high.

**Charged leap twice as high.** Hold A on the ground and let go: up at 12.7
to 21.2 m/s by the charge, sqrt(2) times upstream's 9 to 15, so twice the
height: about 8 to 23 m at WEIGHT 100%, 5 to 15 m at 150%. The push along the
stick is upstream's. RUNNING LEAP uses the same speeds. SPIDY RUN JUMP shared
the leap's lowest speed; it keeps upstream's 9 m/s (`SwingConfig::runJumpUp`).
No protocol or settings change.
