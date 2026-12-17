from __future__ import annotations

import re
import unicodedata


_WORD = re.compile(r"[A-Za-z0-9$£€#@][A-Za-z0-9'’$£€%#@_.,:/-]*")
_SENT_SPLIT = re.compile(r"(?<=[.!?])[\"')\]]*\s+|\n+")
_URL = re.compile(r"(?:https?://|www\.)\S+|\b[a-z0-9-]+\.(?:com|io|co|ai|net|org|me|link|bio|app|shop|store)(?:/\S*)?\b", re.I)
_HASHTAG = re.compile(r"(?<![\w&])#([A-Za-z0-9_]+)")
_MENTION = re.compile(r"(?<![\w.])@([A-Za-z0-9_.]{1,30})")
_PLACEHOLDER = re.compile(r"\{\{[^{}]+\}\}")


def words(text: str) -> list[str]:
    out = []
    for m in _WORD.finditer(text):
        w = m.group(0).rstrip(".,:;-/")
        if w:
            out.append(w)
    return out


def sentences(text: str) -> list[str]:
    parts = _SENT_SPLIT.split(text.strip())
    return [p.strip() for p in parts if p and p.strip() and words(p)]


def lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def urls(text: str) -> list[str]:
    return _URL.findall(text)


def hashtags(text: str) -> list[str]:
    return ["#" + h for h in _HASHTAG.findall(text)]


def mentions(text: str) -> list[str]:
    return ["@" + m.rstrip(".") for m in _MENTION.findall(text)]


def placeholders(text: str) -> list[str]:
    return _PLACEHOLDER.findall(text)


def is_emoji(ch: str) -> bool:
    cp = ord(ch)
    return (
        0x1F300 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or 0x1F000 <= cp <= 0x1F2FF
        or 0x2B00 <= cp <= 0x2BFF
        or cp in (0x203C, 0x2049, 0x2122, 0x2139, 0x3030, 0x303D, 0x3297, 0x3299)
    )


def emoji_list(text: str) -> list[str]:
    return [ch for ch in text if is_emoji(ch)]


def strip_emoji(text: str) -> str:
    return "".join(ch for ch in text if not is_emoji(ch) and ch not in "\ufe0f\u200d")


NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000,
    "million": 10**6, "billion": 10**9, "half": 0.5, "dozen": 12,
}
_WEAK_NUMBER_WORDS = {"one", "half"}

_NUMERIC = re.compile(
    r"[$£€]\s?\d[\d,]*(?:\.\d+)?\s?(?:k|m|bn|b)?\b"
    r"|\b\d[\d,]*(?:\.\d+)?\s?(?:%|(?:x|k|m|bn)\b)"
    r"|\b\d{1,2}:\d{2}\b"
    r"|\b\d[\d,]*(?:\.\d+)?\b",
    re.I,
)
_UNITS = (
    "second", "seconds", "minute", "minutes", "hour", "hours", "day", "days",
    "week", "weeks", "month", "months", "year", "years", "dollars", "bucks",
    "percent", "clients", "followers", "views", "times", "pounds", "kg", "lbs",
    "miles", "km", "am", "pm",
)
_MONTHS = (
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "monday", "tuesday",
    "wednesday", "thursday", "friday", "saturday", "sunday",
)
_COMMON_CAPS = {
    "I", "I'm", "I've", "I'd", "I'll", "OK", "AI", "The", "A", "An", "And", "But",
    "So", "If", "When", "Why", "How", "What", "This", "That", "These", "Those",
    "My", "Your", "You", "We", "They", "It", "Here", "There", "Stop", "Don't",
    "Do", "Never", "Always", "Most", "Every", "Nobody", "Everyone", "Comment",
    "Save", "Follow", "DM", "Steal", "Swipe", "Tag", "Instagram", "Reels",
}


def numbers(text: str) -> list[str]:
    found = [m.group(0).strip() for m in _NUMERIC.finditer(text)]
    toks = re.findall(r"[A-Za-z]+", text.lower())
    for i, t in enumerate(toks):
        if t in NUMBER_WORDS:
            nxt = toks[i + 1] if i + 1 < len(toks) else ""
            if t in _WEAK_NUMBER_WORDS and nxt not in _UNITS:
                continue
            found.append(t)
    return found


def proper_nouns(text: str) -> list[str]:
    out = []
    for sent in sentences(text):
        toks = words(sent)
        for tok in toks[1:]:
            bare = tok.strip("'’\"")
            if (
                bare[:1].isupper()
                and bare not in _COMMON_CAPS
                and not bare.isupper()
                and len(bare) > 1
            ):
                out.append(bare)
    return out


def concrete_markers(text: str) -> list[str]:
    low = text.lower()
    found = numbers(text) + proper_nouns(text) + mentions(text)
    found += [m for m in _MONTHS if re.search(r"\b" + m + r"\b", low)]
    seen, out = set(), []
    for f in found:
        if f.lower() not in seen:
            seen.add(f.lower())
            out.append(f)
    return out


_CONTRACTION = re.compile(r"\b\w+(?:'|’)(?:s|t|re|ve|ll|d|m)\b", re.I)
_FIRST_PERSON = re.compile(r"\b(?:i|i'm|i've|i'd|i'll|me|my|mine|we|our|us)\b", re.I)
_SECOND_PERSON = re.compile(r"\b(?:you|you're|you've|you'll|your|yours)\b", re.I)


def contractions(text: str) -> list[str]:
    return _CONTRACTION.findall(text)


def first_person(text: str) -> int:
    return len(_FIRST_PERSON.findall(text))


def second_person(text: str) -> int:
    return len(_SECOND_PERSON.findall(text))


_ONES = ["", "one", "two", "three", "four", "five", "six", "seven", "eight",
         "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
         "sixteen", "seventeen", "eighteen", "nineteen"]


def _spoken_len_of_int(n: int) -> int:
    if n < 20:
        return 1
    if n < 100:
        return 1 if n % 10 == 0 else 2
    if n < 1000:
        return 2 + (0 if n % 100 == 0 else _spoken_len_of_int(n % 100))
    for size, name_len in ((10**9, 1), (10**6, 1), (1000, 1)):
        if n >= size:
            head, rest = divmod(n, size)
            return _spoken_len_of_int(head) + name_len + (_spoken_len_of_int(rest) if rest else 0)
    return 1


def spoken_words(text: str) -> int:
    total = 0
    for tok in words(text):
        if tok.startswith("#") or tok.startswith("@"):
            total += max(1, len(re.findall(r"[A-Z][a-z]+|[a-z]+|\d+", tok)))
            continue
        m = re.fullmatch(r"([$£€])?(\d[\d,]*)(?:\.(\d+))?(%|x|k|m|bn)?", tok, re.I)
        if m:
            try:
                n = int(m.group(2).replace(",", ""))
            except ValueError:
                n = 0
            count = _spoken_len_of_int(n) if n < 10**12 else 3
            if m.group(3):
                count += 1 + len(m.group(3))
            if m.group(1):
                count += 1
            if m.group(4):
                count += 1
            total += count
        else:
            total += 1
    return total


def speak_seconds(text: str, wpm: float = 165.0) -> float:
    n = spoken_words(text)
    if n == 0:
        return 0.0
    pauses = max(0, len(sentences(text)) - 1) * 0.25
    return n / wpm * 60.0 + pauses


def syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


def reading_grade(text: str) -> float:
    ws = [w for w in words(text) if re.search(r"[A-Za-z]", w)]
    ss = sentences(text) or [text]
    if not ws:
        return 0.0
    syl = sum(syllables(w) for w in ws)
    return round(0.39 * len(ws) / len(ss) + 11.8 * syl / len(ws) - 15.59, 1)


def invisible_chars(text: str) -> list[tuple[int, str]]:
    out = []
    for i, ch in enumerate(text):
        cat = unicodedata.category(ch)
        if cat == "Cf" or ch in "\u00a0\u202f\u2007\u2009\u200a\u3000":
            if ch in "\u200d\ufe0f" and i > 0 and is_emoji(text[i - 1]):
                continue
            out.append((i, unicodedata.name(ch, "U+%04X" % ord(ch))))
    return out


def truncate_visible(text: str, limit: int) -> tuple[str, bool]:
    flat = text.strip()
    if len(flat) <= limit and flat.count("\n") < 2:
        return flat, False
    first_two = "\n".join(flat.split("\n")[:2])
    cut = first_two[:limit]
    return cut, True


def wrap(text: str, width: int) -> list[str]:
    out: list[str] = []
    for para in text.split("\n"):
        line = ""
        for w in para.split(" "):
            if len(line) + len(w) + (1 if line else 0) > width:
                if line:
                    out.append(line)
                while len(w) > width:
                    out.append(w[:width])
                    w = w[width:]
                line = w
            else:
                line = f"{line} {w}" if line else w
        out.append(line)
    return out


def shorten(text: str, n: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 3].rstrip() + "..."
