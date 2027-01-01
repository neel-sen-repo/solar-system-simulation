// System tests for P39 OG/social cards: meta tags + og-image.png integrity over HTTP.
// Usage: node tools/ogcard-test.js [baseURL]    (default http://127.0.0.1:8737)
const BASE = (process.argv[2] || 'http://127.0.0.1:8737').replace(/\/$/, '');

let pass = 0, fail = 0;
const ok = (name, cond, extra = '') => {
  cond ? pass++ : fail++;
  console.log((cond ? 'PASS' : 'FAIL') + '  ' + name + (extra ? '  [' + extra + ']' : ''));
};

(async () => {
  console.log('P39 OG/Social Card System Tests  (base: ' + BASE + ')');

  // ---- Page meta tags ----
  const res = await fetch(BASE + '/');
  ok('page responds 200', res.status === 200, String(res.status));
  const html = await res.text();
  const has = (re, name) => ok(name, re.test(html));

  has(/<meta name="description" content="[^"]{60,}">/, 'meta description present');
  has(/<meta property="og:type" content="website">/, 'og:type=website');
  has(/<meta property="og:title" content="[^"]+">/, 'og:title present');
  has(/<meta property="og:description" content="[^"]{60,}">/, 'og:description present');
  has(/<meta property="og:url" content="https:\/\/ns-solar-system\.vercel\.app\/">/, 'og:url canonical');
  has(/<meta property="og:image" content="https:\/\/ns-solar-system\.vercel\.app\/og-image\.png">/, 'og:image absolute URL');
  has(/<meta property="og:image:width" content="1200">/, 'og:image:width 1200');
  has(/<meta property="og:image:height" content="630">/, 'og:image:height 630');
  has(/<meta name="twitter:card" content="summary_large_image">/, 'twitter:card summary_large_image');
  has(/<meta name="twitter:title" content="[^"]+">/, 'twitter:title present');
  has(/<meta name="twitter:description" content="[^"]{60,}">/, 'twitter:description present');
  has(/<meta name="twitter:image" content="https:\/\/ns-solar-system\.vercel\.app\/og-image\.png">/, 'twitter:image absolute URL');

  // ---- og-image.png integrity ----
  const img = await fetch(BASE + '/og-image.png');
  ok('og-image.png responds 200', img.status === 200, String(img.status));
  const buf = Buffer.from(await img.arrayBuffer());
  ok('PNG magic bytes', buf.length > 24 && buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  ok('dimensions 1200x630', w === 1200 && h === 630, w + 'x' + h);
  ok('reasonable size (< 2 MB)', buf.length < 2 * 1024 * 1024, (buf.length / 1024).toFixed(0) + ' KB');

  console.log('\n' + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('ERROR:', e.message); process.exit(1); });
