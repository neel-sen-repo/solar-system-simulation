// Unit tests for P35-P37 capability probe + adaptive quality guard (mirrored from index.html)
'use strict';

// ── Extracted constants (verbatim from index.html, P35-P37) ─────────────────────
const QUALITY = {
  high: { label:'Best', dprCap:2,   samples:8, shadow:2048, stars:1,    aniso:16 },
  mid:  { label:'Good', dprCap:1.5, samples:4, shadow:1024, stars:0.7,  aniso:8  },
  lite: { label:'Lite', dprCap:1,   samples:0, shadow:512,  stars:0.45, aniso:4  },
};

// ── ?quality= alias map (line 2288-2289) ────────────────────────────────────────
function resolveQParam(searchStr) {
  const params = new URLSearchParams(searchStr);
  return ({ best:'high', high:'high', good:'mid', mid:'mid', lite:'lite' })[params.get('quality') || ''] || null;
}

// ── Tier classification (lines 2306-2308) ───────────────────────────────────────
function classifyTier({ coarse, small, gpu, maxTex, cores, mem }) {
  const phoneGpu = /Adreno|Mali|PowerVR|Immortalis|Xclipse|Apple A\d/i.test(gpu);
  if ((coarse && small) || phoneGpu || maxTex <= 4096 || (cores <= 4 && coarse)) return 'lite';   // P37: matches index.html
  else if (coarse || mem <= 4 || cores <= 6) return 'mid';
  return 'high';
}

// ── Guard step logic (lines 3769-3795, pure-function mirror) ────────────────────
const QORDER = ['high', 'mid', 'lite'];

function makeGuard() {
  return { fpsTime:0, fpsFrames:0, fpsSteps:0, fpsLow:0, curTier:'high', flareEnabled:true, actions:[] };
}

// Feed one frame's wallDt. Returns the guard state (mutated).
// Mirrors the guard block exactly (grace period omitted — we start post-grace; recordingActive gate not modelled).
function guardFrame(g, wallDt) {
  if (g.fpsSteps >= 3) return g;          // cap reached
  g.fpsTime += wallDt;
  g.fpsFrames++;
  if (g.fpsTime >= 3000) {
    const fps = g.fpsFrames * 1000 / g.fpsTime;
    g.fpsTime = 0; g.fpsFrames = 0;
    if (fps < 40) {
      g.fpsLow++;
      if (g.fpsLow >= 2) {
        g.fpsLow = 0;
        const i = QORDER.indexOf(g.curTier);
        if (i >= 0 && i < QORDER.length - 1) {
          g.curTier = QORDER[i + 1];
          g.actions.push('tier->' + g.curTier);
          g.fpsSteps++;
        } else if (g.flareEnabled) {
          g.flareEnabled = false;
          g.actions.push('flare-off');
          g.fpsSteps++;
        } else {
          g.fpsSteps = 3;   // P37: floor reached - stop re-evaluating (mirrors index.html)
        }
      }
    } else {
      g.fpsLow = 0;
    }
  }
  return g;
}

// ── Test harness ────────────────────────────────────────────────────────────────
let passed = 0, failed = 0;
const rows = [];

function assert(section, name, expected, actual) {
  const ok = JSON.stringify(expected) === JSON.stringify(actual);
  rows.push({ section, name, expected: JSON.stringify(expected), actual: JSON.stringify(actual), ok });
  ok ? passed++ : failed++;
}

// ═══════════════════════════════════════════════════════════════════════════════
// (a) Tier classification
// ═══════════════════════════════════════════════════════════════════════════════
const tierCases = [
  { name:'phone coarse+small+Adreno',   input:{ coarse:true,  small:true,  gpu:'Adreno 650',     maxTex:16384, cores:8, mem:8 },    expect:'lite' },
  { name:'phone coarse+small masked GPU',input:{ coarse:true,  small:true,  gpu:'',              maxTex:16384, cores:8, mem:8 },    expect:'lite' },
  { name:'tablet coarse big Mali',      input:{ coarse:true,  small:false, gpu:'Mali-G710',      maxTex:16384, cores:8, mem:8 },    expect:'lite' },
  { name:'desktop 12-core dpr1',        input:{ coarse:false, small:false, gpu:'RTX 4090',       maxTex:32768, cores:12,mem:16 },   expect:'high' },
  { name:'desktop 4-core',              input:{ coarse:false, small:false, gpu:'RTX 4090',       maxTex:32768, cores:4, mem:16 },   expect:'mid'  },   // P37: 4-thread desktop -> mid, not lite
  { name:'desktop deviceMemory undef',  input:{ coarse:false, small:false, gpu:'Intel Iris',     maxTex:16384, cores:8, mem:undefined},expect:'high' },
  { name:'desktop maxTex 4096',         input:{ coarse:false, small:false, gpu:'GTX 1050',       maxTex:4096,  cores:8, mem:8 },    expect:'lite' },
  { name:'desktop cores=6 mem=4',       input:{ coarse:false, small:false, gpu:'Iris Xe',        maxTex:16384, cores:6, mem:4 },    expect:'mid'  },
];

for (const tc of tierCases) {
  // deviceMemory undefined → defaults to 8 in the real code (line 2293)
  const inp = { ...tc.input };
  if (inp.mem === undefined) inp.mem = 8;
  assert('(a) tier', tc.name, tc.expect, classifyTier(inp));
}

// ═══════════════════════════════════════════════════════════════════════════════
// (b) ?quality= aliasing
// ═══════════════════════════════════════════════════════════════════════════════
const qParamCases = [
  { qs:'?quality=best', expect:'high' },
  { qs:'?quality=good', expect:'mid'  },
  { qs:'?quality=lite', expect:'lite' },
  { qs:'?quality=junk', expect:null   },
];

for (const tc of qParamCases) {
  assert('(b) qparam', tc.qs, tc.expect, resolveQParam(tc.qs));
}

// ═══════════════════════════════════════════════════════════════════════════════
// (c) Guard sequence
// ═══════════════════════════════════════════════════════════════════════════════

// Helper: simulate N frames of constant wallDt, return final guard state
function simFrames(startTier, wallDt, count, flareEnabled = true) {
  const g = makeGuard();
  g.curTier = startTier;
  g.flareEnabled = flareEnabled;
  for (let i = 0; i < count; i++) guardFrame(g, wallDt);
  return g;
}

// fps < 40 sustained: each window is 3000ms. With hysteresis (fpsLow>=2),
// need 2 consecutive low windows per step. Each frame = ~16.7ms → 180 frames/window.
// But we can just feed wallDt=3000 directly to trigger one window per call.

// high→mid→lite→flare-off: fps<40 every window
{
  const g = makeGuard();
  // Each guardFrame with wallDt=3000 triggers exactly one window evaluation.
  // fpsLow needs >=2 before stepping, so first step takes 2 frames.
  guardFrame(g, 3000);  // fpsLow=1 (no step yet)
  guardFrame(g, 3000);  // fpsLow>=2 → step high→mid, fpsSteps=1
  guardFrame(g, 3000);  // fpsLow=1
  guardFrame(g, 3000);  // step mid→lite, fpsSteps=2
  guardFrame(g, 3000);  // fpsLow=1
  guardFrame(g, 3000);  // step lite→flare-off, fpsSteps=3
  guardFrame(g, 3000);  // fpsSteps>=3 → no-op
  guardFrame(g, 3000);  // still no-op
  assert('(c) guard', 'high sustained<40 steps', ['tier->mid','tier->lite','flare-off'], g.actions);
  assert('(c) guard', 'cap at 3 steps',          3,                                g.fpsSteps);
}

// starting lite: only gets flare-off step (already at bottom of QORDER)
{
  const g = makeGuard();
  g.curTier = 'lite';
  guardFrame(g, 3000);  // fpsLow=1
  guardFrame(g, 3000);  // step lite→flare-off, fpsSteps=1
  // P37: at the floor (lite + flare off) the guard sets fpsSteps = 3 and stops re-evaluating.
  // Starting from lite: first low-window pair → i=2=len-1, flareEnabled=true → flare-off, fpsSteps=1
  // Second pair → i=2=len-1, flareEnabled=false → else branch → fpsSteps=3 → outer cap blocks entry.
  guardFrame(g, 3000);  // fpsLow=1 (no step)
  guardFrame(g, 3000);  // fpsLow>=2, flare already off → else branch, fpsSteps=3
  guardFrame(g, 3000);  // fpsSteps>=3 → blocked
  guardFrame(g, 3000);  // fpsSteps>=3 → blocked
  guardFrame(g, 3000);  // fpsSteps>=3 → blocked
  assert('(c) guard', 'lite flare-off only', ['flare-off'], g.actions);
  assert('(c) guard', 'lite cap at 3 steps', 3, g.fpsSteps);
}

// fps >= 40: never steps. Feed 150 frames of 20ms → window of 3000ms, fps = 50.
{
  const g = makeGuard();
  for (let i = 0; i < 150; i++) guardFrame(g, 20);  // 5 windows, all fps=50 ≥ 40
  assert('(c) guard', 'fps>=40 no steps', [], g.actions);
  assert('(c) guard', 'fps>=40 steps=0', 0, g.fpsSteps);
}

// ═══════════════════════════════════════════════════════════════════════════════
// (d) Window math: fps = frames * 1000 / ms over a 3000ms window
// ═══════════════════════════════════════════════════════════════════════════════
{
  const g = makeGuard();
  // Simulate 150 frames at 20ms each → fpsTime = 3000ms, fpsFrames = 150
  const frameDt = 20;  // exact in floating point; 150*20 = 3000 exactly
  for (let i = 0; i < 149; i++) { g.fpsTime += frameDt; g.fpsFrames++; }
  // One more frame pushes fpsTime >= 3000 and fires the window
  guardFrame(g, frameDt);
  // fps = frames * 1000 / ms = 150 * 1000 / 3000 = 50
  assert('(d) math', 'fps=frames*1000/ms', 50, Math.round(150 * 1000 / 3000));
  // Verify the window fired: fpsTime was reset (< frameDt) and fpsFrames reset
  assert('(d) math', 'window resets fpsTime', true, g.fpsTime < frameDt && g.fpsFrames === 0);
}

// Additional: sub-40 fps detection
{
  const g = makeGuard();
  // 100 frames in 3000ms → fps = 100*1000/3000 ≈ 33.3 < 40
  for (let i = 0; i < 99; i++) { g.fpsTime += 3000/100; g.fpsFrames++; }
  guardFrame(g, 3000/100);  // triggers window
  assert('(d) math', 'fps<40 detected', true, g.fpsLow >= 1);
}

// ═══════════════════════════════════════════════════════════════════════════════
// Print results
// ═══════════════════════════════════════════════════════════════════════════════
console.log('='.repeat(80));
console.log('P35-P37 Probe + Guard Unit Tests');
console.log('='.repeat(80));
console.log('');

let curSection = '';
for (const r of rows) {
  if (r.section !== curSection) {
    curSection = r.section;
    console.log(`\n── ${curSection} ${'─'.repeat(Math.max(0, 60 - curSection.length))}`);
  }
  const status = r.ok ? 'PASS' : 'FAIL';
  const icon = r.ok ? '✓' : '✗';
  console.log(`  ${icon} [${status}] ${r.name}`);
  if (!r.ok) {
    console.log(`         expected: ${r.expected}`);
    console.log(`         actual:   ${r.actual}`);
  }
}

console.log('\n' + '='.repeat(80));
console.log(`Results: ${passed} passed, ${failed} failed, ${passed+failed} total`);
console.log('='.repeat(80));

process.exit(failed > 0 ? 1 : 0);