from __future__ import annotations

import re

from . import core, text

_BRACKET = re.compile(r"\[([^\]]*)\]")
_DUR = re.compile(r"(\d+(?:\.\d+)?)\s?s(?:ec(?:onds?)?)?\b", re.I)
_CTA = re.compile(
    r"\b(?:comment|save (?:this|it)|follow (?:me|for|along)|share (?:this|it)|send (?:this|it)|"
    r"dm me|message me|link in (?:my )?bio|tag (?:a|someone|your)|subscribe|grab (?:it|the)|"
    r"download)\b", re.I)
STOP = {
    "the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "for", "with",
    "is", "it", "this", "that", "was", "were", "are", "be", "i", "you", "my",
    "your", "me", "we", "our", "they", "he", "she", "at", "by", "from", "so",
    "just", "then", "than", "have", "has", "had", "not", "don't", "do", "did",
    "what", "when", "how", "why", "who", "one", "all", "out", "up", "about",
    "into", "here", "there", "now", "get", "got", "can", "will", "would", "it's",
    "i'm", "that's", "you're", "because", "like", "been", "being", "more",
}

HOOK_WARN, HOOK_FAIL = 3.0, 4.5
STATIC_WARN = 4.0
STATIC_WITH_VISUAL = 6.0
MIN_BEAT = 0.8


def default_wpm() -> float:
    try:
        from . import polish
        voice = polish.load_voice() or {}
        wpm = float(voice.get("wpm") or 0)
        if 90 <= wpm <= 260:
            return wpm
    except Exception:
        pass
    return 165.0


def _content_words(s: str) -> set[str]:
    out = set()
    for w in text.words(s.lower()):
        w = w.strip("'\".,!?").replace("’", "'")
        if len(w) > 3 and w not in STOP:
            out.add(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


def parse(script: str) -> list[dict]:
    beats = []
    for raw in script.splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("#"):
            continue
        visuals = [v.strip() for v in _BRACKET.findall(ln)]
        spoken = " ".join(_BRACKET.sub(" ", ln).split())
        hold = None
        if not text.words(spoken):
            for v in visuals:
                m = _DUR.search(v)
                if m:
                    hold = float(m.group(1))
        beats.append({"spoken": spoken, "visual": "; ".join(v for v in visuals if v), "hold": hold})
    return beats


def build(script: str, target: float | None = None, wpm: float | None = None) -> dict:
    wpm = wpm or default_wpm()
    beats = parse(script)
    t = 0.0
    for b in beats:
        if b["hold"] is not None:
            dur = b["hold"]
        elif b["spoken"]:
            dur = max(MIN_BEAT, text.speak_seconds(b["spoken"], wpm))
        else:
            dur = 1.0
        b["start"] = round(t, 2)
        b["seconds"] = round(dur, 2)
        b["concrete"] = text.concrete_markers(b["spoken"])
        b["cta"] = bool(_CTA.search(b["spoken"]))
        t += dur
    total = round(t, 2)

    spoken_idx = [i for i, b in enumerate(beats) if b["spoken"]]
    for b in beats:
        b["label"] = "BODY" if b["spoken"] else "VISUAL"
    if spoken_idx:
        beats[spoken_idx[0]]["label"] = "HOOK"
        for i in spoken_idx[1:]:
            if beats[i]["cta"]:
                beats[i]["label"] = "CTA"
        non_cta = [i for i in spoken_idx[1:] if beats[i]["label"] != "CTA"]
        if non_cta:
            beats[non_cta[-1]]["label"] = "PAYOFF"

    checks = _lint(beats, total, target)
    return {
        "wpm": wpm,
        "words": sum(text.spoken_words(b["spoken"]) for b in beats),
        "seconds": total,
        "target": target,
        "beats": beats,
        "checks": checks,
        "verdict": core.verdict(checks),
    }


def _lint(beats: list[dict], total: float, target: float | None) -> list[dict]:
    C, P, W, F = core.Check, core.PASS, core.WARN, core.FAIL
    checks: list[dict] = []
    spoken = [b for b in beats if b["spoken"]]
    if not spoken:
        return [C(F, "script", "no spoken lines")]

    hook = spoken[0]
    hs = hook["seconds"]
    checks.append(C(P if hs <= HOOK_WARN else W if hs <= HOOK_FAIL else F, "hook length",
                    f"{hs:.1f}s" + ("" if hs <= HOOK_WARN else
                                     ". Past 3s the swipe decision is already made. Cut words or split the line.")))

    static = []
    for i, b in enumerate(beats):
        limit = STATIC_WITH_VISUAL if b["visual"] else STATIC_WARN
        if b["seconds"] > limit:
            static.append(f"beat {i + 1} ({b['seconds']:.1f}s)")
    checks.append(C(W if static else P, "static frames",
                    ("frame holds too long: " + ", ".join(static) + ". Split the line or cut to a new shot.")
                    if static else f"no frame over {STATIC_WARN:.0f}s without a change"))

    run, worst, start = 0, 0, None
    worst_at = None
    for i, b in enumerate(beats):
        if b["label"] in ("BODY", "PAYOFF") and not b["concrete"]:
            run += 1
            if run == 1:
                start = i
            if run > worst:
                worst, worst_at = run, start
        else:
            run = 0
    checks.append(C(W if worst >= 3 else P, "abstract run",
                    f"{worst} beats in a row from beat {worst_at + 1} with nothing concrete. Add a number, a name or a thing on screen."
                    if worst >= 3 else "concrete detail at least every third beat"))

    ctas = [i + 1 for i, b in enumerate(beats) if b["cta"]]
    if not ctas:
        checks.append(C(W, "one ask", "no ask at the end. Pick one: comment a keyword, save, send or follow."))
    elif len(ctas) > 1:
        checks.append(C(F, "one ask", f"{len(ctas)} asks (beats {', '.join(map(str, ctas))}). Two asks get neither."))
    else:
        checks.append(C(P, "one ask", f"beat {ctas[0]}"))

    hook_words = _content_words(hook["spoken"])
    tail = spoken[-1]["spoken"] + " " + (spoken[-2]["spoken"] if len(spoken) > 1 else "")
    echo = sorted(hook_words & _content_words(tail)) if len(spoken) > 1 else []
    checks.append(C(P if echo else W, "loop",
                    f"ending echoes the hook ({', '.join(echo[:3])}), so a replay lands clean" if echo
                    else "ending shares no word with the hook. Echo one so the replay feels continuous."))

    cap = core.fact("reel.max_seconds")
    if total > cap:
        checks.append(C(F, "length", f"{total:.1f}s is over the {cap}s reel limit"))
    elif target:
        diff = total - target
        if diff > target * 0.2:
            checks.append(C(F, "length", f"{total:.1f}s, {diff:.1f}s over the {target:.0f}s target. Cut a whole beat. Trimming a few words from every beat rarely works."))
        elif diff > target * 0.1:
            checks.append(C(W, "length", f"{total:.1f}s, {diff:.1f}s over target"))
        elif diff < -target * 0.25:
            checks.append(C(core.INFO, "length", f"{total:.1f}s, {-diff:.1f}s under target. Short is usually fine; do not pad."))
        else:
            checks.append(C(P, "length", f"{total:.1f}s against a {target:.0f}s target"))
    else:
        lo, hi = core.fact("reel.working_range_seconds")
        checks.append(C(P if lo <= total <= hi else core.INFO, "length",
                        f"{total:.1f}s" + ("" if lo <= total <= hi else f" (working range {lo}-{hi}s)")))

    holes = [p for b in beats for p in text.placeholders(b["spoken"])]
    if holes:
        checks.append(C(F, "placeholders", f"fill before filming: {', '.join(holes)}"))
    return checks


def _ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def to_srt(sheet: dict, max_words: int = 4) -> str:
    cues = []
    for b in sheet["beats"]:
        ws = b["spoken"].split()
        if not ws:
            continue
        chunks = [ws[i:i + max_words] for i in range(0, len(ws), max_words)]
        weights = [max(1, text.spoken_words(" ".join(c))) for c in chunks]
        total_w = sum(weights)
        t = b["start"]
        for c, w in zip(chunks, weights):
            d = b["seconds"] * w / total_w
            cues.append((t, t + d, " ".join(c)))
            t += d
    out = []
    for n, (a, z, line) in enumerate(cues, 1):
        out.append(f"{n}\n{_ts(a)} --> {_ts(z)}\n{line}\n")
    return "\n".join(out)


def _mmss(sec: float) -> str:
    m, s = divmod(sec, 60)
    return f"{int(m)}:{s:04.1f}"


def render(sheet: dict) -> str:
    tgt = f"  ·  target {sheet['target']:.0f}s" if sheet["target"] else ""
    out = [f"BEAT SHEET  ·  {sheet['words']} spoken words  ·  {sheet['seconds']:.1f}s at {sheet['wpm']:.0f} wpm{tgt}",
           core.rule(78)]
    for b in sheet["beats"]:
        line = b["spoken"] or f"[{b['visual']}]"
        out.append(f"  {_mmss(b['start']):>6}  {b['seconds']:4.1f}s  {b['label']:<7} {text.shorten(line, 52)}")
        if b["visual"] and b["spoken"]:
            out.append(f"  {'':22}  on screen: {text.shorten(b['visual'], 46)}")
    out.append(core.rule(78, "-"))
    out.append(core.render_checks(sheet["checks"], 15))
    out.append(f"\n  {sheet['verdict']}")
    return "\n".join(out)


def cmd_beats(args) -> int:
    script = core.read_input(args.file, args.text)
    sheet = build(script, args.target, args.wpm)
    if args.srt:
        path = core.write_output(args.srt, to_srt(sheet, args.srt_words))
        sheet["srt"] = str(path)
    core.emit(sheet, args.json, render)
    if args.srt and not args.json:
        print(f"  captions written: {sheet['srt']}")
    return core.exit_code(sheet["checks"])


def register(sub) -> None:
    p = sub.add_parser("beats", help="time a reel script into beats, lint it, export captions")
    p.add_argument("file", nargs="?", help="script file, one beat per line, or '-'")
    p.add_argument("--text")
    p.add_argument("--target", type=float, help="target length in seconds")
    p.add_argument("--wpm", type=float, help="speaking pace. Default: voice.json, else 165")
    p.add_argument("--srt", metavar="PATH", help="write burn-in captions as .srt")
    p.add_argument("--srt-words", type=int, default=4, help="max words per caption card")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_beats)
