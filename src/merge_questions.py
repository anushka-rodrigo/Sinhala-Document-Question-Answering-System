"""Merge eval/fixed/*.csv into one file.
    python eval/merge_questions.py            -> eval/merged/questions_draft.csv  (no split)
    python eval/merge_questions.py --split    -> eval/merged/questions.csv        (dev/test split)
Refuses to run if check_questions finds errors. Never edit the merged file by hand."""
import argparse, collections, csv, random
from eval_utils import *
from check_questions import check

OUT = ["id", "orig_qid", "question", "doc", "evidence", "answer", "in_scope", "script", "corpus", "split", "source_file"]


def corpus_of(r):
    if r["in_scope"] == "1":
        return "ai_rebuilt" if r["doc"].startswith("A") else "original"
    return "ai_rebuilt" if "ai_rebuilt" in r["_file"] else "original"   # out-of-scope: batch of its file


def assign_split(rows, seed=42):
    """50/50 dev/test, stratified by in_scope, corpus, script (and document for in-scope)."""
    rng = random.Random(seed)
    groups = collections.defaultdict(list)
    for r in rows:
        groups[(r["in_scope"], r["corpus"], r["script"], r["doc"] if r["in_scope"] == "1" else "")].append(r)
    flip = 0
    for key in sorted(groups):
        g = groups[key]
        rng.shuffle(g)
        half, extra = divmod(len(g), 2)
        n_dev = half + (extra if flip % 2 == 0 else 0)   # odd leftovers alternate between dev and test
        flip += extra
        for i, r in enumerate(g):
            r["split"] = "dev" if i < n_dev else "test"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", action="store_true", help="assign dev/test and write questions.csv")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rows, errors, warns = check(verbose=False)
    if errors:
        print(f"{len(errors)} errors, not merging. Run: python eval/check_questions.py"); raise SystemExit(1)
    rows.sort(key=lambda r: r["_file"])                  # stable: by file name, then row order
    for r in rows:
        r["orig_qid"], r["source_file"], r["split"] = r["qid"], r["_file"], ""
        r["corpus"] = corpus_of(r)
    for i, r in enumerate(rows, 1):
        r["id"] = f"Q{i:03d}"
    if a.split:
        assign_split(rows, a.seed)
    MERGED.mkdir(exist_ok=True)
    out = MERGED / ("questions.csv" if a.split else "questions_draft.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OUT, lineterminator="\r\n", extrasaction="ignore")
        w.writeheader(); w.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows, {len(warns)} warnings ignored)")
    c = collections.Counter((r["split"] or "-", r["corpus"], "in" if r["in_scope"] == "1" else "oos", r["script"]) for r in rows)
    print(f"{'split':6} {'corpus':11} {'type':4} {'script':9} count")
    for k in sorted(c): print(f"{k[0]:6} {k[1]:11} {k[2]:4} {k[3]:9} {c[k]}")