# SinDocQA — Generalization & Question Splitter Fixes

## Overview

Two sets of issues were fixed in the `experiment-M4` branch:

1. **Question splitter bug**: Coordinated noun phrases like `වයස සහ ආදායම් සීමාව මොනවාද?` were wrongly split into separate questions (`["වයස මොනවාද?", "ආදායම් සීමාව මොනවාද?"]`).
2. **Overfitting & too-strict filtering on unseen/live questions**: The previous M3+M4 engine relied on CSV-fitted word lists, topic-specific regex/table rules, and hard filtering that dropped valid results and showed `"No matches"` when questions were paraphrased, colloquial, mixed-language, or slightly altered.

---

## Fixes Made

### 1. Question Splitter Fix (`src/questions.py`)
- **Cause**: `_PREDICATE` treated bare interrogatives and postpositions (`මොනවාද`, `කුමක්ද`, `monawada`, `mokakda`, `පිළිබඳ`, `ගැන`, `සඳහා`, `ගාස්තු`, etc.) the same as action predicates (`ganna`, `apply`, `ලබා ගැනීමට`, `අයදුම්`).
- **Fix**:
  - Split `_PREDICATE` into `_ACTION_PREDICATE` (explicit acquisition/application verbs, optionally preceded by `ekata`/`walata`/`එකට`/`වලට`) and `_TOPIC_PREDICATE` (bare interrogatives and postpositions).
  - `_ACTION_PREDICATE` continues to split independent multi-topic requests (e.g., `EPF saha TIN ganna kohomada?`, `passport saha NIC ekata apply karanne kohomada?`).
  - `_TOPIC_PREDICATE` is now distributed only when every topic is a standalone acronym matching `_ACRONYM` (e.g., `EPF සහ TIN මොනවාද?` still splits, while `වයස සහ ආදායම් සීමාව මොනවාද?` and `EPF සහ ETF දායක මුදල් මොනවාද?` stay intact).
  - Extracted `_split_topics()` and ensured candidate topic fragments do not already contain either predicate/postposition pattern.

### 2. Removed Overfitted Filters & Topic-Specific Rules (`src/qa.py`, `src/evidence.py`, `src/settings.json`)
- **Removed `src/evidence.py`** and all references to it in `src/qa.py`:
  - Webometrics PDF table scraping (`ranking_request`, `ranking_rows`, `_ranking_match`)
  - D07 university directory row override (`location_row`)
  - Topic-specific `required_details()` / `supports_details()` hard filters (e.g., volleyball `ලිබරෝ`, Mahapola bank, ICC chair/committee, specific fee/AL/pass regex rules)
- **Removed hardcoded query rewrite**: deleted the EPF-specific rewrite rule in `to_sinhala()`.
- **Cleaned CSV-fitted vocabulary entries** from `ENGLISH`, `SINGLISH_COMMON`, and `QUERY_ALIASES` (e.g., `libero`, `robert`, `knox`, `calvin`, `cycle`, `photosynthesis`, `oxygen`, `biometric`, `hadena`, `asthaya`, `sanyogayen`, `bankuweda`, `anuradhapura`, `keedenekta`, `salkala`, `gaththa`, `piyawaredi`, `palawani`, `palaweni`, `deweni`, `thunweni`, `waganthiya`, `waganthiye`, `sambandayakda`, `sambandhayakda`, `first`, `second`, `third`, `world`, `global`, `plan`, `hadaddi`, `dark reaction`, `ඇවිදින මාර්ග`).
- **Removed hard-dropping in `_search()`**:
  - `_search()` now ranks deduplicated top-10 candidates with the cross-encoder and always returns the top `k` results for any alphabetic query.
  - Empty results (`results: []`) are only returned when a query has no letters (e.g., `""`, `"???"`, `"123456"`) or when a follow-up has no conversation context.
- **Simplified `src/settings.json`** (calibrated only on `dev` + perturbations; the `test` split was not used for tuning):
  ```json
  {
    "rerank_limit_si": -2.0,
    "rerank_limit_sg": -2.0
  }
  ```

### 3. Fixed Place-Name Collision in Singlish Conversion (`src/qa.py`)
- **Cause**: `_translate_token()` checked `corpus_latin` before romanized Sinhala vocabulary (`rom_vocab`). Place names that appeared in English citations or URLs (`sigiriya`, `sinharaja`, `peradeniya`, `anuradhapura`) were left unconverted in Latin script.
- **Fix**:
  - Added `corpus_acronyms` in `build()` for uppercase abbreviations (`<= 6` chars, e.g., `EPF`, `TIN`, `NIC`, `RTI`, `UGC`, `CAA`, `DMC`, `IRD`).
  - Checked `rom_vocab` (exact and fuzzy match `>= 84`) before falling back to `corpus_latin`, so place names convert automatically from the indexed Sinhala vocabulary (`sigiriya` → `සීගිරිය`, `sinharaja` → `සිංහරාජ`, `anuradhapura` → `අනුරාධපුර`) while acronyms stay intact.

### 4. Warning Banner Alongside Results (`app/app.py`)
- Updated `_render_single()` so that when `not_sure` is `True` and `results` exist, the app displays the low-confidence warning banner **above** the best passage and source excerpts instead of hiding everything behind `"No matches"`.
- `"No matches"` is only shown when `results` is actually empty.
- Removed the Webometrics-specific `ranking` display branch.

### 5. General M4 Improvements Kept
- `src/segmentation.py` — Sinhala/English sentence and abbreviation boundary splitting.
- `src/conversation.py` — Follow-up question resolution using the previous turn's topic/document.
- `src/questions.py` — Multi-question splitting (with the fix above).
- Overlap-chunk continuation in `drop_repeats()`, heading/reference filtering in `_windows()`, and mixed-language token preservation in `to_sinhala()`.

---

## Files Changed

| File | Change |
|---|---|
| `src/questions.py` | Split `_PREDICATE` into `_ACTION_PREDICATE` and acronym-only `_TOPIC_PREDICATE`; added `_split_topics()`. |
| `src/qa.py` | Removed `evidence.py` rules, hard filters, EPF rewrite, and CSV-fitted words; added `corpus_acronyms` and fixed `rom_vocab` priority; simplified `not_sure()` to reranker thresholds (`-2.0`). |
| `src/evidence.py` | Deleted (topic-specific rules no longer used). |
| `src/settings.json` | Simplified to `rerank_limit_si: -2.0` and `rerank_limit_sg: -2.0`. |
| `app/app.py` | Show low-confidence warning alongside excerpts when `results` exist; removed Webometrics `ranking` display branch. |
| `tests/test_multiple_questions.py` | Added regression tests for coordinated noun phrases (e.g., `වයස සහ ආදායම් සීමාව මොනවාද?`) and positive split cases; updated missing-part test to match warning-alongside-results behavior. |
| `tests/test_relevance.py` | Replaced overfitted/topic-specific assertions with checks for low-confidence warnings on OOS queries, non-empty results on paraphrased mixed-language queries, and automatic place-name conversion. |

---

## Results

### `dev` Split Benchmark (`n = 87` in-scope: 61 Sinhala + 26 Singlish; `n = 24` out-of-scope: 14 Sinhala + 10 Singlish)

Comparison between the previous M3+M4 filtered engine and the updated generalizable engine across the original `dev` split and three wording perturbations:

| Variant | Metric | Before (M3+M4) | After |
|---|---|---:|---:|
| **Clean** | Right doc 1st (`doc1`) | 81/87 (si 56/61, sg 25/26) | **86/87** (si **61/61**, sg 25/26) |
| **Clean** | Answer in top 3 (`ev3`) | 75/87 (si 52/61, sg 23/26) | **80/87** (si **55/61**, sg **25/26**) |
| **Clean** | Empty / "No matches" | 6/87 | **0/87** |
| **Drop 1 word** | `doc1` | 78/87 | **83/87** |
| **Drop 1 word** | `ev3` | 69/87 | **76/87** |
| **Drop 1 word** | Empty / "No matches" | 8/87 | **0/87** |
| **1 typo** | `doc1` | 78/87 | **85/87** |
| **1 typo** | `ev3` | 69/87 | **78/87** |
| **1 typo** | Empty / "No matches" | 9/87 | **0/87** |
| **Shuffled word order** | `doc1` | 72/87 | **86/87** |
| **Shuffled word order** | `ev3` | 64/87 | **79/87** |
| **Shuffled word order** | Empty / "No matches" | 15/87 | **1/87*** |

*\*The single empty result under random shuffling occurred on `Q103` when the token `"eke"` randomly moved to position 0, triggering `followup_detail()` without conversation context.*

#### Warning / Out-of-Scope Behavior (`dev`)
In the full benchmark run (at `rerank_limit_si = -2.25`, `rerank_limit_sg = -2.0`):
- **Clean**: `5/87` false warnings (`17/24` OOS warned)
- **Drop 1 word**: `7/87` false warnings (`18/24` OOS warned)
- **1 typo**: `7/87` false warnings (`17/24` OOS warned)
- **Shuffled**: `10/87` false warnings (`18/24` OOS warned)

`rerank_limit_si` was then raised from `-2.25` to `-2.0` (final `src/settings.json`), which kept the exact same offline `dev` warning/OOS counts across all four variants while correctly flagging the passport-height follow-up (`-2.234`) in `test_sessions_and_topic_switch`.

### Fresh Unseen Live-Style Questions (not in `questions.csv`)
Tested on **18** new queries (14 in-scope Sinhala/Singlish + 4 out-of-scope):
- **0/14** in-scope questions returned empty.
- **12/14** matched the exact expected document in top 3 (the remaining 2 returned closely related companion documents: `A13` UGC ragging regulations for `A12` ragging act, and `D07`/`D05` university docs for `D03`).
- **3/4** unseen out-of-scope questions triggered the low-confidence warning (`python code ekak liyanne kohomada`, Colombo–Galle train ticket price, today's USD rate). The 4th (`ලංකාවේ ජනාධිපති කවුද දැන්?`) returned `D05` without a warning because the topic overlaps indexed university/country text.

### Unit & Integration Tests
```bash
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
- Result: **27/27 tests passed (`OK`)** across `test_conversation.py`, `test_multiple_questions.py`, `test_relevance.py`, and `test_segmentation.py`.

---

## Known Trade-off
- Without topic-specific regex rules, **near-miss unanswerable questions on indexed topics** (e.g., asking for a current mayor or a missing fee on a service already covered in the library) still return related passages (sometimes without a warning) rather than blocking them with `"No matches"`.
- For live use, this avoids hiding valid answers when a user paraphrases a question, and users can verify important facts directly against the linked source excerpts.
- The `test` split in `eval/merged/questions.csv` was **not** used for tuning or editing these rules.
