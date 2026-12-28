# Changelog — solar-system cinematic

One entry per change. Git log is the patch mechanism; this file is its human-readable index.

## Post-seed

- P15 anamorphic flare cone spread + unified speed label. P15a: the flare pass now samples
  six taps per horizontal step with vertical half-thickness growing with distance
  (`uSpread`), so the streak reads as a soft cone instead of the hard-edged box that was
  the old "rectangular glow"; 192 taps/px, still cheap at 1920×1200. P15b: `#speedval`
  now goes through `fmtSpeed()` on both the slider and the keyboard path (previously raw
  slider value on `[`/`]` and `fmtRate` min/sec elsewhere); `fmtRate` deleted. Verified in
  browser: Sun-framed flare shows no box edges; `]`x3 reads "1.1 hrs/s", `[`x3 back to
  "1.0 hrs/s". All four builds regenerated; verify green; zip refreshed.
- P14 texture source loader: `tools/fetch.py` materialises `assets/` from the manifest
  (upstream url with 429 backoff, sha256-verified; embedded payload on drift/failure —
  written bytes always match the pin; `assets/` gitignored). `index.html` selects source:
  hosted `assets/` over http, embedded base64 for `file://` or `?assets=embedded`,
  per-texture embedded fallback if an asset is missing, LoadingManager progress overlay.
  First run: 15/15 assets (10,650,078 bytes = pinned total); all 10 upstream urls resolve
  but all 10 drift from their pins → pins win, drift reported. Browser-verified: hosted and
  embedded render identically (ISS cam); server serves all 15 assets 200, embedded mode
  requests only the HTML. Quality tiers deferred (single-resolution payloads only).
- Self-host path opened: zero-dependency `server.py` (ETag/304 revalidation, Cache-Control
  tiers, on-the-fly gzip, `/healthz`); README hosting section; serves the seed folder as web root.
- Unresolved list unchanged; P14 (fetch-by-url + manifest loader) now explicitly next after
  self-host stabilises.

## Seed snapshot — 2026-12-28
Single snapshot of the final code (post P1–P13): self-contained `index.html`, pinned texture
manifest, portable tools. Unresolved items listed at the bottom.

- P1 per-body trail timers (`b.trailAcc`) — trails no longer interleave between bodies
- P2 removed dead planetshine layer-1 lights
- P3 moon orbit planes parented to `tiltGroup` (Earth's Moon excepted) — equatorial-referenced
  inclinations ride the planet's tilt
- P4 Saturn flyby closest approach 7.2 → 10.4 (framing) + comment fix
- P5 `START_WITH_ISS` default; `?start=earth` for the night-side Earth opening
- P6 seeded PRNG, default seed 1977; `?seed=random` / `?seed=N` — reproducible trailer
- P7 recorder: 1920×1200, VP9/VP8 fallback, 30 Mbps
- P8 metering pass reuses the shadow map
- P9 texel-centre sampling
- P10 stale UI strings updated (title, panel header, hint)
- P11 regression hooks `SS.selftest()` / `SS.stepCheck()`
- P12 per-moon orbit guide circles on each moon's own plane; driven by the orbit-guides toggle
- P13 Earth cloud shell reparented `holder` → `tiltGroup`: the shell spun about the ecliptic pole
  while the surface and the shader's cloud shadow/glint mask (`uCloudUvOff`) live in the tilted
  frame — wrong belt latitude, diagonal slide against the ground shadow. The +14.4°/day zonal
  drift is intentional and stays.

Milestones:

- Four builds (master / alias / panel / lite) regenerated from the pass-2 master with identical
  application code; `tools/verify.py` checks markers, donor hashes, `node --check`, cross-build
  identity.
- Voyager 2 trajectory fetched from JPL Horizons and cross-checked against mission records
  (Jupiter 0.04%, Saturn 0.6%, Uranus 4.5%, Neptune timing to minutes); baked to
  `data/voyager2-traj-30d.json`.
- Recreate guide written, then superseded by this seed + changelog.
- Seed snapshot: single snapshot code, 15-entry sha256-pinned texture manifest, tools made
  path-portable (`SOLAR_ATTACHMENTS` / `SOLAR_OUT` env overrides).

Unresolved (owner's call, not in the snapshot):

- Sun glow reads rectangular → anamorphic flare cone-spread fix (recommended, unapplied)
- `#speedval` one-line fix to `fmtSpeed()`
- Startup default: ISS cam vs `?start=earth`
- Spec §12.12: serving model, default quality, procedural preview, `?assets=embedded` longevity,
  fallback fidelity
- Voyager scope: aligned vs honest mode, chase cam, 2100 extension, Voyager 1, trailer beat
- P14: texture fetch-by-url + manifest loader (first commit after the seed)
