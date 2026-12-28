# SinDocQA: NLP stage documentation

## 1. What the system does
The user asks a question in Sinhala or Singlish (Sinhala typed in English letters). The system returns the three document pieces most likely to contain the answer, a short "best passage", and sometimes a "not sure" warning. It **retrieves** text from the documents. It does not write new answers, and no model was trained.

## 2. Data
- 30 documents (19 "A" series, 11 "D" series). Some were reformatted with AI from real source documents.
- 222 questions, split into `dev` (used to choose settings) and `test` (used once at the end).
- A search counts as correct when a returned piece contains the question's evidence phrase (spaces ignored).

## 3. Files
```
src/qa.py               search engine; the app calls ask()
src/eval_utils.py       document loading and text normalisation
src/settings.json       "not sure" limits
notebooks/01_retrieval.ipynb     early experiments
notebooks/02_experiments.ipynb   dev result tables
notebooks/03_final_test.ipynb    final test tables
notebooks/04_different_wording_evaluation.ipynb   robustness check
notebooks/05_bm25.ipynb          BM25 baseline
eval/results/           result tables as CSV
app/app.py              user interface (to be built)
```

## 4. Pipeline
1. **Clean:** fix doubled vowel signs and words split after a zero-width joiner; remove URLs and markers such as `[121]`.
2. **Cut:** pieces of about 700 characters at sentence ends, with a small overlap. Very long sentences are cut by length.
3. **Spelling search:** TF-IDF on character groups of 2 to 4.
4. **Meaning search:** `intfloat/multilingual-e5-small`, a ready-made model.
5. **Sinhala questions:** the two rankings are merged by reciprocal rank fusion (k = 60, top 50 of each).
6. **Singlish questions:** two routes, merged the same way.
   - *Converted:* each word is matched to a similar-sounding Sinhala word from the documents (similarity cutoff 75), then searched as Sinhala.
   - *Sound:* documents are romanised and compared with the question by sound, ignoring most vowels.
   - A small English-to-Sinhala word list covers words such as "passport" and "fee".
7. **Remove repeats:** skip a piece if over 40% of its sentences are already shown.
8. **Best passage:** the pair of neighbouring sentences scoring highest on spelling plus meaning.
9. **Not sure (Sinhala only):** warn if the e5 score is below 0.831 or the word coverage is below 0.283. Both limits are the 5th percentile of answerable `dev` questions.

## 5. Results on `dev` (answer in top 3)
| Sinhala method | Score |
|---|---|
| TF-IDF | 80% |
| e5 | 80% |
| Combined | 89% |

| Singlish method | Score |
|---|---|
| No conversion | 12% |
| Sound | 50% |
| Converted | 54% |
| Converted + sound | 65% |

| Piece size | Cleaning | Sinhala | Singlish |
|---|---|---|---|
| 400 | yes | 84% | 54% |
| 700 | yes | 89% | 65% |
| 1000 | yes | 92% | 62% |
| 700 | no | 87% | 62% |

Size 700 was kept: it was best for Singlish, and larger pieces contain the evidence more easily.

## 6. Final results on `test`
| Sinhala (n=61) | Top 1 | Top 3 |
|---|---|---|
| BM25 (baseline) | 75% | 90% |
| TF-IDF | 61% | 82% |
| e5 | 69% | 90% |
| Combined | 70% | 92% |

| Singlish (n=27) | Top 1 | Top 3 |
|---|---|---|
| No conversion | 0% | 11% |
| Sound | 41% | 63% |
| Converted | 30% | 59% |
| Converted + sound (used) | 37% | 59% |

| Documents | Script | n | Top 1 | Top 3 |
|---|---|---|---|---|
| AI-rebuilt | Sinhala | 28 | 93% | 100% |
| Original | Sinhala | 33 | 52% | 85% |
| AI-rebuilt | Singlish | 12 | 42% | 67% |
| Original | Singlish | 15 | 33% | 53% |

- Best passage contains the evidence: Sinhala 70%, Singlish 30%.
- Not sure: warned on 7 of 14 unanswerable questions and wrongly on 8 of 61 answerable ones.

BM25 is close to the combined method on `test` (higher at top 1, slightly lower at top 3). On `dev` it scored 54% top 1 and 77% top 3. The combined method was kept because it was chosen on `dev`.

## Robustness check (`dev`, answer in top 3)
| Change to the question | Sinhala (n=61) | Singlish (n=26) |
|---|---|---|
| As written | 89% | 65% |
| One word missing | 87% | 54% |
| One typo | 84% | 62% |
| Word order mixed | 87% | 65% |

## 7. How to run
```
pip install -r requirements.txt
```
```python
import sys
sys.path.insert(0, "src")      # from the project folder
from qa import ask
out = ask("your question")     # {"not_sure", "passage", "results": [{"doc", "title", "source", "page", "text"}]}
```
The first run downloads the model. Every start reads and indexes all documents, so it takes a while.

## 8. Limitations
- The question set is small, so a few questions change a percentage noticeably.
- Settings, the Singlish rules and the word list were chosen on `dev`.
- AI-rebuilt documents score higher than original ones; the reason has not been tested.
- Singlish is much weaker than Sinhala.
- The "not sure" warning is unreliable and does not work for Singlish.
- Rewording by other people has not been tested.
- Page numbers exist only for the PDF documents.
- The evidence-phrase check can count a piece as correct when the full answer is cut off.

## 9. Future work
- Compare with larger embedding models.
- Rerank the top results with a second model.
- Use a trained Singlish-to-Sinhala transliteration model.
- Find a better "not sure" signal.
- Collect new questions from real users.
