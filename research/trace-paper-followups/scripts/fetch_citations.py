#!/usr/bin/env python3
"""Fetch papers that CITE a seed paper, via the Semantic Scholar Graph API.

No API key needed (unauthenticated allows ~5000 req / 5 min; set S2_API_KEY for
higher limits). Output is a clean JSON list of citing-paper records that later
stages (judging, verification, download) consume.

Usage:
    python fetch_citations.py 2410.00037 --since-year 2024 --out citations.json
    python fetch_citations.py ARXIV:2410.00037 --out citations.json
    python fetch_citations.py 10.48550/arXiv.2410.00037 --out citations.json   # DOI also works
"""
import os, sys, time, json, argparse, datetime, urllib.request, urllib.parse, urllib.error, ssl

S2 = "https://api.semanticscholar.org/graph/v1"
FIELDS = "intents,isInfluential,title,abstract,year,venue,url,citationCount,publicationDate,externalIds,authors"

FRESH_MONTHS = 6        # papers this recent can't have a fair citation count yet
VELOCITY_FLOOR = 4      # months added to the denominator to damp brand-new spikes


def _ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


def normalize_seed(seed: str) -> str:
    """Accept a bare arXiv id, an ARXIV:/DOI:/S2 id, etc. Bare NNNN.NNNNN -> ARXIV:."""
    s = seed.strip()
    if "/" in s or ":" in s:               # already a qualified id (DOI:, ARXIV:, etc.)
        return s
    head = s.split("v")[0]                  # modern arXiv id e.g. 2410.00037 (optionally vN)
    if head.replace(".", "").isdigit() and "." in head:
        return "ARXIV:" + s
    return s                                # assume it's already an S2 paper id


def fetch(seed, ctx):
    headers = {"x-api-key": os.environ["S2_API_KEY"]} if os.getenv("S2_API_KEY") else {}
    out, offset, limit = [], 0, 1000
    while True:
        params = urllib.parse.urlencode({"fields": FIELDS, "offset": offset, "limit": limit})
        url = f"{S2}/paper/{urllib.parse.quote(seed, safe=':')}/citations?{params}"
        req = urllib.request.Request(url, headers={**headers, "User-Agent": "trace-paper-followups"})
        try:
            raw = urllib.request.urlopen(req, timeout=60, context=ctx).read()
        except urllib.error.HTTPError as e:
            if e.code == 429:                # rate limited -> wait, retry same offset
                time.sleep(5); continue
            raise
        data = json.loads(raw)
        out.extend(data.get("data", []))
        nxt = data.get("next")
        if nxt is None:
            break
        offset = nxt
        if offset >= 9999:                   # S2 offset pagination caps ~10k
            sys.stderr.write("WARNING: hit the 10k offset cap; use the S2 bulk dataset for the rest.\n")
            break
        time.sleep(1)                        # be polite
    return out


TIER_RANK = {"high": 0, "medium": 1, "low": 2}


def triage_tier(intents, influential):
    """Cheap prior on whether a citer is a real follow-up, from S2's own signals.

    methodology-intent or `isInfluential` citations tend to actually use or build
    on the seed (the extends/improves candidates); result-intent typically
    compares against it; background-only is usually a passing mention. Papers
    with no intent labels land in the middle so they're never buried unread.
    This is a reading-order prior, not a verdict — the abstract still decides.
    """
    s = {i.lower() for i in (intents or [])}
    if influential or "methodology" in s:
        return "high"
    if "result" in s:
        return "medium"
    if s == {"background"}:
        return "low"
    return "medium"


def age_months(date_str, year, today):
    """Months since publication, preferring a real date over year-granularity.

    Returns (months, source) where source is 'date' | 'year' | 'none'. Year-only
    can't place a paper within its year, so it's flagged and never trusted for
    freshness (a January paper isn't 'fresh' just because the year is current).
    """
    if date_str:
        try:
            d = datetime.date.fromisoformat(date_str)
            return max((today.year - d.year) * 12 + (today.month - d.month), 0), "date"
        except ValueError:
            pass
    if year:
        return max((today.year - year) * 12 + (today.month - 7), 0), "year"  # mid-year guess
    return None, "none"


def flatten(cits, since_year, today=None):
    today = today or datetime.date.today()
    rows = []
    for c in cits:
        p = c.get("citingPaper", {}) or {}
        yr = p.get("year")
        if since_year and (not yr or yr < since_year):
            continue
        intents = c.get("intents") or []
        influential = c.get("isInfluential")
        cites = p.get("citationCount")
        am, src = age_months(p.get("publicationDate"), yr, today)
        # Age-adjusted notability: citations per month of exposure, smoothed so a
        # 1-month paper with 2 cites doesn't outrank everything. None when undated.
        score = round((cites or 0) / (am + VELOCITY_FLOOR), 4) if am is not None else None
        # 'fresh' = too new for a fair citation count; judged on abstract, not cites.
        # Requires a real date — year-granularity can't tell a fresh paper from a
        # 10-month-old one in the same year.
        fresh = src == "date" and am is not None and am <= FRESH_MONTHS
        rows.append({
            "arxiv": (p.get("externalIds") or {}).get("ArXiv"),
            "title": p.get("title"),
            "year": yr,
            "venue": p.get("venue"),
            "cites": cites,
            "age_months": am,
            "age_source": src,
            "score": score,
            "fresh": fresh,
            "url": p.get("url"),
            "intents": intents,
            "isInfluential": influential,
            "triage": triage_tier(intents, influential),
            "abstract": p.get("abstract"),
        })
    # Order for the human judging pass. Within each triage tier, surface fresh
    # papers first (newest first) — citation-count ranking is structurally unfair
    # to them — then mature papers by age-adjusted velocity, not raw count, so an
    # old paper isn't favored merely for having had longer to accumulate cites.
    def sort_key(r):
        if r["fresh"]:
            return (TIER_RANK[r["triage"]], 0, r["age_months"])
        return (TIER_RANK[r["triage"]], 1, -(r["score"] or 0))
    rows.sort(key=sort_key)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("seed", help="Seed paper: arXiv id, ARXIV:id, DOI, or S2 paper id")
    ap.add_argument("--since-year", type=int, default=None, help="Keep citing papers from this year onward")
    ap.add_argument("--out", default="citations.json")
    args = ap.parse_args()

    seed = normalize_seed(args.seed)
    cits = fetch(seed, _ctx())
    rows = flatten(cits, args.since_year)
    json.dump(rows, open(args.out, "w"), ensure_ascii=False, indent=2)
    tiers = {"high": 0, "medium": 0, "low": 0}
    for r in rows:
        tiers[r["triage"]] += 1
    print(f"seed: {seed}")
    print(f"total citing papers pulled: {len(cits)}")
    print(f"kept (since_year={args.since_year}): {len(rows)}")
    print(f"with abstract: {sum(1 for r in rows if r.get('abstract'))} | with arXiv id: {sum(1 for r in rows if r.get('arxiv'))}")
    fresh = sum(1 for r in rows if r.get("fresh"))
    undated = sum(1 for r in rows if r.get("age_source") == "none")
    print(f"triage (judge in this order): high={tiers['high']} medium={tiers['medium']} low={tiers['low']}"
          "  (high = influential/methodology citers; low = background-only, usually passing mentions)")
    print(f"fresh (<={FRESH_MONTHS}mo, judge on abstract not cites): {fresh}"
          + (f"  | undated (ranked by velocity=0, flagged): {undated}" if undated else ""))
    print(f"saved -> {args.out}")


if __name__ == "__main__":
    main()
