"""Run every labelled question through ask() and write an HTML report.
   python src/evaluate_all.py new      (the name goes into the output file name)
"""
import csv, html, sys, time
from qa import ask
from eval_utils import ROOT, nows

label = sys.argv[1] if len(sys.argv) > 1 else "run"
with open(ROOT / "eval/merged/questions.csv", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

e = lambda s: html.escape(str(s or ""))
stats, body = {}, []
start = time.time()
for n, r in enumerate(rows, 1):
    print(f"{n}/{len(rows)}", end="\r", flush=True)
    out = ask(r["question"])
    res, warned = out["results"], out["not_sure"]
    s = stats.setdefault((r["split"], r["script"]), dict.fromkeys(
        ["in", "doc1", "doc3", "ev1", "ev3", "passage", "false_warn", "oos", "caught"], 0))
    if r["in_scope"] == "1":
        ev = nows(r["evidence"])
        hits = [ev in nows(x["text"]) for x in res]
        docs = [x["doc"] for x in res]
        in_passage = ev in nows(out["passage"])
        s["in"] += 1
        s["doc1"] += docs[:1] == [r["doc"]]
        s["doc3"] += r["doc"] in docs
        s["ev1"] += any(hits[:1])
        s["ev3"] += any(hits)
        s["passage"] += in_passage
        s["false_warn"] += warned
        rank = hits.index(True) + 1 if any(hits) else 0
        good = rank > 0
        verdict = (f"answer in result {rank}" if rank else
                   "right doc, wrong part" if r["doc"] in docs else "wrong document")
        verdict += "<br>best passage: " + ("yes" if in_passage else "NO")
        if warned:
            verdict += "<br>wrongly warned"
    else:
        s["oos"] += 1
        s["caught"] += warned
        good = warned
        verdict = "warned" if warned else "NO WARNING"
    answers = "".join(f"<details><summary>{i}. {e(x['doc'])} {e(x['title'])}</summary>{e(x['text'])}</details>"
                      for i, x in enumerate(res, 1))
    body.append(f"<tr style='background:{'#e8f6e8' if good else '#fdeaea'}'>"
                f"<td>{e(r['id'])} · {e(r['split'])} · {e(r['script'])}<br><b>{e(r['question'])}</b>"
                f"<br><small>{e(out['understood_as'])}</small></td>"
                f"<td>{e(r['answer']) or 'not in documents'}<br><small>{e(r['doc'])}</small></td>"
                f"<td>{'⚠ NOT SURE<br>' if warned else ''}{e(out['reply'] or out['passage'])}{answers}</td>"
                f"<td>{verdict}</td></tr>")

names = [("doc1", "right doc 1st", "in"), ("doc3", "right doc top 3", "in"),
         ("ev1", "answer top 1", "in"), ("ev3", "answer top 3", "in"),
         ("passage", "best passage", "in"), ("false_warn", "wrongly warned", "in"),
         ("caught", "unanswerable warned", "oos")]
keys = sorted(stats)
table = "<tr><th>measure</th>" + "".join(f"<th>{a} {b}</th>" for a, b in keys) + "</tr>"
for k, title, total in names:
    table += f"<tr><td>{title}</td>" + "".join(f"<td>{stats[x][k]}/{stats[x][total]}</td>" for x in keys) + "</tr>"

seconds = (time.time() - start) / len(rows)
target = ROOT / f"eval/results/check_{label}.html"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text("<meta charset='utf-8'><style>body{font-family:sans-serif}td,th{border:1px solid #bbb;"
    "padding:8px;vertical-align:top}table{border-collapse:collapse;width:100%;margin-bottom:20px}</style>"
    f"<h2>{e(label)}: {seconds:.1f} s per question</h2><table>{table}</table><table>"
    "<tr><th style='width:25%'>Question</th><th style='width:18%'>Expected</th>"
    f"<th>System answer</th><th style='width:12%'>Verdict</th></tr>{''.join(body)}</table>", encoding="utf-8")
print("\nOpen:", target)