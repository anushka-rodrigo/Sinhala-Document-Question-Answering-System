"""Shared sentence boundaries for the index and highlighted source passages."""
import re


# Keep ordinary short sentence endings such as වේ. and ය. as boundaries.
_ABBREVIATIONS = set("""
    ඒ. බී. සී. ඩී. ඊ. එෆ්. ජී. එච්. අයි. ජේ. කේ. එල්. එම්. එන්.
    ඕ. පී. කිව්. ආර්. එස්. ටී. යූ. වී. ඩබ්. ඩබ්ලිව්. එක්ස්. වයි. ඉසෙඩ්.
    රු. අං. ආචාර්ය. මහාචාර්ය. ක්‍රි. පූ.
    Mr. Mrs. Ms. Dr. Prof. No. Vol. pp. e.g. i.e.
""".split())
_INITIALS = re.compile(r"[A-Z]\.|(?:[A-Za-z\u0d80-\u0dff\u200d]{1,5}\.){2,}")


def _continues(word):
    """An initial or abbreviation belongs with the word that follows it."""
    if not word.endswith("."):
        return False
    word = word.lstrip('("“')
    return word in _ABBREVIATIONS or bool(_INITIALS.fullmatch(word))


def split_sentences(text):
    """Collapse extraction whitespace, preserving punctuation and word order."""
    sentences = []
    words = []
    for word in text.split():
        words.append(word)
        if word.endswith((".", "?", "!")) and not _continues(word):
            sentences.append(" ".join(words))
            words = []
    if words:
        sentences.append(" ".join(words))
    return sentences


def _split_long(sentence, size):
    """Fall back to word boundaries for oversized sentences and flattened tables."""
    # A small overrun is preferable to leaving a short sentence fragment
    # at the beginning of the next piece.
    if len(sentence) <= size + size // 10:
        yield sentence
        return
    start = boundary = 0
    for word in re.finditer(r"\S+", sentence):
        if word.end() - start > size and boundary > start:
            yield sentence[start:boundary]
            start = boundary + 1
        if not _continues(word.group()):
            boundary = word.end()
    yield sentence[start:]


def split_pieces(text, size):
    """Aim for size characters, carrying a short preceding sentence as context."""
    if size <= 0:
        raise ValueError("Piece size must be positive")
    current = last = ""
    for sentence in split_sentences(text):
        for part in _split_long(sentence, size):
            if current and len(current) + 1 + len(part) > size:
                yield current
                current = last
            current = (current + " " + part).strip()
            last = sentence if len(sentence) < min(250, size) else ""
    if current:
        yield current
