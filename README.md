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
on-the-fly gzip for text types, and `/healthz`. Vercel later = this same folder plus a
`vercel.json`; serverless api/ functions slot in beside it, never inside it.

Controls: click-in enables mouse view · click a world to frame it · drag = orbit · wheel = zoom ·
Esc = back · H = panel · `[` `]` speed · Space pause.

## Layout

| Path | Role |
|---|---|
| `index.html` | snapshot app code + embedded textures (self-contained outcome) |
| `manifest.json` | 15 texture pins: sha256, tier, source, license, pull url (P14 fetch verifies hashes) |
| `data/voyager2-traj-30d.json` | verified Voyager 2 trajectory (Horizons, cross-checked vs mission records) |
| `tools/regenerate.py` | rebuilds the four builds from the pass-2 master + patches (legacy path) |
| `tools/verify.py` | markers / donor hashes / `node --check` / cross-build identity |
| `tools/legacy/apply_patches.py` | provenance: the P1–P11 diff scripts |
| `CHANGELOG.md` | human-readable history index |

## Rebuild & verify

    SOLAR_ATTACHMENTS=/path/to/.unsloth_attachments python3 tools/regenerate.py
    SOLAR_OUT=/path/to/out python3 tools/verify.py

Defaults assume the original workspace layout; the env vars make the tools work from a fresh clone.

## Pull plan (P14 — first commit after the seed)

`manifest.json` pins every payload by sha256. Next step: `tools/fetch.py` downloads by url and
verifies hashes into `assets/`; a loader fetches textures per quality tier with a progress UI;
`?assets=embedded` keeps this self-contained file working. Outputs: hosted (index + assets/,
Vercel-ready) and offline single-file (this snapshot).

## History policy

The tree tip is the snapshot. History lives in `CHANGELOG.md` + git commits (one commit per
change, changelog entry beside it). Legacy patch scripts stay in `tools/legacy/` as provenance —
git diff, not anchor re-application, is the patch mechanism from here on.

## Credits

Planet textures © Solar System Scope, CC BY 4.0 · Earth: NASA Blue Marble NG (public domain) ·
Sky: ESO Milky Way panorama (ESO/S. Brunier), CC BY 4.0.
