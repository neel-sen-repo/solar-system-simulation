# Texture inventory & upgrade plan

Current texture set, the latest/best color source per object (with dates), and the
upgrade priority. Research date: 2027-01-01. This file is the reference for the
texture-upgrade passes.

## Status after the 2027-01-01 moon passes
- **8 moons textured** — pass 1: Io, Europa, Ganymede, Callisto, Triton (USGS global
  mosaics); pass 2: Titan, Phobos, Deimos; plus albedo corrections to Io and Triton.
  All processed to 2048×1024 equirectangular JPGs, committed in `assets/` and pinned in
  `manifest.json` (sha256, 23 pins) and wired via `map:` in the body entries.
  `ASSET_TAG` now 36.
- Remaining flat-color bodies: **the Moon** and the flat **Uranus / Neptune** (planets).

## Why the render can still look dull
- **The Moon renders as a flat solid color** (no texture); Titan/Phobos/Deimos are now
  textured, but Phobos/Deimos are intentionally dark (true low albedo).
- **Uranus (21 KB) and Neptune (38 KB)** Solar-System-Scope textures are nearly flat —
  almost no banding or detail.
- SSO's stylized look is tuned for game art; the MESSENGER / Cassini / Juno / LRO
  products below are *scientifically* color-enhanced and considerably richer.
- Earth is already Blue Marble NG (not the dull one); the Sun is shader-driven from a
  luminance map + AIA band uniforms (not a photographic texture target).
- **Rendered brightness also depends on the app's auto-exposure iris** (the *Auto exp*
  toggle, `autoExp`). Framed against dark space the iris can under-expose a target, so a
  rich texture can still read dark on screen. Unchecking *Auto exp* locks exposure at 1.0
  and shows true albedo — use that when judging texture quality.

## Current textures (committed in `assets/`; the slim index.html loads them by relative path)
| File | Source | Used for |
|---|---|---|
| `2k_sun.jpg` | Solar System Scope | Sun shader luminance map (AIA 171/304 bands) |
| `2k_mercury.jpg` | Solar System Scope | Mercury (grey-brown) — enhanced-color variants evaluated 2027-01-01, not adopted (see below) |
| `2k_venus_atmosphere.jpg` | Solar System Scope | Venus |
| `2k_earth_daymap.jpg` | NASA Blue Marble NG | Earth day side |
| `2k_earth_clouds.jpg` | Solar System Scope | Earth cloud layer |
| `earth_night_1k.jpg`, `earth_spec_1k.jpg` | NASA | Earth night lights / specular |
| `2k_moon.jpg` | Solar System Scope | Moon |
| `2k_mars.jpg` | Solar System Scope | Mars |
| `2k_jupiter.jpg` | Solar System Scope | Jupiter |
| `2k_saturn.jpg`, `2k_saturn_ring_alpha.png` | Solar System Scope | Saturn + rings |
| `2k_uranus.jpg`, `2k_neptune.jpg` | Solar System Scope | Ice giants (flat) |
| `2k_io.jpg`, `2k_europa.jpg`, `2k_ganymede.jpg`, `2k_callisto.jpg`, `2k_triton.jpg` | USGS global mosaics (processed — see below) | Io / Europa / Ganymede / Callisto / Triton — **rich color maps (2027-01-01; Io/Triton darkened to true albedo)** |
| `2k_titan.jpg` | USGS Cassini ISS Titan global mosaic 4 km (938 nm) | Titan — orange-haze colorized (2027-01-01) |
| `2k_phobos.jpg`, `2k_deimos.jpg` | NASA 3D Resources Viking-derived mosaics | Phobos / Deimos — darkened to true low albedo (2027-01-01) |
| `milkyway_eso.jpg` | ESO Milky Way panorama | Sky background |

## Moon texture pass (2027-01-01) — sources & processing
The USGS `.tif` mosaics are raw, partly mono, or partial-coverage. Each was processed
into a rich, well-exposed 2048×1024 equirectangular JPG before embedding:

| Moon | USGS source | Processing applied |
|---|---|---|
| Io | Io Galileo/Voyager SSI color-merged global mosaic 1 km | autocontrast + saturation (vivid sulfur yellows/oranges) |
| Europa | Europa Voyager–Galileo global mosaic 500 m (mono) | mono → ivory colorize + lineae contrast |
| Ganymede | Ganymede Voyager–Galileo color mosaic 1.4 km | autocontrast + saturation |
| Callisto | Callisto Galileo/Voyager global mosaic 1 km (mono) | mono → warm-grey colorize + brightness lift |
| Triton | Triton Voyager 2 global color mosaic 600 m (partial coverage) | gentle highlight compression (Voyager-2 sunlit-only source) |

**Rendered check (exposure locked 1.0, sun-aligned):** Io and Callisto read rich and
detailed; Europa and Ganymede read muted-but-detailed (their real albedo is low-contrast);
Triton reads bright (its nitrogen-ice surface is genuinely high-albedo — a highlight-
compression follow-up is possible). With *Auto exp* on, the iris can darken Europa /
Ganymede against space; that is the exposure system, not the texture.

## Moon texture pass 2 (2027-01-01) — Titan, Phobos, Deimos + albedo corrections
| Moon | Source | Processing applied |
|---|---|---|
| Titan | USGS Cassini ISS Titan global mosaic 4 km (938 nm methane-band albedo) | colorized orange haze + seam-blended |
| Phobos | NASA 3D Resources Phobos Viking-derived global mosaic | darkened + desaturated to true low albedo |
| Deimos | NASA 3D Resources Deimos Viking-derived global mosaic | darkened + desaturated to true low albedo |
| Io | reprocess of the pass-1 texture | darkened to Sun+Jupiter-reflected light levels |
| Triton | reprocess of the pass-1 texture | darkened; un-imaged north blended into shadow |

Gradual edge blending (2027-01-02): all five pass-2 textures then received a seam-
feathering pass so no light/dark zone has a sharp edge — cosine-window feathering of
mosaic seams and 0°/360° meridian wraps, feathered polar edges, and Triton's un-imaged
north now fades along a heavily smoothed boundary curve (wide smoothstep band + blurred
alpha) instead of a flat cutoff. Verified by row/column luminance profiling and visual
review: void-to-terrain and seam hardness dropped to ~2/10.

Note: Phobos/Deimos/Io/Triton are intentionally dim at locked exposure — that is their
true albedo; the auto-exposure iris lifts them in normal viewing.

## Mercury enhanced-color evaluation (2027-01-01) — evaluated, NOT adopted
Tested the USGS Astrogeology NASA MESSENGER MDIS enhanced-color global mosaic
(`Mercury_MESSENGER_MDIS_Basemap_EnhancedColor_Mosaic_Global_665m.tif`, 23040×11520
8-bit RGB equirectangular, −180..180/−90..90, 796 MB, public domain) in two variants:
- **Pure:** RGB convert → LANCZOS downscale to 4096×2048 (matching the old asset tier),
  JPEG q95. Orange/tan = smooth volcanic plains (Caloris lavas); blue/teal = excavated
  low-reflectance material; bright spots = fresh ejecta.
- **Hybrid:** the colour mosaic modulated by the previous SSO texture's local contrast
  (used as a grayscale source): `mult = clip(1 + 0.8·(L/GaussianBlur(L,50) − 1), 0, 2)`,
  `out = colour × mult`, JPEG q92.

**Outcome:** in-render scoring favoured the enhanced variants (7/10 pure, 5/10 hybrid) —
the SSO relief source is flat albedo (~3/10 relief, no baked shadowing) and the default
framing is front-lit (sun behind the body), so relief modulation reads mainly under
side-lighting; at s=0.8 ray craters blow to white blotches. **Neel chose to keep the old
SSO grey-brown texture (2027-01-01)** — nothing shipped; ASSET_TAG stays 36, manifest
unchanged. Revisit only if BepiColombo MPO colour data lands or the framing changes.

## Tally — latest & best color per object

### Planets + Sun
| Object | Current | Latest & best color available | Last update |
|---|---|---|---|
| Sun | SSO `2k_sun.jpg` → shader luminance map | SDO AIA/HMI live UV + continuum | **Live — updated daily** (Dec 2026) |
| Mercury | SSO `2k_mercury.jpg` (enhanced-color evaluated + rejected 2027-01-01) | MESSENGER color global base map (PDS full-res); **BepiColombo MPO color mapping in orbit** | 2013-03-08 full-res; **BepiColombo MOI 2026-11-21, ongoing** |
| Venus | SSO `2k_venus_atmosphere.jpg` | MESSENGER flyby natural-color composite; Venus Express VIRTIS; Akatsuki UV | 2007–2010; Akatsuki ongoing |
| Earth | Blue Marble NG daymap + clouds + night + spec | Blue Marble Next Generation monthly (2004, 500 m/px) | 2004 imagery; dataset page updated Dec 2025 |
| Mars | SSO `2k_mars.jpg` | MRO CTX global mosaic V01 (5 m/px, Murray Lab) + MARCI daily color | CTX V01 **2023**; MARCI ongoing (2025–26) |
| Jupiter | SSO `2k_jupiter.jpg` | JunoCam RGB enhanced color (citizen-processed, CC BY) + Eichstädt global composites | PJ69 **2025-01-28**, PJ73 **2025-06-08**; ongoing |
| Saturn | SSO `2k_saturn.jpg` + ring alpha | Cassini farewell natural-color mosaic (42 RGB WAC) + Grand Finale ring color | **2017-09-13** imagery |
| Uranus | SSO `2k_uranus.jpg` (flat) | Voyager 2 true color; HST WFC3/ACS composite | Voyager 1986; HST released Feb 2020 |
| Neptune | SSO `2k_neptune.jpg` (flat) | Voyager 2; HST 2018 storm composite | Voyager 1989; HST Feb 2020 |

### Moons (8 textured 2027-01-01; Moon still solid)
| Moon | Status | Latest & best color | Last update |
|---|---|---|---|
| Moon | ⬜ solid | LRO LROC WAC Hapke color mosaic — new version (EXR/TIFF, better dynamic range + polar detail) | **Dec 2025** (2019 original 2k also available) |
| Io | ✅ textured, darkened to true albedo | USGS Io Galileo SSI color-merged global mosaic 1km | ~2009 (imagery 1996–2000) |
| Europa | ✅ textured | USGS Europa Voyager–Galileo global mosaic 500m + natural color | 2010 (imagery 1996–2000) |
| Ganymede | ✅ textured | USGS Ganymede Voyager–Galileo color mosaic 1.4km + controlled color photomosaic | ~2009–2010 (2002 photomosaic) |
| Callisto | ✅ textured | USGS Callisto Galileo/Voyager global mosaic 1km | ~2009 (imagery 1996–2000) |
| Titan | ✅ textured | USGS Cassini ISS global mosaic 4 km (938 nm methane band), orange-haze colorized | 2027-01-01 pass |
| Triton | ✅ textured, darkened (north shadow-blended) | USGS Triton Voyager 2 global color mosaic 600m ("best-ever") | USGS 2014-08-21 (imagery 1989) |
| Phobos/Deimos | ✅ textured, darkened to true low albedo | NASA 3D Resources Viking-derived global mosaics | 2027-01-01 pass |

## Upgrade priority (remaining)
1. ~~**8 moons → color textures**~~ — **8 DONE 2027-01-01** (Io/Europa/Ganymede/Callisto/
   Triton + Titan/Phobos/Deimos; Io/Triton darkened to true albedo). Remaining moon:
   Moon (LRO Dec 2025 map is ready to map).
2. Replace flat **Uranus/Neptune** with Voyager/HST color.
3. ~~**Mercury** → MESSENGER color base map~~ — **CLOSED 2027-01-01**: enhanced-color
   variants evaluated, Neel chose to keep the SSO texture. Revisit when BepiColombo MPO
   colour data lands.
4. **Jupiter/Saturn** → JunoCam 2025 / Cassini 2017 composites.
5. **Moon** → LRO Dec 2025 color map.

## Notes
- **Licenses:** NASA/USGS mostly public domain; Solar System Scope CC BY 4.0; JunoCam
  citizen processing CC BY; **BepiColombo is CC BY-SA 3.0 IGO** (share-alike).
- **Worth watching:** BepiColombo's MPO entered Mercury orbit **2026-11-21**; its
  visible+IR color mapping is underway, so fresher Mercury color will land through 2027.
- **Equirectangular readiness:** USGS global mosaics, Blue Marble NG, the LRO CGI-kit
  Moon map, and the Cassini farewell mosaic map cleanly onto spheres; JunoCam/JWST/HST
  single views and HiRISE moons need compositing/reprojection first.
- **phys.org Mercury image** ("Caloris in Color") is the MESSENGER full-disk
  enhanced-color mosaic (credit NASA/JHUAPL/Carnegie; data ~2013-02-15) — the same
  color-base-map family listed above for Mercury.