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
| Charged leap twice as high | always on | not on 0.8.8 |

**Charged leap twice as high.** Hold A on the ground and let go: up at 12.7
to 21.2 m/s by the charge, sqrt(2) times upstream's 9 to 15, so twice the
height: about 8 to 23 m at WEIGHT 100%, 5 to 15 m at 150%. The push along the
stick is upstream's. RUNNING LEAP uses the same speeds. SPIDY RUN JUMP shared
the leap's lowest speed; it keeps upstream's 9 m/s (`SwingConfig::runJumpUp`).
No protocol or settings change.
