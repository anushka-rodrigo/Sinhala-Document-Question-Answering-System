# Sinhala Document Question Answering System (SinDocQA)

Ask a question about a set of Sinhala documents, in **Sinhala** or **Singlish** (Sinhala typed in English letters), and get the passages most likely to contain the answer, with their source.

It is **retrieval-based**: it shows existing text and does not write answers. No model is trained and no GPU is needed.

**Status:** the search engine (`src/qa.py`) is complete. The web app (`app/app.py`) is in development.

## Setup

```bash
conda env create -f environment.yml
conda activate sindocqa
```

The embedding model is downloaded on first use.

## Usage

From the project folder:

```python
import sys
sys.path.insert(0, "src")
from qa import ask

out = ask("your question")
```

`ask()` returns `not_sure` (bool), `passage` (short best passage) and `results`, a list of up to 3 items with `doc`, `title`, `source`, `page` and `text`. `page` is `None` for the AI-rebuilt documents.

## How it works

1. Documents are cleaned and cut into pieces of about 700 characters.
2. Sinhala questions: character n-gram TF-IDF and `multilingual-e5-small`, merged by reciprocal rank fusion.
3. Singlish questions: word-by-word conversion to Sinhala plus sound-based matching.
4. Near-duplicate pieces are removed, and a best passage is picked.
5. A "not sure" flag is set for weak Sinhala matches.

## Results on the test set

| Method | Questions | Top 1 | Top 3 |
|---|---|---|---|
| BM25, Sinhala | 61 | 75% | 90% |
| TF-IDF, Sinhala | 61 | 61% | 82% |
| e5, Sinhala | 61 | 69% | 90% |
| TF-IDF + e5, Sinhala | 61 | 70% | 92% |
| Final Singlish method | 27 | 37% | 59% |

The "not sure" flag caught 7 of 14 unanswerable Sinhala questions and wrongly flagged 8 of 61 answerable ones. Full details are in `docs/nlp_documentation.md`.

## Repository structure

```
app/          web app
src/          search engine and helpers
notebooks/    experiments and result tables
data/         documents and catalogs
eval/         questions and results
docs/         plan and documentation
```

## Limitations

- Singlish is much weaker than Sinhala.
- The "not sure" flag is unreliable and does not apply to Singlish.
- Results are the best match, so always check the source.

## Group members

Member ID | Name | Reg. No. | Index No. | Department | Email |
|---|---|---|---|---|---|
M1 | M.A.O. Rodrigo | FC221019 | FC115278 | CS | anushka.rodrigo14@gmail.com |
M2 | M.W.S. Ekanayaka | FC222011 | FC115571 | SE | wimansasamudine@gmail.com |
M3 | S.H.G. Mithila | FC221013 | FC115264 | CS | gaveshmithila4@gmail.com |
M4 | O.P.S. Perera | FC222026 | FC115652 | SE | poornasachinthana2241@gmail.com |
M5 | W.A. Pramuditha | FC222006 | FC115562 | SE | ashenpramuditha28@gmail.com |
M6 | M.A.S. Karunaratne | FC221015 | FC115268 | CS | akirasandew03@gmail.com |

## Documents and licensing

Only publicly shareable material (public government pages, Wikipedia and similar) is used. The source URL of each document is recorded in the document catalog. No personal records are included.
