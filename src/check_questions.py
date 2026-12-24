"""Check eval/fixed/*.csv against the documents. Run from the repo root:
    python eval/check_questions.py
Exit code 1 if there are ERRORS (warnings do not fail)."""
import collections, sys
from eval_utils  import *


def check(verbose=True):
    docs = load_docs()
    full = {k: nows(v) for k, v in docs.items()}
    errors, warns, rows = [], [], []
    files = sorted(FIXED.glob("questions_*.csv"))
    if not files:
        errors.append(f"no question files in {FIXED}")
    for f in files:
        header, rs = read_csv(f)
        if header != HEADER:
            errors.append(f"{f.name}: header is {header}")
        for r in rs:
            r["_file"] = f.name
            rows.append(r)
    seen = collections.Counter(r["qid"] for r in rows)
    for q, n in seen.items():
        if n > 1:
            warns.append(f"{q}: qid used {n} times (merge assigns new IDs)")
    qtext = collections.Counter(norm(r["question"]) for r in rows)
    for r in rows:
        q, d, ev = r["qid"], r["doc"], r["evidence"]
        tag = f"{q} [{r['_file']}]"
        if r["in_scope"] not in ("0", "1"):
            errors.append(f"{tag}: in_scope must be 0 or 1"); continue
        if r["script"] not in ("si", "singlish"):
            errors.append(f"{tag}: script must be si or singlish")
        elif (r["script"] == "si") != bool(SINHALA.search(r["question"])):
            errors.append(f"{tag}: script '{r['script']}' does not match the question letters")
        if r["split"].strip():
            warns.append(f"{tag}: split is filled (should be empty before merge)")
        if qtext[norm(r["question"])] > 1:
            errors.append(f"{tag}: duplicate question text")
        if r["in_scope"] == "0":
            if d or ev or r["answer"].strip():
                errors.append(f"{tag}: out-of-scope row must have empty doc, evidence and answer")
            continue
        if not (d and ev and r["answer"].strip()):
            errors.append(f"{tag}: in-scope row needs doc, evidence and answer"); continue
        if d not in full:
            errors.append(f"{tag}: unknown doc {d}"); continue
        e = nows(ev)
        n = full[d].count(e)
        wc = len(norm(ev).split())
        if n == 0:
            errors.append(f"{tag}: evidence not found in {d}: {ev}")
        elif n > 1:
            warns.append(f"{tag}: evidence appears {n}x in {d}")
        other = [k for k, v in full.items() if k != d and e in v]
        if other:
            warns.append(f"{tag}: evidence also in {','.join(other)}")
        if wc < 3 or wc > 12:
            warns.append(f"{tag}: evidence has {wc} words (aim for 3-8)")
        qw = {w for w in norm(r["question"]).split() if len(w) > 2}
        ew = {w for w in norm(ev).split() if len(w) > 2}
        if SINHALA.search(r["question"]) and qw and len(qw & ew) / len(qw) > 0.7:
            warns.append(f"{tag}: question copies the passage wording")
    if verbose:
        print(f"{len(rows)} rows from {len(files)} files")
        for w in warns: print("WARNING", w)
        for e in errors: print("ERROR  ", e)
        print(f"\n{len(errors)} errors, {len(warns)} warnings")
    return rows, errors, warns


if __name__ == "__main__":
    sys.exit(1 if check()[1] else 0)