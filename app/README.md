# SinDocQA Web App

Gradio web interface for searching the SinDocQA Sinhala & Singlish document library via `src/qa.py`.

## Tabs & Features

- **Search:** Side-by-side workspace to ask questions in Unicode Sinhala or Singlish, run sample queries or topic shortcuts, revisit recent searches, copy the best matching passage, and open source links for each excerpt.
- **Documents:** Filterable catalog of all indexed original PDFs (`D01–D11`) and AI-rebuilt texts (`A01–A20`, excluding `A11`) with direct source links.
- **About:** Document counts, retrieval overview, key limitations, and team list.

## How to Run

After setting up and activating your virtual environment (see the root `README.md`), run from the project root:

```bash
python app/app.py
```

The first launch may take a moment while the embedding model and document index load. Once ready, open the local URL printed in the terminal (by default `http://127.0.0.1:7860`).

## Files

```
app/
├── app.py        Gradio interface and rendering helpers
├── styles.css    Custom styling and responsive layout
└── assets/       Logo and visual assets
```