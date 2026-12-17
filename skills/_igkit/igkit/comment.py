from __future__ import annotations

import datetime as dt
import re

from . import core
from . import text as T


def _types() -> dict:
    return core.load_data("comment_types")


def split_comments(raw: str) -> list[str]:
    return [c.strip() for c in re.split(r"\n\s*\n", raw.strip()) if c.strip()]


_GENERIC = {"post", "posts", "reel", "reels", "video", "content", "great", "love",
            "amazing", "awesome", "tips", "thanks", "this", "true", "good", "nice"}


def _content_words(s: str) -> set[str]:
    from .polish import COMMON
    out = set()
    for w in T.words(s):
        w = w.lower().strip("'!?.,")
        if len(w) > 3 and w not in COMMON and w not in _GENERIC and not w.startswith(("#", "@")):
            out.add(w)
    return out


def lint_one(comment: str, post: str | None = None) -> dict:
    from . import polish

    data = _types()
    checks: list[dict] = []
    c = comment.strip()
    low = re.sub(r"\s+", " ", c.lower())
    bare = T.strip_emoji(c).strip()
    sents = T.sentences(c)

    if not T.words(bare):
        checks.append(core.Check(core.FAIL, "emoji only", "nothing to read. It costs the creator nothing to ignore and you nothing to skip."))
        return {"comment": c, "checks": checks, "verdict": core.verdict(checks)}
    opener = next((o for o in data["never_open_with"]
                   if re.match(r"\W*" + re.escape(o) + r"(?=\W|$)", low)), None)
    if opener:
        rest = T.words(re.sub(r"^\W*" + re.escape(opener), "", low, count=1))
        status = core.FAIL if len(rest) < 4 else core.WARN
        checks.append(core.Check(status, "opener", f"opens with '{opener}'. Readers skip it; start with the substance."))
    elif T.is_emoji(c[0]):
        checks.append(core.Check(core.WARN, "opener", "first character is an emoji"))
    elif re.match(r"^@?\w+!\s", c):
        checks.append(core.Check(core.WARN, "opener", "name plus exclamation mark reads as a template greeting"))
    else:
        checks.append(core.Check(core.PASS, "opener", "starts on substance"))

    if len(c) > 300 or len(sents) > 3:
        checks.append(core.Check(core.WARN, "length", f"{len(sents)} sentences, {len(c)} characters. Long comments collapse behind 'more'. Three sentences, tops."))
    else:
        checks.append(core.Check(core.PASS, "length", f"{len(sents)} sentence{'s' if len(sents) != 1 else ''}, {len(c)} characters"))

    pitch = [p for p in data["pitch_patterns"] if p in low]
    if T.urls(c) or pitch:
        what = ", ".join(pitch[:3] + (["a link"] if T.urls(c) else []))
        checks.append(core.Check(core.FAIL, "pitch", f"selling in someone else's comments ({what}). Fastest way to get blocked by the person you wanted to reach."))

    qs = c.count("?")
    if qs > 1 or re.search(r"\b(?:also|another thing|on top of that|plus,|p\.?s\.?)\b", low):
        checks.append(core.Check(core.WARN, "one idea", "more than one point or question. Pick the better one."))

    cw = _content_words(c)
    markers = T.concrete_markers(c)
    if post:
        pw = _content_words(post)
        overlap = len(cw & pw) / len(cw) if cw else 0
        if len(cw) >= 4 and overlap >= 0.7:
            checks.append(core.Check(core.WARN, "restates", f"{overlap:.0%} of its words are the post's words. Everyone reading just saw the post."))
        elif not (cw & pw) and not markers and T.first_person(c) == 0:
            checks.append(core.Check(core.WARN, "specific", "nothing here ties it to this post. It could sit under any post on the topic."))
        else:
            checks.append(core.Check(core.PASS, "specific", "tied to this post" + (f", with {', '.join(markers[:2])}" if markers else "")))
    elif not markers and T.first_person(c) == 0:
        checks.append(core.Check(core.WARN, "specific", "no number, name or experience of your own. Add one, or pass --post to check it against the post."))
    else:
        checks.append(core.Check(core.PASS, "specific", ", ".join(markers[:2]) if markers else "speaks from experience"))

    slop = polish.find_slop(c)
    tells = polish.find_tells(c)
    if slop or tells:
        bits = [h["term"] for h in slop[:3]] + [t["tell"] for t in tells[:2]]
        checks.append(core.Check(core.WARN, "polish", "short text makes these loud: " + ", ".join(bits)))
    if "\u2014" in c:
        checks.append(core.Check(core.WARN, "typography", "em dash in a comment. Use a comma or a full stop."))

    holes = T.placeholders(c)
    if holes:
        checks.append(core.Check(core.FAIL, "placeholders", ", ".join(holes)))
    return {"comment": c, "checks": checks, "verdict": core.verdict(checks)}


def lint(raw: str, post: str | None = None) -> dict:
    results = [lint_one(c, post) for c in split_comments(raw)]
    every = [ch for r in results for ch in r["checks"]]
    return {"comments": results, "verdict": core.verdict(every), "count": len(results)}


def _engage_path():
    return core.workspace() / "engage.jsonl"


def track(handles: list[str], date: str | None = None, kind: str = "comment") -> list[dict]:
    day = date or core.today().isoformat()
    recs = []
    for h in handles:
        h = "@" + h.lstrip("@").lower()
        rec = {"date": day, "handle": h, "kind": kind}
        core.append_jsonl(_engage_path(), rec)
        recs.append(rec)
    return recs


def recent(days: int = 7) -> dict:
    since = (core.today() - dt.timedelta(days=days - 1)).isoformat()
    rows = [r for r in core.read_jsonl(_engage_path()) if r.get("date", "") >= since]
    counts: dict[str, dict] = {}
    for r in rows:
        c = counts.setdefault(r["handle"], {"handle": r["handle"], "count": 0, "days": set()})
        c["count"] += 1
        c["days"].add(r["date"])
    out = []
    for c in sorted(counts.values(), key=lambda x: -x["count"]):
        daily = len(c["days"])
        flag = "too often" if daily >= max(4, days // 2 + 1) else ""
        out.append({"handle": c["handle"], "count": c["count"], "days": daily, "flag": flag})
    return {"since": since, "days": days, "accounts": out, "total": len(rows)}


def render(res: dict) -> str:
    out = [f"COMMENT LINT  ·  {res['count']} comment{'s' if res['count'] != 1 else ''}", core.rule(72)]
    for i, r in enumerate(res["comments"], 1):
        out.append(f"[{i}] {T.shorten(r['comment'], 66)}")
        out.append(core.render_checks(r["checks"], 12))
        out.append(f"    -> {r['verdict']}")
        out.append("")
    out.append(f"VERDICT  {res['verdict']}")
    return "\n".join(out)


def cmd_lint(args) -> int:
    raw = core.read_input(args.file, args.text)
    post = core.read_input(args.post) if args.post else None
    res = lint(raw, post)
    core.emit(res, args.json, render)
    return 1 if any(core.exit_code(r["checks"]) for r in res["comments"]) else 0


def cmd_types(args) -> int:
    data = _types()

    def show(d):
        out = []
        for t in d["types"]:
            out.append(f"{t['id']:<14} {t['name']}")
            out.append(f"  when   {t['when']}")
            out.append(f"  shape  {t['shape']}")
            out.append(f"  e.g.   {t['example']}")
            out.append(f"  avoid  {t['avoid']}")
            out.append("")
        return "\n".join(out).rstrip()

    core.emit(data["types"] if args.json else data, args.json, show)
    return 0


def cmd_track(args) -> int:
    recs = track(args.handles, args.date, args.kind)
    print(f"tracked {len(recs)}: " + " ".join(r["handle"] for r in recs))
    rep = recent(7)
    hot = [a for a in rep["accounts"] if a["flag"]]
    if hot:
        print("heads up: " + ", ".join(f"{a['handle']} ({a['days']} of the last 7 days)" for a in hot) +
              ". Daily comments on the same account look like a pod. Rotate.")
    return 0


def cmd_recent(args) -> int:
    rep = recent(args.days)

    def show(r):
        if not r["accounts"]:
            return f"nothing tracked since {r['since']}. `ig comment track @handle ...` after each round."
        rows = [[a["handle"], a["count"], a["days"], a["flag"]] for a in r["accounts"]]
        return (f"ENGAGEMENT  ·  last {r['days']} days  ·  {r['total']} comments\n" +
                core.table(rows, ["account", "comments", "days", ""], "lrrl"))

    core.emit(rep, args.json, show)
    return 0


def register(sub) -> None:
    p = sub.add_parser("comment", help="lint comments for other people's posts; keep the round varied")
    ps = p.add_subparsers(dest="comment_cmd", metavar="<action>")

    lt = ps.add_parser("lint", help="check one or more comments (blank line between each)")
    lt.add_argument("file", nargs="?")
    lt.add_argument("--text")
    lt.add_argument("--post", help="file with the post's caption or transcript, to catch restating it")
    lt.add_argument("--json", action="store_true")
    lt.set_defaults(func=cmd_lint)

    ty = ps.add_parser("types", help="the ten comment types and when to use each")
    ty.add_argument("--json", action="store_true")
    ty.set_defaults(func=cmd_types)

    tr = ps.add_parser("track", help="record who you commented on today (after posting by hand)")
    tr.add_argument("handles", nargs="+")
    tr.add_argument("--date", help="YYYY-MM-DD, default today")
    tr.add_argument("--kind", default="comment", choices=("comment", "reply", "dm", "story-reply"))
    tr.set_defaults(func=cmd_track)

    rc = ps.add_parser("recent", help="who you have engaged with lately, and who too often")
    rc.add_argument("--days", type=int, default=7)
    rc.add_argument("--json", action="store_true")
    rc.set_defaults(func=cmd_recent)
    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
