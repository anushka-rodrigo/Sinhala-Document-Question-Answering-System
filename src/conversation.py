"""Resolve short follow-ups using only the previous answer's subject and source."""
import re


_REFERENCE = re.compile(
    r"^(?:ඒකට|ඒකෙ|ඒකේ|ඒක|ඒ සඳහා|ඒ ගැන|එයට|එහි|එය|මේකට|මේකේ|"
    r"eekata|ekata|eeke|eke|eka|ehi|e sandaha|its|what about it)(?:\s+|$)", re.I
)
_SHORT_DETAIL = re.compile(
    r"(?:ගාස්තුව|ගාස්තු|මිල|උස|වයස) (?:කීයද|කොපමණද)|"
    r"(?:අවශ්‍ය )?(?:ලියකියවිලි|ලේඛන) මොනවාද|"
    r"(?:fee|fees|price|gaasthuwa|gasthuwa)(?: eka)? (?:keeyada|kiyada)|"
    r"(?:one |ona )?documents monawada|වලංගු කාලය (?:කොපමණද|කීයද)|"
    r"(?:validity|valid period)(?: eka)? (?:mokakda|keeyada|kiyada)", re.I
)


def followup_detail(question):
    """Return only the requested detail, or None for a standalone question."""
    text = question.strip().rstrip(" ?？.!")
    ref = _REFERENCE.match(text)
    if ref:
        text = text[ref.end():].strip()
    elif not _SHORT_DETAIL.fullmatch(text):
        return None
    if re.fullmatch(r"(?:fee|fees|gaasthuwa|gasthuwa)(?: eka)? (?:keeyada|kiyada)", text, re.I):
        return "ගාස්තුව කීයද"
    if re.fullmatch(r"(?:one |ona )?documents monawada", text, re.I):
        return "අවශ්‍ය ලියකියවිලි මොනවාද"
    if re.fullmatch(r"(?:validity|valid period)(?: eka)? (?:mokakda|keeyada|kiyada)", text, re.I):
        return "වලංගු කාලය කොපමණද"
    return re.sub(r"^එක දින ", "එක් දින ", text)


def answer_context(question, answer):
    """Use the source of the highlighted passage, which may not be the first hit."""
    if not answer["passage"] or re.search(r"\s(?:saha|and|සහ|හා|&)\s|[?？]\s*\S", question, re.I):
        return None
    source = next((r for r in answer["results"] if answer["passage"] in r["text"]), None)
    if not source:
        return None
    title = source["title"]
    acronym = re.search(r"\(([A-Z]{2,})\)", title)
    topic = acronym[1] if acronym else re.split(r" \(| — ", title)[0]
    topic = re.sub(r"^ශ්‍රී ලංකා(?:වේ)? ", "", topic).strip()
    if not topic:
        return None
    return {"topic": topic, "doc": source["doc"]}


def resolve_question(context, detail):
    topic = context["topic"]
    if topic == "ගමන් බලපත්‍රය" and not re.search(r"ගාස්තු|fee|මිල", detail, re.I):
        topic = "විදේශ " + topic
    return f"{topic} {detail}?"
