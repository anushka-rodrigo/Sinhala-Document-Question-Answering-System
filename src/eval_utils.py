"""Shared helpers for the evaluation scripts (run them from the repo root)."""
import csv, re, unicodedata
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    import fitz

ROOT = Path(__file__).resolve().parent.parent
FIXED = ROOT / "eval" / "fixed"
MERGED = ROOT / "eval" / "merged"
ACCEPTED = ROOT / "data" / "accepted"      # D01-D11 PDFs
AI_REBUILT = ROOT / "data" / "ai_rebuilt"  # A01-A20 .txt (canonical text)

HEADER = ["qid", "question", "doc", "evidence", "in_scope", "split", "script", "answer"]
SINHALA = re.compile(r"[\u0D80-\u0DFF]")


def norm(t):
    """Same normalisation the pipeline uses for matching."""
    t = unicodedata.normalize("NFC", t).replace("\u200d", "").replace("\u200c", "").replace("ාා", "ා")
    t = "".join(" " if unicodedata.category(c)[0] in "PSZC" else c for c in t.lower())
    return re.sub(r"\s+", " ", t).strip()


def nows(t):
    return re.sub(r"\s+", "", norm(t))


def load_docs():
    """{doc_id: text}. D documents come from the PDF, A documents from the .txt."""
    docs = {}
    for f in sorted(ACCEPTED.glob("D*.pdf")):
        with fitz.open(f) as d:
            docs[f.name[:3]] = " ".join(p.get_text() for p in d)
    for f in sorted(AI_REBUILT.glob("A*.txt")):
        docs[f.name[:3]] = f.read_text(encoding="utf-8-sig")
    return docs


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        return rd.fieldnames, list(rd)