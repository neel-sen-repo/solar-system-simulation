# Changelog — solar-system cinematic

One entry per change. Git log is the patch mechanism; this file is its human-readable index.

## Post-seed

- P49 Exposure default gain 1.2 → 1.0 (Neel: "exposure is too bright now"). With
  auto-exp OFF by default (P47) the adapt locks e=1.0, so uGain is now a uniform
  multiplier: 1.2 fed the lift shoulder and raised the space black floor from ~0 to
  ~41/255 (measured: frame mean 64.1 → 25.0, p5 40.8 → 1.0, 65% of pixels near-black
  at 1.0). 1.2 was compensation for the pre-P46 iris darkening, which no longer
  applies; e=1.0 is the deadpan-zone approved look. Slider `value=` and `uGain`
  uniform kept in sync. Tests 112/112.
- P48 Mercury enhanced-color evaluation — NOT shipped. Tested the USGS MESSENGER MDIS
  enhanced-color global mosaic (665 nm, public domain) in two variants — pure, and a
  hybrid modulated by the old SSO texture's local contrast (`mult = clip(1 + 0.8·(L/
  blur(L,50) − 1), 0, 2)`) — against the existing SSO grey-brown map. In-render scoring
  favoured the enhanced variants (7/10 pure, 5/10 hybrid) because the default framing is
  front-lit and the relief source is flat albedo; **Neel chose to keep the old SSO texture
  (2027-01-01)**. No asset change ships; ASSET_TAG stays 36, manifest unchanged.
  Sources/processing documented in TEXTURES.md. Tests 112/112.
- P47 auto-exposure OFF by default; hero-shot intro on every load. (1) Auto
  exposure started ON (checkbox `checked`, `exposureLockUser=false`), and
  toggling it mid-animation could latch the exposure too bright before the lock
  settled; the checkbox now starts unchecked and `exposureLockUser` starts
  `true`, so the UI and the lock state agree on frame 1 — opt-in stays
  available. (2) The hero-shot intro flythrough only played on a first visit
  (the `ss_intro_seen` localStorage gate), so repeat visitors — including the
  developer — landed straight on the ISS cam and reported the hero shot "not
  starting"; `introSeen()` is dropped from `window.__introDone`, so the intro
  now plays on EVERY load, with `?shot=`/`?focus=` deeplinks still skipping it.
  Tests 112/112.
- P46 auto-exposure peak-luminance gate. Auto-exposure was constricting
  (`e→0.25`, ~8.5× darker) on every default object view, not just when the Sun
  was in frame: the `closeAmt` term fired on any moderately-bright small source —
  a planet's lit crescent or an off-frame glow pushed `SHf` into the
  0.0016–0.25 band, so the iris closed on ordinary planet views. The metering
  chain now carries a true peak-luminance metric — `mx`, the max pixel luminance
  in the 8×32 proxy, reduced through `meterReduceMat`→`meterFinalMat` into
  `meterC.b` — and `closeAmt` is gated by `smoothstep(0.88, 0.99, mx)`, so
  constriction requires a genuinely blazing source. Verified in-scene: default
  views now converge to `e=1.0` (was 0.25) with `mx≈0.76` (planet rim), while a
  Sun in frame still constricts (`mx=1.0`). Tests 112/112.
- P45 user exposure (brightness) control. New `Exposure` slider (id `fxExp`,
  range 0.4–2.5, step 0.05) in the Advanced → Film FX section between Auto
  exposure and Milky Way. It drives a new `uGain` uniform on the exposure pass,
  multiplying the adapted value (`e * uGain`) so the existing dim / lift /
  soft-shoulder logic brightens or darkens the whole frame — and it still works
  when auto-exposure is locked by the user. Default set to 1.2: the resting view
  read too dark, and ~1.2 is a brighter-but-natural sweet spot (planet colour and
  highlight integrity hold; beyond ~1.5 the lift path raises the space blacks to
  grey). `tools/panel-test.js` whitelist updated. Tests 112/112.
- P44 embedded-payload fallback removed. With `assets/` committed and served by
  Vercel from the same pinned origin, the P32-33 embedded base64 fallback could
  never fire on the slim master (empty payloads), so it is gone: the `TEXB64`
  block, `ASSETS_MODE`, `HAS_B64`, `texBlobUrl`, the per-texture embedded fallback
  and the `?assets=embedded` mode are deleted, and `tex()` is a pure hosted load
  (`assets/<file>`, `?v=` tag on http only). `tools/slim.py` and `tools/embed.py`
  are removed and the Vercel `buildCommand` is dropped — the committed slim master
  needs no build step. `tools/fetch.py` re-materialises `assets/` from upstream,
  pin-verified, with the embedded fallback now optional. Tests 111/111.
- P43 repo convention switch: the committed `index.html` is now the slim master —
  zero embedded textures (~0.8 MB); `assets/` (23 sha256-pinned files, ~14 MB) is
  committed alongside it, and both http:// and file:// load textures by relative
  path (the `?v=` cache tag applies on http only). `ASSETS_MODE` no longer
  special-cases `file:`; embedded blob mode survives only via `?assets=embedded`
  on a fat copy, and `tex()` degrades to relative paths when payloads are empty.
  New `tools/embed.py` regenerates the fat single-file variant on demand (inverse
  of `slim.py`, pin-verified); `slim.py` stays the Vercel build step and is now a
  no-op on the slim master. `.gitignore` no longer ignores `assets/`; the fat
  master's ~15-19 MB blobs stop accumulating per texture commit (.git was 131 MB).
- P42 moon texture set completion + albedo corrections. Titan, Phobos and Deimos move
  from flat solid colors to color maps: Titan from the USGS Cassini ISS Titan global
  mosaic 4 km (938 nm methane-band albedo) colorized with an orange haze and seam-
  blended; Phobos/Deimos from the NASA 3D Resources Viking-derived global mosaics,
  darkened + desaturated to true low albedo. Io is darkened to Sun+Jupiter-reflected
  light levels; Triton is darkened with its un-imaged north blended into shadow. All
  five then receive a gradual edge-blending pass so no light/dark zone has a sharp
  edge: cosine-feathered mosaic seams and 0°/360° meridian wraps, feathered polar
  edges, and Triton's void-to-terrain boundary faded along a heavily smoothed
  boundary curve (wide smoothstep band + blurred alpha). All
  2048×1024 equirectangular JPGs embedded in `TEXB64`, sha256-pinned in `manifest.json`
  (23 pins) and wired via `map:`; ASSET_TAG 34→36. `tools/slim.py` verifies all 23
  pins; deeplink / panel / quality-tier / ogcard suites pass (27/46/21/17). See
  `TEXTURES.md` for sources + processing. Note: the darkened bodies read genuinely dim
  at locked exposure (that is true albedo) — the auto-exposure iris lifts them in
  normal viewing.
- P41 moon color textures: Io, Europa, Ganymede, Callisto and Triton move from flat solid
  colors to rich equirectangular color maps. Sources are the USGS global mosaics (Io
  Galileo/Voyager SSI color-merged 1 km, Europa Voyager–Galileo 500 m, Ganymede
  Voyager–Galileo color 1.4 km, Callisto Galileo/Voyager 1 km, Triton Voyager-2 600 m);
  the mono / partial-coverage tifs were processed for exposure and color (Europa and
  Callisto colorized from luminance, Ganymede and Triton contrast-boosted, Io
  saturation-lifted) into 2048×1024 JPGs, embedded in `TEXB64`, sha256-pinned in
  `manifest.json` and wired via `map:`; ASSET_TAG 32→34. `tools/slim.py` verifies all 20
  pins; deeplink / panel / quality-tier suites pass (27/46/21). See `TEXTURES.md` for
  sources + processing. Note: rendered brightness also depends on the auto-exposure iris
  (`autoExp`) — uncheck it to lock exposure at 1.0 and judge true albedo.
- P40 panel declutter (UX): the control panel drops from ~21 controls to ~10 basic rows.
  Pause/Trails/Guides/Labels become a compact icon-toggle row (glyph + tooltip; the
  checkboxes keep their ids so all wiring is untouched, and Space now dispatches change
  so the pause icon stays in sync). Sun band, Hero shot, the Film FX sliders/toggles and
  the Quality selector move into a collapsed `<details id="advanced">` — hidden, not
  removed, so the adaptive guard's flare-off, deep links and future presets keep working.
  "ISS cam (live position)" renamed "Follow ISS (live feed)". Test: `tools/panel-test.js`
  (46 structural assertions).
- P39 deep links + OG/social cards. `?focus=<name>` (planets, major moons, Sun,
  case-insensitive) skips the intro and frames that world on arrival through the existing
  focus select; an unknown name toasts instead of failing silently. The intro gate now
  treats any `?focus` like `?shot` (intro done). Full URL-parameter documentation added
  to the README. Social preview: meta description + OpenGraph (type/title/description/
  url/image 1200x630 + declared dimensions) + Twitter summary_large_image tags, and a
  generated `og-image.png` (Saturn close-up with cinematic title lockup) served from the
  repo root. Tests: `tools/deeplink-test.js` (27 unit assertions; planet/moon names are
  extracted from the real PLANETS and findMoon lists so the mirror cannot drift) and
  `tools/ogcard-test.js` (17 system assertions over HTTP: every meta tag + PNG magic,
  1200x630 dimensions, size cap).
- P38 texture-aniso hygiene (reviewer follow-up): textures now carry the tier's
  anisotropy from birth (`tex()` reads `QUALITY[TIER0].aniso` instead of a hard-coded
  16 — hosted builds load images async, after the init sweep), and the tier sweep only
  forces `needsUpdate` on maps whose image is actually loaded (not-yet-loaded textures
  pick up anisotropy at first upload; the flag was churn).
- P37 review-fix batch for the quality tiers (two-agent code review of P35/P36).
  (1) `applyQuality` now drives the composer as well: `composer.setPixelRatio(pr)` +
  `composer.setSize(...)` — EffectComposer snapshots `_pixelRatio` at construction, so
  before this the post chain kept rendering at the FIRST tier's ratio after any tier
  change (soft/stretched output on high-DPR screens; the resize handler kept the stale
  ratio forever). (2) Recorder: the adaptive guard pauses while capturing
  (`recordingActive`), and `rec.onstop` restores the ACTIVE tier's pixel ratio instead
  of a hardcoded 2. (3) Probe: the `cores <= 4` lite rule is gated on coarse pointer —
  a 4-thread desktop lands on Good, not Lite; the probe's WebGL context is released
  (`WEBGL_lose_context`) after reading params. (4) Anisotropy sweep handles array
  materials, covers roughness/metalness/ao maps, and only re-uploads textures whose
  anisotropy actually changes (no needless 2K re-upload hitch on same-tier re-apply).
  (5) Guard dead-end made explicit: once Lite + flare-off are both spent, `fpsSteps`
  caps at 3 instead of re-evaluating every window. Unit mirror updated and moved to
  `tools/quality-tier-test.js` (21/21 pass).
- P36 guard hysteresis + neutral probe defaults (fixes P35 tier drift). Desktop
  sessions silently dropped below Best two ways: (1) a single 3 s window containing
  post-intro jank (shader compiles, exposure settling, GC) could step a tier down -
  the guard now waits a 5 s grace after intro/tab-resume and requires TWO consecutive
  sub-40 fps windows before shedding (a good window resets the streak); (2) browsers
  without `navigator.deviceMemory`/`hardwareConcurrency` (Firefox, Safari) defaulted
  to 4 GB / 4 cores, demoting every desktop to Good - unknowns now default to a
  neutral 8. The Quality select tooltip shows the ACTIVE tier ("Quality: Good
  (probed HIGH) - ..."), not just the probe verdict. A/B-rendered the pre-P35 and
  P35-Best sun close-ups to confirm the Best tier is pixel-faithful to P34.
- P35 capability probe + quality tiers (Best / Good / Lite). Mobile was jittery because
  fill-rate, not assets: a phone at DPR 3 was rendering ~9x the pixels of DPR 1 through
  8x MSAA, 2048 shadows, full starfield and the anamorphic flare. A synchronous probe
  (pointer:coarse + viewport, `WEBGL_debug_renderer_info` GPU name, hardwareConcurrency,
  deviceMemory, MAX_TEXTURE_SIZE, DPR) now picks a tier before the renderer is built:
  **Best** (DPR<=2, 8x MSAA, 2048 shadows, 100% stars, aniso 16), **Good** (DPR<=1.5,
  4x MSAA, 1024, 70%, aniso 8), **Lite** (DPR 1, no MSAA, 512, 45%, aniso 4). An
  adaptive guard in `animate()` measures FPS in 3 s windows and, in auto mode only,
  sheds one tier at a time (high->mid->lite, then the flare pass) while measured FPS
  stays under 40 - windows reset on tab-hide and re-arm when the user changes the
  panel's new Render -> Quality select (`?quality=best|good|lite` pins a tier). The
  select's tooltip reports the probe verdict (GPU / cores / DPR / memory). Star layers
  register in `STAR_LAYERS` so tiers thin them via `setDrawRange`; composer MSAA and
  shadow maps are re-initialised live on tier change. The deferred `?quality=` noted
  in the P14-era README is now implemented.
- P34 themed loader + first-visit opening cinematic. The texture loader is now part of
  the show: radial-space backdrop, letterspaced SOLAR SYSTEM title, a 2px progress bar
  and a status line naming each world as its texture lands ("arriving: Saturn"), fading
  out on completion instead of snapping. On the **first visit per browser**
  (`localStorage ss_intro_seen`, try/catch for `file://`), once textures are ready a new
  `heroShotIntro` flythrough auto-flies — Sun close-up, pull-back past the inner system,
  settle into the wide system view (18 s, letterboxed, timeScale 0.7) — under a title
  card ("SOLAR SYSTEM · a cinematic tour of our neighbourhood · click or Esc to skip")
  that fades itself at 55% progress. Skip/end (click, Esc, natural) all funnel through
  `endHeroShot`'s `wasIntro` hook → `finishIntro`: card hidden, flag set, letterbox off,
  `controls.target` reset to the system centre for a seamless free-camera hand-off, and
  the coach toast deferred until after the cinematic. The intro is replayable from the
  Hero shot dropdown ("Intro flythrough - replay"); `?shot=N` deep-links and returning
  visitors bypass it; embedded mode (`?assets=embedded`, `file://`) hides the loader
  synchronously, so the gate fires from a post-setup check instead. Verified in browser:
  first visit (loader → card → flythrough), skip/end hand-off, return visit (straight to
  ISS cam), dropdown replay, `?shot=` suppression, embedded mode; all 11 script blocks
  pass `node --check`.
- P33 slim deploy build: `tools/slim.py` (the Vercel `buildCommand`) materialises `assets/`
  from the embedded `TEXB64` payloads — sha256-verified against the manifest pins, the
  embedded bytes being the pinned bytes — then blanks each payload in `index.html` so
  hosted mode streams `assets/<file>?v=<tag>` instead of shipping ~14 MB of base64 in the
  HTML. Deployed `index.html`: 15,564,067 → 751,787 bytes (−95%); 15/15 assets, 11,106,369
  bytes, all pin-matched. Idempotent (cached entries skipped; already-slimmed entries
  verified against their asset file). `--keep` materialises assets without stripping.
  The repo snapshot stays self-contained: the committed fat `index.html` still works from
  `file://`; slimming happens only in the build tree. Browser-verified locally over
  `server.py`: LoadingManager reaches 100%, all 15 textures load hosted (0 fallbacks),
  scene renders identically.
- P16 hero shots: shot-list data flown on demand. `HERO_SHOTS` = `{label, dur, timeScale,
  letterbox, guides, fn(e,pos,tgt)}` with smoothstep-eased progress; `fn` writes world-space
  camera pos/target every frame so shots track moving bodies. First bundle: daybreak skim
  (Earth night-side low pass rising over the limb into sunrise), ring-plane skim (Saturn,
  sun-side travel in the ring plane so the rings stay backlit), grand pull-back (Earth to
  whole-system ease-out). Delivery: panel dropdown + keys 1/2/3; drag or Esc cancels and
  restores focus/guides/letterbox; chip reads "Hero · <label>"; letterbox bars are CSS
  (#lbTop/#lbBot). P14 moved into the regeneration pipeline, so verify now also checks
  **seed parity**: the regenerated master's app code equals seed/index.html byte-for-byte.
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

## P17 - Sun bloom anchor + tightened pull-back (2026-12-28)
- P17a: expose the Sun glow sprite as `sun.userData.glow`.
- P17b: glow scale = clamp(camera->sun distance * 0.09, 26, 320); wide/pull-back shots keep a luminous anchor, close views unchanged (clamp at 26).
- Shot 2 (Grand pull-back) settle distance 4200/2300 -> 2400/1250 so the system fills the frame.
- Review tooling: `?shot=N&t=x` deep-links a hero shot; `shots-preview.html` = texture-stripped (<1 MB) hosted-asset preview; `server.py` sends Access-Control-Allow-Origin: *.

## P18 - Sun-relative flyby sweep (2026-12-28)
- flybyShot gains a `sunRel` flag: the azimuth sweeps around the planet->sun line, so a
  flyby always shows the lit hemisphere. World-fixed angles left Jupiter and Uranus on
  their night sides with the sun in frame (auto-exposure closed to 0.25 -> black disc).
- Jupiter a0 0.8 -> -0.7 (sun-relative); Uranus 0.2 -> -0.6 (sun-relative).
- Saturn and Neptune keep world-fixed sweeps (they read correctly in the recording).

## P19 - Per-body diffuse shade (2026-12-28)
- Planet materials gain `color: new THREE.Color().setScalar(d.shade ?? 1)`; gotcha:
  Color(number) is HEX, so a scalar shade must go through setScalar.
- Uranus shade 0.62 tames the pale-albedo blowout (white core) at flyby range.

## P20 - Recorder save-link + label-flash fix (2026-12-28)
- P20a: after a take, a visible "Download trailer (.webm)" link is left in the panel -
  the programmatic download alone gets swallowed by some webviews/panels.
- P20b/c/d: label scaling moved AFTER the camera update (and onto world positions).
  Before, a shot cut drew the incoming shot's label at the previous camera's distance
  for one frame - the "flash of large labels" on every transition.

## P22 - FXAA final pass + Jupiter tessellation (2026-12-28)
- FXAA added last in the composer chain: MSAA on the targets only smooths geometry
  edges; the 4K planet textures alias along their own high-contrast band boundaries
  (the sawtooth bands on Jupiter in the trailer). Resolution uniform tracks the
  drawing buffer every frame, so the recorder's 1920x1200 path is covered too.
- Jupiter sphere segments 96 -> 160 (with Earth) for close-orbit silhouette quality.

## P23 - Supersampled recorder (2026-12-29)
- The sawtooth returned *in the take* because the recorder forced pixelRatio 1
  while the live view runs at devicePixelRatio 2 (supersampled). Recording now
  renders at 2x (3840x2400 canvas), captureStream(30), 60 Mbps - same pixel rate
  as the old 1080p60 take; players downscale, which smooths texture edges.
- FXAA (P22) and MSAA stay in the chain underneath.

## P24 - Bounded Jupiter differential shear (2026-12-29)
- Root cause of the sawtooth bands (live AND in takes): the shader's cumulative
  drift `uTime * 0.0035 * sin(v*28)` made d(uv)/d(pixel) grow without bound, so
  the mip/aniso derivative spike shredded the bands the longer the page ran -
  clean on a fresh reload, sawtooth minutes into a trailer.
- Now two slow bounded octaves (amplitude 0.010/0.004, periods ~3.5/6 min) keep
  the band churn at a constant ~0.6 texel/pixel derivative forever.

## P25 - Jupiter shear at low frequency (2026-12-29)
- P24's bounded octaves still sheared too fast in v (sin(v*28), sin(v*63)):
  ~1.5 texel/pixel in the shear direction, which anisotropic filtering turned
  into fibrous horizontal striations along the belt edges (visible at
  minification, i.e. every normal view of Jupiter).
- Now one slow octave (period ~7 latitudes, ~0.1 texel/pixel): gentle churn
  remains, the marble texture reads clean. Verified against a rigid (drift=0)
  recompile: identical cleanliness, churn preserved.

## P26 - Panel focus fills 75% of frame (2026-12-29)
- Selecting a body from the Focus dropdown framed it at 50% of screen height
  (FOCUS_FILL 0.5, identical in every historical build). Raised to 0.75 as a
  named constant so panel picks read closer to the big-setpiece framing.
- Note: the dashed line across the disc + line past the limb in the reference
  image are moon orbit guides + orbit trail; guides are off by default, so that
  exact composition needs the Orbit-guides toggle on.

## P27 - Seamless Jupiter texture (2026-12-29)
- The hairline vertical seam across the bands was the sphere's u=0/1 wrap: the
  JPEG's left/right edges do not meet. Mirror-blended the 192-column edge bands
  (new[x] = (col[x] + col[W-1-x]) / 2) so the wrap is exactly C0-continuous.
- Asset re-encoded q90 4:4:4; manifest pin (bytes/sha256) refreshed; embedded
  TEXB64 payload replaced in seed and forced into all four builds by the
  regenerate pipeline (donor blocks overridden); verify compares spans with the
  same override applied.

## P28 - Asset cache-bust tag (2026-12-29)
- The server marks /assets/ immutable for a year, so browsers never revalidated
  2k_jupiter.jpg: windows opened before P27 kept the seamed texture while the
  pipeline was already correct. Hosted asset URLs now carry ?v=ASSET_TAG; bump
  the tag on any texture change to invalidate every client at once.

## P29 - Correct-axis seamless blend (2026-12-29)
- P27's numpy mirror flipped the wrong axis on an (H,W,3) array (a[::-1] =
  latitude), so the wrap columns were never blended and the seam survived.
- Redone from the pristine original decoded out of the master attachment:
  a[:, ::-1] longitude mirror, 192-column edge bands, q90 4:4:4. ASSET_TAG
  bumped to 29 so every client re-fetches the fixed texture.

## P30 - Cosine-ramp seamless wrap (2026-12-29)
- P29's constant 50/50 mix kept C0 at the wrap but creased at the band edge
  (derivative kink) - a faint hairline still read as a seam.
- Now: 512-column cosine ramp (zero slope at the wrap, zero slope at the band
  end), left band blended then mirrored onto the right for exact C0 + smooth
  derivative. ASSET_TAG 30.

## P31 - Narrow mirror zone (2026-12-29)
- P30's B=512 mirror zone (12.5% of circumference) made the wrap read as a
  mirrored pair of vortices - wrong, the texture should look unmirrored.
- The mirror is only a device for exact C0+C1 at the wrap; shrunk to B=96
  (~2% of circumference, a few pixels on disc). Wrap stays derivative-
  continuous; everything else is pristine original. ASSET_TAG 31.

## P32 - Jupiter path simplified (2026-12-29)
- Texture: instead of blending/mirroring a seam zone, rotate the columns so the
  wrap lands on the smoothest column pair in the image (seam shift s=4089,
  junction cost 0.67 vs 2.1 at the original wrap) plus a 16-column cosine
  feather. No mirror zone, no wide cross-fade, no ghost stripe.
- Shader: rigid sampling. The differential-shear warp (P24/P25) was another
  artifact source (sheared UV derivative); mesh rotation carries the motion.
- Net: seven artifact-chasing layers collapsed to one roll + one feather +
  a plain texture2D. ASSET_TAG 32.
