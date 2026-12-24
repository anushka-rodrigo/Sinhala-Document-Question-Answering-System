# SinDocQA: updated plan (v2)

State: the document library and the evaluation set are frozen and merged. Next is the pipeline. Day 1 below means the day this plan is adopted.

---

## 1. What we did so far

### 1.1 Document collection and audit

Documents collected by Wimansa and Gavesh.

| Step | What happened | Result |
|---|---|---|
| Batch 1 (24 PDFs + `Title.docx`) | Ran the plan's Stage 1 checks: Sinhala letter ratio, vowel-order defects, replacement characters, scans, page furniture, then read samples | The ratio alone was misleading: four IRD/census files scored 94-99% yet contain wrong characters (for example දස්වාන්ත for සේවාන්ත) |
| Decision | Sorted the batch into three groups | **11 accepted** (D01-D11, Sinhala Wikipedia), **6 noisy** (N01-N06: IRD x3, census summary, UGC First Instruction, Appropriation Act), **7 rejected** (3 scanned, Sad-Excess, 110-page IIT guide, blank F1 form, bilingual Dishanathi). "Solar system" was listed but never received |
| Batch 2 (20 AI-rebuilt documents) | Collectors rebuilt existing documents with AI to fix encoding problems. We kept them, flagged them, and checked them | **A01-A20**, clean text, no defects; flagged `ai_rebuilt = YES`; several are condensed versions |
| Extraction finding | PyMuPDF splits words at ේ/ො in the LibreOffice PDFs and reorders English words; poppler does not | The A documents are read from their `.txt` files, which match the PDFs at 99.8-100% |
| Licence check | **A11** (UGC handbook) is marked "no alteration / redistribution" | **A11 dropped**; its ID is not reused |
| Catalogs | Wrote `data/catalog.md` and `data/catalog_ai_rebuilt.md` (ID prefixes `D`, `N`, `R`, `A`) | Open items: dates, exact URLs, read-aloud check, rebuild method, 3-fact verification |

**Frozen corpus:** 30 main documents (D01-D11 and A01-A20 without A11) plus 6 noisy files kept in a separate index.

### 1.2 Environment and repository

- Conda environment `sindocqa` (Python 3.11, CPU torch), `environment.yml` wrapping `requirements.txt`, so teammates can also use a plain venv.
- `.gitignore` for generated data, embeddings and caches; `.gitattributes` keeping eval CSVs byte-for-byte.
- Folder layout: `data/accepted`, `data/ai_rebuilt`, `data/noisy`, catalogs, `eval/`, `src/`.
- Branching: `main` holds only the raw v1 question files (tag `eval-v1-original`); all fixes and code go to `develop`.

### 1.3 Evaluation set

| Item | Detail |
|---|---|
| Writers | Poorna & Ashen wrote all questions |
| Format | `qid, question, doc, evidence, in_scope, split, script, answer` |
| Size | **222 questions**: 175 in-scope (96 on D documents, 79 on A documents) and 47 out-of-scope |
| Language | 150 Sinhala (`si`), 72 Singlish (53 in-scope, 19 out-of-scope) |
| Out-of-scope | Near-miss questions on document topics, plus 8 unrelated ones, none answered by any of the 30 documents |

**Review rounds and fixes**

1. First review found format problems and invalid out-of-scope questions (one was answered by A01).
2. Second review found **29 evidence phrases not in their documents** (words cut from the middle); 17 in the D file, 12 in the AI file.
3. Each was replaced by an unbroken 3-10 word stretch copied from the answer sentence (verified unique in its document). `evidence_changes.csv` records old and new.
4. The writers changed the out-of-scope question A10-M4-02 (checked: not answered by any document).
5. Ashen's four files needed no evidence changes.

### 1.4 Merge and split

- Merging and fixing issues in eval questions were done by Anushka.
- `eval/raw/` is v1 as submitted; `eval/fixed/` is the corrected working set; `eval/merged/` is generated.
- Scripts in `src/`: `eval_utils.py`, `check_questions.py`, `merge_questions.py`.
- The checker validates format, script labels, evidence against the canonical text (D from the PDF, A from the `.txt`), duplicates and wording overlap.
- The merge writes `eval/merged/questions.csv`: IDs Q001-Q222, `orig_qid`, `corpus` (original or ai_rebuilt), `source_file`, and a **50/50 dev/test split (111 and 111)**, stratified by in-scope, corpus, script and document.
- Verified row by row: every source row appears once and no cell differs from its source except the added IDs and derived columns.

**Seed 42.** The split shuffles questions randomly. A seed fixes the random generator's starting point, so every run produces the same shuffle and the same split. The number itself doesn't matter (42 is a common convention); changing it gives a different split. Don't change it after the freeze.

### 1.5 Known limitations (state them in the paper)

- 4 checker warnings: duplicate qid `A01-M4-04` (two different questions, different IDs after the merge), two phrases repeated inside D09, one phrase also in D05. In each case both places give the same answer.
- Q185 (dev) and Q191 (test) ask about the same Sigiriya sentence.
- All questions come from two writers, so wording style is narrow.
- AI-rebuilt documents are only partly verified against their sources.
- The corpus is small (about 480 chunks).

---

## 2. What to do next

### 2.1 Before moving on (Day 1)

| Task | Done when |
|---|---|
| Commit `src/eval_utils.py`, `check_questions.py`, `merge_questions.py`, `eval/merged/questions.csv`, README | Pushed to `develop` |
| Tag the frozen set | `git tag -a eval-v3-frozen`, pushed |
| Add the rule to the README | Nobody tunes on `test`; `fixed/` is the source, `merged/` is generated |

### 2.2 Rules for everything that follows

1. **One loader.** The pipeline uses the same function as the checker for reading documents: D documents from the PDF (PyMuPDF), A documents from the `.txt`.
2. **Tune only on dev.** Chunk size, fusion settings and thresholds are chosen on the 111 dev questions. Run test once at the end.
3. **A hit** is when the question's evidence phrase appears in one of the top-3 chunks (using `norm` on both sides).
4. **Out-of-scope** is correct when the system declines.
5. **Noisy files** go in a separate index, never in the main one.
6. **Report slices:** all, original vs AI-rebuilt, Sinhala vs Singlish, out-of-scope rejection.

### 2.3 Plan

```
src/
├─ eval_utils.py, check_questions.py, merge_questions.py   done
├─ extract.py   chunk.py   clean.py                         phase 1
├─ index.py     search.py  evaluate.py                       phases 2-3
├─ singlish.py  rules.py                                     phase 4
└─ app.py (repo root)                                        phase 5
```

| Phase | Days | Work | Owner | Done when |
|---|---|---|---|---|
| **1. Pipeline** | 1-4 | `extract.py` (same loader), `clean.py` (page filter, furniture removal, Wikipedia reference cut, join wrapped lines, strip the source line at the end of A `.txt` files), `chunk.py` (300-800 characters on sentence ends, keep doc and page or section) | M1, M2 | `chunks.json` built; 10 random chunks per source type read by hand |
| **2. Harness and baselines** | 3-6 | `evaluate.py` (top-1/top-3 on dev, out-of-scope rejection, slice table); char TF-IDF (2-4), BM25; chunk-size sweep 400/700/1000 | M5, M2 | Baseline table on dev |
| **3. Embeddings and fusion** | 5-9 | e5-small embeddings saved to disk (compare e5-base on 20 questions), RRF fusion, confidence threshold chosen on dev, abstention curve | M3, M5 | Ablation table, threshold chosen |
| **4. Singlish** | 5-9 (parallel) | Romanize and skeleton functions, converter from the clean-document vocabulary, glossary, colloquial-to-formal pairs | M4 | 15 of 20 hand checks pass; Singlish row in the table |
| **5. App** | 9-13 | Gradio: top-3 passages with source, "Understood as" line, rule layer, comparison tab, "not confident" message | M6 | A teammate can use it cold; screen recording as backup |
| **6. Experiments** | 10-14 | Ablation, noise robustness (noisy files vs A17/N04, raw vs repaired), slice report, error analysis with confidence intervals | all | Tables and figures in `eval/results/` |
| **7. Paper and slides** | 8-17 (as results arrive) | Sections: corpus and benchmark, system, experiments, error analysis, limitations; 3 minutes per member | all | Draft submitted; slides rehearsed |
| **8. Packaging** | 16-18 | README, `DATA_LICENSES.md`, fresh-clone test, tag the release | M6, M1 | App runs from a clean clone |

### 2.4 Cut list if time runs short

1. Generated-answer mode
2. Hugging Face deployment
3. Light stemmer
4. e5-base comparison
5. Sentence highlight

### 2.5 Open decisions

1. Final submission date and the date of the presentation.
2. Public or private repo until submission.
3. Who verifies the AI-rebuilt documents (3 facts per document against the source) and who does the Sinhala-speaker read-aloud check.
4. Whether to ask two other members to independently label 30 questions, so the paper can report agreement.
