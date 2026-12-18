import re, shutil
from pathlib import Path

# ---- settings ----
SRC = Path("data/raw/ai_txt")       # folder with the collectors' .txt files (searched recursively)
DST = Path("data/ai_rebuilt")       # same folder as the renamed PDFs
DRY_RUN = False                      # True = preview only; set False to write
DROP_IDS = {"A11"}                  # dropped for licence reasons
OVERRIDES = {}                      # manual fixes: {"their_file_name.txt": "A07"}

def key(stem):
    """'D25_wiki_passport_si' and 'A01_wiki_passport_si' both -> 'wikipassportsi'"""
    s = re.sub(r"^[DdAa]\d+", "", stem)
    return re.sub(r"[^a-z0-9]", "", s.lower())

def is_a11(stem):
    return bool(re.match(r"^[DdAa]0*11(?!\d)", stem)) or "handbook" in stem.lower()

# ---- targets: every renamed PDF except dropped IDs ----
targets = {}
for pdf in sorted(DST.glob("A[0-9][0-9]_*.pdf")):
    aid = pdf.name[:3]
    if aid in DROP_IDS:
        continue
    targets[key(pdf.stem[3:] if pdf.stem[3] == "_" else pdf.stem)] = pdf.stem   # key -> new stem

used = {}
for t in sorted(SRC.rglob("*.txt")):
    if is_a11(t.stem):
        print(f"SKIPPED (A11 dropped): {t.name}")
        continue
    if t.name in OVERRIDES:
        match = next((s for s in targets.values() if s.startswith(OVERRIDES[t.name] + "_")), None)
    else:
        match = targets.get(key(t.stem))
    if match is None:
        print(f"NO MATCH: {t.name}  (add it to OVERRIDES)")
        continue
    if match in used:
        print(f"DUPLICATE for {match}: {t.name} (already used {used[match].name})")
        continue
    used[match] = t

    raw = t.read_bytes()
    text = raw.decode("utf-8-sig")                       # strips a BOM if present
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    sin = sum(1 for c in text if "\u0D80" <= c <= "\u0DFF")
    flag = "  <-- U+FFFD found, check!" if "\ufffd" in text else ""
    print(f"{t.name:40} -> {match}.txt   chars={len(text):6} sinhala={sin:6}{flag}")
    if not DRY_RUN:
        (DST / f"{match}.txt").write_text(text, encoding="utf-8", newline="\n")

# ---- report ----
for stem in sorted(set(targets.values()) - set(used)):
    print(f"MISSING .txt for {stem}")
leftover = sorted(p.name for p in DST.glob("A11*"))
if leftover:
    print("WARNING: A11 files still in", DST, "->", leftover)
print("\nDRY RUN: nothing written" if DRY_RUN else f"\nWrote {len(used)} files to {DST}")