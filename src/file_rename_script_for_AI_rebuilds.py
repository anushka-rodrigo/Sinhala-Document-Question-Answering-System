import csv, re, shutil
from pathlib import Path

# ---- settings ----
SRC = Path("data/raw/doc_gather_phase2")   # unzipped folder with the 20 PDFs + catalog_D1_D20.csv
DST = Path("data/ai_rebuilt")                        # new home for the renamed files
OUT_CATALOG = Path("data/catalog_ai_rebuilt.csv")
DRY_RUN = False                                      # True = only print what would happen

# ---- read the collectors' catalog ----
with open(SRC / "catalog_D1_D20.csv", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
by_num = {int(r["id"][1:]): r for r in rows}         # D1 -> 1, D20 -> 20

def new_id(n):   return f"A{n:02d}"
def new_name(n):
    old_catalog_name = by_num[n]["file_name"]        # e.g. D1_wiki_passport_si.pdf
    return re.sub(r"^D\d+", new_id(n), old_catalog_name)

# ---- copy + rename the PDFs (zip names lost their underscores, so match by number) ----
DST.mkdir(parents=True, exist_ok=True)
seen = set()
for pdf in sorted(SRC.glob("*.pdf")):
    m = re.match(r"^D(\d+)", pdf.name)
    if not m or int(m.group(1)) not in by_num:
        print("SKIP (no catalog match):", pdf.name)
        continue
    n = int(m.group(1)); seen.add(n)
    target = DST / new_name(n)
    print(f"{pdf.name:42} -> {target.name}")
    if not DRY_RUN:
        shutil.copy2(pdf, target)

for n in sorted(set(by_num) - seen):
    print("MISSING PDF for catalog row:", by_num[n]["id"], by_num[n]["file_name"])

# ---- write the updated catalog ----
fields = list(rows[0].keys())
for extra in ("ai_rebuilt", "rebuild_method", "verified_by", "facts_checked"):
    if extra not in fields:
        fields.append(extra)

new_rows = []
for n in sorted(by_num):
    r = dict(by_num[n])
    r["id"] = new_id(n)
    r["file_name"] = new_name(n)
    r["ai_rebuilt"] = "YES"
    r["rebuild_method"] = r.get("rebuild_method") or "TODO (model, prompt, date)"
    r["verified_by"] = r.get("verified_by") or "TODO"
    r["facts_checked"] = r.get("facts_checked") or "TODO (3 facts vs source URL)"
    new_rows.append(r)

if not DRY_RUN:
    with open(OUT_CATALOG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader(); w.writerows(new_rows)
    print(f"\nWrote {OUT_CATALOG} ({len(new_rows)} rows) and copied files to {DST}")
else:
    print("\nDRY RUN: nothing was written")