from __future__ import annotations

import json
import math
import re

from . import core
from . import text as T

GOALS = ("sales", "engagement", "awareness", "community", "launch")
_HUMAN_CUE = re.compile(
    r"\b(face|selfie|me|my|talking|to camera|hand|hands|holding|walking|pov|"
    r"filming|video|clip|moving|b-?roll|behind the scenes|bts|over the shoulder|"
    r"screen record(?:ing)?|unboxing|pouring|typing|writing|drawing)\b", re.I)
_REPOST = re.compile(r"\b(repost|reshare|share(?:d)? (?:my|the) (?:post|reel)|new post)\b", re.I)
_DM_HANDOFF = re.compile(
    r"\b(reply|dm|message me|send me|tap to reply|answer and|i'?ll send|i will send|"
    r"comment|keyword|vote .* and i)\b", re.I)


def sticker_table() -> list[dict]:
    return core.load_data("stickers")["stickers"]


def _interactive_ids() -> set[str]:
    return {s["id"] for s in sticker_table() if s.get("interactive")}


def parse_markdown(src: str) -> dict:
    seq: dict = {"frames": []}
    cur: dict | None = None
    for raw in src.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            if cur is not None:
                seq["frames"].append(cur)
            cur = {}
            continue
        m = re.match(r"^([a-z_]+)\s*:\s*(.*)$", line, re.I)
        if not m:
            if cur is not None and line:
                cur["text"] = (cur.get("text", "") + " " + line).strip()
            continue
        key, val = m.group(1).lower(), m.group(2).strip()
        if cur is None:
            if key == "goal":
                seq["goal"] = val.lower()
            continue
        if key in ("text_y", "text_h"):
            try:
                cur[key] = int(float(val))
            except ValueError:
                pass
        else:
            cur[key] = val
    if cur is not None:
        seq["frames"].append(cur)
    return seq


def load_sequence(src: str) -> dict:
    s = src.lstrip()
    seq = json.loads(s) if s.startswith("{") else parse_markdown(src)
    for fr in seq.get("frames", []):
        st = (fr.get("sticker") or "none").strip().lower().replace(" ", "_").replace("-", "_")
        fr["sticker"] = {"question_box": "question", "questions": "question", "add_yours_sticker": "add_yours"}.get(st, st)
    return seq


def lint(seq: dict) -> dict:
    frames = seq.get("frames") or []
    goal = (seq.get("goal") or "").lower()
    n = len(frames)
    lo, hi = core.fact("story.daily_frames_sweet_spot")
    interactive = _interactive_ids()
    known = {s["id"] for s in sticker_table()}
    checks: list[dict] = []

    if n == 0:
        checks.append(core.Check(core.FAIL, "FRAMES", "no frames"))
        return {"frames": 0, "goal": goal, "checks": checks, "verdict": core.verdict(checks)}
    if n < lo:
        checks.append(core.Check(core.WARN, "FRAMES", f"{n}. Under {lo} rarely tells a story; add the middle."))
    elif n > hi:
        checks.append(core.Check(core.WARN, "FRAMES", f"{n}. Past {hi}, tap-forwards climb and the last frames play to almost nobody."))
    else:
        checks.append(core.Check(core.PASS, "FRAMES", f"{n}, inside {lo} to {hi}"))

    first = frames[0]
    vis = f"{first.get('visual', '')} {first.get('say', '')}"
    if not first.get("visual"):
        checks.append(core.Check(core.WARN, "OPENING FRAME", "no visual described. Say what is on screen."))
    elif _HUMAN_CUE.search(vis):
        checks.append(core.Check(core.PASS, "OPENING FRAME", "a person, a hand or motion up front"))
    else:
        checks.append(core.Check(core.WARN, "OPENING FRAME", "no face, hand or motion. Text on a flat background is the frame people tap past."))

    unknown = sorted({f["sticker"] for f in frames if f["sticker"] not in known})
    if unknown:
        checks.append(core.Check(core.WARN, "STICKERS", f"unknown sticker(s): {', '.join(unknown)}. `ig stories stickers` lists them."))

    asks = [i for i, f in enumerate(frames, 1) if f["sticker"] in interactive]
    allowed = max(1, math.ceil(n / 5))
    if not asks:
        status = core.INFO if goal == "awareness" else core.WARN
        checks.append(core.Check(status, "THE ASK", "no interactive sticker. Followers have no way to answer you."))
    else:
        if asks[0] > 4:
            checks.append(core.Check(core.WARN, "THE ASK", f"first ask on frame {asks[0]}. Viewers drop every tap; put it by frame 4."))
        else:
            checks.append(core.Check(core.PASS, "THE ASK", f"first ask on frame {asks[0]}"))
        if len(asks) > allowed:
            checks.append(core.Check(core.WARN, "ASK COUNT", f"{len(asks)} interactive stickers in {n} frames. One per five frames keeps each one worth answering."))

    heavy = []
    for i, f in enumerate(frames, 1):
        wc = len(T.words(f.get("text", "")))
        if wc > 20:
            heavy.append((i, wc))
    if any(wc > 35 for _, wc in heavy):
        i, wc = max(heavy, key=lambda x: x[1])
        checks.append(core.Check(core.FAIL, "TEXT LOAD", f"frame {i} has {wc} words on screen. Nobody reads a paragraph on a story."))
    elif heavy:
        checks.append(core.Check(core.WARN, "TEXT LOAD", "over 20 words on frame " + ", ".join(str(i) for i, _ in heavy)))
    else:
        checks.append(core.Check(core.PASS, "TEXT LOAD", "20 words or fewer on every frame"))

    for i, f in enumerate(frames, 1):
        if f["sticker"] == "link" and not (f.get("link") or T.urls(f.get("text", ""))):
            checks.append(core.Check(core.FAIL, "LINK", f"frame {i} has a link sticker with no destination"))
        if f["sticker"] == "link" and len(T.words(f.get("text", ""))) < 3:
            checks.append(core.Check(core.WARN, "LINK", f"frame {i}: say why to tap. A bare link sticker gets skipped."))

    zone = core.fact("story.safe_zone")
    fh = core.fact("story.frame")[1]
    for i, f in enumerate(frames, 1):
        y, hgt = f.get("text_y"), f.get("text_h", 0)
        if isinstance(y, int):
            if y < zone["top"] or y + (hgt or 0) > fh - zone["bottom"]:
                checks.append(core.Check(core.FAIL, "SAFE ZONE",
                                         f"frame {i} text spans y={y}..{y + (hgt or 0)}; keep it within {zone['top']}..{fh - zone['bottom']}"))

    for i, f in enumerate(frames, 1):
        if _REPOST.search(f.get("visual", "")) and len(T.words(f.get("text", "") + " " + f.get("say", ""))) < 4:
            checks.append(core.Check(core.WARN, "BARE REPOST", f"frame {i} reshares a post with nothing added. Say why it is worth going back for."))

    if goal in ("sales", "launch"):
        alltext = " ".join(f"{f.get('text', '')} {f.get('say', '')}" for f in frames)
        has_handoff = _DM_HANDOFF.search(alltext) or any(f["sticker"] in ("question", "poll") for f in frames)
        if has_handoff:
            checks.append(core.Check(core.PASS, "DM HANDOFF", "they can raise a hand, and you reply to the ones who do"))
        else:
            checks.append(core.Check(core.WARN, "DM HANDOFF", "sales goal with no way to raise a hand. Add a poll or question, then reply to whoever answers."))
        last = frames[-1]
        if last["sticker"] in interactive and n > 4 and asks and asks[0] == n:
            checks.append(core.Check(core.WARN, "OFFER PLACEMENT", "the only ask is the last frame, where the fewest people are"))

    alltext = "\n".join(f"{f.get('text', '')}\n{f.get('say', '')}" for f in frames)
    ph = T.placeholders(alltext)
    if ph:
        checks.append(core.Check(core.FAIL, "PLACEHOLDERS", f"{len(ph)} left to fill: {', '.join(ph[:3])}"))
    try:
        from . import polish
        slop = polish.find_slop(alltext)
        if slop:
            checks.append(core.Check(core.WARN, "SLOP", f"{len(slop)} stock phrases: {', '.join(sorted({s['term'] for s in slop})[:4])}"))
    except (ImportError, AttributeError):
        pass

    return {
        "frames": n,
        "goal": goal or None,
        "asks": asks,
        "stickers": [f["sticker"] for f in frames],
        "checks": checks,
        "verdict": core.verdict(checks),
    }


def render_lint(res: dict) -> str:
    out = [f"STORIES LINT  ·  {res['frames']} frames" + (f"  ·  goal: {res['goal']}" if res.get("goal") else ""),
           core.rule(72)]
    if res.get("stickers"):
        out.append("  " + "  ".join(f"{i}:{s}" for i, s in enumerate(res["stickers"], 1)))
        out.append("")
    out.append(core.render_checks(res["checks"], 16))
    out.append(core.rule(72, "-"))
    out.append(f"  {res['verdict']}")
    return "\n".join(out)


def render_stickers(rows: list[dict]) -> str:
    out = ["STORY STICKERS", core.rule(72)]
    for s in rows:
        tag = "ask " if s.get("interactive") else "    "
        out.append(f"{tag} {s['id']:<13} {s['job']}")
        out.append(f"{'':18} use: {s['best_for']}")
        out.append(f"{'':18} skip: {s['avoid_when']}")
        if s.get("after"):
            out.append(f"{'':18} after: {s['after']}")
        out.append("")
    return "\n".join(out).rstrip()


def cmd_lint(args) -> int:
    seq = load_sequence(core.read_input(args.file))
    if args.goal:
        seq["goal"] = args.goal
    res = lint(seq)
    core.emit(res, args.json, render_lint)
    return core.exit_code(res["checks"])


def cmd_stickers(args) -> int:
    core.emit(sticker_table(), args.json, render_stickers)
    return 0


def register(sub) -> None:
    p = sub.add_parser("stories", help="lint a day of Story frames; list stickers and their jobs")
    ssub = p.add_subparsers(dest="stories_cmd", metavar="<action>")

    lt = ssub.add_parser("lint", help="check a story sequence (JSON or Markdown)")
    lt.add_argument("file", nargs="?", help="sequence file, '-' for stdin")
    lt.add_argument("--goal", choices=GOALS, help="overrides the goal in the file")
    lt.add_argument("--json", action="store_true")
    lt.set_defaults(func=cmd_lint)

    st = ssub.add_parser("stickers", help="what each sticker is for")
    st.add_argument("--json", action="store_true")
    st.set_defaults(func=cmd_stickers)

    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
