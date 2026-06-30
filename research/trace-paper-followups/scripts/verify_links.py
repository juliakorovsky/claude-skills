#!/usr/bin/env python3
"""Bulk-verify arXiv ids against the live arXiv API and cross-check titles.

Why: links pulled from a third-party DB can be stale or mis-attributed. The arXiv
API lets you confirm many ids at once (id_list) and returns the real title for
each, so you can catch wrong/dead links before relying on them. Far cheaper than
fetching each page individually.

Usage:
    python verify_links.py --in judged.json            # reads 'arxiv' + 'title' fields
    python verify_links.py --ids 2410.00037,2502.03382
"""
import json, argparse, re, html, time, ssl, urllib.request


def _ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        # arXiv API over a misconfigured cert store fails with CERTIFICATE_VERIFY_FAILED;
        # this fallback keeps verification working in minimal environments.
        return ssl._create_unverified_context()


def norm(s):
    return re.sub(r"[^a-z0-9]", "", html.unescape(s or "").lower())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="inp", help="JSON list with 'arxiv' (and optional 'title') fields")
    ap.add_argument("--ids", help="Comma-separated arXiv ids")
    ap.add_argument("--out", default=None, help="Optional: write per-id result JSON")
    args = ap.parse_args()

    titles = {}
    if args.inp:
        for r in json.load(open(args.inp)):
            if r.get("arxiv"):
                titles[r["arxiv"]] = r.get("title", "")
    if args.ids:
        for i in args.ids.split(","):
            titles.setdefault(i.strip(), "")
    ids = [i for i in titles if i]
    if not ids:
        print("no arXiv ids found to verify"); return

    ctx = _ctx()
    found = {}
    B = 40
    for i in range(0, len(ids), B):
        batch = ids[i:i + B]
        url = "https://export.arxiv.org/api/query?id_list=" + ",".join(batch) + "&max_results=" + str(len(batch))
        for _ in range(5):
            try:
                data = urllib.request.urlopen(url, timeout=90, context=ctx).read().decode("utf-8", "replace")
                break
            except Exception as e:
                last = e; time.sleep(4)
        else:
            print("FAILED batch", i, last); continue
        for ent in re.findall(r"<entry>(.*?)</entry>", data, re.S):
            mid = re.search(r"<id>https?://arxiv.org/abs/([^<]+)</id>", ent)
            mt = re.search(r"<title>(.*?)</title>", ent, re.S)
            if mid and mt:
                found[mid.group(1).split("v")[0]] = re.sub(r"\s+", " ", mt.group(1)).strip()
        time.sleep(3)

    ok = mism = miss = 0
    results = {}
    for aid, t in titles.items():
        if not aid:
            continue
        if aid not in found:
            miss += 1; results[aid] = {"status": "not_found"}; print("MISSING  ", aid); continue
        a, b = norm(t), norm(found[aid])
        if not t or a[:40] == b[:40] or a in b or b in a:
            ok += 1; results[aid] = {"status": "ok", "arxiv_title": found[aid]}
        else:
            mism += 1; results[aid] = {"status": "title_mismatch", "ours": t, "arxiv_title": found[aid]}
            print("MISMATCH ", aid, "|", t[:45], "!=", found[aid][:45])
    print(f"\nverified: ok={ok}  title_mismatch={mism}  not_found={miss}  of {len(ids)}")
    if args.out:
        json.dump(results, open(args.out, "w"), ensure_ascii=False, indent=2)
        print("saved ->", args.out)


if __name__ == "__main__":
    main()
