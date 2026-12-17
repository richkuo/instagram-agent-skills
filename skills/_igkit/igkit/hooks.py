from __future__ import annotations

import re

from . import core, text

WEIGHTS = {
    "frontload": 0.22,
    "specificity": 0.22,
    "tension": 0.18,
    "brevity": 0.16,
    "address": 0.10,
    "plainness": 0.12,
}

FILLER = {
    "so", "um", "uh", "like", "okay", "ok", "basically", "honestly", "just",
    "really", "today", "i", "want", "wanted", "to", "talk", "about", "gonna",
    "going", "we're", "i'm", "let's", "let", "me", "you", "guys", "know",
    "the", "a", "an", "and", "of", "this", "that", "is", "it", "be", "here",
    "well", "actually", "literally", "kind", "sort", "quick", "video", "reel",
}
VAGUE = {
    "things", "stuff", "a lot", "lots", "some", "many", "success", "growth",
    "tips", "tricks", "hacks", "content", "value", "amazing", "incredible",
    "everything", "game changer", "game-changer", "next level",
}
MULTIPLIERS = ("twice", "double", "doubled", "triple", "tripled", "halved", "first", "last")
JARGON = {
    "leverage", "synergy", "optimize", "optimise", "utilize", "utilise",
    "scalable", "monetize", "monetise", "ecosystem", "paradigm", "holistic",
    "actionable", "streamline", "empower", "unlock", "elevate", "robust",
    "seamless", "innovative", "cutting-edge", "best practices", "deliverables",
}
TENSION = {
    "negation": r"\b(?:don't|do not|never|stop|wrong|mistake|nobody|no one|isn't|aren't|wasn't|can't|won't|quit|without|not)\b",
    "contrast": r"\b(?:but|actually|instead|until|except|yet|turns out|the real|only)\b",
    "loss": r"\b(?:lost|lose|losing|cost|costs|failed|fail|broke|fired|rejected|refund|wasted|debt|quit|burned|regret|almost)\b",
    "curiosity": r"\b(?:why|how|secret|reason|here's|this is|what happens|guess|nobody tells|the part)\b|\?",
}
EMPTY_CAP = 45
_LEAD_FILLER = re.compile(r"^(?:(?:so|okay|ok|um|uh|like|alright|right|well|look|listen)[,.!]?\s+)+", re.I)


def library() -> dict:
    return core.load_data("hooks")


def formulas() -> list[dict]:
    return list(library()["formulas"])


def formula(fid: str) -> dict | None:
    return next((f for f in formulas() if f["id"] == fid), None)


def normalise(line: str) -> str:
    s = line.strip().lower()
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = text.strip_emoji(s).strip()
    return _LEAD_FILLER.sub("", s).strip()


def classify(line: str) -> str | None:
    norm = normalise(line)
    raw = line.strip().lower().replace("“", '"').replace("’", "'")
    for f in formulas():
        for pat in f.get("patterns", []):
            if re.search(pat, norm) or (pat.startswith("^[") and re.search(pat, raw)):
                return f["id"]
    return None


def dealbreakers(line: str) -> list[dict]:
    raw = text.strip_emoji(line.strip().lower().replace("’", "'")).strip()
    hits = []
    for d in library().get("dealbreakers", []):
        if re.search(d["pattern"], raw):
            hits.append(d)
    return hits


def _frontload(ws: list[str], line: str) -> tuple[int, str]:
    first = [w.lower().strip("'\"") for w in ws[:5]]
    if not first:
        return 0, "empty"
    filler = sum(1 for w in first if w in FILLER)
    score = 100 * (len(first) - filler) / len(first)
    early = " ".join(ws[:6])
    if text.concrete_markers(early) or any(re.search(p, early.lower()) for p in TENSION.values()):
        score += 25
    score = max(0, min(100, round(score)))
    return score, f"{len(first) - filler} of the first {len(first)} words carry meaning"


def _specificity(line: str) -> tuple[int, str]:
    low = line.lower()
    markers = text.concrete_markers(line)
    markers += [w for w in MULTIPLIERS if re.search(r"\b" + w + r"\b", low)]
    base = {0: 35, 1: 70, 2: 90}.get(len(markers), 100)
    vague = [v for v in VAGUE if re.search(r"\b" + re.escape(v) + r"\b", low)]
    score = max(0, base - 15 * len(vague))
    detail = f"{len(markers)} concrete: {', '.join(markers[:3])}" if markers else "nothing a viewer can picture or check"
    if vague:
        detail += f"; vague: {', '.join(vague[:3])}"
    return score, detail


def _tension(line: str) -> tuple[int, str]:
    low = line.lower().replace("’", "'")
    kinds = [k for k, p in TENSION.items() if re.search(p, low)]
    score = min(100, 30 + 25 * len(kinds))
    return score, ("open loop via " + ", ".join(kinds)) if kinds else "no conflict, cost, contrast or question"


def _brevity(line: str) -> tuple[int, str]:
    s = text.speak_seconds(line, 165)
    if s <= 3.0:
        score = 100
    elif s <= 4.5:
        score = 100 - (s - 3.0) * 20
    elif s <= 6:
        score = 70 - (s - 4.5) * 20
    else:
        score = max(0, 40 - (s - 6) * 15)
    return round(score), f"{s:.1f}s to say at 165 wpm"


def _address(line: str, fid: str | None) -> tuple[int, str]:
    if text.second_person(line):
        return 100, "talks to 'you'"
    if text.first_person(line):
        return 85, "first person, a real speaker"
    if fid in ("mid-scene", "quote-open", "cold-number", "teardown"):
        return 80, "third-person scene, fine for this formula"
    return 50, "no 'you' or 'I': reads like a headline"


def _plainness(line: str) -> tuple[int, str]:
    grade = text.reading_grade(line)
    if grade <= 6:
        score = 100.0
    elif grade <= 10:
        score = 100 - (grade - 6) * 10
    else:
        score = max(30.0, 60 - (grade - 10) * 10)
    low = line.lower()
    jargon = [j for j in JARGON if re.search(r"\b" + re.escape(j) + r"\b", low)]
    score -= 15 * len(jargon)
    detail = f"grade {grade}"
    if jargon:
        detail += f"; jargon: {', '.join(jargon[:3])}"
    return max(0, round(score)), detail


def score_hook(line: str) -> dict:
    ws = text.words(line)
    fid = classify(line)
    parts = {
        "frontload": _frontload(ws, line),
        "specificity": _specificity(line),
        "tension": _tension(line),
        "brevity": _brevity(line),
        "address": _address(line, fid),
        "plainness": _plainness(line),
    }
    checks = {k: v[0] for k, v in parts.items()}
    details = {k: v[1] for k, v in parts.items()}
    mean = sum(checks[k] * w for k, w in WEIGHTS.items())
    weakest = min(checks, key=lambda k: checks[k])
    score = 0.75 * mean + 0.25 * checks[weakest]
    breakers = dealbreakers(line)
    if checks["specificity"] <= 35 and checks["tension"] <= 30:
        breakers.append({"id": "flat", "cap": EMPTY_CAP, "reason":
                         "Nothing concrete and nothing at stake. There is no reason to stay for second two."})
    for d in breakers:
        score = min(score, d["cap"])
    score = round(score, 1)
    return {
        "text": line.strip(),
        "score": score,
        "band": core.band(score),
        "checks": checks,
        "details": details,
        "weakest": weakest,
        "dealbreakers": [d["reason"] for d in breakers],
        "formula": fid,
        "spoken_seconds": round(text.speak_seconds(line, 165), 1),
    }


def rank(lines: list[str]) -> list[dict]:
    return sorted((score_hook(ln) for ln in lines), key=lambda r: -r["score"])


def hook_lines(raw: str) -> list[str]:
    return [ln.strip().lstrip("-*0123456789.) ").strip() for ln in raw.splitlines()
            if ln.strip() and not ln.strip().startswith("#")]


def render_rank(results: list[dict]) -> str:
    out = [f"HOOK PANEL  ·  {len(results)} hook{'s' if len(results) != 1 else ''}", core.rule(78)]
    for i, r in enumerate(results):
        mark = "->" if i == 0 else "  "
        fname = r["formula"] or "unclassified"
        out.append(f"{mark} {r['score']:5.1f} {r['band']:<6}  {text.shorten(r['text'], 58)}")
        out.append(f"        formula: {fname}  ·  {r['spoken_seconds']}s  ·  weakest: "
                   f"{r['weakest'].upper()} ({r['checks'][r['weakest']]}) {r['details'][r['weakest']]}")
        for d in r["dealbreakers"]:
            out.append(f"        dealbreaker: {d}")
    if results:
        top = results[0]
        out.append(core.rule(78, "-"))
        out.append("  " + "  ".join(f"{k[:5].upper()} {v}" for k, v in top["checks"].items()))
        if top["score"] < 50:
            out.append("  No hook here is worth filming yet. Rework the idea itself. New wording will not fix it.")
        out.append("  This panel filters weak hooks. It does not predict which strong one wins.")
    return "\n".join(out)


def render_list(fs: list[dict]) -> str:
    out = []
    for f in fs:
        out.append(f"{f['id']:<13} {f['name']:<24} [{f['family']}]")
        out.append(f"{'':13} {f['template']}")
        out.append(f"{'':13} e.g. \"{f['example']}\"   card: {f['on_screen']}")
    return "\n".join(out)


def _gather(args) -> list[str]:
    if args.text:
        return [t for t in args.text if t.strip()]
    return hook_lines(core.read_input(args.file))


def cmd_score(args) -> int:
    lines = _gather(args)
    if not lines:
        raise SystemExit("error: no hooks given")
    results = rank(lines)
    core.emit(results, args.json, render_rank)
    return 0 if results[0]["score"] >= 50 else 1


def cmd_list(args) -> int:
    fs = formulas()
    if args.family:
        fs = [f for f in fs if f["family"] == args.family]
    if args.json:
        core.emit(fs, True, str)
    else:
        print(render_list(fs) if fs else f"no formulas in family {args.family!r}. Families: "
              + ", ".join(library()["families"]))
    return 0


def cmd_classify(args) -> int:
    lines = _gather(args)
    res = [{"text": ln, "formula": classify(ln)} for ln in lines]
    core.emit(res, args.json, lambda rs: "\n".join(
        f"{(r['formula'] or '-'):<13} {text.shorten(r['text'], 64)}" for r in rs))
    return 0


def register(sub) -> None:
    p = sub.add_parser("hooks", help="score, classify and browse reel hooks")
    hs = p.add_subparsers(dest="hooks_cmd", metavar="<action>")

    s = hs.add_parser("score", help="rank hooks, one per line. Exit 1 if none scores 50+")
    s.add_argument("file", nargs="?", help="file with one hook per line, or '-'")
    s.add_argument("--text", action="append", help="a hook; repeat for several")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_score)

    ls = hs.add_parser("list", help="show the formula library")
    ls.add_argument("--family")
    ls.add_argument("--json", action="store_true")
    ls.set_defaults(func=cmd_list)

    c = hs.add_parser("classify", help="name the formula each hook uses")
    c.add_argument("file", nargs="?")
    c.add_argument("--text", action="append")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_classify)

    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
