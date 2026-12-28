import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from qa import ask

import gradio as gr

EXAMPLES = [
    "විශ්වවිද්‍යාල ශිෂ්‍යාධාර ගෙවීම අත්හිටුවන්න පුළුවන් හේතු මොනවාද?",
    "hadisi aapadawakadi peya 24ma wada karana dmc hotline number eka mokakda",
    "අද කොළඹ කාලගුණය කොහොමද?",
]

STYLES_PATH = Path(__file__).with_name("styles.css")

HEAD_HTML = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Sinhala:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
"""

HERO_HTML = """
<div class="sd-hero">
    <h1>SinDocQA</h1>
    <p>Ask about the documents in Sinhala or Singlish</p>
</div>
"""

INITIAL_OUTPUT_HTML = """
<div class="sd-output-wrap">
    <div class="sd-empty-state">
        Type a question above or click an example to search the documents.
    </div>
</div>
"""

FOOTER_HTML = '<div class="sd-footer">Always check the source.</div>'


def _safe_url(url: str) -> str:
    if not url:
        return ""
    u = url.strip()
    if u.startswith(("http://", "https://")):
        return html.escape(u, quote=True)
    return ""


def _load_css() -> str:
    if STYLES_PATH.exists():
        return STYLES_PATH.read_text(encoding="utf-8")
    return ""


def render_output(out: dict) -> str:
    # Greetings, thanks, help: show ONLY reply
    reply = (out.get("reply") or "").strip()
    if reply:
        return (
            '<div class="sd-output-wrap">'
            f'<div class="sd-reply-card">{html.escape(reply)}</div>'
            "</div>"
        )

    blocks = []

    # Singlish conversion (always show when present, even if it looks wrong)
    understood_as = (out.get("understood_as") or "").strip()
    if understood_as:
        blocks.append(
            '<div class="sd-understood">'
            '<span class="sd-understood-label">Understood as:</span> '
            f"{html.escape(understood_as)}"
            "</div>"
        )

    # Warning (only when not_sure is True; results still shown below)
    if out.get("not_sure"):
        blocks.append(
            '<div class="sd-warning">'
            "&#9888;&#65039; The documents may not contain this answer."
            "</div>"
        )

    # Best passage
    passage = (out.get("passage") or "").strip()
    if passage:
        blocks.append(
            '<div class="sd-passage-card">'
            '<div class="sd-section-tag">Best passage</div>'
            f'<p class="sd-passage-text">{html.escape(passage)}</p>'
            "</div>"
        )

    # Top 3 matching excerpts (hide missing page or source link)
    results = out.get("results") or []
    if results:
        blocks.append('<div class="sd-results-heading">Top results</div>')
        for idx, item in enumerate(results, 1):
            title = html.escape(
                (item.get("title") or "").strip() or (item.get("doc") or "Document")
            )
            doc_id = html.escape((item.get("doc") or "").strip())
            page = item.get("page")
            source_url = _safe_url(item.get("source") or "")
            text = html.escape((item.get("text") or "").strip())

            meta_parts = [
                f'<span class="sd-rank">{idx}.</span>',
                f'<span class="sd-title">{title}</span>',
            ]
            if doc_id:
                meta_parts.append(f'<span class="sd-pill">{doc_id}</span>')
            if page is not None and str(page).strip() != "":
                meta_parts.append(f'<span class="sd-pill">page {html.escape(str(page))}</span>')
            if source_url:
                meta_parts.append(
                    f'<a class="sd-source-link" href="{source_url}" '
                    'target="_blank" rel="noopener noreferrer">source link</a>'
                )

            blocks.append(
                '<div class="sd-result-card">'
                f'<div class="sd-result-header">{" &middot; ".join(meta_parts)}</div>'
                f'<p class="sd-result-text">{text}</p>'
                "</div>"
            )

    if not blocks:
        return (
            '<div class="sd-output-wrap">'
            '<div class="sd-empty-state">'
            "No matching excerpts found. Try rephrasing your question."
            "</div>"
            "</div>"
        )

    return f'<div class="sd-output-wrap">{"".join(blocks)}</div>'


def run_search(question: str) -> str:
    q = (question or "").strip()
    if not q:
        return (
            '<div class="sd-output-wrap">'
            '<div class="sd-empty-state">'
            "කරුණාකර සිංහලෙන් හෝ Singlish වලින් ප්‍රශ්නයක් ඇතුළත් කරන්න."
            "</div>"
            "</div>"
        )
    try:
        return render_output(ask(q))
    except Exception:
        return (
            '<div class="sd-output-wrap">'
            '<div class="sd-error-card">'
            "Something went wrong while searching. Please try again."
            "</div>"
            "</div>"
        )


def run_example(example_text: str):
    return example_text, run_search(example_text)


with gr.Blocks(title="SinDocQA") as demo:
    gr.HTML(HERO_HTML)

    with gr.Row(elem_id="sd-search-row"):
        question_box = gr.Textbox(
            placeholder="සිංහලෙන් හෝ Singlish වලින් ප්‍රශ්නයක් අසන්න...",
            show_label=False,
            lines=1,
            max_lines=3,
            scale=5,
            container=False,
            elem_id="sd-question-box",
        )
        search_btn = gr.Button(
            "Search",
            variant="primary",
            scale=1,
            min_width=110,
            elem_id="sd-search-btn",
        )

    gr.HTML('<div class="sd-examples-label">Example questions:</div>')
    with gr.Row(elem_id="sd-examples-row"):
        example_buttons = [
            gr.Button(ex, elem_classes=["sd-example-btn"], size="sm")
            for ex in EXAMPLES
        ]

    output_area = gr.HTML(value=INITIAL_OUTPUT_HTML)
    gr.HTML(FOOTER_HTML)

    search_btn.click(
        fn=run_search,
        inputs=question_box,
        outputs=output_area,
        show_progress="full",
    )
    question_box.submit(
        fn=run_search,
        inputs=question_box,
        outputs=output_area,
        show_progress="full",
    )

    for btn, ex_text in zip(example_buttons, EXAMPLES):
        btn.click(
            fn=lambda t=ex_text: run_example(t),
            inputs=None,
            outputs=[question_box, output_area],
            show_progress="full",
        )


if __name__ == "__main__":
    demo.launch(
        theme=gr.themes.Soft(),
        css=_load_css(),
        head=HEAD_HTML,
    )