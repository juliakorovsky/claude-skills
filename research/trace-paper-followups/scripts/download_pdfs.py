#!/usr/bin/env python3
"""Download arXiv PDFs into a folder, safely.

Why the magic-byte check: arXiv occasionally returns an HTML error/placeholder
page instead of a PDF (rate limiting, withdrawn paper). Verifying the bytes start
with %PDF means you never silently save a broken file.

With --in, only papers the model judged a real follow-up
(extends/improves/competes) are downloaded — never `unrelated`, and never an
unjudged paper. So you can't accidentally deep-read off-topic work; feed it a
judged.json, not a raw citations.json. Use --ids to force specific downloads
(e.g. the seed) regardless of verdict.

Re-runs are idempotent: a paper whose valid PDF is already in --dest is skipped
without re-hitting arXiv (pass --force to override). So interrupting and re-running
only fetches what's missing.

Usage:
    python download_pdfs.py --ids 2410.00037,2502.03382 --dest ./pdfs
    python download_pdfs.py --in judged.json --dest ./pdfs --top 10   # relevant-only, velocity-ranked + fresh quota
"""
import os, re, glob, json, time, argparse, ssl, urllib.request


def _ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl._create_unverified_context()


def slug(t, n=55):
    t = re.sub(r"[^A-Za-z0-9 ]", "", t or "").strip()
    return re.sub(r"\s+", "_", t)[:n]


def existing_pdf(dest, aid):
    """Path to an already-downloaded, valid PDF for this arXiv id, else None.

    Makes re-runs idempotent: skip work already done instead of re-hitting arXiv.
    Matches both `<aid>.pdf` and `<aid>_<title>.pdf` (the title slug can differ
    between runs) and only counts a file that actually starts with %PDF, so a
    previously truncated/corrupt save is re-downloaded rather than trusted.
    """
    aid = glob.escape(aid)
    for cand in glob.glob(os.path.join(dest, aid + ".pdf")) + glob.glob(os.path.join(dest, aid + "_*.pdf")):
        try:
            with open(cand, "rb") as f:
                if f.read(4) == b"%PDF":
                    return cand
        except OSError:
            pass
    return None


# A paper is only worth deep-reading if the model judged it an actual follow-up.
# competes counts (parallel work in the same space); unrelated never does.
RELEVANT_VERDICTS = {"extends", "improves", "competes"}


def filter_relevant(rows):
    """Keep only papers judged relevant; never deep-read unrelated/unjudged work.

    Relevance is the *model's* call (the `verdict` field on judged.json) — this is
    the gate that makes the velocity/freshness ranking operate on follow-ups only,
    so a high-velocity or recent-but-off-topic paper can't sneak into the
    downloads. A **missing** verdict counts as unjudged and is skipped: we don't
    download papers whose relevance was never established (e.g. a raw, un-judged
    citations.json fed in by mistake). Returns (kept, skipped_by_reason).
    """
    kept, skipped = [], {"unrelated": 0, "unjudged": 0}
    for r in rows:
        v = r.get("verdict")
        if v in RELEVANT_VERDICTS:
            kept.append(r)
        else:
            skipped["unrelated" if v == "unrelated" else "unjudged"] += 1
    return kept, skipped


def select(rows, top, fresh_frac):
    """Pick which papers to deep-read: velocity-ranked, with a fresh-paper quota.

    Ranking by age-adjusted velocity (`score`) instead of raw cites stops old
    papers from winning just for having accumulated longer; reserving a fraction
    of slots for `fresh` (recent) papers ensures a brand-new follow-up — which has
    near-zero cites through no fault — still gets deep-read. Falls back to raw
    cites for records produced before scoring existed.
    """
    rank = lambda r: r["score"] if r.get("score") is not None else (r.get("cites") or 0)
    if not top:
        return sorted(rows, key=rank, reverse=True)
    fresh = sorted((r for r in rows if r.get("fresh")),
                   key=lambda r: (r.get("age_months") if r.get("age_months") is not None else 999))
    n_fresh = min(len(fresh), round(top * fresh_frac))
    picked = fresh[:n_fresh]
    picked_ids = {id(r) for r in picked}
    mature = sorted((r for r in rows if id(r) not in picked_ids), key=rank, reverse=True)
    picked += mature[:top - len(picked)]                   # fill the rest by velocity
    return picked


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", help="JSON list with 'arxiv' (+ optional 'title','cites')")
    ap.add_argument("--ids", help="Comma-separated arXiv ids")
    ap.add_argument("--dest", default="./pdfs")
    ap.add_argument("--top", type=int, default=None, help="With --in: only the N best (velocity-ranked)")
    ap.add_argument("--fresh-frac", type=float, default=0.34,
                    help="With --top: reserve ~this fraction of slots for fresh (recent) papers")
    ap.add_argument("--force", action="store_true", help="Re-download even if a valid PDF already exists")
    args = ap.parse_args()

    items = []  # (arxiv, title)
    if args.inp:
        rows = [r for r in json.load(open(args.inp)) if r.get("arxiv")]
        rows, skipped = filter_relevant(rows)
        if skipped["unrelated"] or skipped["unjudged"]:
            print(f"skipped (not deep-read): unrelated={skipped['unrelated']} "
                  f"unjudged/no-verdict={skipped['unjudged']}")
        if not rows and not args.ids:
            print("nothing to download: no paper in --in has a relevant verdict "
                  "(extends/improves/competes). Judge the citations first, or pass explicit --ids.")
        rows = select(rows, args.top, args.fresh_frac)
        items = [(r["arxiv"], r.get("title", "")) for r in rows]
    if args.ids:
        items += [(i.strip(), "") for i in args.ids.split(",")]

    os.makedirs(args.dest, exist_ok=True)
    ctx = _ctx()
    ok, skip, fail = 0, 0, []
    for aid, title in items:
        have = None if args.force else existing_pdf(args.dest, aid)
        if have:
            skip += 1
            print(f"SKIP {aid}  already present ({os.path.basename(have)})")
            continue                          # idempotent: no re-fetch, no politeness sleep
        fn = os.path.join(args.dest, f"{aid}_{slug(title)}.pdf" if title else f"{aid}.pdf")
        url = f"https://arxiv.org/pdf/{aid}.pdf"
        for _ in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                data = urllib.request.urlopen(req, timeout=120, context=ctx).read()
                if data[:4] != b"%PDF":
                    raise ValueError(f"not a PDF ({len(data)} bytes)")
                with open(fn, "wb") as f:
                    f.write(data)
                ok += 1
                print(f"OK  {aid}  {len(data)//1024} KB")
                break
            except Exception as e:
                last = e; time.sleep(5)
        else:
            fail.append((aid, str(last))); print("FAIL", aid, last)
        time.sleep(2)                        # be polite to arXiv
    print(f"\ndownloaded {ok}/{len(items)} into {args.dest}" + (f"  (skipped {skip} already present)" if skip else ""))
    for f in fail:
        print("  failed:", f)


if __name__ == "__main__":
    main()
