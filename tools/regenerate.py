#!/usr/bin/env python3
"""Regenerate the four embedded solar-system builds from the pass-2 master.

The master application code is patched once with P1-P11.  The lite and panel
builds then receive their original TEXB64 payloads, preserving their texture
sets while keeping the same patched application code and pass-2 UI.
"""
from pathlib import Path
import base64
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
# P14: texture source loader - hosted assets/ over http, embedded base64 for file://
# or ?assets=embedded, per-texture embedded fallback, progress overlay. Added to the
# pipeline so the regenerated master converges byte-for-byte with seed/index.html.
("P14a texload overlay",
"""<body>
<div id=\"ui\" style=\"display:none\">""",
"""<body>
<div id=\"texLoad\" style=\"position:fixed;inset:0;z-index:9;display:flex;align-items:center;justify-content:center;background:#05070d;color:#8fa6c8;font:14px/1.6 system-ui,sans-serif\">loading textures <span id=\"texLoadPct\"></span></div>
<div id=\"ui\" style=\"display:none\">"""),
("P14b texture source loader",
"""const texLoader = new THREE.TextureLoader();
function tex(file){
  const bin = atob(TEXB64[file]);
  const bytes = new Uint8Array(bin.length);
  for (let i=0;i<bin.length;i++) bytes[i] = bin.charCodeAt(i);
  const url = URL.createObjectURL(new Blob([bytes]));
  const t = texLoader.load(url);
  t.encoding = THREE.sRGBEncoding; t.anisotropy = 16; return t;
}""",
"""// ---- P14: texture source selection ------------------------------------------
// hosted (default when served over http): assets/<file> per manifest.json, so every
// texture is an individually cacheable artifact and the HTML revalidates cheaply.
// embedded: the base64 payload in this file - used for file:// and ?assets=embedded,
// and as a per-texture fallback if an asset is missing or unfetched.
const QS = new URLSearchParams(location.search);
const ASSETS_MODE = (QS.get('assets') === 'embedded' || location.protocol === 'file:')
  ? 'embedded' : 'hosted';
function hideTexLoad(){ const el = document.getElementById('texLoad'); if (el) el.style.display = 'none'; }
const texManager = new THREE.LoadingManager(
  hideTexLoad,
  (url, loaded, total) => { const el = document.getElementById('texLoadPct');
    if (el && total) el.textContent = Math.round(100 * loaded / total) + '%'; },
  (url) => { hideTexLoad(); console.warn('P14: texture load failed', url); });
const texLoader = new THREE.TextureLoader(texManager);
function texBlobUrl(file){
  const bin = atob(TEXB64[file]);
  const bytes = new Uint8Array(bin.length);
  for (let i=0;i<bin.length;i++) bytes[i] = bin.charCodeAt(i);
  return URL.createObjectURL(new Blob([bytes]));
}
function tex(file){
  const t = texLoader.load(
    ASSETS_MODE === 'hosted' ? 'assets/' + file : texBlobUrl(file),
    undefined, undefined,
    ASSETS_MODE === 'hosted' ? function(){
      // missing/unfetched asset: fall back to the embedded payload, same texture object
      const im = new Image();
      im.onload = () => { t.image = im; t.needsUpdate = true; };
      im.src = texBlobUrl(file);
    } : undefined);
  t.encoding = THREE.sRGBEncoding; t.anisotropy = 16; return t;
}
if (ASSETS_MODE === 'embedded') hideTexLoad();"""),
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
# P16: hero shots - shot-list data + on-demand flight (panel dropdown / keys 1-3).
("P16a letterbox css",
"""</style>""",
"""#lbTop,#lbBot{position:fixed;left:0;right:0;height:0;background:#000;z-index:6;transition:height .6s ease;pointer-events:none}
#lbTop{top:0}#lbBot{bottom:0}
body.letterbox #lbTop,body.letterbox #lbBot{height:11vh}
</style>"""),
("P16b letterbox divs",
"""<div id=\"texLoad\" style=\"position:fixed;inset:0;z-index:9;display:flex;align-items:center;justify-content:center;background:#05070d;color:#8fa6c8;font:14px/1.6 system-ui,sans-serif\">loading textures <span id=\"texLoadPct\"></span></div>""",
"""<div id=\"texLoad\" style=\"position:fixed;inset:0;z-index:9;display:flex;align-items:center;justify-content:center;background:#05070d;color:#8fa6c8;font:14px/1.6 system-ui,sans-serif\">loading textures <span id=\"texLoadPct\"></span></div>
<div id=\"lbTop\"></div><div id=\"lbBot\"></div>"""),
("P16c hero select",
"""  <label>Focus <select id=\"focus\"><option value=\"-1\">Free camera</option></select></label><br>""",
"""  <label>Focus <select id=\"focus\"><option value=\"-1\">Free camera</option></select></label><br>
  <label>Hero shot <select id=\"heroShot\"><option value=\"-1\">- fly a setpiece -</option></select></label><br>"""),
("P16d ui ref",
"""  focus: document.getElementById('focus'),
};""",
"""  focus: document.getElementById('focus'), heroShot: document.getElementById('heroShot'),
};"""),
("P16f shot time scale",
"""  const speed = ui.pause.checked ? 0 : sliderToSpeed(parseFloat(ui.speed.value));""",
"""  const speed = (ui.pause.checked ? 0 : sliderToSpeed(parseFloat(ui.speed.value))) * (hero.active ? hero.shot.timeScale : 1);"""),
("P16g hero camera branch",
"""  } else if (trailer.active){
    trailer.t += dt;""",
"""  } else if (hero.active){
    const sh = hero.shot;
    hero.t += dtRaw / sh.dur;
    const t01 = Math.min(hero.t, 1);
    const e = t01 * t01 * (3 - 2 * t01);   // smoothstep inside the shot
    sh.fn(e, _hp, _ht);
    camera.position.copy(_hp); camera.lookAt(_ht);
    if (hero.t >= 1) endHeroShot();
  } else if (trailer.active){
    trailer.t += dt;"""),
("P16h hero block",
"""function animate(){""",
"""// ---- P16: hero shots - shot-list data flown on demand ------------------------
// Each shot is {label, dur (wall s), timeScale, letterbox, guides, fn(e,pos,tgt)}
// with e smoothstep-eased 0..1; fn writes world-space pos/tgt every frame, so shots
// track moving bodies. Flown from the panel dropdown or keys 1/2/3; drag/Esc cancels.
const _hp = new THREE.Vector3(), _ht = new THREE.Vector3();
const _up = new THREE.Vector3(0,1,0), _org = new THREE.Vector3();
function heroShotDaybreak(e, pos, tgt){
  const b = bodyByName('Earth'); if (!b) return;
  b.holder.getWorldPosition(pos); const wp = pos.clone();
  const r = b.data.r;
  const u = wp.clone().normalize();                       // Sun -> Earth
  const tan = new THREE.Vector3().crossVectors(u, _up).normalize();
  if (e < 0.55){                                         // low skim over night side
    const k = e / 0.55;
    const travel = -r*1.6 + k*r*1.9;
    const alt = r*0.10 + k*k*r*0.55;
    pos.copy(wp).addScaledVector(u, r*1.03).addScaledVector(tan, travel).addScaledVector(_up, alt);
    tgt.copy(wp).addScaledVector(tan, travel + r*2.2).addScaledVector(u, r*0.2);
  } else {                                               // rise over the limb into daybreak
    const k = (e - 0.55) / 0.45, kk = k*k*(3-2*k);
    const from = wp.clone().addScaledVector(u, r*1.03).addScaledVector(tan, r*0.3).addScaledVector(_up, r*0.65);
    const to   = wp.clone().addScaledVector(tan, r*1.9).addScaledVector(_up, r*1.2).addScaledVector(u, r*0.15);
    pos.copy(from).lerp(to, kk);
    tgt.copy(wp).addScaledVector(tan, r*0.3*(1-kk));
  }
}
function heroShotRingskim(e, pos, tgt){
  const b = bodyByName('Saturn'); if (!b) return;
  b.holder.getWorldPosition(pos); const wp = pos.clone();
  const R = b.data.r;
  const q = new THREE.Quaternion(); b.tiltGroup.getWorldQuaternion(q);
  const sunDir = wp.clone().negate().normalize();
  const sL = sunDir.clone().applyQuaternion(q.clone().invert());
  sL.y = 0; sL.normalize();                              // sun direction in the ring plane
  const n = new THREE.Vector3(0,1,0);
  const perp = new THREE.Vector3().crossVectors(n, sL).normalize();
  const d = sL.clone().multiplyScalar(Math.cos(0.44)).addScaledVector(perp, Math.sin(0.44));
  const travel = R*10 - e*(R*6);                        // close in along the ring plane
  const pL = new THREE.Vector3().addScaledVector(d, travel)
    .addScaledVector(n, R*0.06 + R*0.06*Math.sin(Math.PI*e));
  pos.copy(wp).add(pL.applyQuaternion(q));
  const lL = new THREE.Vector3().addScaledVector(d, -R*0.6).addScaledVector(n, R*0.12).addScaledVector(perp, R*0.5);
  tgt.copy(wp).add(lL.applyQuaternion(q));
}
function heroShotPullback(e, pos, tgt){
  const b = bodyByName('Earth'); if (!b) return;
  b.holder.getWorldPosition(pos); const wp = pos.clone();
  const r = b.data.r;
  const u = wp.clone().normalize();
  const from = wp.clone().addScaledVector(u, r*1.4).add(new THREE.Vector3(0, r*0.5, 0));
  const far = u.clone().multiplyScalar(2400).add(new THREE.Vector3(0, 1250, 0));
  const k = 1 - Math.pow(1 - e, 3);                      // ease-out: leaves fast, settles wide
  pos.copy(from).lerp(far, k);
  tgt.copy(wp).lerp(_org, k);
}
const HERO_SHOTS = [
  { label:'Daybreak skim - Earth',        dur:14, timeScale:0.35, letterbox:true, guides:false, fn:heroShotDaybreak },
  { label:'Ring-plane skim - Saturn',     dur:12, timeScale:0.5,  letterbox:true, guides:false, fn:heroShotRingskim },
  { label:'Grand pull-back - system',     dur:18, timeScale:1.0,  letterbox:true, guides:true,  fn:heroShotPullback },
];
const hero = { active:false, shot:null, t:0, prev:null };
function startHeroShot(i){
  if (i < 0 || i >= HERO_SHOTS.length) return;
  if (trailer.active) stopTrailer();
  if (issUI.cam.checked){ issUI.cam.checked = false; issUI.cam.onchange(); }
  if (viewpoint.active) releaseViewpoint();
  hero.prev = { focus: ui.focus.value, guides: ui.guides.checked, letterbox: document.body.classList.contains('letterbox') };
  hero.shot = HERO_SHOTS[i]; hero.t = 0; hero.active = true;
  if (hero.shot.guides !== undefined) ui.guides.checked = hero.shot.guides;
  if (hero.shot.letterbox) document.body.classList.add('letterbox');
  ui.heroShot.value = String(i); updateChip();
}
function endHeroShot(){
  if (!hero.active) return;
  hero.active = false;
  if (hero.prev){
    ui.focus.value = hero.prev.focus; ui.guides.checked = hero.prev.guides;
    if (!hero.prev.letterbox) document.body.classList.remove('letterbox');
  }
  ui.heroShot.value = '-1'; updateChip();
}
HERO_SHOTS.forEach((s, i) => { const o = document.createElement('option'); o.value = String(i); o.textContent = s.label; ui.heroShot.appendChild(o); });
ui.heroShot.addEventListener('change', () => { const v = parseInt(ui.heroShot.value); if (v >= 0) startHeroShot(v); else endHeroShot(); });
// Deep-link a hero shot for review/trailer frames: ?shot=N flies it, &t= sets progress
const shotQ = QS.get('shot');
if (shotQ !== null && parseInt(shotQ) >= 0){
  startHeroShot(parseInt(shotQ));
  if (QS.get('t') !== null){ hero.shot.dur = 240; hero.t = parseFloat(QS.get('t')); }
}
function animate(){"""),
("P16i hero chip",
"""  if (trailer.active) return 'Trailer';""",
"""  if (hero.active) return 'Hero · ' + hero.shot.label;
  if (trailer.active) return 'Trailer';"""),
("P16j hero keys",
"""  else if (e.key === 'Escape'){ releaseViewpoint(); updateChip(); }""",
"""  else if (e.key === '1' || e.key === '2' || e.key === '3'){ startHeroShot(+e.key - 1); }
  else if (e.key === 'Escape'){ endHeroShot(); releaseViewpoint(); updateChip(); }"""),
("P16k drag cancels",
"""renderer.domElement.addEventListener('pointerdown', ()=>{ if (issUI.cam.checked){ issUI.cam.checked = false; issUI.cam.onchange(); } });""",
"""renderer.domElement.addEventListener('pointerdown', ()=>{ if (hero.active) endHeroShot(); if (issUI.cam.checked){ issUI.cam.checked = false; issUI.cam.onchange(); } });"""),
("P17a glow ref",
"""  s.scale.setScalar(26); scene.add(s);""",
"""  s.scale.setScalar(26); sun.userData.glow = s; scene.add(s);"""),
("P17b bloom distance",
"""  clampCamera();""",
"""  // P17: sun bloom tracks camera distance so wide shots keep their anchor
  if (sun.userData.glow){ const gd = camera.position.distanceTo(sun.position);
    sun.userData.glow.scale.setScalar(Math.min(320, Math.max(26, gd * 0.09))); }
  clampCamera();"""),
("P18a sun-relative flyby",
"""function flybyShot(name, dur, closestR, farR, a0, sweepA, y0, y1, yUp){
  return { dur, fn(e, pos, tgt){
    const b = bodyByName(name); if (!b) return; b.holder.getWorldPosition(tgt);
    const u = Math.abs(2*e - 1);                       // 0 at mid-shot = closest approach
    const r = closestR + (farR - closestR) * u * u;    // hyperbola-like radial profile
    const a = a0 + sweepA * (e - 0.5);""",
"""function flybyShot(name, dur, closestR, farR, a0, sweepA, y0, y1, yUp, sunRel){
  return { dur, fn(e, pos, tgt){
    const b = bodyByName(name); if (!b) return; b.holder.getWorldPosition(tgt);
    const u = Math.abs(2*e - 1);                       // 0 at mid-shot = closest approach
    const r = closestR + (farR - closestR) * u * u;    // hyperbola-like radial profile
    // P18: sunRel sweeps around the SUN line (sa = azimuth of planet->sun), so a
    // flyby always shows the lit hemisphere; world-fixed angles left Jupiter and
    // Uranus on their night sides with the sun in frame (exposure closed to 0.25).
    const a = (sunRel ? Math.atan2(tgt.z, -tgt.x) : 0) + a0 + sweepA * (e - 0.5);"""),
("P18b jupiter call",
"""  flybyShot('Jupiter', 11, 23, 150, 0.8, 1.6, -10, 12, 0.04),   // compressed 5 R_J for drama (true pass was 9.0 R_J, 1979-07-09)""",
"""  flybyShot('Jupiter', 11, 23, 150, -0.7, 1.6, -10, 12, 0.04, true),   // compressed 5 R_J for drama (true pass was 9.0 R_J, 1979-07-09); P18 sun-relative sweep"""),
("P18c uranus call",
"""  flybyShot('Uranus',   9, 10.5, 80, 0.2, 1.4, 4, -4, 0.0),     // 4.2 R_U through the sideways equator, 1986-01-24""",
"""  flybyShot('Uranus',   9, 10.5, 80, -0.6, 1.4, 4, -4, 0.0, true),     // 4.2 R_U through the sideways equator, 1986-01-24; P18 sun-relative sweep"""),
("P19a shade support",
"""  else mat = new THREE.MeshStandardMaterial({ map: tex(d.map), roughness:0.95, metalness:0 });""",
"""  else mat = new THREE.MeshStandardMaterial({ map: tex(d.map), color: new THREE.Color().setScalar(d.shade ?? 1), roughness:0.95, metalness:0 });"""),
("P19b uranus shade",
""" color:0x9fd6d9, map:'2k_uranus.jpg', moons:[] },               // 19.19 AU""",
""" color:0x9fd6d9, shade:0.62, map:'2k_uranus.jpg', moons:[] },               // 19.19 AU; P19 shade tames the pale-albedo blowout"""),
("P20a recorder save link",
"""    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'solar-system-trailer.webm';
    a.click();""",
"""    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'solar-system-trailer.webm';
    a.click();
    // P20a: panels/webviews sometimes swallow the programmatic download - leave a
    // visible save-link behind so the take is always recoverable
    let sv = document.getElementById('recSave');
    if (!sv){ sv = document.createElement('a'); sv.id = 'recSave';
      sv.style.cssText = 'display:block;margin-top:6px;color:#8fa3d9';
      document.getElementById('recBtn').after(sv); }
    sv.href = URL.createObjectURL(blob);
    sv.download = 'solar-system-trailer.webm';
    sv.textContent = 'Download trailer (.webm)';"""),
("P20b label scale post-camera",
"""    b.label.visible = ui.labels.checked;
    if (b.label.visible){
      const dcam = camera.position.distanceTo(b.holder.position);
      const k = dcam * 0.022;
      b.label.scale.set(k*4, k, 1);
    }
""",
"""    b.label.visible = ui.labels.checked;   // scale applied post-camera (P20b)
"""),
("P20c ceres scale post-camera",
"""    ceres.rotation.y += (Math.PI*2/(9.07/24))*dt*speed; // Ceres sidereal rotation: 9.07 h
    if (ceresLabel.visible){
      const dc = camera.position.distanceTo(ceresHolder.position);
      ceresLabel.scale.set(dc*0.022*4, dc*0.022, 1);
    }
""",
"""    ceres.rotation.y += (Math.PI*2/(9.07/24))*dt*speed; // Ceres sidereal rotation: 9.07 h
"""),
("P20d post-camera label pass",
"""    controls.update();
  }
  // camera collision: never let the view enter a body — push out of any surface shell""",
"""    controls.update();
  }
  // P20b: label scale after the camera update. A shot cut used to draw the incoming
  // shot's label at the previous camera's distance for one frame - a giant flash.
  for (const b of bodies){
    if (!b.label.visible) continue;
    const dcam = camera.position.distanceTo(b.holder.getWorldPosition(_wp));
    const k = dcam * 0.022;
    b.label.scale.set(k*4, k, 1);
  }
  if (ceresLabel.visible){
    const dc = camera.position.distanceTo(ceresHolder.position);
    ceresLabel.scale.set(dc*0.022*4, dc*0.022, 1);
  }
  // camera collision: never let the view enter a body — push out of any surface shell"""),
("P21 recorder POST save",
"""    sv.textContent = 'Download trailer (.webm)';""",
"""    sv.textContent = 'Download trailer (.webm)';
    // P21: POST the take to the local server (writes into the workspace) when the
    // webview swallows the download; the save-link above stays as last resort
    const saveBase = location.protocol === 'file:' ? 'http://127.0.0.1:8737/'
      : location.href.replace(/[^/]*$/, '');
    fetch(saveBase + 'save?name=solar-system-trailer.webm', { method:'POST', body: blob })
      .then(r => r.text())
      .then(t => { sv.textContent = 'Saved to workspace: ' + t; })
      .catch(()=>{});"""),
("P22a fxaa pass",
"""const gradePass = new THREE.ShaderPass(GradeShader);
composer.addPass(gradePass);""",
"""const gradePass = new THREE.ShaderPass(GradeShader);
composer.addPass(gradePass);
// P22: FXAA last in the chain. MSAA on the composer targets only smooths geometry
// edges; the high-fidelity planet textures alias along their own high-contrast band
// boundaries (sawtooth edges on Jupiter). FXAA blends those post-encode.
const FXAAShader = {
  uniforms: { tDiffuse: { value: null }, resolution: { value: new THREE.Vector2(1/innerWidth, 1/innerHeight) } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform vec2 resolution; varying vec2 vUv;
    #define FXAA_REDUCE_MIN (1.0/128.0)
    #define FXAA_REDUCE_MUL (1.0/8.0)
    #define FXAA_SPAN_MAX 8.0
    void main(){
      vec3 luma = vec3(0.299, 0.587, 0.114);
      vec3 rgbNW = texture2D(tDiffuse, vUv + vec2(-1.0,-1.0)*resolution).rgb;
      vec3 rgbNE = texture2D(tDiffuse, vUv + vec2( 1.0,-1.0)*resolution).rgb;
      vec3 rgbSW = texture2D(tDiffuse, vUv + vec2(-1.0, 1.0)*resolution).rgb;
      vec3 rgbSE = texture2D(tDiffuse, vUv + vec2( 1.0, 1.0)*resolution).rgb;
      vec3 rgbM  = texture2D(tDiffuse, vUv).rgb;
      float lNW = dot(rgbNW,luma), lNE = dot(rgbNE,luma);
      float lSW = dot(rgbSW,luma), lSE = dot(rgbSE,luma);
      float lM  = dot(rgbM, luma);
      float lMin = min(lM, min(min(lNW,lNE), min(lSW,lSE)));
      float lMax = max(lM, max(max(lNW,lNE), max(lSW,lSE)));
      vec2 dir = vec2(-((lNW+lNE)-(lSW+lSE)), ((lNW+lSW)-(lNE+lSE)));
      float dirReduce = max((lNW+lNE+lSW+lSE)*0.25*FXAA_REDUCE_MUL, FXAA_REDUCE_MIN);
      float rcpDirMin = 1.0/(min(abs(dir.x), abs(dir.y)) + dirReduce);
      dir = min(vec2(FXAA_SPAN_MAX), max(vec2(-FXAA_SPAN_MAX), dir*rcpDirMin)) * resolution;
      vec3 rgbA = 0.5*(texture2D(tDiffuse, vUv + dir*(1.0/3.0 - 0.5)).rgb
                     + texture2D(tDiffuse, vUv + dir*(2.0/3.0 - 0.5)).rgb);
      vec3 rgbB = rgbA*0.5 + 0.25*(texture2D(tDiffuse, vUv + dir*-0.5).rgb
                                 + texture2D(tDiffuse, vUv + dir* 0.5).rgb);
      float lB = dot(rgbB, luma);
      gl_FragColor = vec4((lB < lMin || lB > lMax) ? rgbA : rgbB, 1.0);
    }`
};
const fxaaPass = new THREE.ShaderPass(FXAAShader);
composer.addPass(fxaaPass);"""),
("P22b fxaa resolution per frame",
"""  exposurePass.uniforms.uExpTex.value = expA.texture;
  if (!trailer.active) exposureLockTrailer = false;
  composer.render();""",
"""  exposurePass.uniforms.uExpTex.value = expA.texture;
  if (!trailer.active) exposureLockTrailer = false;
  fxaaPass.uniforms.resolution.value.set(1/renderer.domElement.width, 1/renderer.domElement.height);
  composer.render();"""),
("P22c jupiter segments",
"""  const seg = d.name === 'Earth' ? 160 : 96;   // Path A: Earth 160x80 (close-orbit silhouettes), others 96x48""",
"""  const seg = (d.name === 'Earth' || d.name === 'Jupiter') ? 160 : 96;   // Path A: Earth+Jupiter 160x80 (close-orbit silhouettes), others 96x48"""),
("P23 recorder supersample",
"""  renderer.setPixelRatio(1); composer.setPixelRatio(1);   // capture exactly REC_W x REC_H, not x devicePixelRatio
  renderer.setSize(REC_W, REC_H, false); composer.setSize(REC_W, REC_H);
  const stream = renderer.domElement.captureStream(60);
  const rec = new MediaRecorder(stream, { mimeType: MediaRecorder.isTypeSupported('video/webm;codecs=vp9') ? 'video/webm;codecs=vp9' : 'video/webm', videoBitsPerSecond: 30000000 });""",
"""  renderer.setPixelRatio(2); composer.setPixelRatio(2);   // P23: 2x supersample. The 1x capture
  // re-exposed the sawtooth: live view runs at dpr 2 (supersampled), the old 1x
  // recording did not - texture aliasing returned in the take. 4K canvas @30fps,
  // 60 Mbps: same pixel rate as the old 1080p60, player downscales to smooth.
  renderer.setSize(REC_W, REC_H, false); composer.setSize(REC_W, REC_H);
  const stream = renderer.domElement.captureStream(30);
  const rec = new MediaRecorder(stream, { mimeType: MediaRecorder.isTypeSupported('video/webm;codecs=vp9') ? 'video/webm;codecs=vp9' : 'video/webm', videoBitsPerSecond: 60000000 });"""),
("P24 jupiter bounded shear",
"""        // differential rotation: bands shear against each other by latitude (Jupiter's real behavior)
        float drift = uTime * 0.0035 * sin(vUv.y * 28.0);""",
"""        // differential rotation: bands shear against each other by latitude (Jupiter's real behavior)
        // P24: bounded oscillating shear. The old cumulative drift (uTime * rate) made the
        // UV derivative grow without bound, so the mip/aniso derivative spike shredded the
        // bands into sawtooth the longer the page ran - exactly when the trailer plays.
        // Two slow octaves keep the churn at a constant ~0.6 texel/pixel derivative.
        float drift = 0.010 * sin(uTime * 0.03 + vUv.y * 28.0)
                    + 0.004 * sin(uTime * 0.017 - vUv.y * 63.0);"""),
("P25 jupiter low-frequency shear",
"""        // P24: bounded oscillating shear. The old cumulative drift (uTime * rate) made the
        // UV derivative grow without bound, so the mip/aniso derivative spike shredded the
        // bands into sawtooth the longer the page ran - exactly when the trailer plays.
        // Two slow octaves keep the churn at a constant ~0.6 texel/pixel derivative.
        float drift = 0.010 * sin(uTime * 0.03 + vUv.y * 28.0)
                    + 0.004 * sin(uTime * 0.017 - vUv.y * 63.0);""",
"""        // P24/P25: bounded, low-frequency shear. Cumulative drift shredded the bands
        // (unbounded UV derivative); the P24 octaves still sheared too fast in v
        // (sin(v*28), sin(v*63)) and left fibrous striations at minification. One
        // slow octave (period ~7 latitudes) keeps gentle churn at ~0.1 texel/pixel.
        float drift = 0.008 * sin(uTime * 0.02 + vUv.y * 6.0);"""),
("P26 focus fill 75%",
"""function frameObject(obj, r){
  // place camera so the body fills ~50% of screen height: angular size = half the fov
  const d = r / Math.tan(camera.fov * Math.PI / 360 * 0.5);""",
"""const FOCUS_FILL = 0.75;   // P26: body fills ~75% of screen height on panel focus (was 0.5)
function frameObject(obj, r){
  // place camera so the body fills ~FOCUS_FILL of screen height
  const d = r / Math.tan(camera.fov * Math.PI / 360 * FOCUS_FILL);"""),
("P28 asset cache-bust tag",
"""function tex(file){
  const t = texLoader.load(
    ASSETS_MODE === 'hosted' ? 'assets/' + file : texBlobUrl(file),""",
"""const ASSET_TAG = 32;   // P28-P32: cache-bust for hosted assets (server marks /assets/ immutable); bump on any texture change
function tex(file){
  const t = texLoader.load(
    ASSETS_MODE === 'hosted' ? 'assets/' + file + '?v=' + ASSET_TAG : texBlobUrl(file),"""),
("P32 rigid jupiter sampling",
"""        // differential rotation: bands shear against each other by latitude (Jupiter's real behavior)
        // P24/P25: bounded, low-frequency shear. Cumulative drift shredded the bands
        // (unbounded UV derivative); the P24 octaves still sheared too fast in v
        // (sin(v*28), sin(v*63)) and left fibrous striations at minification. One
        // slow octave (period ~7 latitudes) keeps gentle churn at ~0.1 texel/pixel.
        float drift = 0.008 * sin(uTime * 0.02 + vUv.y * 6.0);
        vec3 col = texture2D(uMap, vec2(fract(vUv.x + drift), vUv.y)).rgb;""",
"""        // P32: rigid sampling - mesh rotation carries Jupiter's motion; the shear
        // warp (P24/P25) was another artifact source (sheared UV derivative).
        vec3 col = texture2D(uMap, vUv).rgb;"""),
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
    # P27: the seamless-jupiter payload (mirror-blended edge bands, kills the u-seam)
    # wins over the donor TEXB64 blocks in every build - the fix is global, not per-donor.
    jup_key = "'2k_jupiter.jpg': '"
    jup_b64 = base64.b64encode((ROOT / "solar-system" / "seed" / "assets" / "2k_jupiter.jpg").read_bytes()).decode()
    for _n in builds:
        _s = builds[_n]
        _i = _s.index(jup_key) + len(jup_key)
        _j = _s.index("'", _i)
        builds[_n] = _s[:_i] + jup_b64 + _s[_j:]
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
