"""SinDocQA search engine: the only file the app needs.

    from qa import ask
    out = ask("...")

out = {"reply": str or None,          # greeting/help answer: show only this
       "understood_as": str or None,  # Singlish converted to Sinhala
       "not_sure": bool,
       "passage": str,                # best short passage
       "results": [{"doc", "title", "source", "page", "text"}]}
"""
import collections, json, math, re
from pathlib import Path
from functools import lru_cache

from rapidfuzz import fuzz, process
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

from eval_utils import ACCEPTED, ROOT, fitz, load_docs, norm, nows

SETTINGS = Path(__file__).with_name("settings.json")
model = SentenceTransformer("intfloat/multilingual-e5-small")


# ---------- 1. cleaning and cutting ----------
def clean_text(text):
    text = text.replace("ාා", "ා")
    text = re.sub("\u200d\\s+", "\u200d", text)          # words broken by PDF extraction
    text = re.sub(r"\[(\d+|[a-z])\]", "", text)          # [121], [c]
    text = re.sub(r"(මූලාශ්‍රය\s*:\s*)?https?://\S+", " ", text)
    return text


def make_pieces(size, clean):
    pieces = []
    for name, text in load_docs().items():
        if clean:
            text = clean_text(text)
        text = " ".join(text.split())
        current, last = "", ""
        for sentence in re.split(r"(?<=[.?!])\s+", text):
            for part in [sentence[i:i + size] for i in range(0, len(sentence), size)]:
                if current and len(current) + len(part) > size:
                    pieces.append((name, current))
                    current = last if len(last) < 250 else ""
                current = (current + " " + part).strip()
                last = part
        pieces.append((name, current))
    return pieces


# ---------- 2. Singlish helpers ----------
CONSONANTS = dict(zip("කඛගඝඞඟචඡජඣඤඥටඨඩඪණඬතථදධනඳපඵබභමඹයරලවශෂසහළෆ",
    "k k g g n n c c j j n n t t d d n d t t d d n d p p b b m b y r l w s s s h l f".split()))
VOWELS = dict(zip("අආඇඈඉඊඋඌඑඒඓඔඕඖ", "a a a a i i u u e e ai o o au".split()))
SIGNS = dict(zip("ාැෑිීුූෙේෛොෝෞ", "a a a i i u u e e ai o o au".split()))
ENGLISH = {"application": "අයදුම්පත", "form": "ආකෘති පත්‍රය", "list": "ලැයිස්තුව",
    "passport": "විදේශ ගමන් බලපත්‍රය", "license": "බලපත්‍රය", "driving": "රියදුරු",
    "campus": "විශ්වවිද්‍යාල", "university": "විශ්වවිද්‍යාල", "bursary": "ශිෂ්‍යාධාර",
    "online": "මාර්ගගත", "number": "අංකය", "bank": "බැංකු", "account": "ගිණුම",
    "price": "මිල", "fee": "ගාස්තු", "age": "වයස", "date": "දිනය", "office": "කාර්යාලය",
    "apply": "අයදුම්", "register": "ලියාපදිංචි", "certificate": "සහතිකය",
    "exam": "විභාගය", "student": "ශිෂ්‍යයා", "card": "හැඳුනුම්පත"}


def romanize(text):
    out, i = [], 0
    while i < len(text):
        c, nxt = text[i], text[i + 1:i + 2]
        if c in CONSONANTS:
            out.append(CONSONANTS[c])
            if nxt in SIGNS:
                out.append(SIGNS[nxt]); i += 1
            elif nxt == "්":
                i += 1
            else:
                out.append("a")
        else:
            out.append(VOWELS.get(c, "n" if c == "ං" else c))
        i += 1
    return "".join(out)


def sound_key(s):
    s = s.lower()
    for a, b in [("ch","c"),("sh","s"),("th","t"),("dh","d"),("kh","k"),("gh","g"),("ph","p"),("bh","b"),
                 ("ng","n"),("ae","a"),("aa","a"),("ii","i"),("ee","e"),("oo","o"),("uu","u"),("v","w")]:
        s = s.replace(a, b)
    s = re.sub(r"(.)\1+", r"\1", s)
    return re.sub(r"(?<=\w)[aeiou]", "", s)


# ---------- 3. index ----------
def build(size=700, clean=True):
    """(Re)build everything. Experiments call this with other values."""
    global pieces, maker, table, vectors, s_maker, s_table, vocab, word_counts
    pieces = make_pieces(size, clean)
    texts = [t for _, t in pieces]
    maker = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
    table = maker.fit_transform(texts)
    vectors = model.encode(["passage: " + t for t in texts], normalize_embeddings=True)
    s_maker = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
    s_table = s_maker.fit_transform([sound_key(romanize(norm(t))) for t in texts])
    vocab, word_counts = {}, collections.Counter()
    for word, _ in collections.Counter(
            w for t in texts for w in re.findall(r"[\u0D80-\u0DFF\u200d]+", t)).most_common():
        vocab.setdefault(sound_key(romanize(norm(word))), word)
    for t in texts:
        word_counts.update({w[:4] for w in norm(t).split()})


# ---------- 4. search methods (each returns piece numbers, best first) ----------
def merge(*orders):
    points = {}
    for order in orders:
        for rank, i in enumerate(order[:50]):
            points[i] = points.get(i, 0) + 1 / (60 + rank + 1)
    return sorted(points, key=points.get, reverse=True)


def tfidf(q):
    return (maker.transform([q]) @ table.T).toarray()[0].argsort()[::-1]


def e5(q):
    return (vectors @ model.encode("query: " + q, normalize_embeddings=True)).argsort()[::-1]


def both(q):
    return merge(tfidf(q), e5(q))


def sound(q):
    words = q.lower().replace("?", "").split()
    text = " ".join(romanize(norm(ENGLISH[w])) if w in ENGLISH else w for w in words)
    return (s_maker.transform([sound_key(text)]) @ s_table.T).toarray()[0].argsort()[::-1]


def to_sinhala(q):
    out, keys = [], list(vocab)
    for w in re.findall(r"[a-z0-9]+", q.lower()):
        if w in ENGLISH:
            out.append(ENGLISH[w])
        elif w.isdigit():
            out.append(w)
        else:
            match = process.extractOne(sound_key(w), keys, scorer=fuzz.ratio, score_cutoff=75)
            if match:
                out.append(vocab[match[0]])
    return " ".join(out)


def singlish(q):
    return merge(both(to_sinhala(q)), sound(q))


def is_sinhala(q):
    return bool(re.search(r"[\u0D80-\u0DFF]", q))


def drop_repeats(order, k=3, max_shared=0.4):
    """Skip a piece if much of it (over 40% of sentences) is already shown."""
    chosen, seen = [], set()
    for i in order:
        parts = set(re.split(r"(?<=[.?!])\s+", pieces[i][1]))
        if len(parts & seen) / len(parts) <= max_shared:
            chosen.append(i)
            seen |= parts
        if len(chosen) == k:
            break
    return chosen


def search(q, k=3):
    return drop_repeats(both(q) if is_sinhala(q) else singlish(q), k)


# ---------- 5. "not sure" and best passage ----------
def e5_score(q):
    return float((vectors @ model.encode("query: " + q, normalize_embeddings=True)).max())


def coverage(q):
    top = " ".join(norm(pieces[i][1]) for i in tfidf(q)[:3])
    words = [w[:4] for w in norm(q).split()]
    weights = [math.log((len(pieces) + 1) / (word_counts[w] + 1)) for w in words]
    return sum(x for w, x in zip(words, weights) if w in top) / (sum(weights) or 1)


def not_sure(q):
    if not is_sinhala(q) or not SETTINGS.exists():       # not measured for Singlish
        return False
    limits = json.loads(SETTINGS.read_text())
    return e5_score(q) < limits["e5_limit"] or coverage(q) < limits["cover_limit"]


def best_passage(question_si, ids):
    passages = []
    for i in ids:
        parts = re.split(r"(?<=[.?!])\s+", pieces[i][1])
        passages += [" ".join(parts[j:j + 2]) for j in range(max(1, len(parts) - 1))]
    spelling = (maker.transform(passages) @ maker.transform([question_si]).T).toarray()[:, 0]
    meaning = model.encode(["passage: " + p for p in passages], normalize_embeddings=True) @ \
              model.encode("query: " + question_si, normalize_embeddings=True)
    return passages[int((spelling + meaning).argmax())]

# ---------- 6. source details (title, link, page) ----------
def read_catalog():
    """{doc_id: {"title", "source"}} from the two catalog tables."""
    info = {}
    for name in ("catalog.md", "catalog_ai_rebuilt.md"):
        header = None
        for line in (ROOT / "data" / name).read_text(encoding="utf-8-sig").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if "title" in cells and "source_url" in cells:
                header = cells
            elif header and line.startswith("|") and re.fullmatch(r"[AD]\d\d", cells[0]):
                row = dict(zip(header, cells))
                url = row.get("source_url", "").rstrip("$")
                info[cells[0]] = {"title": row.get("title", ""),
                                  "source": url if url.startswith("http") else ""}
    return info


@lru_cache(maxsize=None)
def pdf_pages(doc):
    """Text of each page, spaces removed. Only the D documents have real page numbers."""
    files = list(ACCEPTED.glob(f"{doc}_*.pdf"))
    if not files:
        return []
    with fitz.open(files[0]) as pdf:
        return [nows(clean_text(page.get_text())) for page in pdf]


def page_of(doc, text):
    pages = pdf_pages(doc)
    start = "".join(pages).find(nows(text)[:80])
    if not pages or start < 0:
        return None
    total = 0
    for number, page in enumerate(pages, 1):
        total += len(page)
        if start < total:
            return number


def result(i):
    doc, text = pieces[i]
    info = CATALOG.get(doc, {"title": "", "source": ""})
    return {"doc": doc, "title": info["title"], "source": info["source"],
            "page": page_of(doc, text), "text": text}


CATALOG = read_catalog()

# ---------- 7. the function the app calls ----------
RULES = [
    (r"(hi|hello|hey|ayubowan|ආයුබෝවන්)", "ආයුබෝවන්! ලේඛන පිළිබඳ ප්‍රශ්නයක් අසන්න."),
    (r"(thanks|thank you|sthuthi|istuti|ස්ත[ුූ]තියි)", "සතුටුයි! තවත් ප්‍රශ්නයක් තිබේ නම් අසන්න."),
    (r"(help|udaw|උදව්)", "සිංහලෙන් හෝ Singlish වලින් ප්‍රශ්නයක් ටයිප් කරන්න."),
]


def ask(q):
    out = {"reply": None, "understood_as": None, "not_sure": False, "passage": "", "results": []}
    text = q.strip().lower().strip(" .!?")
    if not text:
        return out
    for pattern, reply in RULES:                    # greetings, thanks, help: no search
        if re.fullmatch(pattern, text):
            return {**out, "reply": reply}
    ids = search(q)
    question_si = q
    if not is_sinhala(q):
        question_si = out["understood_as"] = to_sinhala(q)
    out["not_sure"] = not_sure(q)
    out["passage"] = best_passage(question_si, ids)
    out["results"] = [result(i) for i in ids]
    return out


build()