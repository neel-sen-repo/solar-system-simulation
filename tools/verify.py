#!/usr/bin/env python3
"""Verify the four regenerated builds: markers, donor textures, syntax, code identity."""
from pathlib import Path
import base64
import hashlib, json, os, re, subprocess

ROOT = Path(__file__).resolve().parents[3]  # workspace root: seed/tools lives two levels down
ATT = Path(os.environ.get("SOLAR_ATTACHMENTS", ROOT / ".unsloth_attachments"))
OUT = Path(os.environ.get("SOLAR_OUT", ROOT / "solar-system" / "regenerated"))
TEX_RE = re.compile(r"const TEXB64\s*=\s*\{.*?\n\};", re.S)
DONORS = {
    "solar-system-cinematic.html": ATT / "bc2c5a6a3497" / "solar-system-cinematic.html",
    "solar-system-cinematic.patched.html": ATT / "bc2c5a6a3497" / "solar-system-cinematic.html",
    "solar-system.html": ATT / "28c092603499" / "solar-system.html",
    "solar-system-cinematic-lite.html": ATT / "87659134c5b4" / "solar-system-cinematic-lite.html",
}
MARKERS = [
    ("P1 trail timer", "b.trailAcc"),
    ("P3 moon planes", "(m.name === 'Moon' ? holder : tiltGroup).add(orbitPlane)"),
    ("P6 seeded rng", "seed=random"),
    ("P11 selftest", "selftest"),
    ("P12a moon guide", "Moon orbit guide"),
    ("P12b guide toggle", "m.guide.visible"),
    ("P13 cloud axis", "earth.tiltGroup.add(earth.cloud)"),
    ("P15a cone spread", "uSpread"),
    ("P15b label fmtSpeed", "ui.speed.oninput = refreshSpeedLabel"),
    ("P14 loader", "ASSETS_MODE"),
    ("P16 hero shots", "HERO_SHOTS"),
    ("P16 letterbox", "body.letterbox"),
]
ABSENT = [("P13 old parent gone", "earth.holder.add(earth.cloud)"),
          ("P15 fmtRate gone", "fmtRate")]

jup_key = "'2k_jupiter.jpg': '"
jup_b64 = base64.b64encode((ROOT / "solar-system" / "seed" / "assets" / "2k_jupiter.jpg").read_bytes()).decode()
def ov_jup(span):
    i = span.index(jup_key) + len(jup_key)
    j = span.index("'", i)
    return span[:i] + jup_b64 + span[j:]

env = dict(os.environ, OPENSSL_CONF="/dev/null")
reports, normalized = [], []
for name, donor in DONORS.items():
    text = (OUT / name).read_text(encoding="utf-8")
    data = text.encode("utf-8")
    missing = [lbl for lbl, m in MARKERS if m not in text]
    missing += [lbl for lbl, m in ABSENT if m in text]
    tex_ok = ov_jup(TEX_RE.search(text).group(0)) == ov_jup(TEX_RE.search(donor.read_text(encoding="utf-8")).group(0))
    block = max((m.group(1) for m in re.finditer(r"<script>(.*?)</script>", text, re.S)), key=len)
    (OUT / "chk.js").write_text(block, encoding="utf-8")
    rc = subprocess.run(["node", "--check", str(OUT / "chk.js")], capture_output=True, env=env).returncode
    (OUT / "chk.js").unlink()
    normalized.append(TEX_RE.sub("TEXB64", text))
    reports.append({"build": name, "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "tex_payload_matches_donor": tex_ok,
                    "missing_markers": missing, "node_check": rc})
    print(f"{name:42s} bytes={len(data):>9} tex_donor={tex_ok} markers_missing={missing} node={rc}")

identical = len(set(normalized)) == 1
# seed parity: the regenerated master's application code must equal seed/index.html
# (payloads aside) - the seed is the tree tip, the pipeline must reproduce it.
seedp = ROOT / "solar-system" / "seed" / "index.html"
parity = None
if seedp.exists():
    sn = TEX_RE.sub("TEXB64", seedp.read_text(encoding="utf-8"))
    parity = all(n == sn for n in normalized)
verification = {"builds": reports, "normalized_application_code_identical": identical,
                "seed_parity": parity}
(OUT / "verification.json").write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
print("normalized application code identical across builds:", identical)
print("seed parity (app code == seed/index.html):", parity)
