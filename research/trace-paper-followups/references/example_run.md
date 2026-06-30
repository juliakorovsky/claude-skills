# Worked example: tracing the follow-ups to a seed paper

A concrete end-to-end run, using seed slug `matcha` and arXiv id `2309.03199`
(Matcha-TTS). Swap the slug and id for any seed you care about.

```bash
cd <working-dir>

# 1. Read the seed first (download + digest it), then write matcha_seed.json
#    capturing its name/aliases/arxiv/what + baseline capabilities/modalities.
python3 scripts/download_pdfs.py --ids 2309.03199 --dest matcha_pdfs
python3 scripts/digest.py matcha_pdfs/2309.03199.pdf --seed Matcha-TTS

# 2. Pull citing papers (recent only)
python3 scripts/fetch_citations.py 2309.03199 --since-year 2024 --out matcha_citations.json
#   -> "total citing papers pulled: <N> / kept: <M> ..."   (figures depend on the seed)

# 3. JUDGE (model-driven): read each abstract in matcha_citations.json, then write
#    matcha_judged.json = the same list with per-paper {"verdict","reason"} plus
#    {"delta","tags"} for every non-"unrelated" paper (what it added vs the seed +
#    capability keywords). verdict in {extends, improves, competes, unrelated}.
#    Read in triage order (high first). Report the tally.

# 4. Verify links
python3 scripts/verify_links.py --in matcha_judged.json --out matcha_linkcheck.json
#   -> "verified: ok=<...> title_mismatch=<...> not_found=<...>"

# 5. Download the top follow-ups to deep-read
python3 scripts/download_pdfs.py --in matcha_judged.json --dest matcha_pdfs --top 10

# 6. Digest them (focused read)
python3 scripts/digest.py --dir matcha_pdfs --seed Matcha-TTS
#   For each PDF: abstract/intro + every "Matcha-TTS" mention + limitations-from-end.

# 7. Write matcha_comparison.md using the per-paper template in SKILL.md.

# 8. Register the trace so a later session can find + query it.
python3 scripts/manifest.py --slug matcha --judged matcha_judged.json \
    --seed matcha_seed.json --since-year 2024
```

## Output files produced
- `matcha_seed.json` — the seed's name/aliases/arxiv/what + baseline capabilities
- `matcha_citations.json` — raw citing papers (triage-ordered, most-likely follow-ups first)
- `matcha_judged.json` — same, plus `verdict` + `reason` for every paper and
  `delta` + `tags` + `code` for the real follow-ups (the queryable contribution
  store; `code` is the implementation repo or `null`)
- `matcha_linkcheck.json` — per-id verification result
- `matcha_pdfs/` — downloaded PDFs of the seed + top follow-ups
- `matcha_comparison.md` — the human-facing write-up
- `followups_manifest.json` — cross-seed index (aliases, files, counts, tags, date)

## What to expect
- The automated keyword/intent filter is noisy — a large fraction of "citing"
  papers only mention the seed in passing or are off-topic. The model-driven
  judging pass is what makes the result trustworthy; don't skip it.
- Some papers have no arXiv id (only a Semantic Scholar page) — those can't be
  bulk-verified or downloaded. List and flag them rather than dropping them.
- Describe the seed from the **seed paper itself**, not from how later papers
  characterize it — secondhand summaries drift, and an inaccurate picture of the
  seed propagates into every comparison. Do step 1 for real.
- Citation counts grow with age, not just value, so the pipeline ranks by
  age-adjusted velocity and flags `fresh` (≤6mo) papers — which are judged on
  their abstract and get a reserved quota in the deep-read set, since a brand-new
  follow-up may show zero cites yet still be the most relevant. Counts are still a
  moving snapshot; say so.
