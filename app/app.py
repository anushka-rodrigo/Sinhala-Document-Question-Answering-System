import base64
import html
import sys
import traceback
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
    const text = Array.from(document.querySelectorAll('.sd-passage-text'), el => {
        const question = el.closest('.sd-question-part')?.querySelector('h3');
        const passage = (el.innerText || el.textContent || '').trim();
        return question ? question.textContent + '\\n' + passage : passage;
    }).join('\\n\\n');
    if (!text) return;

    const markCopied = () => {
        const btn = document.querySelector('#sd-copy-btn button, button#sd-copy-btn');
        if (!btn) return;
        const original = btn.dataset.origLabel || btn.textContent;
        btn.dataset.origLabel = original;
        btn.textContent = 'Copied ✓';
        btn.classList.add('sd-copied');
        window.clearTimeout(btn._sdCopyTimer);
        btn._sdCopyTimer = window.setTimeout(() => {
            btn.textContent = original;
            btn.classList.remove('sd-copied');
        }, 1800);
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

FALLBACK_LOGO_SVG = (
    '<svg class="sd-brand-mark" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<rect width="40" height="40" rx="11" fill="#15803D"/>'
    '<rect x="9" y="8" width="16" height="21" rx="3" fill="#FFFFFF" fill-opacity="0.95"/>'
    '<path d="M13 14H21M13 18H19M13 22H17" stroke="#15803D" stroke-width="1.8" stroke-linecap="round"/>'
    '<circle cx="25.5" cy="24.5" r="5.5" fill="#84CC16" stroke="#FFFFFF" stroke-width="2"/>'
    '<path d="M29.6 28.6L33 32" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>'
    "</svg>"
)

FALLBACK_EMPTY_SVG = (
    '<svg class="sd-empty-svg" viewBox="0 0 56 56" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<rect x="10" y="9" width="28" height="36" rx="7" fill="#FFFFFF" stroke="#D5E3DA" stroke-width="1.8"/>'
    '<path d="M17 19H31M17 25H28M17 31H24" stroke="#9BB0A3" stroke-width="2" stroke-linecap="round"/>'
    '<circle cx="37" cy="36" r="9" fill="#ECFCCB" stroke="#65A30D" stroke-width="2.2"/>'
    '<path d="M43.5 42.5L48 47" stroke="#15803D" stroke-width="2.6" stroke-linecap="round"/>'
    "</svg>"
)


def _asset_data_uri(candidates: list[tuple[str, str]]) -> str:
    for filename, mime in candidates:
        path = ASSETS_DIR / filename
        if path.exists():
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{encoded}"
    return ""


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
    """Load metadata for documents indexed by src/qa.py (D*.pdf & A*.txt)."""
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

LOGO_URI = _asset_data_uri(
    [("logo.png", "image/png"), ("logo.svg", "image/svg+xml")]
)
HERO_BG_URI = _asset_data_uri([("hero-bg.jpg", "image/jpeg"), ("hero-bg.png", "image/png")])
HERO_ART_URI = _asset_data_uri([("hero_library.svg", "image/svg+xml")])
EMPTY_ICON_URI = _asset_data_uri([("docs-icon.png", "image/png")])

FAVICON_TAG = f'<link rel="icon" href="{LOGO_URI}">' if LOGO_URI else ""

HEAD_HTML = f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Sinhala:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">
{FAVICON_TAG}
"""

_BRAND_VISUAL = (
    f'<img class="sd-brand-mark" src="{LOGO_URI}" alt="SinDocQA logo" width="38" height="38">'
    if LOGO_URI
    else FALLBACK_LOGO_SVG
)

_EMPTY_VISUAL = (
    f'<img class="sd-empty-img" src="{EMPTY_ICON_URI}" alt="" width="76" height="76">'
    if EMPTY_ICON_URI
    else FALLBACK_EMPTY_SVG
)

TOPBAR_HTML = f"""
<header class="sd-topbar">
    <div class="sd-brand">
        {_BRAND_VISUAL}
        <div class="sd-brand-text">
            <span class="sd-brand-name">SinDocQA</span>
            <span class="sd-brand-sub">Sinhala &amp; Singlish Document Search</span>
        </div>
    </div>
    <div class="sd-topbar-pills">
        <span class="sd-top-pill"><span class="sd-live-dot"></span>Sinhala &amp; Singlish</span>
        <span class="sd-top-pill">Source-Backed Retrieval</span>
    </div>
</header>
"""


def _build_hero_html() -> str:
    bg_style = (
        f' style="background-image: linear-gradient(120deg, rgba(255,255,255,0.88) 0%, rgba(240,253,244,0.80) 100%), url(\'{HERO_BG_URI}\');"'
        if HERO_BG_URI
        else ""
    )
    art_html = (
        f'<div class="sd-hero-visual"><img src="{HERO_ART_URI}" alt="Document search illustration"></div>'
        if HERO_ART_URI
        else (
            '<div class="sd-hero-cards" aria-hidden="true">'
            '<div class="sd-mini-card sd-mc-1"><span class="sd-mc-dot"></span><span>Direct Excerpts</span></div>'
            '<div class="sd-mini-card sd-mc-2"><span class="sd-mc-dot"></span><span>Sinhala &amp; Singlish</span></div>'
            '<div class="sd-mini-card sd-mc-3"><span class="sd-mc-dot"></span><span>Verified Source Links</span></div>'
            "</div>"
        )
    )
    return f"""
<section class="sd-hero"{bg_style}>
    <div class="sd-hero-copy">
        <span class="sd-hero-badge">Document Search Interface</span>
        <h1>Find exact passages from Sinhala reference documents</h1>
        <p>Ask questions in Unicode Sinhala or everyday Singlish and inspect matching excerpts alongside their original source links.</p>
    </div>
    {art_html}
</section>
"""


HERO_HTML = _build_hero_html()

SEARCH_PANE_HEADER_HTML = """
<div class="sd-pane-head">
    <span class="sd-pane-kicker">Ask a question</span>
    <h2>Search the documents</h2>
    <p>Type in Unicode Sinhala or Singlish. Results appear on the right.</p>
</div>
"""

INITIAL_OUTPUT_HTML = f"""
<div class="sd-output-wrap sd-output-initial">
    <div class="sd-answer-head">
        <div>
            <span class="sd-pane-kicker">Results workspace</span>
            <h2>Answer &amp; Source Excerpts</h2>
        </div>
        <span class="sd-status-chip">Ready</span>
    </div>
    <div class="sd-empty-state">
        {_EMPTY_VISUAL}
        <div class="sd-empty-title">Ask anything from the reference library</div>
        <p>Enter a question on the left, click an example, or choose a topic to view the best matching passage and supporting source excerpts here.</p>
        <div class="sd-empty-hints">
            <span>Unicode Sinhala</span>
            <span>Singlish</span>
            <span>Source Links</span>
        </div>
    </div>
    <div class="sd-guide-strip">
        <div class="sd-guide-item">
            <span class="sd-guide-num">1</span>
            <div>
                <strong>Ask naturally</strong>
                <p>Use Unicode Sinhala or everyday Singlish keywords.</p>
            </div>
        </div>
        <div class="sd-guide-item">
            <span class="sd-guide-num">2</span>
            <div>
                <strong>Review best passage</strong>
                <p>The closest excerpt is highlighted at the top for quick reading.</p>
            </div>
        </div>
        <div class="sd-guide-item">
            <span class="sd-guide-num">3</span>
            <div>
                <strong>Verify the source</strong>
                <p>Open the linked document to confirm official details.</p>
            </div>
        </div>
    </div>
</div>
"""

FOOTER_HTML = """
<footer class="sd-footer">
    <strong>Always check the source.</strong>
    <span>SinDocQA retrieves direct excerpts from indexed documents and does not write or invent answers.</span>
</footer>
"""


def _origin_badge(doc_id: str) -> str:
    clean_id = (doc_id or "").strip().upper()
    if clean_id.startswith("A"):
        return '<span class="sd-origin sd-origin-rebuilt">AI-rebuilt</span>'
    if clean_id.startswith("D"):
        return '<span class="sd-origin sd-origin-orig">Original PDF</span>'
    return ""


def _answer_head(status_text: str) -> str:
    return (
        '<div class="sd-answer-head">'
        "<div>"
        '<span class="sd-pane-kicker">Results workspace</span>'
        "<h2>Answer &amp; Source Excerpts</h2>"
        "</div>"
        f'<span class="sd-status-chip sd-status-active">{html.escape(status_text)}</span>'
        "</div>"
    )


def render_output(out: dict) -> tuple[str, bool]:
    """Return (html, has_best_passage)."""
    parts = out.get("parts")
    if not parts:
        return _render_single(out)
    answered = sum(not part["not_sure"] for part in parts)
    blocks = [_answer_head(f"{answered} of {len(parts)} answered")]
    has_passage = False
    for index, part in enumerate(parts, 1):
        body, can_copy = _render_single(part, grouped=True)
        has_passage |= can_copy
        blocks.append(
            '<section class="sd-question-part">'
            f'<h3>{index}. {html.escape(part["question"])}</h3>'
            f'{body}</section>'
        )
    return f'<div class="sd-output-wrap">{"".join(blocks)}</div>', has_passage


def _render_single(out: dict, grouped: bool = False) -> tuple[str, bool]:
    resolved = out.get("resolved_question")
    context_note = (
        f'<div class="sd-followup">Searched for <strong>{html.escape(resolved)}</strong></div>'
        if resolved else ""
    )
    # Show only reply for greetings, thanks, or help prompts
    reply = (out.get("reply") or "").strip()
    if reply:
        return (
            '<div class="sd-output-wrap">'
            f"{'' if grouped else _answer_head('Reply')}"
            f'<div class="sd-reply-card">{html.escape(reply)}</div>'
            "</div>",
            False,
        )

    results = out.get("results") or []
    if out.get("not_sure") and not results:
        return (
            '<div class="sd-output-wrap">'
            f"{'<strong>No matches</strong>' if grouped else _answer_head('No matches')}"
            f"{context_note}"
            '<div class="sd-warning">'
            '<span class="sd-warn-icon" aria-hidden="true">!</span>'
            "<span>No sufficiently relevant passage was found in the indexed documents. "
            "Try rephrasing the question or ask about a topic covered by the reference library.</span>"
            "</div></div>",
            False,
        )

    not_sure = bool(out.get("not_sure"))
    status_label = f"{len(results)} matching excerpt" + ("" if len(results) == 1 else "s") if results else "No matches"
    blocks = [] if grouped else [_answer_head(status_label)]
    if context_note:
        blocks.append(context_note)

    if not_sure:
        blocks.append(
            '<div class="sd-warning">'
            '<span class="sd-warn-icon" aria-hidden="true">!</span>'
            "<span>The documents may not contain this answer. Please verify the excerpts below against their original sources.</span>"
            "</div>"
        )

    passage = "" if not_sure else (out.get("passage") or "").strip()
    if passage:
        blocks.append(
            '<div class="sd-passage-card">'
            '<div class="sd-passage-top">'
            '<span class="sd-section-tag">Best passage</span>'
            '<span class="sd-passage-note">Direct excerpt from source text</span>'
            "</div>"
            f'<p class="sd-passage-text">{html.escape(passage)}</p>'
            "</div>"
        )

    # Top matching excerpts
    if results:
        if grouped:
            docs = ", ".join(dict.fromkeys(item["doc"] for item in results))
            blocks.append(
                '<details class="sd-part-sources">'
                f'<summary>View sources · {html.escape(docs)}</summary>'
            )
        results_heading = "Closest related excerpts" if not_sure else "Top results"
        blocks.append(
            '<div class="sd-results-heading">'
            f"<span>{results_heading}</span>"
            f'<span class="sd-results-sub">{status_label}</span>'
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

            meta_pills = []
            if doc_id:
                meta_pills.append(f'<span class="sd-doc-code">{doc_id}</span>')
            badge = _origin_badge(raw_doc_id)
            if badge:
                meta_pills.append(badge)
            if page is not None and str(page).strip() != "":
                meta_pills.append(
                    f'<span class="sd-pill">Page {html.escape(str(page))}</span>'
                )

            source_html = (
                f'<a class="sd-source-link" href="{source_url}" '
                'target="_blank" rel="noopener noreferrer">Open source</a>'
                if source_url
                else ""
            )

            blocks.append(
                '<article class="sd-result-card">'
                '<div class="sd-result-header">'
                f'<span class="sd-rank">{idx}</span>'
                '<div class="sd-result-title-block">'
                f'<div class="sd-title">{title}</div>'
                f'<div class="sd-result-pills">{"".join(meta_pills)}</div>'
                "</div>"
                f"{source_html}"
                "</div>"
                f'<p class="sd-result-text">{text}</p>'
                "</article>"
            )

        if grouped:
            blocks.append("</details>")

    if not passage and not results:
        return (
            '<div class="sd-output-wrap">'
            f"{_answer_head('No matches')}"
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
            label = history[i] if len(history[i]) <= 54 else history[i][:51] + "..."
            btn_updates.append(gr.update(value=label, visible=True))
        else:
            btn_updates.append(gr.update(value="", visible=False))
    return [row_vis, *btn_updates]


def _push_history(history: list[str], query: str) -> list[str]:
    clean = [q for q in (history or []) if q.lower() != query.lower()]
    return [query, *clean][:MAX_RECENT]


def run_search(question: str, history: list[str], context=None):
    q = (question or "").strip()
    if not q:
        empty_html = (
            '<div class="sd-output-wrap">'
            f"{_answer_head('Waiting')}"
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
            context,
        )

    try:
        out = ask(q, context=context)
        rendered, has_passage = render_output(out)
        # Recent buttons must replay the original subject after a topic switch.
        new_history = _push_history(history, out.get("resolved_question", q))
        context = out["context"]
    except Exception:
        traceback.print_exc()
        rendered = (
            '<div class="sd-output-wrap">'
            f"{_answer_head('Error')}"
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
        context,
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
            gr.update(),
        )
    return run_preset(items[idx], items)


def clear_search(history: list[str]):
    return (
        "",
        INITIAL_OUTPUT_HTML,
        gr.update(visible=False),
        history or [],
        *_recent_updates(history or []),
        None,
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
        page_label = "1 page" if d["pages"] == "1" else f"{d['pages']} pages"
        pages_pill = (
            f'<span class="sd-pill">{html.escape(page_label)}</span>'
            if d["pages"]
            else ""
        )
        link_html = (
            f'<a class="sd-source-link" href="{url}" target="_blank" rel="noopener noreferrer">Open source</a>'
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
        f'<td><span class="sd-doc-code">{html.escape(mid)}</span></td>'
        f"<td>{html.escape(name)}</td>"
        f'<td><span class="sd-dept">{html.escape(dept)}</span></td>'
        "</tr>"
        for mid, name, dept in TEAM_MEMBERS
    )

    return f"""
<div class="sd-about-wrap">
    <div class="sd-about-intro">
        <span class="sd-pane-kicker">System overview</span>
        <h2>About SinDocQA</h2>
        <p>SinDocQA is a retrieval-based Sinhala &amp; Singlish document question-answering interface. It finds the closest matching passages directly from indexed reference documents and links back to the original source &mdash; it never invents text.</p>
    </div>

    <div class="sd-kpi-grid">
        <div class="sd-kpi-card">
            <span class="sd-kpi-label">Total Documents</span>
            <strong class="sd-kpi-value">{DOC_COUNT_TOTAL}</strong>
            <span class="sd-kpi-sub">Indexed Sinhala references</span>
        </div>
        <div class="sd-kpi-card">
            <span class="sd-kpi-label">Original PDFs</span>
            <strong class="sd-kpi-value">{DOC_COUNT_ORIG}</strong>
            <span class="sd-kpi-sub"><code>D01&ndash;D11</code> collection</span>
        </div>
        <div class="sd-kpi-card">
            <span class="sd-kpi-label">AI-Rebuilt Texts</span>
            <strong class="sd-kpi-value">{DOC_COUNT_REBUILT}</strong>
            <span class="sd-kpi-sub"><code>A01&ndash;A20</code> clean Unicode</span>
        </div>
        <div class="sd-kpi-card">
            <span class="sd-kpi-label">Input Scripts</span>
            <strong class="sd-kpi-value">2</strong>
            <span class="sd-kpi-sub">Sinhala &amp; Singlish</span>
        </div>
    </div>

    <div class="sd-steps-grid">
        <div class="sd-step-card">
            <div class="sd-step-num">01</div>
            <h3>Ask in Sinhala or Singlish</h3>
            <p>Type naturally in Sinhala Unicode or romanised Singlish to search across the indexed reference documents.</p>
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
                <li><strong>AI-rebuilt documents ({DOC_COUNT_REBUILT} files)</strong> were rebuilt cleanly to fix legacy PDF encoding defects and are marked with an <em>AI-rebuilt</em> badge.</li>
                <li><strong>Always check the original source</strong> before relying on dates, fees, rules, or legal text.</li>
            </ul>
        </div>

        <div class="sd-info-panel">
            <h3>Project team ({len(TEAM_MEMBERS)} members)</h3>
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
    context_state = gr.State(None)

    gr.HTML(TOPBAR_HTML)

    with gr.Tabs(elem_id="sd-main-tabs"):
        # Search tab
        with gr.Tab("Search", id="search"):
            gr.HTML(HERO_HTML)

            with gr.Row(elem_id="sd-workspace"):
                # Left search panel
                with gr.Column(elem_id="sd-left-pane", scale=5, min_width=320):
                    gr.HTML(SEARCH_PANE_HEADER_HTML)

                    with gr.Row(elem_id="sd-search-row"):
                        question_box = gr.Textbox(
                            placeholder="සිංහලෙන් හෝ Singlish වලින් ප්‍රශ්නයක් අසන්න...",
                            show_label=False,
                            lines=3,
                            max_lines=3,
                            scale=1,
                            container=False,
                            elem_id="sd-question-box",
                        )

                    with gr.Row(elem_id="sd-search-actions"):
                        search_btn = gr.Button(
                            "Search",
                            variant="primary",
                            scale=3,
                            elem_id="sd-search-btn",
                        )
                        clear_btn = gr.Button(
                            "Clear",
                            variant="secondary",
                            scale=1,
                            elem_id="sd-clear-btn",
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

                    gr.HTML(
                        '<div class="sd-section-divider">'
                        '<span class="sd-divider-title">Browse by topic</span>'
                        '<span class="sd-divider-sub">Run a sample search</span>'
                        "</div>"
                    )
                    topic_buttons = []
                    with gr.Row(elem_classes=["sd-topics-grid"]):
                        for topic in TOPICS:
                            btn = gr.Button(
                                f"{topic['label']}\n{topic['meta']}",
                                elem_classes=["sd-topic-card"],
                            )
                            topic_buttons.append((btn, topic["query"]))

                # Right results panel
                with gr.Column(elem_id="sd-right-pane", scale=7, min_width=380):
                    output_area = gr.HTML(
                        value=INITIAL_OUTPUT_HTML,
                        elem_id="sd-output-area",
                    )

                    with gr.Row(visible=False, elem_id="sd-copy-row") as copy_row:
                        copy_btn = gr.Button(
                            "Copy answers",
                            variant="secondary",
                            size="sm",
                            elem_id="sd-copy-btn",
                        )

        # Documents tab
        with gr.Tab("Documents", id="documents"):
            gr.HTML(
                '<div class="sd-tab-header">'
                '<span class="sd-pane-kicker">Reference library</span>'
                "<h2>Indexed Documents</h2>"
                f"<p>Browse all {DOC_COUNT_TOTAL} documents searched by SinDocQA: "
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

        # About tab
        with gr.Tab("About", id="about"):
            gr.HTML(build_about_html())

    gr.HTML(FOOTER_HTML)

    search_outputs = [output_area, copy_row, recent_state, recent_row, *recent_buttons, context_state]
    preset_outputs = [question_box, *search_outputs]

    search_btn.click(
        fn=run_search,
        inputs=[question_box, recent_state, context_state],
        outputs=search_outputs,
        show_progress="minimal",
    )
    question_box.submit(
        fn=run_search,
        inputs=[question_box, recent_state, context_state],
        outputs=search_outputs,
        show_progress="minimal",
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
            show_progress="minimal",
        )

    for idx, btn in enumerate(recent_buttons):
        btn.click(
            fn=lambda h, i=idx: run_recent(i, h),
            inputs=[recent_state],
            outputs=preset_outputs,
            show_progress="minimal",
        )

    for btn, q_text in topic_buttons:
        btn.click(
            fn=lambda h, t=q_text: run_preset(t, h),
            inputs=[recent_state],
            outputs=preset_outputs,
            show_progress="minimal",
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