import base64
import html
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
ASSETS_DIR = APP_DIR / "assets"
STYLES_PATH = APP_DIR / "styles.css"

sys.path.insert(0, str(ROOT_DIR / "src"))
from qa import ask

import gradio as gr

MAX_RECENT = 4

EXAMPLES = [
    "විශ්වවිද්‍යාල ශිෂ්‍යාධාර ගෙවීම අත්හිටුවන්න පුළුවන් හේතු මොනවාද?",
    "hadisi aapadawakadi peya 24ma wada karana dmc hotline number eka mokakda",
    "EPF saha TIN ganna one karana mulika thorathuru monawada",
    "අද කොළඹ කාලගුණය කොහොමද?",
]

TOPICS = [
    {
        "label": "University & UGC",
        "meta": "Bursary · Mahapola · Ragging Act",
        "query": "මහපොළ ශිෂ්‍යත්ව ගෙවීම පිළිබඳ නීති මොනවාද?",
    },
    {
        "label": "Passport & Identity",
        "meta": "Passport · NIC · Driving Licence",
        "query": "passport ekata apply karanne kohomada",
    },
    {
        "label": "Tax, RTI & EPF",
        "meta": "TIN Guide · RTI Manual · EPF",
        "query": "EPF prathilaba labaganne kohomada",
    },
    {
        "label": "Health & Safety",
        "meta": "DMC Hotline · Dengue · Leptospirosis",
        "query": "hadisi aapadawakadi peya 24ma wada karana dmc hotline number eka mokakda",
    },
    {
        "label": "Exams & Education",
        "meta": "O/L Exam · Re-scrutiny · UoC",
        "query": "උත්තර පත්‍ර නැවත සමීක්ෂණය සඳහා අයදුම් කරන්නේ කොහොමද?",
    },
    {
        "label": "History & Nature",
        "meta": "Sigiriya · Sinharaja · Anuradhapura",
        "query": "සීගිරිය පිළිබඳ වැදගත් තොරතුරු මොනවාද?",
    },
]

TEAM_MEMBERS = [
    ("M1", "M.A.O. Rodrigo", "CS"),
    ("M2", "M.W.S. Ekanayaka", "SE"),
    ("M3", "S.H.G. Mithila", "CS"),
    ("M4", "O.P.S. Perera", "SE"),
    ("M5", "W.A. Pramuditha", "SE"),
    ("M6", "M.A.S. Karunaratne", "CS"),
]

COPY_JS = """
() => {
    const el = document.querySelector('.sd-passage-text');
    const text = el ? (el.innerText || el.textContent || '').trim() : '';
    if (!text) return;

    const markCopied = () => {
        const btn = document.querySelector('#sd-copy-btn button, button#sd-copy-btn');
        if (!btn) return;
        const original = btn.dataset.origLabel || btn.textContent;
        btn.dataset.origLabel = original;
        btn.textContent = 'Copied to clipboard';
        btn.classList.add('sd-copied');
        window.clearTimeout(btn._sdCopyTimer);
        btn._sdCopyTimer = window.setTimeout(() => {
            btn.textContent = original;
            btn.classList.remove('sd-copied');
        }, 1900);
    };

    const fallbackCopy = (val) => {
        const ta = document.createElement('textarea');
        ta.value = val;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        try {
            document.execCommand('copy');
            markCopied();
        } catch (_) {}
        document.body.removeChild(ta);
    };

    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(markCopied).catch(() => fallbackCopy(text));
    } else {
        fallbackCopy(text);
    }
}
"""


def _svg_data_uri(filename: str) -> str:
    path = ASSETS_DIR / filename
    if not path.exists():
        return ""
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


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


def _format_topic(raw: str) -> str:
    cleaned = (raw or "").strip().replace("_", " ")
    if not cleaned:
        return "General"
    return cleaned.title().replace("Epf", "EPF").replace("Ugc", "UGC").replace("Rti", "RTI")


def _load_indexed_docs() -> list[dict]:
    """Load metadata for the exact documents indexed by src/qa.py (D*.pdf & A*.txt)."""
    accepted_dir = ROOT_DIR / "data" / "accepted"
    rebuilt_dir = ROOT_DIR / "data" / "ai_rebuilt"
    indexed_ids = set()
    if accepted_dir.exists():
        indexed_ids.update(p.name[:3] for p in accepted_dir.glob("D*.pdf"))
    if rebuilt_dir.exists():
        indexed_ids.update(p.name[:3] for p in rebuilt_dir.glob("A*.txt"))

    docs: list[dict] = []
    seen: set[str] = set()
    catalog_specs = [
        (ROOT_DIR / "data" / "catalog.md", "Original PDF"),
        (ROOT_DIR / "data" / "catalog_ai_rebuilt.md", "AI-rebuilt"),
    ]
    for cat_path, kind in catalog_specs:
        if not cat_path.exists():
            continue
        for line in cat_path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("|") or line.startswith("|---"):
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) < 9:
                continue
            doc_id = cols[0]
            if doc_id not in indexed_ids or doc_id in seen:
                continue
            seen.add(doc_id)
            docs.append(
                {
                    "id": doc_id,
                    "title": cols[2],
                    "topic": _format_topic(cols[3]),
                    "source_name": cols[4],
                    "source_url": cols[5],
                    "pages": cols[8] if cols[8].isdigit() else "",
                    "kind": kind,
                }
            )

    docs.sort(key=lambda d: (0 if d["id"].startswith("D") else 1, d["id"]))
    return docs


INDEXED_DOCS = _load_indexed_docs()
DOC_COUNT_TOTAL = len(INDEXED_DOCS)
DOC_COUNT_ORIG = sum(1 for d in INDEXED_DOCS if d["kind"] == "Original PDF")
DOC_COUNT_REBUILT = sum(1 for d in INDEXED_DOCS if d["kind"] == "AI-rebuilt")

LOGO_URI = _svg_data_uri("logo.svg")
HERO_URI = _svg_data_uri("hero_library.svg")

FAVICON_TAG = (
    f'<link rel="icon" type="image/svg+xml" href="{LOGO_URI}">' if LOGO_URI else ""
)

HEAD_HTML = f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Noto+Sans+Sinhala:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap" rel="stylesheet">
{FAVICON_TAG}
"""

_BRAND_IMG = (
    f'<img class="sd-brand-mark" src="{LOGO_URI}" alt="" width="34" height="34">'
    if LOGO_URI
    else ""
)

TOPBAR_HTML = f"""
<div class="sd-topbar">
    <div class="sd-brand">
        {_BRAND_IMG}
        <div class="sd-brand-text">
            <span class="sd-brand-name">SinDocQA</span>
            <span class="sd-brand-sub">Sinhala Document Archive</span>
        </div>
    </div>
    <div class="sd-topbar-meta">
        <span>{DOC_COUNT_TOTAL} indexed documents</span>
        <span class="sd-meta-dot" aria-hidden="true"></span>
        <span>Retrieval only</span>
    </div>
</div>
"""

_HERO_VISUAL = (
    f'<div class="sd-hero-art">'
    f'<img src="{HERO_URI}" alt="Illustration of stacked Sinhala archival books and a brass magnifying glass">'
    f"</div>"
    if HERO_URI
    else ""
)

HERO_HTML = f"""
<div class="sd-hero">
    <div class="sd-hero-copy">
        <div class="sd-kicker">Public &amp; Academic Reference Index</div>
        <h1>Ask about the documents in Sinhala or Singlish</h1>
        <p>Search {DOC_COUNT_TOTAL} Sri Lankan government, university, and reference documents. Results quote the original passages directly &mdash; no answers are generated.</p>
        <div class="sd-stat-row">
            <div class="sd-stat"><strong>{DOC_COUNT_TOTAL}</strong><span>Documents</span></div>
            <div class="sd-stat"><strong>{DOC_COUNT_ORIG}</strong><span>Original PDFs</span></div>
            <div class="sd-stat"><strong>{DOC_COUNT_REBUILT}</strong><span>AI-rebuilt texts</span></div>
            <div class="sd-stat"><strong>2</strong><span>Input scripts</span></div>
        </div>
    </div>
    {_HERO_VISUAL}
</div>
"""

INITIAL_OUTPUT_HTML = """
<div class="sd-output-wrap">
    <div class="sd-empty-state">
        <div class="sd-empty-title">Ready to search the archive</div>
        <p>Type a question in Sinhala or Singlish above, pick an example chip, or browse a topic below to see matching passages and their sources.</p>
    </div>
</div>
"""

FOOTER_HTML = """
<footer class="sd-footer">
    <strong>Always check the source.</strong>
    <span>SinDocQA is retrieval-based: it displays quoted excerpts from the indexed documents and does not write or generate answers.</span>
</footer>
"""


def _origin_badge(doc_id: str) -> str:
    clean_id = (doc_id or "").strip().upper()
    if clean_id.startswith("A"):
        return '<span class="sd-origin sd-origin-rebuilt">AI-rebuilt</span>'
    if clean_id.startswith("D"):
        return '<span class="sd-origin sd-origin-orig">Original PDF</span>'
    return ""


def render_output(out: dict) -> tuple[str, bool]:
    """Return (html, has_best_passage)."""
    # Greetings, thanks, help: show ONLY reply
    reply = (out.get("reply") or "").strip()
    if reply:
        return (
            '<div class="sd-output-wrap">'
            f'<div class="sd-reply-card">{html.escape(reply)}</div>'
            "</div>",
            False,
        )

    blocks = []

    # Singlish conversion (always show when present, even if it looks wrong)
    understood_as = (out.get("understood_as") or "").strip()
    if understood_as:
        blocks.append(
            '<div class="sd-understood">'
            '<span class="sd-understood-label">Understood as</span>'
            f'<span class="sd-understood-text">{html.escape(understood_as)}</span>'
            "</div>"
        )

    # Warning (only when not_sure is True; results still shown below)
    if out.get("not_sure"):
        blocks.append(
            '<div class="sd-warning">'
            '<span class="sd-warn-icon" aria-hidden="true">!</span>'
            "<span>The documents may not contain this answer. Please verify the excerpts below against their original sources.</span>"
            "</div>"
        )

    # Best passage
    passage = (out.get("passage") or "").strip()
    if passage:
        blocks.append(
            '<div class="sd-passage-card">'
            '<div class="sd-passage-top">'
            '<span class="sd-section-tag">Best passage</span>'
            '<span class="sd-passage-note">Quoted directly from the source text</span>'
            "</div>"
            f'<p class="sd-passage-text">{html.escape(passage)}</p>'
            "</div>"
        )

    # Top 3 matching excerpts (hide missing page or source link)
    results = out.get("results") or []
    if results:
        blocks.append(
            '<div class="sd-results-heading">'
            "<span>Top results</span>"
            f'<span class="sd-results-count">{len(results)} excerpts</span>'
            "</div>"
        )
        for idx, item in enumerate(results, 1):
            raw_doc_id = (item.get("doc") or "").strip()
            title = html.escape(
                (item.get("title") or "").strip() or (raw_doc_id or "Document")
            )
            doc_id = html.escape(raw_doc_id)
            page = item.get("page")
            source_url = _safe_url(item.get("source") or "")
            text = html.escape((item.get("text") or "").strip())

            meta_parts = [
                f'<span class="sd-rank">{idx}</span>',
                f'<span class="sd-title">{title}</span>',
            ]
            if doc_id:
                meta_parts.append(f'<span class="sd-pill">{doc_id}</span>')
            badge = _origin_badge(raw_doc_id)
            if badge:
                meta_parts.append(badge)
            if page is not None and str(page).strip() != "":
                meta_parts.append(
                    f'<span class="sd-pill">Page {html.escape(str(page))}</span>'
                )
            if source_url:
                meta_parts.append(
                    f'<a class="sd-source-link" href="{source_url}" '
                    'target="_blank" rel="noopener noreferrer">Source link</a>'
                )

            blocks.append(
                '<div class="sd-result-card">'
                f'<div class="sd-result-header">{"".join(meta_parts)}</div>'
                f'<p class="sd-result-text">{text}</p>'
                "</div>"
            )

    if not blocks:
        return (
            '<div class="sd-output-wrap">'
            '<div class="sd-empty-state">'
            '<div class="sd-empty-title">No matching excerpts found</div>'
            "<p>Try rephrasing your question using simpler Sinhala or Singlish keywords.</p>"
            "</div>"
            "</div>",
            False,
        )

    return f'<div class="sd-output-wrap">{"".join(blocks)}</div>', bool(passage)


def _recent_updates(history: list[str]):
    row_vis = gr.update(visible=bool(history))
    btn_updates = []
    for i in range(MAX_RECENT):
        if i < len(history):
            label = history[i] if len(history[i]) <= 58 else history[i][:55] + "..."
            btn_updates.append(gr.update(value=label, visible=True))
        else:
            btn_updates.append(gr.update(value="", visible=False))
    return [row_vis, *btn_updates]


def _push_history(history: list[str], query: str) -> list[str]:
    clean = [q for q in (history or []) if q.lower() != query.lower()]
    return [query, *clean][:MAX_RECENT]


def run_search(question: str, history: list[str]):
    q = (question or "").strip()
    if not q:
        empty_html = (
            '<div class="sd-output-wrap">'
            '<div class="sd-empty-state">'
            '<div class="sd-empty-title">Enter a question first</div>'
            "<p>කරුණාකර සිංහලෙන් හෝ Singlish වලින් ප්‍රශ්නයක් ඇතුළත් කරන්න.</p>"
            "</div>"
            "</div>"
        )
        return (
            empty_html,
            gr.update(visible=False),
            history or [],
            *_recent_updates(history or []),
        )

    try:
        rendered, has_passage = render_output(ask(q))
        new_history = _push_history(history, q)
    except Exception:
        rendered = (
            '<div class="sd-output-wrap">'
            '<div class="sd-error-card">'
            "Something went wrong while searching. Please try again."
            "</div>"
            "</div>"
        )
        has_passage = False
        new_history = history or []

    return (
        rendered,
        gr.update(visible=has_passage),
        new_history,
        *_recent_updates(new_history),
    )


def run_preset(query: str, history: list[str]):
    result = run_search(query, history)
    return (query, *result)


def run_recent(idx: int, history: list[str]):
    items = history or []
    if idx >= len(items):
        return (
            gr.update(),
            gr.update(),
            gr.update(),
            items,
            *_recent_updates(items),
        )
    return run_preset(items[idx], items)


def clear_search(history: list[str]):
    return (
        "",
        INITIAL_OUTPUT_HTML,
        gr.update(visible=False),
        history or [],
        *_recent_updates(history or []),
    )


def render_documents_html(filter_text: str, collection: str) -> str:
    q = (filter_text or "").strip().lower()
    filtered = []
    for d in INDEXED_DOCS:
        if collection == "Original PDF (D)" and d["kind"] != "Original PDF":
            continue
        if collection == "AI-rebuilt (A)" and d["kind"] != "AI-rebuilt":
            continue
        if q:
            hay = f"{d['id']} {d['title']} {d['topic']} {d['source_name']}".lower()
            if q not in hay:
                continue
        filtered.append(d)

    if not filtered:
        return (
            '<div class="sd-empty-state sd-doc-empty">'
            '<div class="sd-empty-title">No documents match your filter</div>'
            "<p>Try clearing the search box or switching the collection filter back to All.</p>"
            "</div>"
        )

    cards = []
    for d in filtered:
        url = _safe_url(d["source_url"])
        origin_cls = "sd-origin-orig" if d["kind"] == "Original PDF" else "sd-origin-rebuilt"
        pages_pill = (
            f'<span class="sd-pill">{html.escape(d["pages"])} pages</span>'
            if d["pages"]
            else ""
        )
        link_html = (
            f'<a class="sd-source-link" href="{url}" target="_blank" rel="noopener noreferrer">Source link</a>'
            if url
            else '<span class="sd-missing-link">Source URL not recorded</span>'
        )
        cards.append(
            '<div class="sd-doc-row">'
            f'<div class="sd-doc-id">{html.escape(d["id"])}</div>'
            '<div class="sd-doc-body">'
            f'<div class="sd-doc-title">{html.escape(d["title"])}</div>'
            '<div class="sd-doc-meta">'
            f'<span class="sd-pill">{html.escape(d["topic"])}</span>'
            f'<span class="sd-origin {origin_cls}">{html.escape(d["kind"])}</span>'
            f"{pages_pill}"
            f'<span class="sd-doc-source">{html.escape(d["source_name"])}</span>'
            "</div>"
            "</div>"
            f'<div class="sd-doc-action">{link_html}</div>'
            "</div>"
        )

    count_label = f"Showing {len(filtered)} of {DOC_COUNT_TOTAL} indexed documents"
    return (
        f'<div class="sd-doc-summary">{count_label}</div>'
        f'<div class="sd-doc-list">{"".join(cards)}</div>'
    )


def build_about_html() -> str:
    member_rows = "".join(
        "<tr>"
        f'<td><span class="sd-pill">{html.escape(mid)}</span></td>'
        f"<td>{html.escape(name)}</td>"
        f'<td><span class="sd-dept">{html.escape(dept)}</span></td>'
        "</tr>"
        for mid, name, dept in TEAM_MEMBERS
    )

    return f"""
<div class="sd-about-wrap">
    <div class="sd-about-intro">
        <h2>How SinDocQA works</h2>
        <p>SinDocQA is a retrieval-based search interface over {DOC_COUNT_TOTAL} Sinhala reference documents. It locates the closest matching passages and links back to the original source &mdash; it never writes or invents answers.</p>
    </div>

    <div class="sd-steps-grid">
        <div class="sd-step-card">
            <div class="sd-step-num">01</div>
            <h3>Ask in Sinhala or Singlish</h3>
            <p>Type naturally in Sinhala Unicode or romanised Singlish. When Singlish is used, the app displays how your query was understood in Sinhala.</p>
        </div>
        <div class="sd-step-card">
            <div class="sd-step-num">02</div>
            <h3>Hybrid passage retrieval</h3>
            <p>Documents are split into passages of roughly 700 characters. Sinhala queries combine character n-gram TF-IDF and <code>multilingual-e5-small</code> via reciprocal rank fusion; Singlish queries add word conversion and phonetic matching.</p>
        </div>
        <div class="sd-step-card">
            <div class="sd-step-num">03</div>
            <h3>Review the source</h3>
            <p>You receive the best short passage plus up to three matching excerpts with document IDs, collection tags, page numbers where available, and source links.</p>
        </div>
    </div>

    <div class="sd-about-split">
        <div class="sd-info-panel">
            <h3>Important limitations</h3>
            <ul>
                <li><strong>Singlish is weaker than Sinhala.</strong> Whenever possible, try phrasing important questions directly in Sinhala Unicode.</li>
                <li><strong>The warning banner is imperfect</strong> and does not apply to Singlish queries.</li>
                <li><strong>AI-rebuilt documents ({DOC_COUNT_REBUILT} files)</strong> were rebuilt cleanly to fix legacy PDF encoding defects and are clearly marked with an <em>AI-rebuilt</em> badge.</li>
                <li><strong>Always check the original source</strong> before relying on dates, fees, rules, or legal text.</li>
            </ul>
        </div>

        <div class="sd-info-panel">
            <h3>Project team</h3>
            <table class="sd-team-table">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Member</th>
                        <th>Dept.</th>
                    </tr>
                </thead>
                <tbody>
                    {member_rows}
                </tbody>
            </table>
        </div>
    </div>
</div>
"""


with gr.Blocks(title="SinDocQA — Sinhala Document Search") as demo:
    recent_state = gr.State([])

    gr.HTML(TOPBAR_HTML)

    with gr.Tabs(elem_id="sd-main-tabs"):
        # -------------------- TAB 1: SEARCH --------------------
        with gr.Tab("Search", id="search"):
            gr.HTML(HERO_HTML)

            with gr.Row(elem_id="sd-search-row"):
                question_box = gr.Textbox(
                    placeholder="සිංහලෙන් හෝ Singlish වලින් ප්‍රශ්නයක් අසන්න...",
                    show_label=False,
                    lines=1,
                    max_lines=3,
                    scale=6,
                    container=False,
                    elem_id="sd-question-box",
                )
                clear_btn = gr.Button(
                    "Clear",
                    variant="secondary",
                    scale=0,
                    min_width=82,
                    elem_id="sd-clear-btn",
                )
                search_btn = gr.Button(
                    "Search",
                    variant="primary",
                    scale=0,
                    min_width=118,
                    elem_id="sd-search-btn",
                )

            gr.HTML('<div class="sd-micro-heading">Try an example</div>')
            with gr.Row(elem_id="sd-examples-row"):
                example_buttons = [
                    gr.Button(ex, elem_classes=["sd-example-btn"], size="sm")
                    for ex in EXAMPLES
                ]

            with gr.Row(visible=False, elem_id="sd-recent-row") as recent_row:
                gr.HTML('<span class="sd-recent-label">Recent</span>')
                recent_buttons = [
                    gr.Button(
                        "",
                        visible=False,
                        elem_classes=["sd-recent-btn"],
                        size="sm",
                    )
                    for _ in range(MAX_RECENT)
                ]

            output_area = gr.HTML(value=INITIAL_OUTPUT_HTML, elem_id="sd-output-area")

            with gr.Row(visible=False, elem_id="sd-copy-row") as copy_row:
                copy_btn = gr.Button(
                    "Copy best passage",
                    variant="secondary",
                    size="sm",
                    elem_id="sd-copy-btn",
                )

            gr.HTML(
                '<div class="sd-section-divider">'
                '<span class="sd-divider-title">Browse by topic</span>'
                '<span class="sd-divider-sub">Select a collection to run a sample search</span>'
                "</div>"
            )
            topic_buttons = []
            for row_start in (0, 3):
                with gr.Row(elem_classes=["sd-topics-row"]):
                    for topic in TOPICS[row_start : row_start + 3]:
                        btn = gr.Button(
                            f"{topic['label']}\n{topic['meta']}",
                            elem_classes=["sd-topic-card"],
                        )
                        topic_buttons.append((btn, topic["query"]))

        # -------------------- TAB 2: DOCUMENTS --------------------
        with gr.Tab(f"Documents ({DOC_COUNT_TOTAL})", id="documents"):
            gr.HTML(
                '<div class="sd-tab-header">'
                "<h2>Indexed Document Library</h2>"
                f"<p>All {DOC_COUNT_TOTAL} documents currently searched by SinDocQA: "
                f"{DOC_COUNT_ORIG} original Wikipedia PDFs (<code>D01&ndash;D11</code>) and "
                f"{DOC_COUNT_REBUILT} clean Unicode AI-rebuilt texts (<code>A01&ndash;A20</code>, excluding <code>A11</code>). "
                "Verify facts against the linked original source.</p>"
                "</div>"
            )
            with gr.Row(elem_id="sd-doc-controls"):
                doc_filter_box = gr.Textbox(
                    placeholder="Filter by title, ID, topic, or source...",
                    show_label=False,
                    container=False,
                    scale=3,
                    elem_id="sd-doc-search",
                )
                doc_collection = gr.Radio(
                    choices=["All", "Original PDF (D)", "AI-rebuilt (A)"],
                    value="All",
                    show_label=False,
                    container=False,
                    scale=2,
                    elem_id="sd-doc-radio",
                )

            docs_list_html = gr.HTML(
                value=render_documents_html("", "All"),
                elem_id="sd-docs-html",
            )

        # -------------------- TAB 3: ABOUT --------------------
        with gr.Tab("About", id="about"):
            gr.HTML(build_about_html())

    gr.HTML(FOOTER_HTML)

    search_outputs = [output_area, copy_row, recent_state, recent_row, *recent_buttons]
    preset_outputs = [question_box, *search_outputs]

    search_btn.click(
        fn=run_search,
        inputs=[question_box, recent_state],
        outputs=search_outputs,
        show_progress="full",
    )
    question_box.submit(
        fn=run_search,
        inputs=[question_box, recent_state],
        outputs=search_outputs,
        show_progress="full",
    )
    clear_btn.click(
        fn=clear_search,
        inputs=[recent_state],
        outputs=preset_outputs,
        show_progress="hidden",
    )
    copy_btn.click(
        fn=None,
        inputs=None,
        outputs=None,
        js=COPY_JS,
    )

    for btn, ex_text in zip(example_buttons, EXAMPLES):
        btn.click(
            fn=lambda h, t=ex_text: run_preset(t, h),
            inputs=[recent_state],
            outputs=preset_outputs,
            show_progress="full",
        )

    for idx, btn in enumerate(recent_buttons):
        btn.click(
            fn=lambda h, i=idx: run_recent(i, h),
            inputs=[recent_state],
            outputs=preset_outputs,
            show_progress="full",
        )

    for btn, q_text in topic_buttons:
        btn.click(
            fn=lambda h, t=q_text: run_preset(t, h),
            inputs=[recent_state],
            outputs=preset_outputs,
            show_progress="full",
        )

    doc_filter_box.change(
        fn=render_documents_html,
        inputs=[doc_filter_box, doc_collection],
        outputs=docs_list_html,
        show_progress="hidden",
    )
    doc_collection.change(
        fn=render_documents_html,
        inputs=[doc_filter_box, doc_collection],
        outputs=docs_list_html,
        show_progress="hidden",
    )


if __name__ == "__main__":
    demo.launch(
        theme=gr.themes.Base(),
        css=_load_css(),
        head=HEAD_HTML,
    )
