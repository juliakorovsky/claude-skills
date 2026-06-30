# trace-paper-followups

Point it at one paper. It maps everything that built on that paper since — and tells you which later work actually **extended** or **improved** it, versus the hundreds of papers that just name-drop it in passing.

The result is a **comprehensive comparison report**: for every notable follow-up, what it is, exactly what it changed relative to your paper, the limitations the authors admit, and a link to its code if one exists.

And it doesn't cut corners getting there — it reads the actual papers (not just abstracts), hunts down each follow-up's code, and leaves behind results you can query later, by you or an LLM.

> 📄 **Want to see what it produces first?** A real sample report is in
> [`examples/dmel-followups-report.md`](examples/dmel-followups-report.md).

## Why it's actually useful

Here's the stuff you'll care about:

- **It reads the papers.** Not "skim the abstract and guess" — it downloads the PDFs of the notable follow-ups and reads them: the abstract, every line that mentions your paper, the limitations. So the comparison is grounded in what the papers actually say.

- **It looks at *every* citation, not a handful.** Whether your paper has 13 citations or 600, it goes through all of them and sorts the real follow-ups out of the noise. Most papers that "cite" your work just mention it in passing — this tells you which ones genuinely did something with it.

- **The results are queryable — later, by you or an LLM.** A run doesn't just print a report — it leaves behind structured files. Hand those to an LLM weeks later and just ask: *"Did anyone add streaming to VITS?"* or *"Which follow-ups added a video modality?"* — and it answers from the saved files. No re-running, no re-reading 600 abstracts.

- **It finds the code.** For each follow-up it digs out the implementation link (GitHub / Hugging Face / GitLab) — and if there genuinely isn't one, it says **"not found"**.

- **New papers don't get buried.** It doesn't just rank by citation count (which always favors old papers). A great paper from last month with five citations shows up where it should.

## What it does (the technical bit)

Under the hood it's a pipeline of cheap automated steps wrapped around one step that's genuinely done by reading and judging — because citation databases and keyword filters are noisy, and that judgment is where the value is.

1. **Reads your seed paper first** and writes down what it is and does (so "did anyone add X?" has a baseline to compare against).
2. **Pulls every citing paper** from the Semantic Scholar API.
3. **Triages them** with cheap signals — citation intent, influence, recency, and age-adjusted *velocity* — so the likely follow-ups float to the top.
4. **Judges each one** by reading its abstract: `extends` / `improves` / `competes` / `unrelated`, plus a note on what it changed, capability tags, and a code link.
5. **Verifies every link** against the live arXiv API.
6. **Downloads** the papers that matter (only the real follow-ups — never the unrelated ones).
7. **Reads those PDFs** down to the parts that count.
8. **Writes the comparison report.**
9. **Saves a cross-paper index** so future you can find and reuse the whole thing.

## Install

```bash
cp -r trace-paper-followups ~/.claude/skills/
```

It should land at `~/.claude/skills/trace-paper-followups/SKILL.md`.

## Dependencies

```bash
pip install pymupdf certifi
```

- `pymupdf` — required, to read text from PDFs.
- `certifi` — recommended, avoids TLS certificate errors on some setups.

No API key needed. (Optionally set `S2_API_KEY` for higher Semantic Scholar rate limits.)

## Usage

Just point Claude at a paper in plain language:

> *"Trace what later work built on or improved SAM (arXiv 2304.02643), and compare the main follow-ups."*

It runs the whole thing and drops everything into your working directory.

## What you walk away with

- **`<paper>_comparison.md`** — the report. The thing you actually read.
- **`<paper>_judged.json`** — every citing paper with its verdict, what-it-changed note, tags, and code link. *This is the file you hand to an LLM to ask questions later.*
- `<paper>_seed.json` — the profile of your paper.
- `<paper>_citations.json` — the full ranked, labelled citation list.
- `<paper>_linkcheck.json` — link-verification results.
- `<paper>_pdfs/` — the downloaded PDFs.
- `followups_manifest.json` — the index of everything you've traced.



Tested with Claude Opus 4.8; not yet tested on smaller/weaker models.
