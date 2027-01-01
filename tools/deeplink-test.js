// Unit tests for P39 deep links (?focus=<name>) - matching + intro-gate logic.
// Names are extracted from the real index.html so the mirror can never drift:
// planet names from the PLANETS array, moon names from the findMoon list.
const fs = require('fs');
const path = require('path');

const src = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');

let pass = 0, fail = 0;
const ok = (name, cond, extra = '') => {
  cond ? pass++ : fail++;
  console.log((cond ? 'PASS' : 'FAIL') + '  ' + name + (extra ? '  [' + extra + ']' : ''));
};

// ---- Extract the real name lists from index.html ----
const planetsStart = src.indexOf('const PLANETS = [');
const planetsEnd = src.indexOf('];', planetsStart);
const planetsBlock = src.slice(planetsStart, planetsEnd);
// top-level planet entries are "{ name:'X'" (space); nested moon entries are "{name:'X'" (no space)
const planetNames = [...planetsBlock.matchAll(/\{ name:\s*'([^']+)'/g)].map(m => m[1]);
const moonListMatch = src.match(/for \(const mn of \[([^\]]+)\]\)/);
const moonNames = moonListMatch ? [...moonListMatch[1].matchAll(/'([^']+)'/g)].map(m => m[1]) : [];
const targets = [...planetNames, ...moonNames, 'Sun'];   // mirrors focusTargets order: planets, moons, Sun

console.log('P39 Deep-Link Unit Tests');
console.log('extracted planets:', planetNames.join(', '));
console.log('extracted moons:', moonNames.join(', '));

ok('8 planets extracted', planetNames.length === 8, String(planetNames.length));
ok('9 moons extracted', moonNames.length === 9, String(moonNames.length));

// ---- Mirror of the app's matching logic (P39 block) ----
function matchFocusIndex(param) {
  const fq = (param || '').trim();
  if (!fq) return -1;                       // no/empty param -> no pending focus, no toast
  return targets.findIndex(t => t.toLowerCase() === fq.toLowerCase());
}
// Mirror of the intro gate: ?focus (any non-empty value) marks the intro done
function introDoneFlag(introSeen, shotParam, focusParam) {
  return introSeen || shotParam !== null || (focusParam || '').trim() !== '';
}

// ---- Exact matches ----
ok('Saturn exact', matchFocusIndex('Saturn') === targets.indexOf('Saturn'));
ok('Earth exact', matchFocusIndex('Earth') === targets.indexOf('Earth'));
ok('Sun exact', matchFocusIndex('Sun') === targets.length - 1);
ok('Moon exact', matchFocusIndex('Moon') === targets.indexOf('Moon'));
ok('Titan exact', matchFocusIndex('Titan') === targets.indexOf('Titan'));

// ---- Case insensitivity + whitespace (app trims, then lowercases both sides) ----
const satIdx = targets.indexOf('Saturn');
ok('saturn lowercase', matchFocusIndex('saturn') === satIdx);
ok('SATURN uppercase', matchFocusIndex('SATURN') === satIdx);
ok('SaTuRn mixed', matchFocusIndex('SaTuRn') === satIdx);
ok(' Saturn  padded', matchFocusIndex('  Saturn  ') === satIdx);
ok('earth lowercase', matchFocusIndex('earth') === targets.indexOf('Earth'));

// ---- Unknown / empty -> no focus (-1); app toasts for non-empty unknown ----
ok('Pluto unknown', matchFocusIndex('Pluto') === -1);
ok('empty string', matchFocusIndex('') === -1);
ok('whitespace only', matchFocusIndex('   ') === -1);
ok('null param', matchFocusIndex(null) === -1);

// ---- Intro gate: ?focus skips the intro like ?shot does ----
ok('intro skipped with ?focus', introDoneFlag(false, null, 'saturn') === true);
ok('intro skipped with empty ?focus=', introDoneFlag(false, null, '') === false);
ok('intro skipped with whitespace ?focus=', introDoneFlag(false, null, '   ') === false);
ok('intro seen -> skipped', introDoneFlag(true, null, '') === true);
ok('shot param -> skipped', introDoneFlag(false, 'x', '') === true);
ok('fresh visit no params -> intro plays', introDoneFlag(false, null, '') === false);

// ---- Implementation consistency: the app really contains the P39 block ----
ok('app has pendingFocus declaration', /let pendingFocus = -1;/.test(src));
ok('app matches focusTargets case-insensitively', /t\.data\.name\.toLowerCase\(\) === fq\.toLowerCase\(\)/.test(src));
ok('app toasts unknown focus', /Unknown focus target/.test(src));
ok('app applies pendingFocus in animate', /pendingFocus >= 0 && bodies\[0\]\.holder\.position\.lengthSq\(\) > 0/.test(src));
ok('intro gate includes focus', /\(QS\.get\('focus'\) \|\| ''\)\.trim\(\) !== ''/.test(src));

console.log('\n' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
