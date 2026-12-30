"""Evidence requirements for questions that name a specific detail."""
import re
from dataclasses import dataclass
from functools import lru_cache

from eval_utils import ACCEPTED, fitz, norm


@dataclass(frozen=True)
class Ranking:
    year: int
    place: int
    name: str
    row: str
    page: int


def ranking_request(question):
    """Recognize a question asking which university held a national rank."""
    q = norm(question)
    if not re.search(r"webometrics|වෙබ්මිතික|වෙබෝමෙට්රික්ස්", q):
        return None
    years = re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", q)
    order = re.search(r"(?<!\d)(\d{1,3})\s*(?:වැනි|වෙනි|වන|ස්ථාන|st|nd|rd|th)", q)
    if order:
        place = int(order[1])
    elif re.search(r"පළමු|පළවෙනි|පළවැනි|පලවෙනි|ප්රථම|first", q):
        place = 1
    elif re.search(r"දෙවැනි|දෙවන|දෙවෙනි|second", q):
        place = 2
    elif re.search(r"තුන්වැනි|තුන්වෙනි|තෙවන|third", q):
        place = 3
    else:
        return None
    # Ambiguous dates and worldwide rankings cannot be answered by a
    # national-rank lookup. Do not silently substitute another edition.
    if len(years) != 1 or re.search(r"ලෝක|world|global", q):
        return (None, place)
    return (int(years[0]), place)


@lru_cache(maxsize=None)
def ranking_rows(doc):
    """Read the actual PDF columns, including empty change cells lost in plain text."""
    path = next(ACCEPTED.glob(f"{doc}_*.pdf"), None)
    if not path:
        return ()
    rows = []
    with fitz.open(path) as pdf:
        previous = ""
        for page in pdf:
            content = page.get_text().lower()
            # The heading can be on the page preceding the table.
            if "webometrics" in content + previous and "රටේ" in content:
                for table in page.find_tables().tables:
                    cells = table.extract()
                    if len(cells) < 3:
                        continue
                    for col, header in enumerate(cells[0]):
                        year = re.match(r"(\d{4})\b", header or "")
                        if not year or not (cells[1][col] or "").startswith("රටේ"):
                            continue
                        for row in cells[2:]:
                            rank = (row[col] or "").strip()
                            if not row[0] or not rank.isdigit():
                                continue
                            name = " ".join(row[0].split())
                            text = " ".join(" ".join(cell or "" for cell in row).split())
                            rows.append(Ranking(int(year[1]), int(rank), name, text, page.number + 1))
            previous = content
    return tuple(rows)


def required_details(question):
    """Patterns that must occur together in the source, beyond topical similarity."""
    q = norm(question)
    section = re.search(r"(?:^| )(\d+)\s*(?:(?:වැනි|වන|වෙනි) )?වගන්ති", q)
    if not section:
        section = re.search(r"වගන්තිය (?:අංක )?(\d+)", q)
    if section:
        n = section[1]
        yield rf"(?:^| ){n} (?:\d+ )?(?:(?:වැනි|වන|වෙනි) )?වගන්ති|වගන්තිය (?:අංක )?{n}(?: |$)"

    # A bank account alone doesn't identify a bank. A generic sport or
    # organization name likewise doesn't establish the requested role.
    if re.search(r"(?:මොන|කුමන|කවර) බැංකු|බැංකුව (?:මොක|කුම)", q):
        yield r"බැංකුව|බැංකු නාම|බැංකු නම"
    if re.search(r"වර්තමාන|වත්මන්|නවතම", q):
        yield r"වර්තමාන|වත්මන්|නවතම"
    if re.search(r"සභාපති|නායකයා|පුහුණුකරු|කමිටුව", q):
        for term in ("සභාපති", "නායක", "පුහුණුකර", "කමිටු", "කාන්තා", "පිරිමි"):
            if term in q:
                yield term
    if "ගාස්තු" in q:
        yield r"ගාස්තු|රුපියල්|නොමිලේ"
        for term in ("එක් දින", "රියදුරු", "බාලවයස්"):
            if term in q:
                yield term
    if re.search(r"කාලසීමා|කොච්චර දවස්|කොපමණ කාල", q):
        yield r"(?:^| )(?:දින|දවස්|පැය|සති|මාස|වසර|අවුරුදු|\d{4} \d{4}(?: |$))"
    for number in re.findall(r"(?<!\d)(\d+)\s*(?:%|සියයට)", question):
        yield rf"(?:^| ){number}(?: |$)"
    if "උසස් පෙළ" in q:
        yield r"උසස් පෙළ|a l "
    if " සමත් " in f" {q} ":
        # අසමත් (fail) must not be taken as evidence of සමත් (pass).
        yield r"(?:^| )සමත්(?: |$)"
    # Parenthetical names often disambiguate a technical term. Accept the
    # Sinhala equivalent immediately before the parentheses as well.
    for name, alias in re.findall(r"(\S+) \(([A-Za-z]{4,})\)", question):
        yield rf"(?:^| )(?:{re.escape(norm(name)[:5])}|{alias.lower()}(?: |$))"
    if "ලිබරෝ" in q and "(libero)" not in question.lower():
        yield r"ලිබරෝ|libero"


def supports_details(patterns, text):
    if not patterns:
        return True
    source = norm(text)
    return all(re.search(pattern, source) for pattern in patterns)


def location_row(question, text):
    """Extract the named institution and location columns of a flattened directory."""
    if not re.search(r"කොහෙ|කොහේ|පිහිට|පිහිටි", question):
        return ""
    # The directory has repeated institution names followed by town, district,
    # province and a date. Require an exact name, not just a shared prefix.
    institution = r"විශ්ව\s*විද්[\u200d]?යාලය"
    if len(re.findall(institution, text)) < 2:
        return ""
    name = re.search(rf"(\S+) {institution} (?:පිහිට|කොහේ|කොහෙ)", question)
    if not name:
        return ""
    row = re.search(rf"(?<!\S){re.escape(name[1])} {institution} (?:[^\d ]+ ){{2,5}}\d+", text)
    if not row:
        return ""
    # Keep the original source spelling and stop before the establishment date.
    return re.split(r" (?:ජනවාරි|පෙබරවාරි|මාර්තු|අප්‍රේල්|මැයි|ජූනි|ජූලි|අගෝස්තු|"
                    r"සැප්තැම්බර්|ඔක්තෝබර්|නොවැම්බර්|දෙසැම්බර්|\d)", row[0])[0]
