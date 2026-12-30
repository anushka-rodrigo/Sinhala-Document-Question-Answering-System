"""SinDocQA search engine: the only file the app needs.

    from qa import ask
    out = ask("...")

out = {"reply": str or None,          # greeting/help answer: show only this
       "understood_as": str or None,  # Singlish converted to Sinhala
       "context": dict or None,       # pass to ask() on the next turn
       "resolved_question": str,      # only present on a resolved follow-up
       "not_sure": bool,
       "passage": str,                # best short passage or source table row
       "answer": str,                 # optional formatted table answer
       "parts": list,                 # only for multiple questions, in input order
       "results": [{"doc", "title", "source", "page", "text"}]}
"""
import collections
import hashlib
import json
import math
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from rapidfuzz import fuzz, process
from sentence_transformers import CrossEncoder, SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

from conversation import answer_context, followup_detail, resolve_question
from eval_utils import ACCEPTED, ROOT, fitz, load_docs, norm, nows
from evidence import location_row, ranking_request, ranking_rows, required_details, supports_details
from questions import split_questions
from segmentation import split_pieces, split_sentences

SETTINGS = Path(__file__).with_name("settings.json")
MODEL_NAME = "intfloat/multilingual-e5-small"
RERANKER_NAME = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"

try:                                     # use the downloaded copy, no internet check
    model = SentenceTransformer(MODEL_NAME, local_files_only=True)
except Exception:                        # first run only: download it
    model = SentenceTransformer(MODEL_NAME)

try:                                     # use the downloaded copy, no internet check
    reranker = CrossEncoder(RERANKER_NAME, local_files_only=True)
except Exception:                        # first run only: download it
    reranker = CrossEncoder(RERANKER_NAME)

CACHE = ROOT / "cache" / (MODEL_NAME.split("/")[-1] + ".npz")


def embed_pieces(texts):
    """Numbers for each piece. Only pieces not seen before are sent to the model."""
    inputs = ["passage: " + t for t in texts]
    keys = [hashlib.sha1(x.encode("utf-8")).hexdigest() for x in inputs]
    saved = {}
    if CACHE.exists():
        try:
            with np.load(CACHE) as data:
                saved = dict(zip(data["keys"].tolist(), data["vectors"]))
        except Exception:
            print("Cache unreadable, rebuilding it.")
    new = {k: x for k, x in zip(keys, inputs) if k not in saved}
    if new:
        print(f"Preparing {len(new)} new pieces (saved for next time)...")
        saved.update(zip(new, model.encode(list(new.values()), normalize_embeddings=True)))
        CACHE.parent.mkdir(exist_ok=True)
        np.savez(CACHE, keys=np.array(list(saved)), vectors=np.array(list(saved.values())))
    return np.array([saved[k] for k in keys])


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
        pieces.extend((name, part) for part in split_pieces(text, size))
    return pieces


# ---------- 2. Singlish and stopword helpers ----------
CONSONANTS = dict(zip(
    "කඛගඝඞඟචඡජඣඤඥටඨඩඪණඬතථදධනඳපඵබභමඹයරලවශෂසහළෆ",
    "k k g g n n c c j j n n t t d d n d t t d d n d p p b b m b y r l w s s s h l f".split(),
))
VOWELS = dict(zip("අආඇඈඉඊඋඌඑඒඓඔඕඖ", "a a a a i i u u e e ai o o au".split()))
SIGNS = dict(zip("ාැෑිීුූෙේෛොෝෞ", "a a a i i u u e e ai o o au".split()))

# Common English and domain terms mapped to standard Sinhala
ENGLISH = {
    "application": "අයදුම්පත", "form": "ආකෘති පත්‍රය", "list": "ලැයිස්තුව",
    "passport": "විදේශ ගමන් බලපත්‍රය", "license": "බලපත්‍රය", "licence": "බලපත්‍රය",
    "driving": "රියදුරු", "campus": "විශ්වවිද්‍යාල", "university": "විශ්වවිද්‍යාල",
    "bursary": "ශිෂ්‍යාධාර", "scholarship": "ශිෂ්‍යත්ව", "online": "මාර්ගගත",
    "number": "අංකය", "bank": "බැංකු", "account": "ගිණුම", "price": "මිල",
    "fee": "ගාස්තු", "fees": "ගාස්තු", "age": "වයස", "date": "දිනය",
    "office": "කාර්යාලය", "apply": "අයදුම්", "register": "ලියාපදිංචි",
    "certificate": "සහතිකය", "exam": "විභාගය", "student": "ශිෂ්‍යයා",
    "students": "ශිෂ්‍යයන්", "card": "හැඳුනුම්පත", "hotline": "ක්ෂණික ඇමතුම්",
    "dengue": "ඩෙංගු", "complaint": "පැමිණිලි", "complain": "පැමිණිලි",
    "arrest": "අත්අඩංගුවට", "corruption": "දූෂණ", "unit": "ඒකකය",
    "cricket": "ක්‍රිකට්", "match": "තරග", "fixing": "පාවාදීම",
    "law": "නීතිය", "act": "පනත", "fine": "දඩය", "penalty": "දඬුවම්",
    "tax": "බදු", "department": "දෙපාර්තමේන්තුව", "authority": "අධිකාරිය",
    "private": "පෞද්ගලික", "degree": "උපාධි", "emergency": "හදිසි",
    "hospital": "රෝහල", "police": "පොලිස්", "loan": "ණය", "debt": "ණය",
    "salary": "වැටුප්", "percent": "සියයට", "ticket": "ටිකට්", "train": "දුම්රිය",
    "head": "ප්‍රධාන", "appointment": "හමුවීම", "weather": "කාලගුණය",
    "score": "ලකුණු", "rate": "අනුපාතය", "anti": "විරෝධී",
    "federation": "සම්මේලනය", "railway": "දුම්රිය", "station": "දුම්රියපොළ",
    "ragging": "නවකවදය", "rescrutiny": "නැවත සමීක්ෂණය", "cover": "ආවරණය",
    "ird": "දේශීය ආදායම් දෙපාර්තමේන්තුව", "caa": "පාරිභෝගික කටයුතු අධිකාරිය",
    "dmc": "ආපදා කළමනාකරණ මධ්‍යස්ථානය", "ugc": "විශ්වවිද්‍යාල ප්‍රතිපාදන කොමිෂන් සභාව",
    "volleyball": "වොලිබෝල්", "libero": "ලිබරෝ",
    "consumer": "පාරිභෝගිකයා", "labour": "කම්කරු", "labor": "කම්කරු",
    "balance": "ශේෂය", "check": "පරීක්ෂා", "website": "වෙබ් අඩවිය",
    "download": "බාගත", "documents": "ලියකියවිලි", "results": "ප්‍රතිඵල",
    "ol": "සාමාන්‍ය පෙළ", "al": "උසස් පෙළ", "biometric": "ජෛවමිතික",
    "robert": "රොබට්", "knox": "නොක්ස්", "calvin": "කැල්වින්", "cycle": "චක්‍රය",
    "photosynthesis": "ප්‍රභාසංශ්ලේෂණය", "oxygen": "ඔක්සිජන්",
    "section": "වගන්තිය", "current": "වර්තමාන", "latest": "නවතම",
}

SINGLISH_COMMON = {
    "sri": "ශ්‍රී", "lanka": "ලංකා", "lankawe": "ලංකාවේ", "loke": "ලෝකයේ",
    "eka": "එක", "eke": "එකේ", "ekak": "එකක්", "ekata": "එකට",
    "mokakda": "මොකක්ද", "monawada": "මොනවාද", "mona": "මොන",
    "kohomada": "කොහොමද", "kawadada": "කවදාද", "koheda": "කොහේද",
    "keeyada": "කීයද", "kiyada": "කීයද", "kawda": "කවුද",
    "thiyena": "තියෙන", "thiyenne": "තියෙන්නේ", "thiyenawada": "තියෙනවාද",
    "wenne": "වෙන්නේ", "wenna": "වෙන්න", "wela": "වෙලා", "unoth": "වුණොත්",
    "one": "ඕනෑ", "oneda": "ඕනෑද", "ona": "ඕනෑ",
    "karanna": "කරන්න", "karanne": "කරන්නේ", "karana": "කරන", "kaloth": "කළොත්",
    "ganna": "ගන්න", "danna": "දාන්න", "daddi": "දැමීමේදී", "kiyanna": "කියන්න",
    "bari": "බැරි", "puluwan": "පුළුවන්", "puluwanda": "පුළුවන්ද",
    "wage": "වගේ", "dewal": "දේවල්", "dewalda": "දේවල්ද",
    "awurudda": "අවුරුද්ද", "awuruddeda": "අවුරුද්දේද",
    "wadi": "වැඩි", "wisthara": "විස්තර", "ahanna": "අහන්න",
    "katha": "කතා", "bo": "බෝ", "maduru": "මදුරු", "warga": "වර්ග",
    "deka": "දෙක", "nayak": "ණයක්", "gewana": "ගෙවන", "gewanna": "ගෙවන්න",
    "lokkanta": "ප්‍රධානීන්ට", "nawaththanna": "නැවැත්වීමට",
    "haduwe": "හැදුවේ", "amunala": "අමුණා", "yawanna": "යවන්න",
    "pihitala": "පිහිටා", "usama": "උසම", "kanda": "කන්ද",
    "eye": "ඊයේ", "idan": "සිට", "walata": "වලට", "inna": "ඉන්න",
    "kiyala": "කියලා", "simawak": "සීමාවක්", "saha": "සහ", "ho": "හෝ",
    "yatathe": "යටතේ", "pilibanda": "පිළිබඳ", "sandaha": "සඳහා", "peya": "පැය",
    "neethiya": "නීතිය", "bhaara": "භාර", "bhara": "භාර",
    "purawanna": "පුරවන්න", "maruna": "මියගිය", "miya": "මිය",
    "kaata": "කාට", "kaatada": "කාටද", "katada": "කාටද", "kiyanne": "කියන්නේ",
    "sambandayakda": "සම්බන්ධතාවයද", "sambandhayakda": "සම්බන්ධතාවයද",
    "widiyata": "විදිහට", "wee": "වී", "eken": "එකෙන්", "karaganna": "කරගන්න",
    "weni": "වැනි", "wani": "වැනි", "waganthiya": "වගන්තිය", "waganthiye": "වගන්තියේ",
    "palaweni": "පළවෙනි", "gaththa": "ගත්", "piyawaredi": "පියවරේදී",
    "palawani": "පළවැනි", "palamu": "පළමු", "deweni": "දෙවෙනි", "thunweni": "තුන්වෙනි",
    "first": "පළමු", "second": "දෙවන", "third": "තෙවන", "world": "ලෝක", "global": "ලෝක",
    "hadena": "හැදෙන", "asthaya": "අස්ථායි", "sanyogayen": "සංයෝගයෙන්",
    "bankuweda": "බැංකුවේද", "bankuwa": "බැංකුව", "bankuwe": "බැංකුවේ",
    "anuradhapura": "අනුරාධපුර", "hadaddi": "හදද්දී", "keedenekta": "කීදෙනෙකුට",
    "salkala": "සලකා", "plan": "සැලැස්ම",
}

QUERY_ALIASES = {
    "පාස්පෝට්": "විදේශ ගමන් බලපත්‍රය", "පාස්පෝර්ට්": "විදේශ ගමන් බලපත්‍රය",
    "ඇප්ලයි": "අයදුම්", "dark reaction": "අඳුරු ප්‍රතික්‍රියාව",
    "one-day": "එක් දින", "o/l": "සාමාන්‍ය පෙළ", "a/l": "උසස් පෙළ",
    "ඇවිදින මාර්ග": "ඇවිදින මංපෙත්",
}

# High-frequency Sinhala question and function words excluded from coverage checks
SI_STOP_PREFIXES = {
    "මොනව", "කොහො", "කීයද", "කවදා", "කවුද", "කුමක", "මොන", "කොහේ", "මොකක", "කොපම",
    "සඳහා", "පිළි", "වලට", "වලි", "එකක", "එකේ", "එකට", "එක", "මේ",
    "කරන", "වෙන", "වෙලා", "තියෙ", "පුළු", "ඕනෑ", "ඕන", "අද",
    "සහ", "හෝ", "යටත", "ගැන", "කියල", "දෙවල", "වගේ", "අවශ", "ලබා",
}

# Syllable transliteration tables for Singlish fallback
_SI_CONSONANTS = [
    ("ndh", "ඳ"), ("ng", "ඟ"), ("nd", "ඬ"), ("mb", "ඹ"),
    ("kh", "ඛ"), ("gh", "ඝ"), ("ch", "ච"), ("jh", "ඣ"),
    ("th", "ත"), ("dh", "ද"), ("ph", "ඵ"), ("bh", "භ"),
    ("sh", "ශ"), ("gn", "ඥ"), ("kn", "ඤ"),
    ("k", "ක"), ("g", "ග"), ("c", "ච"), ("j", "ජ"),
    ("t", "ට"), ("d", "ඩ"), ("n", "න"), ("p", "ප"),
    ("b", "බ"), ("m", "ම"), ("y", "ය"), ("r", "ර"),
    ("l", "ල"), ("v", "ව"), ("w", "ව"), ("s", "ස"),
    ("h", "හ"), ("f", "ෆ"),
]
_SI_VOWEL_SIGNS = [
    ("aa", "ා"), ("ae", "ැ"), ("ii", "ී"), ("ee", "ේ"),
    ("uu", "ූ"), ("oo", "ෝ"), ("ai", "ෛ"), ("au", "ෞ"),
    ("a", ""), ("i", "ි"), ("u", "ු"), ("e", "ෙ"), ("o", "ො"),
]
_SI_INDEP_VOWELS = [
    ("aa", "ආ"), ("ae", "ඇ"), ("ii", "ඊ"), ("ee", "ඒ"),
    ("uu", "ඌ"), ("oo", "ඕ"), ("ai", "ඓ"), ("au", "ඖ"),
    ("a", "අ"), ("i", "ඉ"), ("u", "උ"), ("e", "එ"), ("o", "ඔ"),
]


def transliterate_word(w):
    """Rule-based Singlish syllable transliteration to Sinhala Unicode."""
    out, i, n = [], 0, len(w)
    while i < n:
        matched = False
        for rom, si in _SI_CONSONANTS:
            if w.startswith(rom, i):
                i += len(rom)
                v_matched = False
                for vrom, vsign in _SI_VOWEL_SIGNS:
                    if w.startswith(vrom, i):
                        out.append(si + vsign)
                        i += len(vrom)
                        v_matched = True
                        break
                if not v_matched:
                    out.append(si + "්")
                matched = True
                break
        if matched:
            continue
        for vrom, vsi in _SI_INDEP_VOWELS:
            if w.startswith(vrom, i):
                out.append(vsi)
                i += len(vrom)
                matched = True
                break
        if not matched:
            out.append(w[i])
            i += 1
    return "".join(out)


def romanize(text):
    out, i = [], 0
    while i < len(text):
        c, nxt = text[i], text[i + 1:i + 2]
        if c in CONSONANTS:
            out.append(CONSONANTS[c])
            if nxt in SIGNS:
                out.append(SIGNS[nxt])
                i += 1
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
    for a, b in [("ch", "c"), ("sh", "s"), ("th", "t"), ("dh", "d"), ("kh", "k"), ("gh", "g"),
                 ("ph", "p"), ("bh", "b"), ("ng", "n"), ("ae", "a"), ("aa", "a"), ("ii", "i"),
                 ("ee", "e"), ("oo", "o"), ("uu", "u"), ("v", "w")]:
        s = s.replace(a, b)
    s = re.sub(r"(.)\1+", r"\1", s)
    return re.sub(r"(?<=\w)[aeiou]", "", s)


def _norm_rom(s):
    s = s.lower()
    for a, b in [("ch", "c"), ("sh", "s"), ("th", "t"), ("dh", "d"), ("kh", "k"), ("gh", "g"),
                 ("ph", "p"), ("bh", "b"), ("aa", "a"), ("ii", "i"), ("ee", "e"),
                 ("oo", "o"), ("uu", "u"), ("v", "w")]:
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)


# ---------- 3. index ----------
def build(size=700, clean=True):
    """(Re)build everything. Experiments call this with other values."""
    global pieces, maker, table, vectors, s_maker, s_table
    global vocab, rom_vocab, rom_by_first, corpus_latin, word_counts
    pieces = make_pieces(size, clean)
    texts = [t for _, t in pieces]
    maker = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
    table = maker.fit_transform(texts)
    vectors = embed_pieces(texts)
    s_maker = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
    s_table = s_maker.fit_transform([sound_key(romanize(norm(t))) for t in texts])

    vocab, rom_vocab, rom_by_first = {}, {}, collections.defaultdict(list)
    corpus_latin, word_counts = set(), collections.Counter()

    for word, _ in collections.Counter(
        w for t in texts for w in re.findall(r"[\u0D80-\u0DFF\u200d]+", t)
    ).most_common():
        rom = _norm_rom(romanize(norm(word)))
        if len(rom) >= 3 and rom not in rom_vocab:
            rom_vocab[rom] = word
            rom_by_first[rom[0]].append(rom)
        vocab.setdefault(sound_key(romanize(norm(word))), word)

    for t in texts:
        for tok in re.findall(r"[a-zA-Z]{2,}", t):
            corpus_latin.add(tok.lower())
        word_counts.update({w[:4] for w in norm(t).split()})


# ---------- 4. search methods (each returns piece numbers, best first) ----------
def merge(*weighted_orders):
    points = {}
    for item in weighted_orders:
        if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], (int, float)):
            order, weight = item
        else:
            order, weight = item, 1.0
        for rank, i in enumerate(order[:50]):
            points[i] = points.get(i, 0.0) + weight / (60 + rank + 1)
    return sorted(points, key=points.get, reverse=True)


def _encode_query(q):
    return model.encode("query: " + q, normalize_embeddings=True)


def tfidf(q):
    return (maker.transform([q]) @ table.T).toarray()[0].argsort()[::-1]


def e5_scores(q, q_vec=None):
    vec = q_vec if q_vec is not None else _encode_query(q)
    return vectors @ vec


def e5(q, q_vec=None):
    return e5_scores(q, q_vec).argsort()[::-1]


def both(q, q_vec=None):
    return merge((tfidf(q), 1.0), (e5(q, q_vec), 1.0))


def sound(q):
    words = q.lower().replace("?", "").split()
    text = " ".join(romanize(norm(ENGLISH[w])) if w in ENGLISH else w for w in words)
    return (s_maker.transform([sound_key(text)]) @ s_table.T).toarray()[0].argsort()[::-1]


def _translate_token(token, mixed):
    w = token.lower()
    if is_sinhala(token) or (mixed and token.isupper() and len(token) <= 5 and w in corpus_latin):
        return token
    if w in ENGLISH:
        return ENGLISH[w]
    if w in SINGLISH_COMMON:
        return SINGLISH_COMMON[w]
    if w.isdigit() or w.endswith("%") or re.fullmatch(r"\d+(?:st|nd|rd|th)", w) or (mixed and (token.isupper() or w in corpus_latin)):
        return token
    if w in corpus_latin:
        return w.upper() if len(w) <= 5 else w
    nw = _norm_rom(w)
    if nw in rom_vocab:
        return rom_vocab[nw]
    if len(nw) >= 4:
        match = process.extractOne(nw, rom_by_first.get(nw[0], ()), scorer=fuzz.ratio, score_cutoff=84)
        if match:
            return rom_vocab[match[0]]
    return token if mixed else transliterate_word(w)


def to_sinhala(q):
    """Translate Latin tokens in place, preserving Sinhala, numbers and source abbreviations."""
    mixed = is_sinhala(q)
    # The benefits guide indexes application documents under EPF ප්‍රතිලාභ.
    q = re.sub(r"^EPF (?:ලබා ගැනීමට|ගන්න) (?=අවශ්‍ය (?:ලියකියවිලි|ලේඛන))",
               "EPF ප්‍රතිලාභ ලබා ගැනීමට ", q, flags=re.I)
    for phrase, replacement in QUERY_ALIASES.items():
        q = re.sub(r"(?<![a-zA-Z\u0d80-\u0dff])" + re.escape(phrase) + r"(?![a-zA-Z\u0d80-\u0dff])",
                   replacement, q, flags=re.I)
    if mixed:
        # Retain explicit aliases such as "(Libero)" for evidence matching.
        return re.sub(r"\([a-zA-Z]+\)|[a-zA-Z0-9]+",
                      lambda m: m[0] if m[0].startswith("(") else _translate_token(m[0], True), q)
    tokens = re.findall(r"\d+%|[a-zA-Z0-9]+|[\u0d80-\u0dff\u200d]+", q)
    return " ".join(_translate_token(w, False) for w in tokens)


def singlish(q, q_si=None, q_si_vec=None):
    si_query = q_si if q_si is not None else to_sinhala(q)
    return merge(
        (tfidf(si_query), 1.0),
        (e5(si_query, q_si_vec), 1.4),
        (sound(q), 1.0),
        (e5(q), 0.7),
    )


def is_sinhala(q):
    return bool(re.search(r"[\u0D80-\u0DFF]", q))


def drop_repeats(order, k=3, max_shared=0.4):
    """Skip a piece if much of it (over 40% of sentences) is already shown."""
    chosen, seen = [], set()
    for i in order:
        doc, text = pieces[i]
        # A short heading may be repeated at the start of the next chunk.
        # Keep its continuation so deduplication doesn't remove the actual data.
        if i + 1 < len(pieces) and pieces[i + 1][0] == doc and pieces[i + 1][1].startswith(text + " "):
            i += 1
            text = pieces[i][1]
        parts = set(split_sentences(text))
        if not parts:
            continue
        if len(parts & seen) / len(parts) <= max_shared:
            chosen.append(i)
            seen |= parts
        if len(chosen) == k:
            break
    return chosen


def rerank(question_si, cand_ids):
    """Score candidate chunks with the cross-encoder, returning [(piece_id, score), ...]."""
    if not cand_ids or not question_si.strip():
        return [(i, 0.0) for i in cand_ids]
    pairs = [(question_si, pieces[i][1]) for i in cand_ids]
    scores = reranker.predict(pairs)
    return sorted(zip(cand_ids, [float(s) for s in scores]), key=lambda x: x[1], reverse=True)


def _ranking_match(request, indices):
    """Only use a table row if it is present in the indexed source text."""
    year, place = request
    if year is None:
        return None
    for i in indices:
        doc, text = pieces[i]
        if "රටේ" not in text and not re.search(r"\d{4}", text):
            continue
        for entry in ranking_rows(doc):
            if (entry.year, entry.place) == (year, place) and entry.row in text:
                return i, entry
    return None


def _search(q, k=3, pool=10, source_doc=None):
    """Return the normalized question and only passages with matching evidence."""
    question_si = to_sinhala(q)
    has_sinhala = is_sinhala(q)
    si_mode = has_sinhala and question_si == q
    if k <= 0 or pool <= 0 or not any(c.isalpha() for c in question_si):
        return question_si, []

    request = ranking_request(question_si)
    if request:
        docs = {doc for doc, text in pieces if "webometrics" in text.lower()}
        if source_doc:
            docs.intersection_update([source_doc])
        match = _ranking_match(request, (i for i, (doc, _) in enumerate(pieces) if doc in docs))
        return question_si, [match[0]] if match else []

    q_si_vec = _encode_query(question_si)
    order = both(question_si, q_si_vec) if has_sinhala else singlish(q, question_si, q_si_vec)
    if source_doc:
        order = [i for i in order if pieces[i][0] == source_doc]
    cand_ids = drop_repeats(order, k=pool)
    limits = _load_settings()
    details = list(required_details(question_si))
    ids = []
    for i, score in rerank(question_si, cand_ids):
        text = pieces[i][1]
        if not supports_details(details, text):
            continue
        overlap = coverage(question_si, i)
        similarity = vectors[i] @ q_si_vec
        if overlap < limits.get("cover_limit", 0.10):
            continue
        # A flattened table scores poorly as prose. Only allow a location
        # lookup to override the reranker for a structurally matched row.
        row = location_row(question_si, text)
        if row and supports_details(details, row) and similarity >= limits.get("e5_limit", 0.80):
            return question_si, [i]
        min_similarity = limits.get("e5_limit", 0.80)
        if score > 0 and overlap >= limits.get("strong_cover", 0.30):
            min_similarity = limits.get("e5_limit_strong_match", 0.78)
        if score < _rerank_limit(si_mode, limits, overlap) or similarity < min_similarity:
            continue
        if any(_windows(text, details)):
            ids.append(i)
            if len(ids) == k:
                break
    return question_si, ids


def search(q, k=3, pool=10):
    """Interleave matches so the first question cannot consume all result slots."""
    groups = [_search(part, k, pool)[1] for part in split_questions(q)]
    ordered = (group[rank] for rank in range(max(map(len, groups)))
               for group in groups if rank < len(group))
    return list(dict.fromkeys(ordered))[:k]


# ---------- 5. "not sure" and best passage ----------
def e5_score(q, q_vec=None):
    return float(e5_scores(q, q_vec).max())


def coverage(q, piece_id=None):
    """IDF-weighted query prefix coverage. Experiments can still use the top three."""
    ids = tfidf(q)[:3] if piece_id is None else [piece_id]
    top = " " + " ".join(norm(pieces[i][1]) for i in ids)
    words = [w[:4] for w in norm(q).split() if len(w) >= 2 and w[:4] not in SI_STOP_PREFIXES]
    weights = [math.log((len(pieces) + 1) / (word_counts[w] + 1)) for w in words]
    return sum(x for w, x in zip(words, weights) if " " + w in top) / (sum(weights) or 1)


def _load_settings():
    if SETTINGS.exists():
        return json.loads(SETTINGS.read_text(encoding="utf-8"))
    return {}


def _rerank_limit(si_mode, limits, overlap):
    if si_mode:
        return limits.get("rerank_limit_si", -1.0)
    # Transliteration can lower reranker scores even when key terms match.
    if overlap >= limits.get("strong_cover_sg", 0.30):
        return limits.get("rerank_limit_sg_strong_cover", -2.5)
    return limits.get("rerank_limit_sg", -1.5)


def not_sure(q, top_rerank_score=None):
    """A score alone cannot confirm evidence or rule out an exact directory row."""
    parts = split_questions(q)
    if len(parts) > 1:
        return not any(_search(part, k=1)[1] for part in parts)
    question_si, ids = _search(q, k=1)
    if not ids:
        return True
    if top_rerank_score is None or ranking_request(question_si) or location_row(question_si, pieces[ids[0]][1]):
        return False
    si_mode = is_sinhala(q) and question_si == q
    return top_rerank_score < _rerank_limit(si_mode, _load_settings(), coverage(question_si, ids[0]))


def _windows(text, details):
    """Keep the answer with its heading and exclude standalone references."""
    parts = split_sentences(text)
    if not parts:
        return
    for j in range(max(1, len(parts) - 1)):
        # A following heading may introduce a different question. Keep
        # the preceding answer even when this is the only window.
        window = parts[j]
        if j + 1 < len(parts) and not parts[j + 1].endswith(("?", "පහත දැක්වේ.")):
            window += " " + parts[j + 1]
        if window.endswith(("?", "පහත දැක්වේ.")):
            continue
        if re.match(r'^\d+\. ["“]', window) or window.startswith("වෙතින් සම්ප්‍රවේශනය"):
            continue
        if supports_details(details, window):
            yield window


def best_passage(question_si, ids):
    """Rerank windows that still contain the detail requested by the user."""
    request = ranking_request(question_si)
    if request:
        match = _ranking_match(request, ids)
        return match[1].row if match else ""
    details = list(required_details(question_si))
    passages = []
    for i in ids:
        text = pieces[i][1]
        row = location_row(question_si, text)
        if row and supports_details(details, row):
            return row
        passages.extend(_windows(text, details))
    if not passages:
        return ""
    if not question_si.strip():
        return passages[0]
    scores = reranker.predict([(question_si, p) for p in passages])
    return passages[int(max(range(len(scores)), key=lambda idx: float(scores[idx])))]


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


def _ask_one(q, context=None):
    """Pass the previous response's context for follow-ups. No global chat state."""
    out = {"reply": None, "understood_as": None, "not_sure": False, "passage": "", "results": [],
           "context": context}
    text = q.strip().lower().strip(" .!?")
    if not text:
        return {**out, "not_sure": True} if q.strip() else out
    for pattern, reply in RULES:                    # greetings, thanks, help: no search
        if re.fullmatch(pattern, text):
            return {**out, "reply": reply}

    detail = followup_detail(q)
    if detail is not None:
        if not context or not detail:
            out["reply"] = "කරුණාකර ඔබ අසන විෂය සඳහන් කර ප්‍රශ්නය නැවත අසන්න."
            out["not_sure"] = True
            return out
        q = resolve_question(context, detail)
        out["resolved_question"] = q
        question_si, ids = _search(q, source_doc=context["doc"])
    else:
        # A standalone question starts a new topic even when it has no answer.
        out["context"] = None
        question_si, ids = _search(q)
    if question_si != q:
        out["understood_as"] = question_si
    if not ids:
        out["not_sure"] = True
        return out

    request = ranking_request(question_si)
    if request:
        i, entry = _ranking_match(request, ids)
        doc = pieces[i][0]
        out["answer"] = f"{entry.name} විශ්වවිද්‍යාලය"
        out["ranking"] = {"year": entry.year, "place": entry.place}
        out["passage"] = entry.row
        out["results"] = [{"doc": doc, **CATALOG[doc], "page": entry.page, "text": entry.row}]
        out["context"] = {"topic": out["answer"], "doc": doc}
        return out

    out["passage"] = best_passage(question_si, ids)
    if not out["passage"]:
        out["not_sure"] = True
        return out
    out["results"] = [result(i) for i in ids]
    if detail is None:
        out["context"] = answer_context(q, out)
    return out


def ask(q, context=None):
    """Answer independent questions separately, retaining each one's evidence."""
    questions = split_questions(q)
    if len(questions) == 1:
        return _ask_one(q, context=context)

    parts = [{"question": question, **_ask_one(question)} for question in questions]
    supported = [part for part in parts if not part["not_sure"] and (part["passage"] or part["reply"])]
    # Keep the aggregate useful for callers that don't render the individual
    # sections. Each passage contributes its own source, even for a long list.
    sources = []
    for part in supported:
        if part["passage"]:
            sources.append(next(r for r in part["results"] if part["passage"] in r["text"]))
    return {
        "parts": parts,
        "partial": 0 < len(supported) < len(parts),
        "not_sure": not supported,
        "reply": None,
        "understood_as": None,
        "context": None,
        "passage": "\n\n".join(part["passage"] for part in supported if part["passage"]),
        "results": sources,
    }


build()
