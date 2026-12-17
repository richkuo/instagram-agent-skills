from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

from . import core
from . import text as T

EM = "\u2014"


_PROTECT = re.compile(
    r"\{\{[^{}]*\}\}"
    r"|```.*?```"
    r"|`[^`\n]+`"
    r"|(?:https?://|www\.)\S+"
    r"|(?<![\w&])[#@][A-Za-z0-9_.]+",
    re.S,
)


def _protected(text: str) -> list[tuple[int, int]]:
    return [m.span() for m in _PROTECT.finditer(text)]


def _inside(spans: list[tuple[int, int]], a: int, b: int) -> bool:
    return any(a < e and b > s for s, e in spans)


def _line_of(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


def lexicon() -> dict:
    return core.load_data("lexicon")


_STOCK_RE: dict[int, list] = {}


def _stock_patterns() -> list[tuple[re.Pattern, dict]]:
    lex = lexicon()
    key = id(lex)
    if key not in _STOCK_RE:
        entries = sorted(lex["stock"], key=lambda e: -len(e["term"]))
        pats = []
        for e in entries:
            term = re.escape(e["term"].replace("\u2019", "'")).replace("\\ ", r"\s+")
            pats.append((re.compile(r"(?<![\w'])" + term + r"(?![\w'])", re.I), e))
        _STOCK_RE.clear()
        _STOCK_RE[key] = pats
    return _STOCK_RE[key]


def find_slop(text: str) -> list[dict]:
    norm = text.replace("\u2019", "'")
    spans = _protected(norm)
    taken: list[tuple[int, int]] = []
    hits = []
    for pat, e in _stock_patterns():
        for m in pat.finditer(norm):
            a, b = m.span()
            if _inside(spans, a, b) or _inside(taken, a, b):
                continue
            taken.append((a, b))
            hits.append({"term": m.group(0), "replacement": e["replacement"],
                         "category": e.get("category", ""), "index": a,
                         "line": _line_of(norm, a)})
    return sorted(hits, key=lambda h: h["index"])


def _match_case(src: str, repl: str) -> str:
    if not repl:
        return repl
    if len(src) > 1 and src.isupper():
        return repl.upper()
    if src[:1].isupper():
        return repl[:1].upper() + repl[1:]
    return repl


_SENT_START = re.compile(r"(?:^|[.!?]\s+|\n\s*)$")


def _tidy(text: str) -> str:
    t = text
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"[ \t]+([,.;:!?])", r"\1", t)
    t = re.sub(r",\s*,", ",", t)
    t = re.sub(r",\s*([.!?;:])", r"\1", t)
    t = re.sub(r"([.!?])\s*,", r"\1", t)
    t = re.sub(r"(?m)^[ \t]*[,;:][ \t]*", "", t)
    t = re.sub(r"(?m)[ \t]+$", "", t)
    t = re.sub(r"(?m)^[ \t]+(?=\S)", lambda m: m.group(0) if m.group(0).startswith("  ") else "", t)
    t = re.sub(r"(?m)(^|[.!?][ \t]+)(?:and|but|or|so)?[ \t]*[.!?]+(?=[ \t]|$)", r"\1", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"(?m)^ (?=\S)", "", t)
    t = re.sub(r"([.!?])\.(?!\.)", r"\1", t)
    t = re.sub(r"(?<!\.)\.\.(?!\.)", ".", t)
    return t


def _capitalise_after(text: str, idx: int) -> str:
    m = re.compile(r"[ \t,;:]*([a-z])").match(text, idx)
    if not m:
        return text
    i = m.start(1)
    return text[:i] + text[i].upper() + text[i + 1:]


_PRONOUNS = {"i", "we", "you", "it", "they", "he", "she", "that", "this", "there"}
_CLAUSE_START = {
    "i", "we", "you", "it", "that", "this", "they", "he", "she", "there", "my",
    "our", "your", "the", "nobody", "everyone", "most", "every",
}


def _fix_dashes(text: str, changes: list[dict]) -> str:
    spans = _protected(text)
    pair = re.compile(r"\s*" + EM + r"\s*([^" + EM + r"\n.!?]{1,90}?)\s*" + EM + r"\s*")
    out, last = [], 0
    for m in pair.finditer(text):
        if _inside(spans, *m.span()):
            continue
        out.append(text[last:m.start()])
        out.append(", " + m.group(1).strip() + ", ")
        changes.append({"kind": "typography", "line": _line_of(text, m.start()),
                        "before": m.group(0).strip(), "after": ", " + m.group(1).strip() + ","})
        last = m.end()
    out.append(text[last:])
    text = "".join(out)

    def single(m: re.Match) -> str:
        if _inside(spans, *m.span()):
            return m.group(0)
        after = text[m.end():]
        line = _line_of(text, m.start())
        nxt = re.match(r"\s*([A-Za-z']+)", after)
        rest = re.split(r"[.!?\n]", after, maxsplit=1)[0]
        if not after.strip() or after.startswith("\n"):
            repl = ""
        elif nxt and (
            (nxt.group(1).lower() in _PRONOUNS and len(T.words(rest)) >= 2)
            or (nxt.group(1).lower() in _CLAUSE_START and len(T.words(rest)) >= 5)
        ):
            repl = ". "
        else:
            repl = ", "
        changes.append({"kind": "typography", "line": line, "before": EM,
                        "after": repl.strip() or "(removed)"})
        return repl

    text = re.sub(r"\s*" + EM + r"\s*", single, text)
    text = re.sub(r"(\. )([a-z])", lambda m: m.group(1) + m.group(2).upper(), text)
    return text


def clean(text: str, keep_dashes: bool = False) -> tuple[str, list[dict]]:
    changes: list[dict] = []

    inv = T.invisible_chars(text)
    if inv:
        chars = list(text)
        for idx, name in sorted(inv, reverse=True):
            space_like = "SPACE" in name and "ZERO" not in name
            changes.append({"kind": "invisible", "line": _line_of(text, idx), "before": name,
                            "after": "space" if space_like else "(removed)"})
            chars[idx] = " " if space_like else ""
        text = "".join(chars)
        changes.sort(key=lambda c: c["line"])

    if not keep_dashes and EM in text:
        text = _fix_dashes(text, changes)
    for sub in lexicon().get("typography", []):
        ch = sub["char"]
        if ch in text:
            n = text.count(ch)
            first = text.index(ch)
            text = text.replace(ch, sub["replacement"])
            changes.append({"kind": "typography", "line": _line_of(text, first),
                            "before": sub["name"], "after": sub["replacement"], "count": n})

    for hit in sorted(find_slop(text), key=lambda h: -h["index"]):
        a = hit["index"]
        b = a + len(hit["term"])
        repl = _match_case(hit["term"], hit["replacement"])
        at_start = bool(_SENT_START.search(text[:a]))
        text = text[:a] + repl + text[b:]
        if not repl and at_start:
            tail = re.match(r"[ \t]*,?[ \t]*(?:(?:and|but|or|so|then)\b[ \t]*)?", text[a:])
            text = text[:a] + text[a + tail.end():]
            text = _capitalise_after(text, a)
        elif repl and at_start:
            text = text[:a] + repl[:1].upper() + repl[1:] + text[a + len(repl):]
        changes.append({"kind": "stock", "line": hit["line"], "before": hit["term"],
                        "after": repl or "(removed)", "category": hit["category"]})

    text = _tidy(text)
    text = re.sub(r"(?m)^([a-z])", lambda m: m.group(1).upper(), text) if _mostly_cased(text) else text
    changes.sort(key=lambda c: c["line"])
    return text, changes


def _mostly_cased(text: str) -> bool:
    starts = [s.lstrip("\"'([")[:1] for s in T.sentences(text)]
    letters = [c for c in starts if c.isalpha()]
    return bool(letters) and sum(c.isupper() for c in letters) / len(letters) >= 0.6


def find_tells(text: str) -> list[dict]:
    out = []
    for tell in lexicon().get("tells", []):
        if tell.get("builtin") == "emoji_bullets":
            hits = [i for i, ln in enumerate(text.splitlines(), 1)
                    if ln.strip() and T.is_emoji(ln.strip()[0])]
            if len(hits) >= tell.get("min_count", 3):
                out.append({"tell": tell["name"], "line": hits[0],
                            "detail": f"{len(hits)} lines open with an emoji",
                            "why": tell["why"], "fix": tell["fix"], "excerpt": ""})
            continue
        flags = re.I if "i" in tell.get("flags", "") else 0
        pat = re.compile(tell["pattern"], flags)
        matches = list(pat.finditer(text))
        if len(matches) < tell.get("min_count", 1):
            continue
        for m in matches:
            out.append({"tell": tell["name"], "line": _line_of(text, m.start()),
                        "detail": T.shorten(m.group(0), 60), "why": tell["why"],
                        "fix": tell["fix"], "excerpt": T.shorten(m.group(0), 60)})
    return sorted(out, key=lambda t: t["line"])


COMMON = set("""
a about after again all also am an and any are as at back be because been before
being but by can could day did do does doing don't done down each even every few
for from get gets getting go going good got had has have having he her here him his
how i i'd i'll i'm i've if in into is it it's its just know like little look lot
made make many me more most much my need never new no not now of off on one only
or other our out over people really right said same say see she should so some
something still such take than that that's the their them then there these they
thing things think this those through time to too two up us very want was way we
well were what when where which while who why will with would year years yes yet
you you're your what's there's let's isn't can't won't didn't doesn't wasn't
""".split())


def _split_samples(raw: str) -> list[str]:
    parts = re.split(r"\n\s*---+\s*\n|\n\s*\n\s*\n", raw.strip())
    if len(parts) == 1:
        parts = re.split(r"\n\s*\n", raw.strip())
    return [p.strip() for p in parts if T.words(p)]


def measure(samples: list[str]) -> dict:
    joined = "\n\n".join(samples)
    ws = T.words(joined)
    n = max(1, len(ws))
    sents = [s for smp in samples for s in T.sentences(smp)]
    lens = [len(T.words(s)) for s in sents] or [0]
    mean = sum(lens) / len(lens)
    sd = math.sqrt(sum((x - mean) ** 2 for x in lens) / len(lens)) if len(lens) > 1 else 0.0
    starts = [s.lstrip("\"'([")[:1] for s in sents]
    letters = [c for c in starts if c.isalpha()]
    lower = [w.lower().strip("'") for w in ws if re.search(r"[a-z]", w, re.I)]
    content = [w for w in lower if w not in COMMON and len(w) > 2 and not w.startswith(("#", "@"))]
    word_counts = Counter(content)
    bigrams: Counter = Counter()
    trigrams: Counter = Counter()
    for smp in samples:
        toks = [w.lower() for w in T.words(smp)]
        for pair in zip(toks, toks[1:]):
            if not all(p in COMMON for p in pair):
                bigrams[" ".join(pair)] += 1
        for tri in zip(toks, toks[1:], toks[2:]):
            if sum(p in COMMON for p in tri) < 3:
                trigrams[" ".join(tri)] += 1
    pets = [p for p, c in (trigrams + bigrams).most_common(40) if c >= 2][:10]
    em_count = sum(smp.count(EM) for smp in samples)
    return {
        "samples": len(samples),
        "words": len(ws),
        "avg_words_per_sample": round(len(ws) / max(1, len(samples)), 1),
        "avg_sentence_words": round(mean, 1),
        "sentence_length_sd": round(sd, 1),
        "contractions_per_100w": round(100 * len(T.contractions(joined)) / n, 2),
        "emoji_per_100w": round(100 * len(T.emoji_list(joined)) / n, 2),
        "samples_with_emoji": round(sum(1 for s in samples if T.emoji_list(s)) / max(1, len(samples)), 2),
        "lowercase_start_rate": round(sum(c.islower() for c in letters) / max(1, len(letters)), 2),
        "exclaim_per_sentence": round(joined.count("!") / max(1, len(sents)), 2),
        "question_per_sentence": round(joined.count("?") / max(1, len(sents)), 2),
        "first_person_per_100w": round(100 * T.first_person(joined) / n, 2),
        "second_person_per_100w": round(100 * T.second_person(joined) / n, 2),
        "em_dash_per_100w": round(100 * em_count / n, 2),
        "hashtags_per_sample": round(len(T.hashtags(joined)) / max(1, len(samples)), 1),
        "reading_grade": T.reading_grade(joined),
        "distinctive_words": [w for w, c in word_counts.most_common(25) if c >= 2][:15],
        "pet_phrases": pets,
    }


def _voice_md_lists() -> dict:
    p = core.workspace(create=False) / "voice.md"
    out = {"never_say": [], "says": []}
    if not p.exists():
        return out
    for ln in p.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*-\s*\*\*(.+?):\*\*\s*(.*)$", ln)
        if not m or not m.group(2).strip() or m.group(2).strip().startswith("("):
            continue
        label, val = m.group(1).lower(), m.group(2)
        items = [v.strip(" \"'.") for v in re.split(r"[,;/]", val) if v.strip(" \"'.")]
        if "never say" in label or "would never" in label:
            out["never_say"] += items
        elif "actually say" in label or "phrases i" in label:
            out["says"] += items
    return out


def load_voice(path: str | None = None) -> dict | None:
    p = Path(path).expanduser() if path else core.workspace(create=False) / "voice.json"
    if not p.exists():
        return None
    voice = json.loads(p.read_text(encoding="utf-8"))
    if not path:
        lists = _voice_md_lists()
        voice.setdefault("never_say", [])
        voice["never_say"] = sorted(set(voice["never_say"]) | set(lists["never_say"]))
        voice["pet_phrases"] = list(dict.fromkeys(voice.get("pet_phrases", []) + lists["says"]))
    return voice


_VOICE_DIMS = [
    ("avg_sentence_words", 4.0),
    ("contractions_per_100w", 2.0),
    ("emoji_per_100w", 1.5),
    ("lowercase_start_rate", 0.3),
    ("exclaim_per_sentence", 0.25),
    ("first_person_per_100w", 3.0),
    ("second_person_per_100w", 3.0),
]


def voice_match(text: str, voice: dict) -> dict:
    draft = measure([text])
    dims = {}
    for key, tol in _VOICE_DIMS:
        if key not in voice:
            continue
        gap = abs(draft[key] - voice[key])
        dims[key] = {"draft": draft[key], "voice": voice[key],
                     "score": round(max(0.0, 100.0 * (1 - gap / (2 * tol))), 1)}
    base = sum(d["score"] for d in dims.values()) / max(1, len(dims))
    low = text.lower()
    banned = [w for w in voice.get("never_say", []) if w and re.search(r"(?<!\w)" + re.escape(w.lower()) + r"(?!\w)", low)]
    pets = [p for p in voice.get("pet_phrases", []) if p and p.lower() in low]
    score = max(0.0, min(100.0, base - 20 * len(banned) + 4 * min(2, len(pets))))
    worst = min(dims.items(), key=lambda kv: kv[1]["score"])[0] if dims else None
    return {"score": round(score, 1), "dimensions": dims, "banned_used": banned,
            "pet_phrases_used": pets, "furthest": worst}


def score(text: str, voice: dict | None = None) -> dict:
    ws = T.words(text)
    n = len(ws)
    per100 = 100.0 / max(n, 1)
    sents = T.sentences(text)
    lens = [len(T.words(s)) for s in sents]
    checks: dict[str, dict] = {}

    if len(lens) >= 3:
        mean = sum(lens) / len(lens)
        cv = math.sqrt(sum((x - mean) ** 2 for x in lens) / len(lens)) / mean if mean else 0
        s = 25 + min(1.0, cv / 0.55) * 75
        if mean > 24:
            s -= 15
        checks["rhythm"] = {"score": round(max(0, s), 1),
                            "detail": f"sentence length {min(lens)}-{max(lens)} words, variation {cv:.2f}"}
    else:
        checks["rhythm"] = {"score": 75.0, "detail": "too few sentences to judge"}

    markers = T.concrete_markers(text)
    if n < 15:
        s = 100.0 if markers else 60.0
    else:
        s = 30 + min(1.0, len(markers) * per100 / 4.0) * 70
    checks["specificity"] = {"score": round(s, 1),
                             "detail": f"{len(markers)} concrete markers" + (f": {', '.join(markers[:5])}" if markers else "")}

    slop = find_slop(text)
    density = len(slop) * per100
    checks["stock phrases"] = {"score": round(max(0.0, 100 - density * 18), 1),
                               "detail": f"{len(slop)} found" + (f": {', '.join(h['term'] for h in slop[:4])}" if slop else "")}

    inv = T.invisible_chars(text)
    dashes = text.count(EM)
    curly = sum(text.count(c) for c in "\u201c\u201d\u2018\u2019")
    dash_ok = bool(voice and voice.get("em_dash_per_100w", 0) >= 0.3)
    pen = (35 if inv else 0) + (0 if dash_ok else min(48, 14 * dashes)) + min(15, 3 * curly) + (5 if "\u2026" in text else 0)
    detail = []
    if inv:
        detail.append(f"{len(inv)} invisible")
    if dashes:
        detail.append(f"{dashes} em dash" + ("es" if dashes > 1 else "") + (" (your voice uses them)" if dash_ok else ""))
    if curly:
        detail.append(f"{curly} curly quotes")
    checks["typography"] = {"score": float(max(0, 100 - pen)), "detail": ", ".join(detail) or "clean"}

    tells = find_tells(text)
    checks["structure"] = {"score": float(max(0, 100 - 20 * len(tells))),
                           "detail": f"{len(tells)} tells" + (f": {', '.join(sorted({t['tell'] for t in tells}))}" if tells else "")}

    if n < 25:
        s, d = 80.0, "too short to judge"
    else:
        rate = len(T.contractions(text)) * per100
        s = 40 + min(1.0, rate / 3.0) * 60
        people = T.first_person(text) + T.second_person(text)
        s = min(100.0, s + (10 if people else -10))
        d = f"{rate:.1f} contractions per 100 words, {people} I/you"
    checks["conversational"] = {"score": round(s, 1), "detail": d}

    if voice:
        vm = voice_match(text, voice)
        d = f"furthest on {vm['furthest']}" if vm["furthest"] else "no dimensions"
        if vm["banned_used"]:
            d += f"; uses never-say: {', '.join(vm['banned_used'])}"
        checks["voice match"] = {"score": vm["score"], "detail": d, "dimensions": vm["dimensions"]}

    scores = [c["score"] for c in checks.values()]
    mean = sum(scores) / len(scores)
    low_name = min(checks, key=lambda k: checks[k]["score"])
    overall = round(0.6 * mean + 0.4 * checks[low_name]["score"], 1)
    holes = T.placeholders(text)
    if holes:
        verdict = "FLAGGED"
    elif overall >= 72 and checks[low_name]["score"] >= 55:
        verdict = "PASS"
    elif overall >= 55:
        verdict = "REVIEW"
    else:
        verdict = "FLAGGED"
    return {"score": overall, "verdict": verdict, "checks": checks, "weakest": low_name,
            "placeholders": holes, "tells": tells, "stock": slop, "words": n}


def _render_score(res: dict, label: str = "") -> str:
    out = []
    if label:
        out.append(label)
    for name, c in res["checks"].items():
        out.append(f"  {name.upper():<15} {core.bar(c['score'])} {c['score']:5.1f}   {c['detail']}")
    out.append("  " + "-" * 66)
    out.append(f"  {'OVERALL':<15} {core.bar(res['score'])} {res['score']:5.1f}   {res['verdict']}  (weakest: {res['weakest']})")
    if res["placeholders"]:
        out.append(f"  FAIL  {len(res['placeholders'])} placeholder(s) still in the text: {', '.join(res['placeholders'])}")
    return "\n".join(out)


def _render_changes(changes: list[dict]) -> str:
    if not changes:
        return "  no mechanical changes needed"
    rows = []
    for c in changes:
        extra = f" x{c['count']}" if c.get("count", 1) > 1 else ""
        rows.append(f"  L{c['line']:<4} {c['kind']:<10} {T.shorten(str(c['before']), 34):<34} -> {c['after']}{extra}")
    return "\n".join(rows)


def _render_tells(tells: list[dict]) -> str:
    if not tells:
        return "  no structural tells"
    return "\n".join(f"  L{t['line']:<4} {t['tell']:<20} \"{t['detail']}\"\n        fix: {t['fix']}" for t in tells)


def cmd_clean(args) -> int:
    raw = core.read_input(args.file, args.text)
    cleaned, changes = clean(raw, keep_dashes=args.keep_dashes)
    tells = find_tells(cleaned)
    written = core.write_output(args.output, cleaned)
    result = {"text": cleaned, "changes": changes, "tells": tells,
              "written": str(written) if written else None}
    if args.json:
        core.emit(result, True, str)
        return 0
    if args.report or written:
        print(f"POLISH CLEAN  ·  {len(changes)} changes  ·  {len(tells)} tells left for you")
        print(core.rule(72))
        print(_render_changes(changes))
        if tells:
            print("\nREWRITE BY HAND (needs judgement)")
            print(_render_tells(tells))
        if written:
            print(f"\nwritten: {written}")
        else:
            print("\n" + core.rule(72, "-"))
            print(cleaned)
    else:
        print(cleaned)
    return 0


def cmd_score(args) -> int:
    raw = core.read_input(args.file, args.text)
    voice = load_voice(args.voice_file) if (args.voice or args.voice_file) else None
    if (args.voice or args.voice_file) and voice is None:
        print("note: no voice.json yet. Run `ig voice learn SAMPLES --save` first. Scoring without it.\n")
    res = score(raw, voice)
    if args.compare:
        after = score(core.read_input(args.compare), voice)
        result = {"before": res, "after": after, "delta": round(after["score"] - res["score"], 1)}
        if args.json:
            core.emit(result, True, str)
        else:
            print(_render_score(res, f"BEFORE  {args.file}"))
            print()
            print(_render_score(after, f"AFTER   {args.compare}"))
            print(f"\n  DELTA  {result['delta']:+.1f}")
        return 0 if after["verdict"] != "FLAGGED" else 1
    if args.json:
        core.emit(res, True, str)
    else:
        print(f"POLISH SCORE  ·  {res['words']} words" + ("  ·  voice: on" if voice else ""))
        print(core.rule(72))
        print(_render_score(res))
        if res["tells"]:
            print("\nTELLS")
            print(_render_tells(res["tells"]))
    return 0 if res["verdict"] != "FLAGGED" else 1


def cmd_tells(args) -> int:
    raw = core.read_input(args.file, args.text)
    tells = find_tells(raw)
    core.emit(tells, args.json, lambda t: f"TELLS  ·  {len(t)}\n" + core.rule(72) + "\n" + _render_tells(t))
    return 0


def cmd_voice_learn(args) -> int:
    samples: list[str] = []
    for f in args.samples:
        samples += _split_samples(core.read_input(f))
    if not samples:
        raise SystemExit("error: no text found in the samples")
    fp = measure(samples)
    if args.wpm:
        fp["wpm"] = args.wpm
    if fp["words"] < 150:
        fp["warning"] = f"only {fp['words']} words of samples. 300+ gives a steadier fingerprint."
    saved = None
    if args.save:
        saved = core.workspace() / "voice.json"
        saved.write_text(json.dumps(fp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.json:
        core.emit(fp, True, str)
        return 0
    print(f"VOICE  ·  {fp['samples']} samples  ·  {fp['words']} words")
    print(core.rule(60))
    for k, v in fp.items():
        if k in ("samples", "words"):
            continue
        print(f"  {k:<26} {', '.join(v) if isinstance(v, list) else v}")
    if saved:
        print(f"\nsaved: {saved}")
    else:
        print("\nAdd --save to write voice.json to the workspace.")
    return 0


def cmd_voice_show(args) -> int:
    v = load_voice()
    if not v:
        print("no voice.json yet. `ig voice learn SAMPLES --save`")
        return 1
    core.emit(v, args.json, lambda d: "\n".join(f"  {k:<26} {', '.join(map(str, x)) if isinstance(x, list) else x}" for k, x in d.items()))
    return 0


def register(sub) -> None:
    p = sub.add_parser("polish", help="clean a draft, flag template shapes, score how human it reads")
    ps = p.add_subparsers(dest="polish_cmd", metavar="<action>")

    c = ps.add_parser("clean", help="fix invisibles, typography and stock phrases; report every change")
    c.add_argument("file", nargs="?")
    c.add_argument("--text")
    c.add_argument("-o", "--output", help="write the cleaned text here")
    c.add_argument("--report", action="store_true", help="also show the change list")
    c.add_argument("--keep-dashes", action="store_true", help="leave em dashes alone (if the user really uses them)")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_clean)

    s = ps.add_parser("score", help="six checks, plus voice match with --voice")
    s.add_argument("file", nargs="?")
    s.add_argument("--text")
    s.add_argument("--voice", action="store_true", help="compare against the workspace voice.json")
    s.add_argument("--voice-file", help="compare against this voice.json instead")
    s.add_argument("--compare", metavar="AFTER", help="score AFTER too and show the delta")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_score)

    t = ps.add_parser("tells", help="structural patterns to rewrite by hand")
    t.add_argument("file", nargs="?")
    t.add_argument("--text")
    t.add_argument("--json", action="store_true")
    t.set_defaults(func=cmd_tells)
    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])

    v = sub.add_parser("voice", help="measure how the user writes, from their own samples")
    vs = v.add_subparsers(dest="voice_cmd", metavar="<action>")
    learn = vs.add_parser("learn", help="fingerprint from samples (files; split on blank lines or ---)")
    learn.add_argument("samples", nargs="+")
    learn.add_argument("--save", action="store_true", help="write workspace voice.json")
    learn.add_argument("--wpm", type=int, help="speaking pace, stored for ig beats")
    learn.add_argument("--json", action="store_true")
    learn.set_defaults(func=cmd_voice_learn)
    show = vs.add_parser("show", help="print the saved voice")
    show.add_argument("--json", action="store_true")
    show.set_defaults(func=cmd_voice_show)
    v.set_defaults(func=lambda a: (v.print_help(), 2)[1])
