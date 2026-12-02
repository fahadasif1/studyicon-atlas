"""Study Icon Atlas build: CSV -> classified rows + geocoded universities/branches -> AES-GCM encrypted data.enc
Usage: python3 build/build.py [source.csv]   (default: newest Applications_*.csv in ../ and ../../all erp data)
Key: ./atlas_key.txt (created if missing, never commit/publish), salt ./atlas_salt.bin"""
import unicodedata, csv, json, os, re, sys, glob, secrets, hashlib
sys.path.insert(0, os.path.dirname(__file__))
from geo import U, PATHWAY, CITY, BRANCH
HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
P = os.path.abspath(os.path.join(HERE, ".."))
src = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(os.path.join(P, "..", "all erp data", "Applications_*.csv")) + glob.glob(os.path.join(P, "Applications_*.csv")), key=lambda f: os.path.basename(f))[-1]
print("source:", src)
rows = [r for r in csv.DictReader(open(src, encoding="utf-8-sig")) if r["Project"] == "Study Icon"]

STAGES = ["Draft", "Processing", "Compliance Check 1", "Compliance Check 2", "UOL", "Acceptance", "Deposited", "COL", "VISA Applied", "VISA Granted", "Enrolled", "Lost"]
MONN = ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
MON = {m: i for i, m in enumerate(MONN) if m}
LEVELS = [("PhD / DBA", r"\bph\.?d\b|doctor|\bdba\b"), ("MBA", r"\bmba\b|master of business"), ("LLM", r"\bllm\b"),
  ("Postgraduate (MSc/MA/MRes)", r"\bm\.?sc\b|\bm\.?a\b|\bmres\b|\bmeng\b|master|\bmpa\b|\bmph\b|\bmed\b|\bpgce\b|postgraduate|\bpgd\b|\bpgcert\b"),
  ("Undergraduate (BSc/BA/BEng)", r"\bb\.?sc\b|\bb\.?a\b|\bbeng\b|\bllb\b|bachelor|\bbba\b|undergraduate"),
  ("Foundation / Pathway / Diploma", r"foundation|pathway|diploma|\bbtc\b|\bhnd\b|\bhnc\b|international year|stage (one|two|1|2)|certificate|\bbtec\b|access")]
LV = [(n, re.compile(p, re.I)) for n, p in LEVELS]
def level(c):
    for n, p in LV:
        if p.search(c): return n
    return "Unspecified"

def uni_of(name):
    n = name.strip().lower().replace("univeristy", "university")
    if not n: return None
    for rx, canon, ctry, la, lo in U:
        if rx.search(n): return canon, ctry, la, lo, bool(PATHWAY.search(n))
    return None
unis, uidx, unmapped = [], {}, {}
CITYRX = re.compile(r"(?<![a-z])(" + "|".join(sorted(map(re.escape, CITY), key=len, reverse=True)) + r")(?![a-z])", re.I)

out = []
for r in rows:
    course = r["Course"].strip(); un = r["University"].strip()
    g = uni_of(un)
    if not g and not un:  # blank: recover from the "<name>-<course>-<University-Slug>-" tail of Student Name
        k = r["Student Name"].find("-" + course) if course else -1
        tail = r["Student Name"][k + len(course) + 1:] if k > 0 else ""
        g = uni_of(tail.replace("-", " "))
        if g: un = "(recovered) " + tail.strip("-").replace("-", " ")
    if g:
        canon, ctry, la, lo, pw = g
        if canon not in uidx: uidx[canon] = len(unis); unis.append({"n": canon, "c": ctry, "la": la, "lo": lo})
        ui = uidx[canon]
    else:
        ui = -1; unmapped[un or "(blank)"] = unmapped.get(un or "(blank)", 0) + 1; pw = bool(PATHWAY.search(un.lower()))
    name = r["Student Name"]; i = name.find("-" + course) if course else -1
    name = (name[:i] if i > 0 else name.split("-")[0]).strip()
    st = r["Stage"].strip(); st = st if st in STAGES else "Unknown"
    m = re.match(r"([A-Za-z]{3})[A-Za-z]*\s*(\d{4})?", r["Intake"].strip())
    im = MON.get(m.group(1).upper()) if m else None; iy = int(m.group(2)) if m and m.group(2) else None
    cy = re.search(r"-\s*(\d{4})\s*\(", course)
    created = r["Created At"][:10]
    if im and not iy:
        iy = int(cy.group(1)) if cy else int(created[:4]) + (1 if int(created[5:7]) > im else 0)
    cn = "".join(ch for ch in unicodedata.normalize("NFKD", course.replace("\u0131", "i")) if not unicodedata.combining(ch))
    cities = sorted({c.lower() for c in CITYRX.findall(re.sub(r"\(.*?\)", "", cn))})
    sid = (r["Client Passport"] or r["Client Email"] or name).strip().lower()
    out.append({"id": r["Record ID"], "nm": name, "em": r["Client Email"].strip(), "ph": r["Client Phone"].strip(), "u": ui, "un": un, "co": course,
      "lv": level(course), "st": st, "sr": r["Source"].strip() or "Unknown", "ad": r["Assigned To"].strip() or "Unassigned", "br": r["Branch"].strip() or "Unknown",
      "tg": [t.strip() for t in r["Tag"].split(",") if t.strip()], "in": (f"{MONN[im]} {iy}" if im and iy else (r["Intake"].strip() or "Unknown")),
      "iy": iy, "im": im, "cr": created, "ct": r["Created At"][11:16], "d": int(r["Days at Stage"] or 0), "nt": int(r["Notes Count"] or 0), "tk": int(r["Task Count"] or 0),
      "ci": cities, "pw": pw, "ol": r["Applicant Location"].strip(), "sid": sid})

branches = {b: {"n": b, "la": la, "lo": lo, "c": c} for b, (la, lo, c) in BRANCH.items()}
cities = {k: {"la": v[0], "lo": v[1], "c": v[2]} for k, v in CITY.items()}
data = {"generated": max(o["cr"] for o in out), "source": os.path.basename(src), "stages": STAGES, "unis": unis, "branches": branches, "cities": cities, "rows": out}
print("rows", len(out), "unis", len(unis), "students", len({o['sid'] for o in out}))
print("unmapped universities:", sorted(unmapped.items(), key=lambda x: -x[1]))
print("unmapped branches:", {o['br'] for o in out} - set(BRANCH))
lv = {}
for o in out: lv[o["lv"]] = lv.get(o["lv"], 0) + 1
print("levels", lv)
print("no-city rows", sum(1 for o in out if not o["ci"]), "no intake yr", sum(1 for o in out if not o["iy"]))
os.makedirs(os.path.join(HERE, "_plain"), exist_ok=True)
plain = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode()
open(os.path.join(HERE, "_plain", "data.json"), "wb").write(plain)

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
kp, sp = os.path.join(HERE, "atlas_key.txt"), os.path.join(HERE, "atlas_salt.bin")
if not os.path.exists(kp): open(kp, "w").write(secrets.token_urlsafe(9)); os.chmod(kp, 0o600); print("created new key file")
if not os.path.exists(sp): open(sp, "wb").write(os.urandom(16))
pw = open(kp).read().strip().encode(); salt = open(sp, "rb").read()
aes = AESGCM(PBKDF2HMAC(hashes.SHA256(), 32, salt, 250000).derive(pw))
iv = os.urandom(12)
open(os.path.join(HERE, "docs", "data.enc"), "wb").write(iv + aes.encrypt(iv, plain, None))
open(os.path.join(HERE, "docs", "salt.bin"), "wb").write(salt)
print("encrypted ->", os.path.join(HERE, "docs", "data.enc"), len(plain) // 1024, "KB plain")
