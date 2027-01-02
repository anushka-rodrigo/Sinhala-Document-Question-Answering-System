"""Identify independent questions before Singlish conversion and document search."""
import re


_JOIN = r"(?:saha|and|සහ|හා|වගේම|ඒ වගේම|[&+])"
_CONNECTOR = re.compile(rf"\s+{_JOIN}\s+|\s*[&+]\s*", re.I)
_QUESTION_END = re.compile(
    r"(?:kohomada|koheda|mokakda|monawada|monavada|keeyada|kiyada|kawada(?:da)?|"
    r"kawda|kaatada|puluwanda|කොහොමද|කොහේද|කොහෙද|මොකක්ද|කුමක්ද|මොනවාද|"
    r"කීයද|කවදාද|කවුද|කාටද|පුළුවන්ද)\s*[,.:]?$", re.I
)
_DEPENDENT = re.compile(r"^(?:එහි|ඒක|එය|එම|ඒ සඳහා|ඒකට|ehi|eka|ekata|its|it)(?:\s|$)", re.I)
_RELATION = re.compile(
    r"(?:^|\s)(?:අතර|වෙනස\S*|සම්බන්ධ\S*|athara?|wenasa\S*|"
    r"difference\S*|compare|between|together|vs\.?)(?:\s|[?.,]|$)", re.I
)
_ACRONYM = re.compile(r"(?:[A-Z]{2,8}|epf|tin|nic|rti|ugc|caa)\??")
# Action predicates imply repeating the request for each listed topic.
_ACTION_PREDICATE = re.compile(
    r"\s+(?=(?:(?:ekata|walata|එකට|වලට)\s+)?"
    r"(?:ganna|labaganna|labaa?|apply|register|"
    r"ගන්න|ගැනීමට|ලබා|ලබාගන්න|ලබාගැනීමට|අයදුම්)(?:\s|[?.,]|$))", re.I
)
# Bare interrogatives and postpositions often govern a single coordinated phrase
# (e.g. "වයස සහ ආදායම් සීමාව මොනවාද?"), so only distribute them across acronyms.
_TOPIC_PREDICATE = re.compile(
    r"\s+(?=(?:kiyanne|gana|pilibanda|sandaha|walata|ekata|mokakda|monawada|kohomada|documents|fees?|"
    r"කියන්නේ|ගැන|පිළිබඳ|සඳහා|වලට|එකට|යනු|මොනවාද|කුමක්ද|ගාස්තු)(?:\s|[?.,]|$))", re.I
)


def _split_topics(clauses, predicate, acronyms_only=False):
    last = predicate.split(clauses[-1], maxsplit=1)
    if len(last) != 2:
        return None
    topics = [*clauses[:-1], last[0]]
    topics = [name.strip() for topic in topics for name in topic.split(",") if name.strip()]
    if any(len(name.split()) > 3 or not any(c.isalpha() for c in name)
           or _ACTION_PREDICATE.search(name) or _TOPIC_PREDICATE.search(name) for name in topics):
        return None
    if acronyms_only and not all(_ACRONYM.fullmatch(name) for name in topics):
        return None
    return [f"{topic} {last[1]}" for topic in topics]


def _split_clause(text):
    clauses = _CONNECTOR.split(text)
    if len(clauses) == 1 and "," in text:
        # Keep lists, dates and numbers together unless a question ends here.
        comma_parts = text.split(",")
        if all(_QUESTION_END.search(part.strip().rstrip("?？")) for part in comma_parts):
            clauses = [part.strip() for part in comma_parts]
    if len(clauses) < 2 or any(not part.strip() for part in clauses):
        return [text]

    # Two complete questions can be joined without a question mark.
    if all(_QUESTION_END.search(part) for part in clauses[:-1]):
        if any(_DEPENDENT.match(part) for part in clauses[1:]):
            return [text]
        return [part.rstrip(",") for part in clauses]

    # "EPF saha TIN ganna ..." -> "EPF ganna ...", "TIN ganna ...".
    # Don't detach a noun from a longer question about a single shared fact.
    if _RELATION.search(text):
        return [text]
    for predicate, acronyms_only in ((_ACTION_PREDICATE, False), (_TOPIC_PREDICATE, True)):
        parts = _split_topics(clauses, predicate, acronyms_only=acronyms_only)
        if parts:
            return parts
    if all(_ACRONYM.fullmatch(part.strip()) for part in clauses):
        return [part.strip() for part in clauses]
    return [text]


def split_questions(question):
    """Preserve the original string for a single question and the order of multiple ones."""
    parts = []
    for clause in re.split(r"[;\r\n]+|(?<=[?？])\s*(?=[^?？\s])", question.strip()):
        clause = clause.strip()
        if parts:
            clause = re.sub(rf"^{_JOIN}\s+", "", clause, flags=re.I)
        if any(c.isalnum() for c in clause):
            parts.extend(_split_clause(clause))
    return parts if len(parts) > 1 else [question]
