#!/usr/bin/env python3
"""Apply the review patches to solar-system-cinematic.html.

Usage:  python3 apply_patches.py IN.html OUT.html
Every patch must match EXACTLY ONCE or the script aborts without writing anything.
"""
import sys


PATCHES = [
# ---- P1 trails: one timer per body (shared timer starved Mercury/Earth/Jupiter/Uranus at 60 Hz)
("P1 trails per-body timer",
"""    if (ui.trails.checked && speed > 0){
      lastTrailPush += dt;
      if (lastTrailPush > 0.02){
        lastTrailPush = 0;""",
"""    if (ui.trails.checked && speed > 0){
      b.trailAcc = (b.trailAcc || 0) + dt;
      if (b.trailAcc > 0.02){
        b.trailAcc = 0;"""),

# ---- P2 planetshine: lights on layer 1 are never collected by a layer-0 camera; remove dead code
("P2 remove dead planetshine",
"""    const shine = new THREE.PointLight(0xfff2e0, 0.04 * dist * dist, dist * 3, 2);
    shine.layers.set(1);
    mm.layers.enable(1);
    holder.add(shine);""",
"""    // (planetshine removed: three.js only collects lights on the camera's layers and has no
    // per-object light filtering, so the layer-1 light was never applied. Re-do it in the moon shader if wanted.)"""),

# ---- P3 moon orbit planes follow the planet's equator (axial tilt), except Earth's Moon (ecliptic-referenced)
("P3 moon planes in tiltGroup",
"""    holder.add(orbitPlane);""",
"""    (m.name === 'Moon' ? holder : tiltGroup).add(orbitPlane);   // equatorial-referenced inclinations ride the planet's tilt"""),

# ---- P4 Saturn flyby: centre-based distance like the other planets
("P4a Saturn closest approach",
"flybyShot('Saturn',  10, 7.2, 90,",
"flybyShot('Saturn',  10, 10.4, 90,"),
("P4b Saturn comment",
"// 1.7 R_S ring-plane crossing, 1981-08-26",
"// 100,800 km above cloud tops = ~2.67 R_S from centre (centre-based like the others); crossing just beyond the G ring, 1981-08-26"),

# ---- P5 startup mode: default unchanged (ISS cam); ?start=earth opens on the night-side Earth shot
("P5a startup mode switch",
"""
issUI.cam.checked = true;
issUI.cam.onchange();""",
"""
// Default opening = ISS cam (unchanged). Add ?start=earth to open on the night-side Earth shot instead.
const START_WITH_ISS = new URLSearchParams(location.search).get('start') !== 'earth';
if (START_WITH_ISS){ issUI.cam.checked = true; issUI.cam.onchange(); }"""),
("P5b anchor Earth opening",
"  earth.holder.add(earth.cloud);",
"  earth.holder.add(earth.cloud);\n  if (!START_WITH_ISS) setAnchor(earth.mesh);   // ride with Earth so the opening shot stays framed as Earth orbits"),

# ---- P6 seeded randomness -> reproducible scene/trailer (use ?seed=random for the old behaviour)
("P6 seeded Math.random",
"const renderer = new THREE.WebGLRenderer({ antialias:true });",
"""// Seeded PRNG: planet phases, moon nodes, belt and stars are identical every load, so the trailer is
// reproducible. ?seed=random restores true randomness; ?seed=1234 picks another fixed layout.
{ const q = new URLSearchParams(location.search).get('seed');
  if (q !== 'random'){
    let a = (q ? parseInt(q, 10) : 1977) >>> 0;
    Math.random = function(){ a = (a + 0x6D2B79F5) >>> 0; let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  } }
const renderer = new THREE.WebGLRenderer({ antialias:true });"""),

# ---- P7 recorder: true 1920x1200 on HiDPI, higher bitrate, codec fallback
("P7a recorder pixel ratio",
"renderer.setSize(REC_W, REC_H, false); composer.setSize(REC_W, REC_H);",
"renderer.setPixelRatio(1); composer.setPixelRatio(1);   // capture exactly REC_W x REC_H, not x devicePixelRatio\n  renderer.setSize(REC_W, REC_H, false); composer.setSize(REC_W, REC_H);"),
("P7b recorder bitrate/codec",
"{ mimeType:'video/webm;codecs=vp9', videoBitsPerSecond: 16000000 }",
"{ mimeType: MediaRecorder.isTypeSupported('video/webm;codecs=vp9') ? 'video/webm;codecs=vp9' : 'video/webm', videoBitsPerSecond: 30000000 }"),
("P7c recorder restore",
"composer.setSize(innerWidth, innerHeight);\n    stopTrailer();",
"renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); composer.setPixelRatio(Math.min(devicePixelRatio, 2));\n    renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight);\n    stopTrailer();"),

# ---- P8 don't redraw all cube shadow faces for the 64x32 metering render
("P8 meter pass skips shadow update",
"renderer.render(scene, camera);   // 64x32 proxy of the frame",
"renderer.shadowMap.autoUpdate = false;   // metering proxy reuses last frame's shadow maps\nrenderer.render(scene, camera);   // 64x32 proxy of the frame\nrenderer.shadowMap.autoUpdate = true;"),

# ---- P9 metering samples texel centres (NEAREST on exact texel edges is implementation-defined)
("P9 meter texel centres",
"texture2D(uTex, origin + vec2(float(x)/64.0, float(y)/32.0))",
"texture2D(uTex, origin + vec2((float(x)+0.5)/64.0, (float(y)+0.5)/32.0))"),

# ---- P10 stale UI strings
("P10a title", "<title>Solar System - v1</title>", "<title>Solar System - Cinematic</title>"),
("P10b panel header", "<b>Solar System v1</b> - low-poly validation build", "<b>Solar System</b> - cinematic build"),
("P10c hint", "Click a world to stand beside it", "Click a world to frame it"),

# ---- P11 in-page self-test hooks (SS.selftest(), await SS.stepCheck())
("P11 selftest",
"window.SS = { camera, controls, bodies, framePicked, pickForgiving, findMoon, findBody, anchorMesh: ()=>anchorMesh };",
"""window.SS = { camera, controls, bodies, framePicked, pickForgiving, findMoon, findBody, anchorMesh: ()=>anchorMesh,
  // Regression guard. Returns [] when healthy. Run after >= 5 s of unpaused time with trails on.
  selftest(){ const f = [];
    const fin = v => Number.isFinite(v.x) && Number.isFinite(v.y) && Number.isFinite(v.z);
    if (!fin(camera.position)) f.push('camera position not finite (NaN camera regression)');
    if (!(simDays >= 0)) f.push('simDays invalid');
    focusTargets.forEach((t,i)=>{ if (!t.mesh || !t.data || !(t.data.r > 0)) f.push('focusTargets['+i+'] missing mesh/data.r'); });
    for (const b of bodies) for (const m of b.moonBodies) if (!m.mesh.parent) f.push('moon detached: ' + m.data.name);
    const lens = bodies.map(b => b.trail.history.length);
    if (ui.trails.checked && !ui.pause.checked && Math.min(...lens) < 0.5 * Math.max(...lens)) f.push('trail lengths uneven: ' + lens.join(','));
    return f; },
  stepCheck(ms = 1000){ const s0 = simDays;
    return new Promise(r => setTimeout(() => r((simDays > s0 || ui.pause.checked) ? [] : ['simDays not advancing (dt=0 regression)']), ms)); }
};"""),
]

def main(src, dst):
    s = open(src, encoding='utf-8').read()
    for name, old, new in PATCHES:
        n = s.count(old)
        if n != 1:
            sys.exit(f"ABORT: patch '{name}' matched {n} times (expected 1). Nothing written.")
        s = s.replace(old, new)
        print("ok  ", name)
    open(dst, 'w', encoding='utf-8').write(s)
    print("wrote", dst)

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
