---
name: trace-paper-followups
description: >-
  Given a seed paper, model, method, or architecture, trace and analyze what
  later research did with it — which papers cite it, which actually extend or
  improve on it versus merely mention it, and how the notable follow-ups compare.
  Use this whenever the user points at a specific paper/architecture/model (by
  name or arXiv id/URL) and wants to know "what was done with this later", "what
  built on this", "what improved on this", "who cites this and how", "what's the
  follow-up work", "survey the impact", or "what came after". Also use it for
  citation-driven literature reviews and "find papers that extend X" requests,
  even if the user doesn't say the word "survey" or "citations". Prefer this over
  ad-hoc web search when the starting point is one known paper and the goal is its
  downstream research.
---

# Trace what later research did with a paper

The job: start from one **seed** work (a paper, model, method, or architecture)
and produce an honest map of the research that came after it — separating real
follow-ups (things that extend or improve the seed) from the large mass of papers
that only cite it in passing.

This is a pipeline of cheap automated steps wrapped around one irreducibly
**model-driven** step: *reading and judging* each candidate. Citation databases
and keyword filters are noisy; the value you add is reading abstracts and deciding
what each paper actually did relative to the seed. Don't try to automate that
judgment away.

## The pipeline

Work through these in order. Each script lives in `scripts/` and is run with
`python3`. Keep every stage's output in **separate files** so the lineage is
traceable (raw citations → judged → prose), and pick a short `<slug>` for the
seed (e.g. `sam`, `mamba`).

### 1. Identify the seed and read it first
Get the seed's arXiv id (or DOI / Semantic Scholar id). **If you'll be making
claims about what the seed *is*, read the seed paper before trusting how other
papers describe it** — secondhand summaries drift, and a comparison built on a
wrong mental model of the seed is wrong everywhere. Download it with
`download_pdfs.py --ids <seed-id>` and digest it with `digest.py`.

Then write a small `<slug>_seed.json` profile of the seed — its `name`, any
`aliases` it's known by, `arxiv` id, a one-line `what` it is, and its baseline
`capabilities`/`modalities`. This is what later questions are answered *against*:
"did anyone add video to Moshi?" can only be answered honestly if the record says
Moshi has no video to begin with. Shape:
```json
{ "slug": "moshi", "name": "Moshi", "aliases": ["Moshi", "Mimi"],
  "arxiv": "2410.00037", "what": "Full-duplex speech-text model for real-time dialogue.",
  "capabilities": ["speech-in", "speech-out", "full-duplex", "real-time"],
  "modalities": ["audio", "text"],
  "code": "https://github.com/kyutai-labs/moshi" }
```
Include the seed's own reference implementation (`code`) if it has one — set it to
`null` if there genuinely isn't one.

### 2. Pull the citing papers
```
python3 scripts/fetch_citations.py <seed-id> --since-year <Y> --out <slug>_citations.json
```
Uses the Semantic Scholar Graph API (no key needed). `--since-year` trims to
recent work — useful for fast-moving fields. Each record carries S2's own
citation signals — `intents` (background/methodology/result) and `isInfluential`
— plus a derived `triage` tier (`high`/`medium`/`low`), and the output is
**ordered by that tier**, most-likely follow-ups first. It also carries an
age-adjusted `score` (citations per month, smoothed) and a `fresh` flag (≤6
months old): within each tier, fresh papers come first and the rest are ranked by
`score`, not raw count — so a paper isn't favored merely for having had longer to
accumulate citations. Tell the user how many came back, the tier split, and the
fresh count.

### 3. Judge every candidate (you, not a script)
Records arrive ordered by their `triage` tier — use it as a **reading-order
prior, not a verdict**. Read `high` first (influential or methodology-intent
citers — where the real `extends`/`improves` work concentrates), then `medium`
(includes papers S2 gave no intent for, so they must be read), and treat `low`
(background-only mentions) as probable `unrelated` you can skim in bulk and
confirm. This front-loads the papers worth your attention; the abstract still
decides the actual verdict.

**Judge `fresh` papers (the flag) on their abstract, never on citation count** —
they're too recent to have accumulated a fair count, so a near-zero `cites` on a
fresh paper means *new*, not *unimportant*. Don't discount or drop them for low
cites; a recent, on-topic `extends`/`improves` is often the most useful result.

Read each record's title + abstract and assign one verdict from this rubric:

| verdict | meaning |
|---|---|
| `extends` | builds **directly** on the seed (adapts it, fine-tunes it, bolts onto it, is the same lineage) |
| `improves` | demonstrably **beats** the seed or a named component of it (better quality/speed/cost), or fixes a known weakness |
| `competes` | a parallel work in the same space — an alternative, with no clear win over the seed claimed |
| `unrelated` | benchmark, survey, toolkit, off-topic, or only cites the seed as background |

Store verdicts next to the data — write `<slug>_judged.json` = the citations list
with these added fields per paper:
- `verdict` — one of the four above.
- `reason` — a one-line justification.
- `delta` — for every non-`unrelated` paper, **one concrete line on what it
  added/changed vs the seed** ("adds a streaming/causal decoder", "adds a video
  modality"). This is the field that answers "who added X?" later.
- `tags` — a few short capability keywords for the same papers (`["streaming"]`,
  `["video","multimodal"]`): the modality/feature/task it added or the component
  it beat. Lowercase, kebab-case, and **reuse existing tags** across papers so the
  vocabulary stays small and filterable.
- `code` — the paper's implementation repo if one exists (`digest.py` greps
  github/gitlab/huggingface links out of the PDF for the deep-read set; you can
  also read it off the abstract or arXiv page). Set it to the verified repo URL,
  or to `null` when no implementation is found — never guess a URL. This is what
  lets the report tell the reader where the code is, or honestly say it's missing.

These two extra fields are nearly free — you're already reading each abstract to
assign the verdict. They make the artifact queryable: a later session can filter
`judged.json` by `tags` to find candidates, then confirm against `delta` +
`abstract`. Treat `tags` as a fast recall aid, not ground truth — vocabulary
drifts ("video"/"visual"/"multimodal"), so the `delta`/`abstract` text is the
semantic fallback that makes the lookup robust.

For large sets, read in batches and append; don't hold 300 judgments in your head.
**The `extends`/`improves` line and the `competes`/`improves` line are judgment
calls** — be consistent: draw `improves` only when the paper explicitly benchmarks
against and beats the seed (or a named part of it). State the rule you used.

Report the tally (how many of each). Typically only a minority are real
follow-ups; that filtering *is* the deliverable.

### 4. Verify links in bulk
```
python3 scripts/verify_links.py --in <slug>_judged.json --out <slug>_linkcheck.json
```
Confirms every arXiv id resolves and its title matches, against the live arXiv
API. Do this before citing any link. Flag papers with no arXiv id — they can't be
auto-verified or downloaded; note them rather than dropping them silently.

### 5. Download the notable follow-ups
```
python3 scripts/download_pdfs.py --in <slug>_judged.json --dest <slug>_pdfs --top <N>
```
Usually you only deep-read the most-relevant `extends` + `improves` papers, not
all of them. Decide N with the user. **`--in` downloads only papers you judged a
real follow-up** (`extends`/`improves`/`competes`) — `unrelated` and any paper
with no verdict are skipped, so off-topic work can't slip in via a high velocity
or fresh-quota slot. (Feed it `<slug>_judged.json`, not a raw `citations.json`, or
nothing matches; use `--ids` to force a specific download like the seed.) Within
that relevant set, `--top` ranks by age-adjusted velocity (not raw cites) and
**reserves a quota (`--fresh-frac`, default ~⅓) for `fresh` papers**, so the
deep-read set is never all old, high-cite work. The script checks `%PDF` bytes so
you never save a broken file.

### 6. Read the PDFs (focused, not cover-to-cover)
```
python3 scripts/digest.py --dir <slug>_pdfs --seed "<SeedName>"
```
For each PDF this prints the abstract/intro, every sentence mentioning the seed
(the explicit comparison), any code-repository links found in the text, and the
conclusion/limitations searched from the end. That's enough to write an honest
comparison without reading 20 pages each. Read more of a PDF only when the digest
is ambiguous. Confirm a grepped repo link resolves before putting it in the report.

### 7. Write the comparison
Write `<slug>_comparison.md`. For **each** deep-read follow-up use this structure
so entries are scannable and comparable:

```
## <Name> (<org/authors>, <year>, <cites> cites)
**Relation to <seed>.** extends / improves / competes — one sentence on how.
**Main idea.** The core contribution in 2-3 sentences.
**What it changed vs <seed>.** The concrete delta — what it added/removed/beat.
**Code.** A markdown link to the implementation repo, or **not found** if none.
**Limitations (as stated).** What the authors themselves admit. If there is no
dedicated limitations section, say so explicitly rather than inventing weaknesses.
```

Every deep-read entry **must** carry the **Code.** line — a real link or the
literal words "not found". Don't omit it and don't invent a URL; "not found" is a
useful, honest answer (it tells the reader the work isn't readily runnable).

Lead with a short orientation on the seed itself, and (optionally) a one-line
relationship table. Order by citations or group by relation, whichever serves the
user.

### 8. Register the trace in the manifest
```
python3 scripts/manifest.py --slug <slug> --judged <slug>_judged.json \
    --seed <slug>_seed.json --since-year <Y>
```
Upserts an entry into `followups_manifest.json` (one per traced seed): aliases,
file paths, verdict counts, the snapshot date, and the union of `tags` seen. This
is the index a *future* session uses to discover that this seed was already
traced and where its files are — without it the artifacts are unfindable islands.

## Answering follow-up questions later from the saved artifacts
When a user asks "did anyone add streaming to VITS?" / "list follow-ups that added
video to Moshi" and a trace already exists, you don't re-run the pipeline:
1. **Resolve the seed** — scan `followups_manifest.json` for an entry whose
   `name`/`aliases` match. No entry → no trace exists yet; offer to run one.
2. **Load `<slug>_judged.json`** and filter: match the asked-about capability
   against `tags` first, then fall back to reading `delta`/`abstract` (tags are a
   recall aid, not exhaustive). Use `<slug>_seed.json` to know what the seed
   already had — so a true negative ("nothing added video; the seed is audio-only")
   is answerable, not just a positive.
3. **Verify before asserting** — confirm each cited paper's link (it's in the
   record) rather than trusting a months-old snapshot blindly.
4. **State the snapshot** — every trace is dated (`date_traced`) with a coverage
   window (`since_year`). If the trace is stale or the asked capability isn't in
   `tags_seen` yet, say so and offer a cheap refresh (re-run from step 2 with an
   updated `--since-year`).

## Conventions that keep this trustworthy
- **Separate files for separate stages**: raw data, judgments, and prose never
  get mixed — so any claim can be traced back to its source. Generate them as
  `<slug>_seed.json`, `<slug>_citations.json`, `<slug>_judged.json`,
  `<slug>_comparison.md`, and register the trace in `followups_manifest.json`.
- **Make the judgment artifact queryable, not just readable**: the `delta` + `tags`
  on `<slug>_judged.json` are what let a later session answer "who added X to the
  seed?" from the files instead of re-running the whole trace.
- **Read primary sources before trusting summaries** (especially the seed).
- **Verify links against the primary archive in bulk**, not by eye.
- **Don't let citation count stand in for value**: it grows with age, so ranking
  is by age-adjusted velocity and recent papers (`fresh`) get judged on content,
  not count. Still say so — counts are a moving snapshot and the newest, most
  relevant follow-up may show near-zero cites.
- **State the limits honestly**: the judging is informed but subjective;
  code/links you didn't open aren't "confirmed". Surfacing these makes the survey
  more useful, not less.

## Gotchas (already handled in the scripts, but worth knowing)
- `urllib` over a misconfigured cert store throws `CERTIFICATE_VERIFY_FAILED`; the
  scripts use a `certifi` SSL context with a permissive fallback.
- The Read tool's PDF view needs `poppler`/`pdftoppm`. If that's unavailable,
  `digest.py` (PyMuPDF) extracts text with no system binaries — use it.
- Semantic Scholar's offset pagination caps near 10k results; for seeds with more
  citations than that you'd need the S2 bulk dataset (rare).
- Freshness needs a real `publicationDate`; S2 sometimes only has the year. Such
  records fall back to a mid-year age estimate, are flagged (`age_source:"year"`),
  and are never marked `fresh` (year-granularity can't tell a January paper from a
  current one) — so a genuinely recent, year-only paper can slip the fresh quota.
- Dependencies: `pymupdf` (required for digesting), `certifi` (recommended).
  Install with `pip install pymupdf certifi`.

See `references/example_run.md` for a worked end-to-end example.
