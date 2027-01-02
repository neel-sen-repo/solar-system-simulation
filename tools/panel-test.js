// P40 panel declutter structural test.
// Asserts: advanced controls collapsed into <details>, icon-toggle row preserves
// every checkbox id + wiring, ISS renamed, basic panel keeps its essentials.
const fs = require('fs');
const path = require('path');
const src = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');

let pass = 0, fail = 0;
function ok(name, cond, extra) {
  if (cond) { pass++; console.log('PASS ' + name); }
  else { fail++; console.log('FAIL ' + name + (extra ? ' :: ' + extra : '')); }
}

// ---- 1. Advanced details: collapsed, contains every demoted control ----
const det = src.match(/<details id="advanced">([\s\S]*?)<\/details>/);
ok('details#advanced exists', !!det);
ok('details starts collapsed (no open attr)', det && !/<details id="advanced"[^>]*\bopen\b/.test(src));
if (det) {
  const inner = det[1];
  for (const id of ['heroShot', 'sunBand', 'fxBloom', 'autoExp', 'fxExp', 'mwLevel', 'fxBlur', 'fxFlare', 'fxGrade', 'fxVig', 'fxGrain', 'qualitySel']) {
    ok('advanced contains ' + id, inner.includes('id="' + id + '"'));
  }
  ok('advanced has summary', inner.includes('<summary>'));
}

// ---- 2. Icon toggle row: 4 toggles, ids + default states preserved ----
const row = src.match(/<span class="iconRow">([\s\S]*?)<\/span><br>/);
ok('iconRow exists', !!row);
if (row) {
  const r = row[1];
  ok('four iconToggle spans', (r.match(/class="iconToggle"/g) || []).length === 4);
  for (const [id, checked] of [['pause', false], ['trails', true], ['guides', false], ['labels', true]]) {
    const m = r.match(new RegExp('<input id="' + id + '"[^>]*>'));
    ok('icon input ' + id + ' present', !!m);
    if (m) ok('icon ' + id + (checked ? ' checked' : ' unchecked'), checked ? m[0].includes('checked') : !m[0].includes('checked'));
  }
  ok('tooltips present', /title="Pause \(Space\)"/.test(r) && /title="Motion trails"/.test(r) && /title="Orbit guides"/.test(r) && /title="Labels"/.test(r));
  ok('glyphs present', r.includes('\u23F8') && r.includes('\u224B') && r.includes('\u25CE') && r.includes('Aa'));
}

// ---- 3. Basic panel keeps its essentials ----
const uiBlock = src.match(/<div id="ui"[\s\S]*?>([\s\S]*?)<button id="showUiBtn"/);
ok('ui block captured', !!uiBlock);
if (uiBlock) {
  const basic = uiBlock[1].replace(/<details id="advanced">[\s\S]*?<\/details>/, ''); // strip advanced
  for (const frag of ['id="speed"', 'id="focus"', 'id="trailerBtn"', 'id="recBtn"', 'id="hideUiBtn"', 'id="issCam"']) {
    ok('basic panel keeps ' + frag, basic.includes(frag));
  }
  ok('ISS renamed to Follow ISS (live feed)', basic.includes('Follow ISS (live feed)'));
  ok('old ISS label gone', !basic.includes('ISS cam (live position)'));
  ok('hero shot NOT in basic panel', !basic.includes('id="heroShot"'));
  ok('sun band NOT in basic panel', !basic.includes('id="sunBand"'));
}

// ---- 4. CSS for icon toggles + advanced ----
ok('CSS .iconToggle.on rule', src.includes('.iconToggle.on{'));
ok('CSS #advanced rule', src.includes('#advanced{'));
ok('CSS iconToggle base rule', src.includes('.iconToggle{'));

// ---- 5. JS wiring intact (hidden controls still referenced) ----
ok('icon sync code present', src.includes("querySelectorAll('.iconToggle')"));
ok('space dispatches change', src.includes("ui.pause.dispatchEvent(new Event('change'))"));
for (const ref of ["getElementById('fxFlare')", "getElementById('qualitySel')", "getElementById('sunBand')", "ui.heroShot"]) {
  ok('wiring reference intact: ' + ref, src.includes(ref));
}

console.log('\n' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
