from __future__ import annotations

import re

from . import core
from .text import concrete_markers, sentences, shorten, words

KINDS = ("claim", "number", "story", "mechanism", "mistake", "line")
FORMAT_FOR = {"claim": "reel", "story": "reel", "mistake": "reel", "number": "reel",
              "mechanism": "carousel", "line": "story"}

_CUES = {
    "claim": [
        r"\b(?:most|every|no|all|nobody's) (?:people|one|\w+(?:ers|ors|ists|ians|s))\b",
        r"\bthe (?:truth|reality|problem|secret|real reason|mistake) is\b",
        r"\b(?:never|always|nobody|everyone|stop|don't|do not)\b",
        r"\b(?:is|are) (?:dead|overrated|a lie|a myth|a trap|wrong|backwards)\b",
        r"\bthe only\b", r"\bnot because\b", r"\bunpopular opinion\b", r"\bi (?:believe|think) (?:that )?\w+ (?:is|are)\b",
        r"\b(?:should|shouldn't|have to|need to|must)\b",
    ],
    "story": [
        r"\b(?:i|we) (?:was|were|had|got|went|called|walked|sat|asked|told|said|remember|decided|sent|opened|watched|found)\b",
        r"\b(?:last|that) (?:year|week|month|night|summer|winter|spring|tuesday|monday|friday)\b",
        r"\b(?:yesterday|years ago|months ago|one day|the day|the first time|back when|in 20\d\d)\b",
        r"\b(?:my|our) (?:client|boss|dad|mom|mum|wife|husband|partner|friend|first|co-?founder|team)\b",
    ],
    "mechanism": [
        r"\bthe way (?:it|this|that) (?:works|actually works)\b", r"\bhere(?:'s| is) (?:how|why|what)\b",
        r"\bbecause\b", r"\b(?:step|first|second|third|then|finally|next)\b", r"\bthe reason\b",
        r"\bwhat (?:actually )?happens is\b", r"\bwhich means\b", r"\bso that\b", r"\bif you .+ then\b",
    ],
    "mistake": [
        r"\b(?:i|we) (?:was|were) wrong\b", r"\bmistake\b", r"\b(?:i|we) (?:failed|lost|wasted|blew|screwed up|messed up|got it wrong)\b",
        r"\bbiggest regret\b", r"\bshould have\b", r"\bdon't do what i did\b", r"\bcost (?:me|us)\b", r"\bnever again\b",
    ],
}
_DANGLING = re.compile(r"^(?:and|but|so|or|because|which|also|then|this|that|these|those|it|they|he|she|"
                       r"there|here|like|yeah|right|anyway|well|um|uh|again|plus)\b", re.I)
_BACKREF = re.compile(r"\b(?:as i (?:said|mentioned)|like i said|earlier|above|below|in this (?:video|episode|post)|"
                      r"last episode|previous|the (?:first|second|third) one|you guys|this guy)\b", re.I)
_FILLER = re.compile(r"\b(?:um+|uh+|erm|you know,?|i mean,?|kind of|sort of|basically|literally|like,)\s*", re.I)
_REPEAT = re.compile(r"\b(\w+)(?:\s+\1\b)+", re.I)


_TS = r"(\d{1,2}:)?(\d{1,2}):(\d{2})[.,](\d{1,3})"


def _secs(m) -> float:
    h = int(m.group(1)[:-1]) if m.group(1) else 0
    return h * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4).ljust(3, "0")) / 1000


def parse_segments(content: str) -> tuple[list[dict], bool]:
    content = content.replace("\r\n", "\n").lstrip("\ufeff")
    cue = re.compile(_TS + r"\s*-->\s*" + _TS)
    if not cue.search(content):
        return [{"start": None, "end": None, "text": content}], False
    segs = []
    for block in re.split(r"\n\s*\n", content):
        lines_ = block.strip().split("\n")
        for i, ln in enumerate(lines_):
            m = cue.search(ln)
            if m:
                start = _secs(re.match(_TS, m.group(0)))
                end_m = re.search(r"-->\s*" + _TS, ln)
                end = _secs(re.match(_TS, end_m.group(0)[3:].strip()))
                text = " ".join(re.sub(r"<[^>]+>", "", t).strip() for t in lines_[i + 1:])
                if text:
                    segs.append({"start": start, "end": end, "text": text})
                break
    out = []
    for s in segs:
        if out and s["text"] == out[-1]["text"]:
            out[-1]["end"] = s["end"]
            continue
        if out and s["text"].startswith(out[-1]["text"]) and len(s["text"]) > len(out[-1]["text"]):
            s = dict(s, text=s["text"][len(out[-1]["text"]):].strip())
            if not s["text"]:
                continue
        out.append(s)
    return out, True


def timed_sentences(segs: list[dict]) -> list[dict]:
    text, spans = "", []
    for s in segs:
        if text:
            text += " "
        spans.append((len(text), len(text) + len(s["text"]), s["start"], s["end"]))
        text += s["text"]
    out, cursor = [], 0
    for sent in sentences(text):
        idx = text.find(sent, cursor)
        if idx < 0:
            idx = cursor
        end = idx + len(sent)
        cursor = end
        covering = [sp for sp in spans if sp[1] > idx and sp[0] < end]
        start_t = covering[0][2] if covering else None
        end_t = covering[-1][3] if covering else None
        out.append({"text": sent, "start": start_t, "end": end_t})
    return out


def merge_short(sents: list[dict], max_words: int = 5) -> list[dict]:
    out: list[dict] = []
    for s in sents:
        prev = out[-1] if out else None
        if prev and prev.get("_short") and len(words(s["text"])) <= max_words:
            prev["text"] = prev["text"] + " " + s["text"]
            prev["end"] = s["end"]
            prev["_short"] = len(words(prev["text"])) <= 2 * max_words
            continue
        out.append(dict(s, _short=len(words(s["text"])) <= max_words))
    return out


def clean_spoken(s: str) -> str:
    s = _FILLER.sub("", s)
    s = _REPEAT.sub(r"\1", s)
    s = re.sub(r"\s+([,.!?])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ,")
    return s[:1].upper() + s[1:] if s else s


def kinds_of(s: str) -> list[str]:
    low = s.lower()
    found = [k for k, pats in _CUES.items() if any(re.search(p, low) for p in pats)]
    if concrete_markers(s) and re.search(r"\d|\b(?:percent|thousand|million|hundred|dollars|hours|days|weeks|months|years)\b", low):
        found.append("number")
    n = len(words(s))
    if 4 <= n <= 12 and not _DANGLING.match(s) and not s.endswith("?"):
        found.append("line")
    return found


def score(s: str, kinds: list[str]) -> tuple[int, list[str]]:
    notes = []
    n = len(words(s))
    pts = 30.0
    markers = concrete_markers(s)
    pts += min(30, 12 * len(markers))
    if not markers:
        notes.append("nothing concrete")
    if _DANGLING.match(s):
        pts -= 25
        notes.append("leans on what came before")
    if _BACKREF.search(s):
        pts -= 20
        notes.append("refers back to the source")
    if 8 <= n <= 28:
        pts += 15
    elif n > 40:
        pts -= 15
        notes.append("too long to open with")
    elif n < 6:
        pts -= 5
    strength = {"mistake": 15, "story": 12, "claim": 12, "number": 10, "mechanism": 8, "line": 5}
    pts += max((strength[k] for k in kinds), default=0)
    if len(kinds) >= 2:
        pts += 5
    return max(0, min(100, round(pts))), notes


def _jaccard(a: str, b: str) -> float:
    x = {w.lower() for w in words(a) if len(w) > 3}
    y = {w.lower() for w in words(b) if len(w) > 3}
    return len(x & y) / len(x | y) if x and y else 0.0


def _hook_info(s: str) -> dict:
    try:
        from . import hooks
    except Exception:
        return {}
    info = {}
    try:
        info["formula"] = hooks.classify(s)
        sc = hooks.score_hook(s)
        info["hook_score"] = round(sc["score"]) if isinstance(sc.get("score"), (int, float)) else None
        info["hook_band"] = sc.get("band")
    except Exception:
        pass
    return info


def extract(content: str, min_words: int = 6, top: int = 12, good: int = 55) -> dict:
    segs, timed = parse_segments(content)
    sents = timed_sentences(segs) if timed else [{"text": s, "start": None, "end": None}
                                                  for s in sentences(segs[0]["text"])]
    total_words = len(words(" ".join(s["text"] for s in sents)))
    sents = merge_short(sents)
    cands = []
    for i, s in enumerate(sents):
        text = clean_spoken(s["text"])
        if len(words(text)) < min_words and not (4 <= len(words(text)) and "line" in kinds_of(text)):
            continue
        ks = kinds_of(text)
        if not ks:
            continue
        clip_end, context = s["end"], []
        if {"story", "mechanism"} & set(ks):
            for nxt in sents[i + 1:i + 3]:
                if len(words(" ".join(context) + " " + nxt["text"])) > 45:
                    break
                context.append(clean_spoken(nxt["text"]))
                clip_end = nxt["end"]
        sc, notes = score(text, ks)
        if sc < 25:
            continue
        primary = max(ks, key=lambda k: {"mistake": 6, "story": 5, "claim": 4, "number": 3,
                                         "mechanism": 2, "line": 1}[k])
        if "line" in ks and len(words(text)) <= 8 and primary not in ("mistake", "story"):
            primary = "line"
        cands.append({"text": text, "kinds": ks, "kind": primary, "score": sc, "notes": notes,
                      "format": "carousel" if primary == "number" and len(concrete_markers(text)) >= 3
                      else FORMAT_FOR[primary],
                      "context": " ".join(context), "start": s["start"], "end": clip_end})

    cands.sort(key=lambda c: c["score"], reverse=True)
    kept: list[dict] = []
    for c in cands:
        if any(_jaccard(c["text"], k["text"]) > 0.6 for k in kept):
            continue
        kept.append(c)
    counts = {k: sum(1 for c in kept if k in c["kinds"]) for k in KINDS}
    best = kept[:top]
    for c in best:
        c.update(_hook_info(c["text"]))
    n_good = sum(1 for c in kept if c["score"] >= good)
    warnings = []
    if n_good < 4:
        warnings.append(f"thin source: {n_good} strong item(s). Four posts squeezed from it will be thin too. "
                        "Ask the user for the story behind it, or a number, before drafting.")
    if timed:
        backrefs = sum(1 for c in kept if "refers back to the source" in c["notes"])
        if backrefs:
            warnings.append(f"{backrefs} candidate(s) refer back to the source. Rewrite them so a stranger understands.")
    return {"timed": timed, "sentences": len(sents), "words": total_words, "counts": counts,
            "strong": n_good, "candidates": best, "warnings": warnings}


_PLURAL = {"claim": "claims", "number": "numbers", "story": "stories", "mechanism": "mechanisms",
           "mistake": "mistakes", "line": "lines"}


def _ts(t) -> str:
    if t is None:
        return ""
    m, s = divmod(int(t), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def render(r: dict) -> str:
    out = [f"SOURCE  {r['words']:,} words  ·  {r['sentences']} sentences" + ("  ·  timed" if r["timed"] else ""),
           "FOUND   " + ", ".join(f"{v} {_PLURAL[k] if v != 1 else k}" for k, v in r["counts"].items()),
           f"STRONG  {r['strong']} stand on their own (score 55+)", core.rule(78)]
    for i, c in enumerate(r["candidates"], 1):
        clip = f"  [{_ts(c['start'])}-{_ts(c['end'])}]" if c["start"] is not None else ""
        hook = ""
        if c.get("formula") or c.get("hook_score") is not None:
            hook = f"  hook {c.get('hook_score', '-')}" + (f" {c['formula']}" if c.get("formula") else "")
        out.append(f"{i:>2}. {c['score']:>3}  {c['kind'].upper():<9} -> {c['format']:<8}{clip}{hook}")
        out.append(f"      \"{shorten(c['text'], 110)}\"")
        if c["context"]:
            out.append(f"      then: {shorten(c['context'], 100)}")
        if c["notes"]:
            out.append(f"      note: {'; '.join(c['notes'])}")
    if r["warnings"]:
        out += [""] + [f"WARN  {w}" for w in r["warnings"]]
    return "\n".join(out)


def cmd_extract(args) -> int:
    content = core.read_input(args.file, args.text)
    r = extract(content, min_words=args.min_words, top=args.top)
    core.emit(r, args.json, render)
    return 0


def register(sub) -> None:
    p = sub.add_parser("repurpose", help="mine a transcript, article or newsletter for stand-alone posts")
    ps = p.add_subparsers(dest="repurpose_cmd", metavar="<action>")
    e = ps.add_parser("extract", help="find claims, numbers, stories, mechanisms, mistakes and lines")
    e.add_argument("file", nargs="?", help=".srt, .vtt, .txt or .md; '-' for stdin")
    e.add_argument("--text")
    e.add_argument("--min-words", type=int, default=6)
    e.add_argument("--top", type=int, default=12)
    e.add_argument("--json", action="store_true")
    e.set_defaults(func=cmd_extract)
    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
