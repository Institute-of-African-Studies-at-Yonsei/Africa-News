"""Themes, keywords and search queries for the resource database.
Edit themes.json to change themes/keywords. Edit the query lists below to change what gets collected.
Run by fetch_resources.py (see README note) and, on its own, re-tags resources.json:  python themes_config.py"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "themes.json"), encoding="utf-8") as f:
    THEMES = json.load(f)
DEFAULT_THEME = "General"

def _rx(term):
    """'*' at the end = any word ending. ALL-CAPS terms (AI, TVET, 5G) are case-sensitive. Spaces also match hyphens."""
    letters = re.sub(r"[^A-Za-z]", "", term)
    body = re.escape(term.rstrip("*")).replace("\\ ", r"[\s-]")
    body = r"\b" + body + (r"\w*" if term.endswith("*") else r"\b")
    return f"(?-i:{body})" if letters and letters.isupper() else body

_AUTO = [(t["name"], [(re.compile(_rx(x), re.I), 2 if " " in x else 1) for x in t.get("terms", [])])
         for t in THEMES if t.get("auto", True)]

def theme_of(text):
    """Score every theme (multi-word terms count double); the best score wins, ties go to the earlier theme."""
    best, top = DEFAULT_THEME, 0
    for name, rules in _AUTO:
        s = sum(w for rx, w in rules if rx.search(text))
        if s > top:
            best, top = name, s
    return best

THEME_RULES = [(t["name"], "|".join(_rx(x) for x in t.get("terms", []))) for t in THEMES if t.get("auto", True)]

# ── FOCUS: gender ── supports the optional Focus filter (focus.js). Delete this block (and the three
# "+ FOCUS_..." additions further down) if you drop that filter.
FOCUS_CORE = ["gender digital divide", "digital gender divide", "digital gender gap", "mobile gender gap", "women in tech*",
              "women in STEM", "women in AI", "girls in STEM", "girls in coding", "technology-facilitated gender",
              "online gender-based violence", "online violence against women"]
FOCUS_NEWS_QUERIES = [
    'Africa "gender digital divide" OR "women in tech" OR "women in STEM" OR "women in AI"',
    'Africa women OR girls AI OR digital OR "mobile money" OR fintech',
    'Africa "online violence" women OR "technology-facilitated" gender',
]
FOCUS_PAPER_QUERIES = [
    '"gender digital divide" AND Africa', '(women OR gender) AND ("artificial intelligence" OR AI) AND Africa',
    '("women entrepreneurs" OR "women-led") AND (digital OR "mobile money") AND Africa',
    '"online violence" AND women AND Africa', '("women in STEM" OR "girls in STEM") AND Africa',
]

# An item is relevant if it mentions a general digital/AI word OR a theme's self-sufficient ("core") term.
# Weak terms (TVET, STEM, startups, World Bank...) only help choose the theme; they never admit an item on their own.
_BASE = ["AI", "artificial intelligence", "machine learning", "generative*", "LLM", "LLMs", "cloud computing", "hyperscal*",
         "broadband", "fiber", "fibre", "submarine cable*", "subsea cable*", "5G", "4G", "spectrum", "telecom*", "satellite*",
         "Starlink", "internet", "connectivity", "digital*", "semiconductor*", "GPU", "GPUs", "comput*", "fintech",
         "mobile money", "cyber*", "technology cooperation"]
_CORE = [c for t in THEMES if t.get("auto", True) for c in t.get("core", [])] + FOCUS_CORE
RELEVANT_RE = re.compile(r"^(?!.*\bafrican[- ]americans?\b)(?=.*(?:" + "|".join(_rx(x) for x in _BASE + _CORE) + "))", re.I | re.S)

# Specific phrases of the four professor-driven themes (education, public infrastructure & governance, sectors, innovation).
# Used to let on-topic items through the stricter news/paper filters in fetch_resources.py.
EXCLUDE_RE = re.compile(r"\bafrican[- ]americans?\b", re.I)
_NEW = {"Digital education & research", "Digital public infrastructure & governance",
        "Sectoral digital transformation", "Innovation ecosystem & international cooperation"}
THEME_CORE_RE = re.compile("|".join(_rx(x) for x in [c for t in THEMES if t["name"] in _NEW for c in t.get("core", [])] + FOCUS_CORE), re.I)
# OpenAlex fields normally excluded by fetch_resources.py, allowed only when THEME_CORE_RE also matches
EXTRA_FIELDS = {"engineering", "energy", "medicine", "health professions", "agricultural and biological sciences",
                "environmental science", "economics, econometrics and finance", "business, management and accounting",
                "decision sciences"}

NEWS_QUERIES = [
    'Africa "artificial intelligence"', 'Africa "data centre" OR "data center"',
    'Africa broadband OR "submarine cable" OR fibre', 'Africa "digital infrastructure"',
    'Africa "digital literacy" OR "digital skills" OR TVET',
    'Africa AI "higher education" OR university OR "AI lab" OR "research hub"',
    'Africa "digital ID" OR "e-government" OR "digital government"',
    'Africa "mobile money" OR fintech OR "digital payments"',
    'Africa "data protection" OR cybersecurity OR "AI regulation" OR "AI policy"',
    'Africa "digital health" OR telemedicine OR "health AI"',
    'Africa agritech OR "digital agriculture" OR "precision agriculture" OR AI farmers',
    'Africa edtech OR "e-learning" OR "AI in education"',
    'Africa "climate tech" OR "smart grid" OR "mini-grid" OR solar digital',
    'Africa "tech hub" OR "tech startup" OR "venture capital" AI OR digital',
    'Africa "African Development Bank" OR "World Bank" OR "digital ODA" digital OR AI',
]
PAPER_QUERIES = [
    "artificial intelligence Africa", "AI governance Africa", "data centres Africa", "digital infrastructure Africa",
    "broadband connectivity Africa", "cloud computing Africa", "machine learning African languages", "digital public infrastructure Africa",
    '"digital literacy" Africa',
    '(TVET OR "vocational training") AND (digital OR "artificial intelligence") AND Africa',
    '"artificial intelligence" AND "higher education" AND Africa',
    '(STEM OR "computer science") AND "artificial intelligence" AND Africa',
    '("research collaboration" OR "research partnership") AND "artificial intelligence" AND Africa',
    '"digital identity" AND Africa', '("mobile money" OR fintech OR "digital payments") AND Africa',
    '("e-government" OR "digital government") AND Africa', '"data protection" AND Africa',
    '("AI regulation" OR "AI ethics" OR "AI governance") AND Africa', 'cybersecurity AND Africa',
    '"digital health" AND Africa', '(agritech OR "digital agriculture" OR "precision agriculture") AND Africa',
    '(edtech OR "educational technology") AND Africa', '("climate tech" OR "smart grid") AND Africa',
    '("tech hubs" OR "startup ecosystem") AND Africa', '("development finance" OR "official development assistance") AND digital AND Africa',
]

EXTRA_NEWS_QUERIES = NEWS_QUERIES[4:] + FOCUS_NEWS_QUERIES    # everything after the 4 original queries
EXTRA_PAPER_QUERIES = PAPER_QUERIES[8:] + FOCUS_PAPER_QUERIES  # everything after the 8 original queries

def retag(path="resources.json", manual="manual_resources.json"):
    """Re-apply the current theme rules to everything in resources.json, except entries whose theme is set by hand."""
    with open(os.path.join(HERE, path), encoding="utf-8") as f:
        data = json.load(f)
    try:
        with open(os.path.join(HERE, manual), encoding="utf-8") as f:
            fixed = {m["url"] for m in json.load(f) if m.get("theme")}
    except Exception:
        fixed = set()
    changed = 0
    for r in data.get("resources", []):
        if r.get("url") in fixed:
            continue
        new = theme_of(f'{r.get("title", "")} {r.get("desc", "")}')
        if new != r.get("theme"):
            r["theme"], changed = new, changed + 1
    with open(os.path.join(HERE, path), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"Re-tagged {changed} of {len(data.get('resources', []))} resources.")

if __name__ == "__main__":
    retag()
