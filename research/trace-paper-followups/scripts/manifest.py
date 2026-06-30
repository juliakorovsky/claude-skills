#!/usr/bin/env python3
"""Maintain a cross-seed manifest so later sessions can FIND and QUERY past traces.

Each trace produces per-seed artifacts (`<slug>_judged.json`, ...). On their own
those are islands: a future run asking "did anyone add video to Moshi?" has no way
to know `moshi_judged.json` exists or that "Moshi" maps to that slug. This script
keeps a single `followups_manifest.json` at the working-dir root — one entry per
traced seed, with its aliases, file paths, verdict counts, snapshot date, and the
union of capability tags seen — so a later LLM can resolve a seed by alias, load
its judged file, and filter by tag/delta without re-running the pipeline.

Run it once at the END of a trace (after `<slug>_judged.json` exists):
    python manifest.py --slug moshi --judged moshi_judged.json --seed moshi_seed.json --since-year 2024

Query is just reading the JSON — no command needed; an LLM scans entries by alias.
"""
import os, json, argparse, datetime


def load(path, default):
    if path and os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slug", required=True, help="Short seed slug, e.g. moshi")
    ap.add_argument("--judged", required=True, help="<slug>_judged.json (verdicts + delta/tags)")
    ap.add_argument("--seed", default=None, help="<slug>_seed.json (name/aliases/arxiv/capabilities)")
    ap.add_argument("--since-year", type=int, default=None, help="Coverage window used by fetch_citations")
    ap.add_argument("--manifest", default="followups_manifest.json")
    args = ap.parse_args()

    judged = load(args.judged, [])
    seed = load(args.seed, {})

    counts = {"total": len(judged), "extends": 0, "improves": 0, "competes": 0, "unrelated": 0}
    tags = set()
    with_code = 0
    for r in judged:
        v = r.get("verdict")
        if v in counts:
            counts[v] += 1
        for t in (r.get("tags") or []):
            tags.add(t)
        if v in ("extends", "improves", "competes") and r.get("code"):
            with_code += 1

    # File paths follow the skill's <slug>_* convention; record only those present.
    base = os.path.dirname(os.path.abspath(args.manifest))
    candidates = {
        "seed": f"{args.slug}_seed.json",
        "citations": f"{args.slug}_citations.json",
        "judged": f"{args.slug}_judged.json",
        "linkcheck": f"{args.slug}_linkcheck.json",
        "comparison": f"{args.slug}_comparison.md",
        "pdfs": f"{args.slug}_pdfs",
    }
    files = {k: v for k, v in candidates.items() if os.path.exists(os.path.join(base, v))}

    entry = {
        "name": seed.get("name", args.slug),
        "aliases": seed.get("aliases", []),
        "arxiv": seed.get("arxiv"),
        "slug": args.slug,
        "date_traced": datetime.date.today().isoformat(),
        "since_year": args.since_year,
        "capabilities": seed.get("capabilities", []),
        "files": files,
        "counts": counts,
        "with_code": with_code,
        "tags_seen": sorted(tags),
    }

    manifest = load(args.manifest, {})
    existed = args.slug in manifest
    manifest[args.slug] = entry  # upsert: re-tracing a seed refreshes its entry
    with open(args.manifest, "w") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"{'updated' if existed else 'added'} '{args.slug}' in {args.manifest}")
    print(f"  aliases: {entry['aliases'] or '(none — add some in <slug>_seed.json)'}")
    print(f"  counts:  {counts}")
    print(f"  with code: {with_code} of {counts['extends'] + counts['improves'] + counts['competes']} follow-ups")
    print(f"  tags:    {entry['tags_seen'] or '(none — judging step should add tags)'}")


if __name__ == "__main__":
    main()
