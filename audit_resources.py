"""Audit resources.json: duplicates, weak keyword matches and a breakdown by type / theme / source.
Run:  python audit_resources.py      Writes audit_report.md (read this first) and audit_flags.csv (open in Excel/Sheets).
It only reads resources.json; it never changes it."""
import csv, collections, difflib, json, os, re
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(HERE, "resources.json"), encoding="utf-8"))
R = data.get("resources", [])
try: manual = json.load(open(os.path.join(HERE, "manual_resources.json"), encoding="utf-8"))
except Exception: manual = []
ov, base_urls = {m.get("url"): m for m in manual if isinstance(m, dict)}, {r.get("url") for r in R}
R = [{**r, **ov.get(r.get("url"), {})} for r in R] + [m for m in manual if isinstance(m, dict) and m.get("url") not in base_urls]
R = [r for r in R if not r.get("hidden") and r.get("title") and r.get("url")]   # same list the website builds
try: KNOWN = {t["name"] for t in json.load(open(os.path.join(HERE, "themes.json"), encoding="utf-8"))}
except Exception: KNOWN = set()

# Clear, specific signals vs. words that are often used in unrelated senses.
STRONG = re.compile(r"(?-i:\bAI\b)|artificial intelligence|machine learning|deep learning|(?-i:\bLLMs?\b)|large language|data cent(?:er|re)|cloud computing|hyperscal|"
    r"broadband|fib(?:er|re) (?:optic|network|cable)|submarine cable|subsea cable|(?-i:\b[45]G\b)|mobile money|fintech|e-government|telecom|"
    r"digital (?:id\b|identity|public infrastructure|infrastructure|health|literacy|skills|government|payment|economy|transformation|divide|inclusion|platform|technolog)|"
    r"data (?:protection|sovereignty|governance|privacy)|cybersecurity|internet (?:access|penetration|shutdown|governance)|edtech|agritech|tech hub", re.I)
WEAK = re.compile(r"spectrum|satellite|connectivity|internet|comput\w*|digital\w*|cyber\w*|generative|cloud|semiconductor|\bGPUs?\b", re.I)
FALSE_FRIENDS = re.compile(r"autism spectrum|broad[- ]spectrum|spectrum of|electromagnetic spectrum|satellite cells?|habitat connectivity|ecological connectivity|"
    r"functional connectivity|brain connectivity|digital elevation|computational fluid|african[- ]american", re.I)

norm = lambda t: re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()
def canon(u):
    u = (u or "").strip(); m = re.match(r"https?://(?:dx\.)?doi\.org/(.+)", u, re.I)
    if m: return "doi:" + m.group(1).lower()
    p = urlsplit(u); return (p.netloc.lower() + p.path.rstrip("/")).lower()
text = lambda r: f'{r.get("title","")} {r.get("desc","")}'
flags = []
def flag(kind, r, detail=""):
    flags.append([kind, r.get("type",""), r.get("date",""), r.get("source",""), r.get("theme",""), r.get("title",""), r.get("url",""), detail])

# 1. duplicates
by_url, by_title = collections.defaultdict(list), collections.defaultdict(list)
for r in R:
    by_url[canon(r.get("url"))].append(r)
    if len(norm(r.get("title"))) >= 15: by_title[norm(r.get("title"))].append(r)
dup_url = dup_title = 0
for k, g in by_url.items():
    if len(g) > 1: dup_url += len(g) - 1; [flag("duplicate: same link", r, f"{len(g)} copies") for r in g]
for k, g in by_title.items():
    if len(g) > 1 and len({canon(r.get("url")) for r in g}) > 1:
        dup_title += len(g) - 1; [flag("duplicate: same title", r, f"{len(g)} copies, sources: " + "; ".join(sorted({r.get('source','') for r in g}))) for r in g]
blocks = collections.defaultdict(list)
for t in {norm(r.get("title")) for r in R if r.get("title")}:
    w = t.split(); blocks[" ".join(w[:4])].append(t); blocks["~" + " ".join(w[-4:])].append(t)
seen, near = set(), 0
for g in blocks.values():
    for i in range(len(g)):
        for j in range(i + 1, len(g)):
            a, b = g[i], g[j]
            if (a, b) in seen or a == b or len(a) < 25: continue
            seen.add((a, b))
            if difflib.SequenceMatcher(None, a, b).ratio() >= 0.92:
                near += 1
                for r in by_title[a] + by_title[b]: flag("near-duplicate title", r, f"similar to: {a if r in by_title[b] else b}")

# 1b. the same report / index listed once per edition (the website groups these; this shows what it groups)
def _src(s):
    m = re.search(r"\(([A-Za-z0-9& .-]{2,14})\)", s or ""); return re.sub(r"[^a-z0-9]+", "", (m.group(1) if m else (s or "")).lower())
def _series(t):
    x = re.sub(r"\([^)]*\)", " ", t or ""); c = x.find(":")
    if c > 0 and len(x[:c].split()) >= 3: x = x[:c]
    x = re.sub(r"\b(19|20)\d{2}(\s*[-–/]\s*\d{2,4})?\b", " ", x.lower()); x = re.sub(r"\b(edition|ed|vol|volume|no|update|the)\b", " ", x)
    x = re.sub(r"[^a-z0-9]+", " ", x).strip(); return x if len(x.split()) >= 3 else ""
series = collections.defaultdict(list)
for r in R:
    if r.get("type") in ("Report", "Dataset / Index"):
        k = ("s:" + str(r["series"]).lower().strip()) if r.get("series") else _series(r.get("title"))
        if k: series[(k, "" if r.get("series") else _src(r.get("source")))].append(r)
editions = 0
for (k, s_), g in series.items():
    if len(g) > 1: editions += len(g) - 1; [flag("report edition listed separately", r, f"{len(g)} entries in series '{k}'") for r in g]

# 2. weak keyword matches
weak_only = false_friend = 0
for r in R:
    if r.get("type") in ("Dataset / Index",) or r.get("manual"): continue
    t = text(r)
    if FALSE_FRIENDS.search(t): false_friend += 1; flag("likely off-topic wording", r, FALSE_FRIENDS.search(t).group(0))
    elif WEAK.search(t) and not STRONG.search(t):
        weak_only += 1; flag("weak keyword match only", r, "matched: " + ", ".join(sorted({m.lower() for m in WEAK.findall(t)})))

# 3. housekeeping
old_theme = [r for r in R if KNOWN and r.get("theme") not in KNOWN and r.get("theme") != "General"]
general = [r for r in R if r.get("theme") == "General"]
for r in general: flag("theme: General (no theme matched)", r)
no_cit = [r for r in R if r.get("type") == "Academic paper" and r.get("citation_count") in (None, "")]
cnt = lambda f: collections.Counter(f(r) for r in R).most_common()
rows = lambda items, n=25: "\n".join(f"| {k or '(blank)'} | {v} |" for k, v in items[:n])

md = f"""# Resource audit — {len(R)} resources (file updated: {data.get('updated','?')})

## Things to look at first
| Check | Count | Share |
|---|---|---|
| Duplicates: same link | {dup_url} | {dup_url/max(len(R),1):.1%} |
| Duplicates: same title, different link | {dup_title} | {dup_title/max(len(R),1):.1%} |
| Reports / indices listed once per edition (the site groups them) | {editions} | |
| Near-duplicate title pairs (>=92% alike) | {near} | |
| Matched only on an ambiguous word (spectrum, satellite, connectivity, digital, comput*, internet...) | {weak_only} | {weak_only/max(len(R),1):.1%} |
| Wording that usually means something else (autism spectrum, habitat connectivity...) | {false_friend} | |
| Still carrying an old theme label (re-tagging not applied) | {len(old_theme)} | |
| Theme "General" (nothing matched) | {len(general)} | {len(general)/max(len(R),1):.1%} |
| Papers without a citation count | {len(no_cit)} | |

Open **audit_flags.csv** to see every flagged item with its link. "Weak keyword match" rows are candidates, not verdicts: read the title before deciding.

## By type
| Type | Count |
|---|---|
{rows(cnt(lambda r: r.get('type')))}

## By theme
| Theme | Count |
|---|---|
{rows(cnt(lambda r: r.get('theme')))}

## By year-month of publication (newest first)
| Month | Count |
|---|---|
{rows(sorted(cnt(lambda r: (r.get('date') or '')[:7]), reverse=True), 18)}

## Top sources
| Source | Count |
|---|---|
{rows(cnt(lambda r: r.get('source')), 30)}

## Top countries
| Country | Count |
|---|---|
{rows(cnt(lambda r: r.get('country')), 15)}
"""
open(os.path.join(HERE, "audit_report.md"), "w", encoding="utf-8").write(md)
with open(os.path.join(HERE, "audit_flags.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["flag", "type", "date", "source", "theme", "title", "url", "detail"]); w.writerows(sorted(flags))
print(md.split("## By type")[0]); print(f"{len(flags)} flagged rows written to audit_flags.csv")
