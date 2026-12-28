#!/usr/bin/env python3
"""Regenerate the four embedded solar-system builds from the pass-2 master.

The master application code is patched once with P1-P11.  The lite and panel
builds then receive their original TEXB64 payloads, preserving their texture
sets while keeping the same patched application code and pass-2 UI.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re

ROOT = Path(__file__).resolve().parents[3]  # workspace root: seed/tools lives two levels down
ATT = Path(os.environ.get("SOLAR_ATTACHMENTS", ROOT / ".unsloth_attachments"))
OUT = Path(os.environ.get("SOLAR_OUT", ROOT / "solar-system" / "regenerated"))
PATCH_SCRIPT = ATT / "c361a716eaf8" / "apply_patches.py"
MASTER = ATT / "bc2c5a6a3497" / "solar-system-cinematic.html"
PANEL = ATT / "28c092603499" / "solar-system.html"
LITE = ATT / "87659134c5b4" / "solar-system-cinematic-lite.html"

TEX_RE = re.compile(r"const TEXB64\s*=\s*\{.*?\n\};", re.S)

# Feature patches applied on top of the review set (P1-P11).
EXTRA_PATCHES = [
# P12a: give each moon an orbit guide circle on its own orbital plane
("P12a moon orbit guide",
"""    return { data:{...m, dist}, mesh:mm, angle:Math.random()*Math.PI*2 };""",
"""    // Moon orbit guide: a circle on the moon's actual orbital plane (orbitPlane), so it
    // rides the planet's tilt / node orientation exactly like the moon itself.
    const mgp = [];
    for (let i=0;i<=96;i++){ const a=i/96*Math.PI*2; mgp.push(Math.cos(a)*dist, 0, -Math.sin(a)*dist); }
    const mguide = new THREE.Line(
      new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(mgp,3)),
      new THREE.LineBasicMaterial({ color:0x2a3560, transparent:true, opacity:0.40 }));
    orbitPlane.add(mguide);
    return { data:{...m, dist}, mesh:mm, angle:Math.random()*Math.PI*2, guide:mguide };"""),
# P12b: drive moon-guide visibility from the same orbit-guides toggle
("P12b moon guide visibility",
"""    b.guide.visible = ui.guides.checked;""",
"""    b.guide.visible = ui.guides.checked;
    for (const m of b.moonBodies) if (m.guide) m.guide.visible = ui.guides.checked;"""),
# P13: Earth cloud shell must spin about the planet's tilted axis, not the ecliptic one.
# The surface mesh AND the surface shader's cloud shadow / glint mask (uCloudUvOff) both
# live in tiltGroup; a shell parented to `holder` rotated about the untilted Y axis, so the
# cloud belt sat at the wrong latitude and the shell clouds slid diagonally against the
# ground shadow instead of drifting zonally with them.
("P13 earth cloud axis",
"""  earth.cloud = new THREE.Mesh(new THREE.SphereGeometry(earth.data.r * 1.008, 128, 64), cloudMat);
  earth.holder.add(earth.cloud);""",
"""  earth.cloud = new THREE.Mesh(new THREE.SphereGeometry(earth.data.r * 1.008, 128, 64), cloudMat);
  earth.tiltGroup.add(earth.cloud);  // P13: tilted frame, matches surface + shader cloud mask"""),
# P15a: anamorphic flare cone spread - vertical half-thickness grows with distance,
# killing the hard top/bottom box edges the horizontal-only sampling produced.
("P15a flare uniforms",
"""  uniforms: { tDiffuse:{value:null}, uStrength:{value:1.0}, uThreshold:{value:0.80} },""",
"""  uniforms: { tDiffuse:{value:null}, uStrength:{value:1.0}, uThreshold:{value:0.80}, uSpread:{value:0.5} },"""),
("P15a flare decl",
"""    uniform sampler2D tDiffuse; uniform float uStrength; uniform float uThreshold; varying vec2 vUv;""",
"""    uniform sampler2D tDiffuse; uniform float uStrength; uniform float uThreshold; uniform float uSpread; varying vec2 vUv;"""),
("P15a flare loop",
"""      for (int i=1;i<=32;i++){
        float off = float(i) * 0.006;
        vec3 s1 = texture2D(tDiffuse, vUv + vec2(off, 0.0)).rgb;
        vec3 s2 = texture2D(tDiffuse, vUv - vec2(off, 0.0)).rgb;
        float w = 1.0 - float(i)/40.0;
        streak += (max(s1 - uThreshold, vec3(0.0)) + max(s2 - uThreshold, vec3(0.0))) * w;
      }""",
"""      for (int i=1;i<=32;i++){
        float off = float(i) * 0.006;
        // P15: cone spread - vertical half-thickness grows with distance from the
        // source, so the flare reads as a cone instead of a hard-edged box.
        float vy = off * uSpread;
        float w = 1.0 - float(i)/40.0;
        streak += (max(texture2D(tDiffuse, vUv + vec2(off,  vy)).rgb - uThreshold, vec3(0.0)) * 0.25
                 + max(texture2D(tDiffuse, vUv + vec2(off, 0.0)).rgb  - uThreshold, vec3(0.0)) * 0.50
                 + max(texture2D(tDiffuse, vUv + vec2(off, -vy)).rgb - uThreshold, vec3(0.0)) * 0.25
                 + max(texture2D(tDiffuse, vUv - vec2(off,  vy)).rgb - uThreshold, vec3(0.0)) * 0.25
                 + max(texture2D(tDiffuse, vUv - vec2(off, 0.0)).rgb - uThreshold, vec3(0.0)) * 0.50
                 + max(texture2D(tDiffuse, vUv - vec2(off, -vy)).rgb - uThreshold, vec3(0.0)) * 0.25) * w;
      }"""),
# P15b: one speed-label format everywhere (panel label was raw slider value on the
# keyboard path and fmtRate min/sec elsewhere; chip uses fmtSpeed).
("P15b speed oninput",
"""ui.speed.oninput = ()=> ui.speedval.textContent = ui.speed.value;""",
"""ui.speed.oninput = refreshSpeedLabel;  // P15: label goes through the shared formatter (hoisted fn)"""),
("P15b fmtRate gone",
"""function fmtRate(r){
  const sec = r*86400;
  if (sec < 60) return sec.toFixed(1)+' sec/sec';
  const min = sec/60;
  if (min < 60) return min.toFixed(1)+' min/sec';
  const hrs = r*24;
  if (hrs < 24) return hrs.toFixed(1)+' hrs/sec';
  return (r < 10 ? r.toFixed(1) : String(Math.round(r)))+' days/sec';
}
function refreshSpeedLabel(){ document.getElementById('speedval').textContent = fmtRate(sliderToSpeed(parseFloat(ui.speed.value))); }""",
"""// P15: one label format everywhere - the panel label now uses fmtSpeed(), the same
// function as the HUD chip, so slider, keyboard and chip never disagree again.
function refreshSpeedLabel(){ ui.speedval.textContent = fmtSpeed(); }"""),
]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def tex_span(text):
    match = TEX_RE.search(text)
    if not match:
        raise RuntimeError("TEXB64 block not found")
    return match


def with_donor_textures(source, donor):
    source_match = tex_span(source)
    donor_match = tex_span(donor)
    return (source[:source_match.start()] + donor_match.group(0)
            + source[source_match.end():])


def main():
    spec = importlib.util.spec_from_file_location("apply_patches", PATCH_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    master = MASTER.read_text(encoding="utf-8")
    panel = PANEL.read_text(encoding="utf-8")
    lite = LITE.read_text(encoding="utf-8")
    patched = master
    for name, old, new in module.PATCHES:
        count = patched.count(old)
        if count != 1:
            raise RuntimeError(f"{name}: anchor matched {count} times; expected 1")
        patched = patched.replace(old, new)
        print(f"ok   {name}")

    # ---- P12: per-moon orbit guides, on the moon's own orbit plane, same toggle ----
    for name, old, new in EXTRA_PATCHES:
        count = patched.count(old)
        if count != 1:
            raise RuntimeError(f"{name}: anchor matched {count} times; expected 1")
        patched = patched.replace(old, new)
        print(f"ok   {name}")

    builds = {
        "solar-system-cinematic.html": patched,
        "solar-system-cinematic.patched.html": patched,
        "solar-system.html": with_donor_textures(patched, panel),
        "solar-system-cinematic-lite.html": with_donor_textures(patched, lite),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {
        "base": str(MASTER.relative_to(ROOT)),
        "patches": [name for name, _, _ in module.PATCHES],
        "pass2_ui": "preserved from pass-2 master",
        "builds": {},
    }
    for filename, text in builds.items():
        path = OUT / filename
        path.write_text(text, encoding="utf-8")
        data = path.read_bytes()
        manifest["builds"][filename] = {
            "bytes": len(data),
            "sha256": sha256(data),
        }
        print(f"wrote {path} ({len(data)} bytes)")
    (OUT / "regeneration-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
