# Solar System Cinematic — seed

Single-file Three.js cinematic solar system. This folder is the portable snapshot: final code
(post P1–P13), pinned texture manifest, tools, changelog. Everything with an upstream is declared
here for pulling; nothing has to be re-derived.

## Run

Open `index.html` — works from `file://`, no network needed. Or serve the folder:

    python3 server.py                 # http://127.0.0.1:8737
    python3 server.py --port 8080 --host 0.0.0.0

The server is stdlib-only and adds what `file://` cannot: ETag revalidation (304),
`Cache-Control` (no-cache for html/json, immutable for `/assets` and hashed names),
on-the-fly gzip for text types, and `/healthz`.

## Deploy

Live: **https://ns-solar-system.vercel.app** (pushes to `main` auto-deploy). The Vercel
build runs `tools/slim.py` (`vercel.json` → `buildCommand`, `outputDirectory: "."`):
it materialises `assets/` from the embedded `TEXB64` payloads (sha256-verified against
`manifest.json` pins) and blanks them in `index.html`, so the deployed HTML is ~735 KB
instead of ~15.5 MB and textures stream as individually cacheable artifacts. The
committed `index.html` stays the fat, self-contained snapshot — slimming happens only
in the build tree. Serverless api/ functions would slot in beside `tools/`, never inside it.

Controls: click-in enables mouse view · click a world to frame it · drag = orbit · wheel = zoom ·
Esc = back · H = panel · `[` `]` speed · Space pause.

First visit plays a themed texture loader ("arriving: Saturn…"), then a once-per-browser
opening cinematic: title card + Sun-to-system flythrough. Click or Esc skips; the Hero shot
dropdown replays it ("Intro flythrough").

Deep links and URL parameters:

- `?focus=<name>` — skip the intro and frame that world on arrival (planets, major moons,
  Sun; case-insensitive, e.g. `?focus=saturn`, `?focus=Moon`). Unknown names toast.
- `?quality=best|good|lite` — pin a quality tier (panel: Render → Quality).
- `?seed=<n|random>` — pick the procedural layout (planet phases, moons, belt, stars).
- `?start=earth` — open on the night-side Earth shot instead of the ISS cam.
- `?shot=<n>` — jump straight to a Hero shot (intro counts as seen).
- `?assets=embedded` — force the embedded texture payload (default: hosted over http).

Social preview: sharing the link renders a 1200×630 card (OpenGraph + Twitter
summary_large_image; image generated in-app, `og-image.png` at the repo root).

## Layout

| Path | Role |
|---|---|
| `index.html` | snapshot app code + embedded textures (self-contained outcome) |
| `vercel.json` | Vercel config: `slim.py` build command, cache headers, `outputDirectory: "."` |
| `manifest.json` | 15 texture pins: sha256, tier, source, license, pull url (P14 fetch verifies hashes) |
| `data/voyager2-traj-30d.json` | verified Voyager 2 trajectory (Horizons, cross-checked vs mission records) |
| `tools/regenerate.py` | rebuilds the four builds from the pass-2 master + patches (legacy path) |
| `tools/slim.py` | Vercel build step: materialise `assets/` from embedded payloads, slim `index.html` |
| `tools/verify.py` | markers / donor hashes / `node --check` / cross-build identity |
| `tools/quality-tier-test.js` | P35-P37 unit tests: capability probe + adaptive guard mirror |
| `tools/deeplink-test.js` | P39 unit tests: `?focus` matching + intro gate (names from source) |
| `tools/ogcard-test.js` | P39 system tests: OG/Twitter meta tags + og-image.png integrity |
| `og-image.png` | 1200×630 social preview card (og:image / twitter:image) |
| `tools/legacy/apply_patches.py` | provenance: the P1–P11 diff scripts |
| `CHANGELOG.md` | human-readable history index |

## Rebuild & verify

    SOLAR_ATTACHMENTS=/path/to/.unsloth_attachments python3 tools/regenerate.py
    SOLAR_OUT=/path/to/out python3 tools/verify.py

Defaults assume the original workspace layout; the env vars make the tools work from a fresh clone.

## Pull plan (P14 — implemented)

`manifest.json` pins every payload by sha256. `tools/fetch.py` materialises `assets/`
(gitignored — pulled, never packed): each entry's upstream url is downloaded with 429
backoff and sha256-verified against the pin; on drift or failure the embedded payload in
`index.html` is used instead, so the bytes written always match the pin. `index.html` then
loads textures in **hosted** mode by default over http (`assets/<file>`, individually
cacheable artifacts served `immutable`) and **embedded** mode for `file://` or
`?assets=embedded`; a missing asset falls back per-texture to the embedded payload, with a
LoadingManager progress overlay in hosted mode.

First run: 15/15 assets materialised (10,650,078 bytes = pinned total). All 10 upstream
urls resolve, but all 10 have drifted from their pins — the embedded payloads are the
re-encoded, visually verified ones — so pins win and drift is reported, not silently
accepted. Quality tiers are live (P35): a synchronous capability probe (pointer
type, core/memory counts, GPU name, max texture size, DPR) picks **Best / Good / Lite**
at startup, an adaptive guard steps a tier down after two consecutive sub-40 fps windows (5 s settle grace), and
`?quality=best|good|lite` pins a tier (panel: Render -> Quality).

## History policy

The tree tip is the snapshot. History lives in `CHANGELOG.md` + git commits (one commit per
change, changelog entry beside it). Legacy patch scripts stay in `tools/legacy/` as provenance —
git diff, not anchor re-application, is the patch mechanism from here on.

## Credits

Planet textures © Solar System Scope, CC BY 4.0 · Earth: NASA Blue Marble NG (public domain) ·
Sky: ESO Milky Way panorama (ESO/S. Brunier), CC BY 4.0.
