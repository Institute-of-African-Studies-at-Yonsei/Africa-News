"""Collects news, academic papers and reports on AI & digital infrastructure in Africa.
Run daily by GitHub Actions. Results accumulate in resources.json (deduplicated by URL).
Edit the CONFIG section below to change sources, search queries and themes."""
import hashlib, html, json, os, re, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

# ───────────────────────── CONFIG ─────────────────────────
NOW = datetime.now(timezone.utc)
NEWS_START_DATE = datetime(2026, 1, 1, tzinfo=timezone.utc)
PAPER_LOOKBACK_DAYS = 730
KEEP_NEWS_DAYS = 548
OUTPUT, MANUAL = "resources.json", "manual_resources.json"
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "")

OUTLETS = {"BBC": "bbc.com", "The Guardian": "theguardian.com", "Al Jazeera": "aljazeera.com",
           "CNN": "cnn.com", "Semafor": "semafor.com"}
NEWS_QUERIES = [
    'Africa "artificial intelligence"',
    'Africa "AI policy" OR "AI governance" OR "AI regulation"',
    'Africa "data centre" OR "data center" OR "cloud infrastructure"',
    'Africa broadband OR "submarine cable" OR "fibre" OR connectivity policy',
    'Africa "digital infrastructure" OR "digital public infrastructure"',
    'Africa spectrum telecom regulation internet access',
]

COUNTRY_FOCUS = ("South Africa", "Nigeria", "Kenya", "Egypt", "Ghana",
                 "Ethiopia", "Rwanda", "Uganda", "Tanzania", "Morocco")
COUNTRY_NEWS_QUERY_GROUPS = (
    '("artificial intelligence" OR "AI governance" OR "AI policy" OR "AI regulation" OR "AI strategy")',
    '("digital infrastructure" OR "digital public infrastructure" OR "digital identity" OR '
    '"data center" OR "data centre" OR "cloud infrastructure")',
    '(broadband OR connectivity OR telecom OR "mobile network" OR spectrum OR "submarine cable")',
)
COUNTRY_PAPER_QUERY_GROUPS = ("artificial intelligence", "digital infrastructure")

DIRECT_FEEDS = [("TechCabal", "https://techcabal.com/feed/", "News"),
                ("Rest of World", "https://restofworld.org/feed/", "News"),
                ("Africanews", "https://www.africanews.com/feed/rss", "News"),
                ("Disrupt Africa", "https://disrupt-africa.com/feed/", "News"),
                ("Brookings", "https://www.brookings.edu/feed/", "Report")]

PAPER_QUERIES = ["artificial intelligence Africa", "AI governance Africa", "data centres Africa",
                 "digital infrastructure Africa", "broadband connectivity Africa", "cloud computing Africa",
                 "machine learning African languages", "digital public infrastructure Africa"]

ALLOWED_PRIMARY_FIELDS = {
    "computer science", "social sciences", "political science and international relations",
    "political science", "public administration",
}

THEME_RULES = [
    ("AI policy & governance", r"regulat|policy|strateg|governance|ethic|law\b|legislat|framework|AU |african union|data protection|privacy"),
    ("Data centres & cloud", r"data cent|datacent|cloud|hyperscal|colocation|aws|azure|google cloud|equinix|teraco|raxio"),
    ("Connectivity & telecoms", r"broadband|fib(er|re)|submarine|subsea|cable|5g|4g|spectrum|telecom|satellite|starlink|internet|mobile network|connectivity"),
    ("Energy & compute", r"energy|power|electric|grid|solar|gpu|chip|semiconductor|compute"),
    ("Digital public infrastructure", r"digital id|e-government|egovernment|payment|mobile money|fintech|public infrastructure|digital public"),
    ("Startups & investment", r"startup|invest|fund|venture|raise|acqui|unicorn|billion|million"),
    ("Skills & research", r"skill|education|universit|research|train|talent|language|dataset|lab\b"),
    ("AI applications", r"health|agricult|farm|climate|machine learning|generative|chatbot|llm|\bai\b|artificial intelligence"),
]
DEFAULT_THEME = "General"

COUNTRIES = {
    "South Africa": r"south africa|johannesburg|cape town|pretoria", "Nigeria": r"nigeria|lagos|abuja",
    "Kenya": r"kenya|nairobi", "Egypt": r"egypt|cairo", "Ethiopia": r"ethiopia|addis", "Ghana": r"ghana|accra",
    "Rwanda": r"rwanda|kigali", "Morocco": r"morocc|rabat|casablanca", "Tanzania": r"tanzania|dar es salaam",
    "Uganda": r"uganda|kampala", "Senegal": r"senegal|dakar", "Tunisia": r"tunisia|tunis",
    "Algeria": r"algeria|algiers", "Zambia": r"zambia|lusaka", "Zimbabwe": r"zimbabwe|harare",
    "Mozambique": r"mozambique|maputo", "Angola": r"angola|luanda", "DRC": r"\bdrc\b|congo|kinshasa",
    "Côte d'Ivoire": r"ivory coast|côte d.ivoire|abidjan", "Cameroon": r"cameroon", "Namibia": r"namibia",
    "Botswana": r"botswana", "Mauritius": r"mauritius", "Malawi": r"malawi", "Sudan": r"\bsudan\b|khartoum",
    "Somalia": r"somalia", "Mali": r"\bmali\b", "Libya": r"libya", "Djibouti": r"djibouti",
}
AFRICA_RE = re.compile(r"africa|" + "|".join(COUNTRIES.values()) + r"|sahel|sahara", re.I)
# Broad topical matcher is retained for academic-paper screening.
RELEVANT_RE = re.compile(r"\bAI\b|artificial intelligence|AI governance|AI policy|AI adoption|machine learning|generative|\bLLMs?\b|data cent|cloud|hyperscal|"
    r"broadband|fib(er|re)|submarine|subsea|\b[45]G\b|spectrum|telecom|satellite|starlink|internet|connectivity|"
    r"digital|technology cooperation|semiconductor|\bGPUs?\b|compute|fintech|mobile money|cyber|digital learning|digital skills|digital inclusion", re.I)

# News must match a relevant topic and then either a policy/governance signal
# or a concrete infrastructure-development signal.
NEWS_TOPIC_RE = re.compile(
    r"\bartificial intelligence\b|\bAI\b|\bmachine learning\b|\bgenerative AI\b|\bLLMs?\b|"
    r"\bdata cent(?:er|re)s?\b|\bcloud infrastructure\b|\bcloud computing\b|\bhyperscalers?\b|"
    r"\bdigital infrastructure\b|\bdigital public infrastructure\b|\bdigital identity\b|"
    r"\bbroadband\b|\bfib(?:er|re)\b|\bsubmarine cables?\b|\bsubsea cables?\b|"
    r"\binternet access\b|\bconnectivity\b|\btelecommunications?\b|\btelecoms?\b|"
    r"\b(?:4G|5G)\b|\bspectrum\b|\bmobile networks?\b|\bdata sovereignty\b", re.I)
NEWS_POLICY_RE = re.compile(
    r"\bpolicy\b|\bpolicies\b|\bpolicymakers?\b|\bgovernance\b|\bregulat(?:ion|ions|ory|e|es|ed)\b|"
    r"\blegislat(?:ion|ive)\b|\blaw\b|\blaws\b|\bbill\b|\bgovernment\b|\bminister(?:y|ial)?\b|"
    r"\bregulator\b|\bpublic sector\b|\bpublic service\b|\bnational (?:plan|strategy)\b|\bstrategy\b|"
    r"\bframework\b|\bdata protection\b|\bprivacy\b|\bcybersecurity\b|\bdigital rights\b|"
    r"\bsafeguards?\b|\bresponsible AI\b|\bAI safety\b|\bethics?\b|\baffordability\b|"
    r"\buniversal service\b|\bspectrum allocation\b|\bspectrum auction\b|\blicen[cs](?:e|ing|ed)\b|"
    r"\bcompetition\b|\bmarket access\b|\bdigital inclusion\b|\baccess gap\b|\bcoverage gap\b|"
    r"\bpublic investment\b|\bgovernment investment\b|\binfrastructure investment\b|"
    r"\bpublic[- ]private partnership\b|\bprocurement\b|\bsovereignty\b|\bnetwork sharing\b|\binterconnection\b", re.I)
NEWS_INFRA_TOPIC_RE = re.compile(
    r"\bdata cent(?:er|re)s?\b|\bcloud infrastructure\b|\bhyperscalers?\b|"
    r"\bdigital infrastructure\b|\bbroadband\b|\bfib(?:er|re)\b|\bsubmarine cables?\b|"
    r"\bsubsea cables?\b|\binternet access\b|\bconnectivity\b|\btelecommunications?\b|"
    r"\btelecoms?\b|\bmobile networks?\b|\bspectrum\b", re.I)
NEWS_INFRA_DEVELOPMENT_RE = re.compile(
    r"\binfrastructure (?:project|investment|financing|funding|development|build(?:out|ing)?)\b|"
    r"\bdata cent(?:er|re)s? (?:project|investment|financing|funding|construction|expansion|capacity)\b|"
    r"\b(?:network|broadband|connectivity|fibre|fiber|cable|cloud) (?:investment|financing|funding|project|expansion|upgrade|rollout|buildout|deployment|coverage)\b|"
    r"\b(?:investment|financing|funding|project|expansion|upgrade|rollout|buildout|deployment|coverage)\b.{0,60}\b(?:network|broadband|connectivity|fibre|fiber|cable|cloud|data cent(?:er|re)s?)\b|"
    r"\bdata cent(?:er|re)s?\b.{0,60}\b(?:planned|proposed|build|building|construct(?:ion)?|develop(?:ment)?|expand(?:s|ed|ing)?|power|water|capacity)\b|"
    r"\b(?:planned|proposed|build|building|construct(?:ion)?|develop(?:ment)?|expand(?:s|ed|ing)?|power|water|capacity)\b.{0,60}\bdata cent(?:er|re)s?\b|"
    r"\b(?:submarine|subsea) cable landing\b|\blanding station\b|\bnetwork expansion\b|\bnetwork rollout\b|\bnetwork infrastructure\b", re.I)
STOP = set("africa african the and for with from that this into after over amid says said have been its was are has new will than more".split())
# ──────────────────────────────────────────────────────────

def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (AIAfricaDatabase/1.0)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except Exception as e:
        print(f"  ! {url[:90]} -> {e}")

def clean(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()

def primary_topic_in_scope(work):
    """Keep papers only when OpenAlex's primary topic is in an allowed field."""
    primary_topic = work.get("primary_topic") or {}
    field = (primary_topic.get("field") or {}).get("display_name", "")
    return field.strip().casefold() in ALLOWED_PRIMARY_FIELDS

def parse_date(s):
    if not s: return None
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try: d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception: return None
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)

def theme_of(text):
    for name, pat in THEME_RULES:
        if re.search(pat, text, re.I): return name
    return DEFAULT_THEME

def country_of(text):
    hits = [c for c, p in COUNTRIES.items() if re.search(p, text, re.I)]
    return hits[0] if len(hits) == 1 else ("Multiple countries" if hits else "Pan-African")

def news_in_scope(text):
    """Keep topical news with policy relevance or tangible infrastructure development."""
    if not NEWS_TOPIC_RE.search(text):
        return False
    return bool(NEWS_POLICY_RE.search(text) or
                (NEWS_INFRA_TOPIC_RE.search(text) and NEWS_INFRA_DEVELOPMENT_RE.search(text)))

def keywords_of(title):
    w = re.sub(r"[^a-z\s]", " ", title.lower()).split()
    return [x for x in w if len(x) > 3 and x not in STOP][:4]

def make(title, desc, url, date, rtype, source, authors=""):
    url = canonical_url(url)
    text = f"{title} {desc}"
    return {"id": hashlib.sha1(url.encode()).hexdigest()[:12], "title": title, "desc": desc[:300],
            "url": url, "date": date.strftime("%Y-%m-%d"), "type": rtype, "source": source,
            "theme": theme_of(text), "country": country_of(text), "authors": authors,
            "keywords": keywords_of(title)}

def rss_items(content):
    try: root = ET.fromstring(content)
    except Exception: return
    for it in root.iter():
        if it.tag.split("}")[-1] not in ("item", "entry"): continue
        f = {c.tag.split("}")[-1]: c for c in it}
        link = f["link"].text if "link" in f and f["link"].text else (f["link"].get("href") if "link" in f else "")
        txt = lambda k: clean(f[k].text) if k in f else ""
        yield (txt("title"), txt("description") or txt("summary"), (link or "").strip(),
               txt("pubDate") or txt("published") or txt("updated"), f.get("source"))

def collect_news():
    out = []
    start_date = NEWS_START_DATE.date()
    google_date_filter = f"after:{(start_date - timedelta(days=1)).isoformat()}"
    for outlet, domain in OUTLETS.items():
        queries = [(q, None) for q in NEWS_QUERIES]
        queries.extend((f"{group} AND ({country})", country)
                       for country in COUNTRY_FOCUS for group in COUNTRY_NEWS_QUERY_GROUPS)
        for q, country in queries:
            qs = urllib.parse.urlencode({"q": f"{q} {google_date_filter} site:{domain}", "hl": "en", "gl": "US", "ceid": "US:en"})
            data = get(f"https://news.google.com/rss/search?{qs}")
            for title, desc, link, pub, _ in rss_items(data or b""):
                title = re.sub(r"\s+-\s+[^-]+$", "", title)  # drop outlet suffix
                d = parse_date(pub)
                geography_matches = (AFRICA_RE.search(title) if country is None
                                     else re.search(COUNTRIES[country], title, re.I))
                if d and d >= NEWS_START_DATE and d <= NOW and link and geography_matches and news_in_scope(f"{title} {desc}"):
                    out.append(make(title, desc, link, d, "News", outlet))
    for name, url, rtype in DIRECT_FEEDS:
        for title, desc, link, pub, _ in rss_items(get(url) or b""):
            d, text = parse_date(pub), f"{title} {desc}"
            if d and NEWS_START_DATE <= d <= NOW and link and AFRICA_RE.search(text) and news_in_scope(text):
                out.append(make(title, desc, link, d, rtype, name))
    return out

def abstract_of(inv):
    pos = {i: w for w, ix in (inv or {}).items() for i in ix}
    return " ".join(pos[i] for i in sorted(pos))

def collect_papers():
    out, since = [], (NOW - timedelta(days=PAPER_LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    queries = [(q, None) for q in PAPER_QUERIES]
    queries.extend((f"{topic} {country}", country)
                   for country in COUNTRY_FOCUS for topic in COUNTRY_PAPER_QUERY_GROUPS)
    for q, country in queries:
        params = {"search": q, "filter": f"from_publication_date:{since},type:article|preprint|book-chapter",
                  "sort": "relevance_score:desc", "per-page": 25}
        if CONTACT_EMAIL: params["mailto"] = CONTACT_EMAIL
        data = get("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
        for w in (json.loads(data).get("results", []) if data else []):
            title, abs_ = clean(w.get("title")), clean(abstract_of(w.get("abstract_inverted_index")))
            text = f"{title} {abs_}"
            loc = w.get("primary_location") or {}
            url = w.get("doi") or loc.get("landing_page_url") or w.get("id")
            d = parse_date(w.get("publication_date"))
            geography_matches = (AFRICA_RE.search(text) if country is None
                                 else re.search(COUNTRIES[country], text, re.I))
            if not (title and url and d and geography_matches and RELEVANT_RE.search(text)
                    and primary_topic_in_scope(w)): continue
            authors = ", ".join(a["author"]["display_name"] for a in w.get("authorships", [])[:4])
            if len(w.get("authorships", [])) > 4: authors += " et al."
            rec = make(title, abs_, url, d, "Academic paper", (loc.get("source") or {}).get("display_name") or "OpenAlex", authors)
            rec["citation_count"], rec["openalex_id"] = w.get("cited_by_count", 0), w.get("id", "")
            out.append(rec)
    return out

# ── Duplicates ──────────────────────────────────────────────────────────────
def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()

def canonical_url(u):
    """One spelling per link: DOIs lower-cased, tracking parameters, fragments and trailing slashes removed."""
    u = (u or "").strip()
    m = re.match(r"https?://(?:dx\.)?doi\.org/(.+)", u, re.I)
    if m: return "https://doi.org/" + m.group(1).lower()
    try: p = urllib.parse.urlsplit(u)
    except ValueError: return u
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
         if not (k.lower().startswith("utm_") or k.lower() in ("fbclid", "gclid", "ref", "ref_src"))]
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/") or "/", urllib.parse.urlencode(q), ""))

def _is_repository(source):
    s = (source or "").lower()
    return bool(re.match(r"hal\b", s)) or any(w in s for w in ("zenodo", "arxiv", "ssrn", "research square", "preprints",
            "osf", "figshare", "techrxiv", "researchgate", "openalex", "repository", "semantic scholar"))

def _score(r):
    """Which copy to keep: hand-picked > has a DOI > more citations > journal rather than repository > longer summary."""
    return (bool(r.get("manual")), r.get("url", "").startswith("https://doi.org/"), r.get("citation_count") or 0,
            not _is_repository(r.get("source")), len(r.get("desc", "")))

def _title_key(r):
    if r.get("type") != "Academic paper": return None
    t = norm_title(r.get("title"))
    if not t: return None
    if len(t) >= 30: return t
    first = (r.get("authors") or "").split(",")[0].split()  # short titles also need the same year and first author
    return f'{t}|{r.get("date", "")[:4]}|{first[-1].lower() if first else ""}'

def _collapse(items, keyfn):
    best, loose = {}, []
    for r in items:
        k = keyfn(r)
        if k is None: loose.append(r)
        elif k not in best or _score(r) > _score(best[k]): best[k] = r
    return loose + list(best.values())

def dedupe(resources):
    """Remove duplicates (same link, or the same paper held in several repositories). Runs on every update."""
    resources = _collapse(resources, lambda r: canonical_url(r["url"]) if r.get("url") else None)
    return _collapse(resources, _title_key)

# ── Citation counts (OpenAlex) ───────────────────────────────────────────────
def refresh_citations(papers):
    """Update citation counts for every paper identified by DOI or OpenAlex ID, 50 per request."""
    groups = {"doi": {}, "openalex": {}}
    for r in papers:
        u = r.get("url", "")
        if u.startswith("https://doi.org/"):
            d = u[len("https://doi.org/"):].lower()
            if "," not in d and "|" not in d: groups["doi"].setdefault(d, []).append(r)
        elif r.get("openalex_id"):
            groups["openalex"].setdefault(r["openalex_id"].rsplit("/", 1)[-1], []).append(r)
    for kind, table in groups.items():
        keys = list(table)
        for i in range(0, len(keys), 50):
            chunk = keys[i:i + 50]
            vals = ["https://doi.org/" + k for k in chunk] if kind == "doi" else chunk
            params = {"filter": f"{kind}:" + "|".join(vals), "select": "id,doi,cited_by_count", "per-page": 50}
            if CONTACT_EMAIL: params["mailto"] = CONTACT_EMAIL
            data = get("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
            try: results = json.loads(data).get("results", []) if data else []
            except ValueError: results = []
            for w in results:
                key = ((w.get("doi") or "")[len("https://doi.org/"):].lower() if kind == "doi"
                       else (w.get("id") or "").rsplit("/", 1)[-1])
                for r in table.get(key, []): r["citation_count"] = w.get("cited_by_count", 0)

def load(path, default):
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception: return default

def main():
    existing = {r["id"]: r for r in load(OUTPUT, {}).get("resources", [])}
    n_before = len(existing)
    new = collect_news() + collect_papers()
    for r in new:
        old = existing.setdefault(r["id"], r)
        if old is not r and r["type"] == "Academic paper":  # papers seen again: refresh citation data
            old.update({k: r[k] for k in ("citation_count", "openalex_id") if r.get(k) is not None})
    manual = load(MANUAL, [])
    hidden = {m["url"] for m in manual if m.get("hidden") and m.get("url")}
    for m in manual:  # hand-picked resources: explicit tags override auto-tagging
        if m.get("hidden") or not (m.get("title") and m.get("url")):
            continue  # "hidden" stubs only exist to remove an entry; incomplete rows are skipped
        d = parse_date(m.get("date", "")) or NOW
        r = make(m["title"], m.get("desc", ""), m["url"], d, m.get("type", "Report"), m.get("source", ""), m.get("authors", ""))
        r.update({k: m[k] for k in ("theme", "country") if k in m})
        r["manual"] = True
        existing[r["id"]] = r  # manual entries always win
    added = len(existing) - n_before
    existing = {k: v for k, v in existing.items() if v["url"] not in hidden}  # drop entries marked hidden
    start_date = NEWS_START_DATE.strftime("%Y-%m-%d")
    # Keep only qualifying news published from 2026-01-01 onward; this also
    # removes pre-2026 news and old items that fail the current relevance rules.
    res = [r for r in existing.values()
           if r["type"] != "News" or (r["date"] >= start_date and news_in_scope(f"{r.get('title', '')} {r.get('desc', '')}"))]
    res = dedupe(res)
    refresh_citations([r for r in res if r["type"] == "Academic paper"])
    res.sort(key=lambda r: r["date"], reverse=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump({"updated": NOW.strftime("%Y-%m-%d %H:%M UTC"), "count": len(res), "resources": res}, f, ensure_ascii=False, indent=1)
    print(f"Done: {added} new, {len(res)} total.")

# ── Theme keywords, extra searches and sector-aware filters (see themes.json / themes_config.py) ──
from themes_config import (THEME_RULES, DEFAULT_THEME, theme_of, RELEVANT_RE, EXCLUDE_RE, THEME_CORE_RE,
                           EXTRA_FIELDS, EXTRA_NEWS_QUERIES, EXTRA_PAPER_QUERIES)
NEWS_QUERIES = NEWS_QUERIES + EXTRA_NEWS_QUERIES      # keeps the queries above, adds the new ones
PAPER_QUERIES = PAPER_QUERIES + EXTRA_PAPER_QUERIES

# Keep the strict news rule, but also admit items with a specific phrase from the new themes
# (digital literacy, fintech, digital health, agritech, tech hubs...).
_strict_news_in_scope = news_in_scope
def news_in_scope(text):
    if EXCLUDE_RE.search(text): return False
    return bool(THEME_CORE_RE.search(text)) or _strict_news_in_scope(text)

# Same idea for papers: Medicine, Agriculture, Environment, Energy, Engineering and Economics papers
# are admitted only when they contain one of those specific phrases.
_strict_field_check = primary_topic_in_scope
def primary_topic_in_scope(work):
    if _strict_field_check(work): return True
    field = ((work.get("primary_topic") or {}).get("field") or {}).get("display_name", "").strip().casefold()
    text = f'{clean(work.get("title"))} {clean(abstract_of(work.get("abstract_inverted_index")))}'
    return field in EXTRA_FIELDS and bool(THEME_CORE_RE.search(text))

if __name__ == "__main__":
    main()
