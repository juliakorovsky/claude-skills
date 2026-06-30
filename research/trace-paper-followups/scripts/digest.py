#!/usr/bin/env python3
"""Extract a focused, read-it-fast digest from paper PDFs using PyMuPDF.

Why this exists: reading whole PDFs is slow and blows up context. For "what did
this paper do relative to a seed work?" you mostly need three things:
  1. the abstract / intro (the main idea),
  2. every sentence that mentions the seed work (the explicit comparison),
  3. any code-repository links (github/gitlab/huggingface) found in the text,
  4. the limitations/conclusion (searched from the END so you skip the dozens of
     places "limitation" appears in related-work).
This prints exactly those, per PDF.

PyMuPDF is used instead of a PDF *renderer* (pdftoppm/poppler) because text
extraction needs no system binaries and works in minimal environments.

Usage:
    python digest.py paper.pdf --seed Moshi
    python digest.py --dir ./pdfs --seed "Segment Anything"
    python digest.py --dir ./pdfs --extract-only --txt-dir ./txt   # just dump .txt
"""
import os, re, glob, argparse

try:
    import fitz  # PyMuPDF
except ImportError:
    raise SystemExit("PyMuPDF is required: pip install pymupdf")


def extract(pdf):
    doc = fitz.open(pdf)
    return "\n".join(p.get_text() for p in doc), len(doc)


# Code links: most papers print a "code at github.com/..." line. We allow
# whitespace inside the URL because PDF text wraps URLs across lines, and bound
# the match to owner/repo so trailing prose doesn't get glued on.
_REPO_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:github\.com|gitlab\.com|bitbucket\.org)\s*/\s*[\w.\-]+\s*/\s*[\w.\-]+", re.I)
_HF_RE = re.compile(r"(?:https?://)?(?:www\.)?huggingface\.co\s*/\s*[\w.\-]+(?:\s*/\s*[\w.\-]+)?", re.I)


def find_repos(raw):
    """Grep code-repository URLs out of raw PDF text. Returns deduped clean URLs."""
    out, seen = [], set()
    for rx in (_REPO_RE, _HF_RE):
        for m in rx.finditer(raw):
            u = re.sub(r"\s+", "", m.group(0)).rstrip(".,);]")     # un-wrap + strip trailing punct
            if not u.lower().startswith("http"):
                u = "https://" + u
            key = u.lower().rstrip("/")
            if key not in seen:
                seen.add(key)
                out.append(u)
    return out


def tail_section(t):
    """Return the last concluding section (skips related-work uses of 'limitation')."""
    idxs = [m.start() for m in re.finditer(r"(?i)\b(limitations?|conclusions?|future work|discussion)\b", t)]
    cut = int(len(t) * 0.55)
    cand = [i for i in idxs if i > cut] or idxs
    if not cand:
        return "(no conclusion/limitations heading found)"
    seg = t[cand[0]:cand[0] + 1700]
    return re.split(r"(?i)\bReferences\b", seg)[0].replace("\n", " ")


def digest_one(pdf, seed, intro_chars):
    raw, npages = extract(pdf)
    t = re.sub(r"[ \t]+", " ", raw)
    print("\n" + "#" * 70)
    print("#", os.path.basename(pdf), f"({npages} pages)")
    print("#" * 70)
    print(f"\n----- FIRST {intro_chars} CHARS (abstract / intro) -----")
    print(t[:intro_chars])
    if seed:
        print(f"\n----- MENTIONS OF '{seed}' -----")
        seen = set()
        for m in re.finditer(r"[^.]*\b" + re.escape(seed) + r"\b[^.]*\.", t, re.I):
            s = m.group().strip().replace("\n", " ")
            if s[:55] in seen:
                continue
            seen.add(s[:55])
            if len(s) < 400:
                print(" •", s)
            if len(seen) >= 10:
                break
        if not seen:
            print(f"  (no explicit mention of '{seed}')")
    print("\n----- CODE / IMPLEMENTATION LINKS (grepped from text) -----")
    repos = find_repos(raw)
    if repos:
        for u in repos:
            print("  •", u)
    else:
        print("  (none found in text — record code as 'not found' unless the paper page lists one)")
    print("\n----- CONCLUSION / LIMITATIONS (from end) -----")
    print(tail_section(t))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", nargs="?", help="A single PDF")
    ap.add_argument("--dir", help="Folder of PDFs")
    ap.add_argument("--seed", default="", help="Seed work name to grep for (e.g. Moshi)")
    ap.add_argument("--intro-chars", type=int, default=2600)
    ap.add_argument("--extract-only", action="store_true", help="Just dump .txt, no digest")
    ap.add_argument("--txt-dir", default=None, help="Where to write .txt with --extract-only")
    args = ap.parse_args()

    pdfs = []
    if args.pdf:
        pdfs.append(args.pdf)
    if args.dir:
        pdfs += sorted(glob.glob(os.path.join(args.dir, "*.pdf")))
    if not pdfs:
        raise SystemExit("give a PDF or --dir")

    if args.extract_only:
        out = args.txt_dir or "."
        os.makedirs(out, exist_ok=True)
        for p in pdfs:
            raw, n = extract(p)
            fn = os.path.join(out, os.path.basename(p)[:-4] + ".txt")
            open(fn, "w").write(raw)
            print(f"{os.path.basename(p)}  {n} pages -> {fn}")
        return

    for p in pdfs:
        digest_one(p, args.seed, args.intro_chars)


if __name__ == "__main__":
    main()
