# Sinhala Document Question Answering System (SinDocQA)

SinDocQA is a web app where you ask a question about a set of Sinhala documents, in **Sinhala** or in **Singlish** (Sinhala typed in English letters), and it shows the passages most likely to contain the answer, with the **document name and page number** so you can check the source.

It is a **retrieval-based** system: it finds and shows existing text from the documents. It does not generate or rephrase answers, and nothing is trained (no GPU needed).

## Example

**Sinhala question**

```
විභාගයට ලියාපදිංචි වෙන්නේ කොහොමද?
```

**Singlish question**

```
vibhagayata liyapadinchi wenne kohomada
```

The app replies with `Understood as: විභාගයට ලියාපදිංචි වෙන්නේ කොහොමද`, then the top 3 matching Sinhala passages, each with document name, page and score. If nothing matches well, it says it could not find a confident answer instead of showing a random passage.

## Features

- Text extraction from Sinhala PDFs (PyMuPDF) and UTF-8 `.txt` files, with page numbers kept
- Cleaning: removal of repeated headers and footers, Unicode-safe normalization for Sinhala
- Paragraph-first chunking (about 300-800 characters) with sentence overlap
- **Hybrid retrieval**: character n-gram TF-IDF + multilingual embeddings (`intfloat/multilingual-e5-small`), merged with Reciprocal Rank Fusion (RRF)
- **Singlish input**: rule-based romanization, spelling "skeleton" and fuzzy matching against the library vocabulary, plus a glossary for English words
- Confidence threshold tuned on dev questions, including out-of-scope ones
- Simple rule layer (regex) for greetings, thanks and help
- Gradio web interface

## How it works

**Offline (once per document)**

1. Text extraction
2. Cleaning and preprocessing
3. Chunking
4. Indexing: TF-IDF matrix, embedding vectors, Singlish word list

**Online (every question)**

5. Rule layer (greetings, thanks, help)
6. Singlish detection and conversion to Sinhala
7. Question normalization
8. Hybrid passage retrieval (TF-IDF + embeddings, merged with RRF)
9. Confidence check against a threshold
10. Show top 3 passages with source document and page

## Repository structure

```
Sinhala-Document-Question-Answering-System/
├── README.md
├── requirements.txt
├── app.py                 # Gradio app
├── src/
│   ├── extract.py         # text extraction + cleaning
│   ├── chunk.py           # chunking
│   ├── index.py           # TF-IDF + embeddings index
│   ├── search.py          # retrieval, RRF, threshold
│   └── singlish.py        # Singlish converter
├── data/
│   ├── raw/               # original documents
│   └── processed/         # chunks.json, embeddings.npy, tfidf (generated)
├── eval/
│   ├── questions.csv      # test questions
│   └── evaluate.py
└── docs/                  # report, slides, screenshots
```

## Installation

Requires Python 3.11 and conda.

```bash
git clone https://github.com/<username>/Sinhala-Document-Question-Answering-System.git
cd Sinhala-Document-Question-Answering-System

conda create -n sindocqa python=3.11 -y
conda activate sindocqa

pip install pymupdf scikit-learn rank_bm25 gradio pandas numpy rapidfuzz
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install sentence-transformers
```

Or install the pinned versions directly:

```bash
pip install -r requirements.txt
```

The embedding model (about 470 MB) is downloaded automatically the first time it is used and then cached. It is not stored in this repository.

Quick check:

```bash
python -c "import pymupdf, sklearn, gradio; print('ok')"
```

## Usage

1. Put your Sinhala documents (text-based PDFs or UTF-8 `.txt`) in `data/raw/`.
2. Build the index (extract, clean, chunk, index):
3. Start the app:

   ```bash
   python app.py
   ```

   Then open the local link shown in the terminal (usually `http://127.0.0.1:7860`).

4. Evaluate on the test questions:

   ```bash
   python eval/evaluate.py
   ```

## Evaluation

Questions are written by people (about 100, roughly 20% out-of-scope, plus about 30 Singlish questions), split into **dev** (for tuning) and **test** (used once for the reported numbers). A question counts as answered if a correct passage is in the top 3. Target: **at least 75% top-3 on Sinhala test questions**. Singlish is reported separately.

| Method | Top-1 | Top-3 | Out-of-scope rejected |
|---|---|---|---|
| Char n-gram TF-IDF | TBD | TBD | TBD |
| Embeddings | TBD | TBD | TBD |
| Hybrid (RRF), Sinhala questions | TBD | TBD | TBD |
| Hybrid (RRF), Singlish questions | TBD | TBD | TBD |

## Scope and limitations

- It finds passages; it does not understand, reason or write answers.
- Works best on clear, text-based Unicode Sinhala documents. Scanned PDFs (OCR), tables, charts and images are out of scope.
- Many Sinhala PDFs use legacy font encodings and extract as garbage; every document is checked for a Sinhala ratio of at least 0.5 before use.
- Embedding quality for Sinhala varies and is measured on our own test set.
- Accuracy numbers come from about 100 questions we wrote ourselves, so they are indicative, not definitive.
- Singlish only works for words that appear in the document library or the common-word list. Unknown words and English words stay as typed (a glossary covers common ones).
- Results are the system's best match. Always check the cited source.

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