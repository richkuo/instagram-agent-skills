from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
from pathlib import Path

from . import core
from .text import placeholders

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DEFAULT_DAYS = {
    1: ("wed",), 2: ("tue", "fri"), 3: ("tue", "thu", "sun"), 4: ("tue", "wed", "fri", "sun"),
    5: ("mon", "tue", "thu", "fri", "sun"), 6: ("mon", "tue", "wed", "thu", "fri", "sun"), 7: DAYS,
}
DEFAULT_TIME = "19:00"
TYPE_ORDER = ("proof", "teach", "opinion", "story", "offer", "community")
TYPE_FORMAT = {"proof": "reel", "teach": "carousel", "opinion": "reel", "story": "reel",
               "offer": "carousel", "community": "reel"}
TYPE_FAMILIES = {
    "proof": ("proof", "transformation", "confession"),
    "teach": ("instruction", "list", "warning", "curiosity"),
    "opinion": ("contrarian", "warning", "identity"),
    "story": ("story", "confession", "transformation"),
    "offer": ("proof", "transformation", "question"),
    "community": ("question", "reaction", "identity", "challenge"),
}
ANGLE_PLACEHOLDER = "{{angle from this week}}"
ENGAGE_TARGET = {"reach": 5, "peers": 3, "buyers": 2}


def parse_pillars(voice_md: str) -> list[str]:
    m = re.search(r"^##\s*Pillars\s*$(.*?)(?=^##\s|\Z)", voice_md, re.M | re.S | re.I)
    if not m:
        return []
    out = []
    for ln in m.group(1).splitlines():
        item = re.match(r"\s*(?:\d+[.)]|[-*])\s*(.+)", ln)
        if item and item.group(1).strip():
            out.append(item.group(1).strip())
    return out


def _read_json(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None


def _formula_ids(obj) -> list[str]:
    out: list[str] = []
    if obj is None:
        return out
    if isinstance(obj, dict):
        for key in ("over_indexing", "overindexing", "top_formulas", "winning_formulas", "formulas"):
            if key in obj:
                return _formula_ids(obj[key])
        return out
    if isinstance(obj, list):
        for item in obj:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, dict):
                fid = item.get("formula") or item.get("id")
                if fid:
                    out.append(str(fid))
    return out


def _all_formulas() -> list[dict]:
    try:
        from . import hooks
        return list(hooks.formulas())
    except Exception:
        return []


def parse_times(spec: str | None) -> dict:
    out = {}
    for part in (spec or "").split(","):
        bits = part.strip().lower().split()
        if len(bits) == 2 and bits[0][:3] in DAYS and re.fullmatch(r"\d{1,2}:\d{2}", bits[1]):
            h, m = bits[1].split(":")
            out[bits[0][:3]] = f"{int(h):02d}:{m}"
        elif part.strip():
            raise SystemExit(f"error: bad --times entry {part.strip()!r}. Use 'tue 19:30'.")
    return out


def parse_accounts(content: str) -> dict:
    groups: dict = {"reach": [], "peers": [], "buyers": []}
    for row in csv.DictReader(io.StringIO(content)):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        handle = row.get("handle") or row.get("account") or ""
        if not handle:
            continue
        g = (row.get("group") or row.get("type") or "reach").lower()
        g = "peers" if g.startswith("peer") else "buyers" if g.startswith("buy") else "reach"
        groups[g].append({"handle": handle if handle.startswith("@") else "@" + handle,
                          "note": row.get("note", "")})
    return groups


def build(week: dt.date, posts: int = 4, reels_min: int = 3, tz: str = "local",
          times: dict | None = None, angles: list[str] | None = None,
          accounts: dict | None = None, pillars: list[str] | None = None,
          log: list[dict] | None = None, trends=None, audit=None,
          formulas: list[dict] | None = None) -> dict:
    start = week - dt.timedelta(days=week.weekday())
    posts = max(1, min(7, posts))
    reels_min = min(reels_min, posts)
    times = times or {}
    log = log or []
    formulas = formulas if formulas is not None else _all_formulas()
    notes: list[str] = []

    since = (start - dt.timedelta(days=14)).isoformat()
    recent = [r for r in log if r.get("date", "") >= since]
    recent_types = [r.get("pillar") for r in recent if r.get("pillar")]
    recent_formulas = {r.get("formula") for r in recent if r.get("formula")}
    last_week = (start - dt.timedelta(days=7)).isoformat()
    offer_recent = any(r.get("pillar") == "offer" and r.get("date", "") >= last_week for r in log)
    story_recent = any(r.get("pillar") == "story" and r.get("date", "") >= last_week for r in log)

    more = {(i["dimension"], str(i["value"])) for i in (audit or {}).get("more", [])}
    stop = {(i["dimension"], str(i["value"])) for i in (audit or {}).get("stop", [])}
    tests = [i for i in (audit or {}).get("test", []) if i.get("dimension") == "formula"]

    types = ["proof"] + ([] if offer_recent else ["offer"]) + ["teach", "opinion"] \
        + ([] if story_recent else ["story"]) + ["community", "story", "offer"]
    preferred = [t for t in TYPE_ORDER if ("pillar", t) in more]
    distinct: list[str] = []
    for t in preferred + types:
        if t not in distinct and ("pillar", t) not in stop:
            distinct.append(t)
    distinct = distinct or ["proof", "teach", "opinion"]
    chosen = distinct[:posts]
    while len(chosen) < posts:
        chosen.append(distinct[len(chosen) % len(distinct)])
    chosen.sort(key=lambda t: (recent_types.count(t), TYPE_ORDER.index(t) if t in TYPE_ORDER else 9))
    chosen = _no_repeats(chosen)

    formats = [TYPE_FORMAT.get(t, "reel") for t in chosen]
    if ("format", "carousel") in stop:
        formats = ["reel"] * len(formats)
    i = 0
    while formats.count("reel") < reels_min and i < len(formats):
        if formats[i] != "reel" and chosen[i] != "offer":
            formats[i] = "reel"
        i += 1
    i = 0
    while formats.count("reel") < reels_min and i < len(formats):
        formats[i] = "reel"
        i += 1

    trend_ids = _formula_ids(trends)
    audit_ids = [str(v) for d, v in more if d == "formula"]
    known = [f["id"] for f in formulas]
    pool = []
    for fid in audit_ids + trend_ids + known:
        if fid not in pool and ("formula", fid) not in stop:
            pool.append(fid)
    fresh = [f for f in pool if f not in recent_formulas] or pool
    names = {f["id"]: f.get("name", f["id"]) for f in formulas}
    family = {f["id"]: f.get("family") for f in formulas}
    used: set = set()

    def pick_formula(kind: str, candidates: list[str]):
        fams = TYPE_FAMILIES.get(kind, ())
        ranked = [f for f in candidates if f not in used]
        for fam in fams:
            for f in ranked:
                if family.get(f) == fam or (family.get(f) is None and fam == fams[0]):
                    return f
        return ranked[0] if ranked else None

    test_formula = None
    for t in tests:
        if str(t["value"]) not in recent_formulas:
            test_formula = str(t["value"])
            break
    tried = {r.get("formula") for r in log}
    untried = [f for f in known if f not in tried and f not in trend_ids and f not in audit_ids
               and ("formula", f) not in stop]

    days = list(DEFAULT_DAYS[posts])
    if times:
        chosen_days = [d for d in DAYS if d in times]
        if len(chosen_days) >= posts:
            days = chosen_days[:posts]
    slots = []
    trial_index = max((k for k, f in enumerate(formats) if f == "reel"), default=None)
    for k, (t, fmt, day) in enumerate(zip(chosen, formats, days)):
        date = start + dt.timedelta(days=DAYS.index(day))
        trial = k == trial_index and formats.count("reel") >= 2
        formula = None
        if fmt == "reel":
            if trial:
                formula = test_formula or pick_formula(t, untried) or pick_formula(t, fresh)
            else:
                formula = pick_formula(t, fresh)
            if formula:
                used.add(formula)
        angle = angles[k] if angles and k < len(angles) and angles[k].strip() else ANGLE_PLACEHOLDER
        slots.append({
            "day": day, "date": date.isoformat(), "time": times.get(day, DEFAULT_TIME),
            "format": fmt, "pillar": t,
            "theme": (pillars[k % len(pillars)] if pillars else None),
            "formula": formula, "formula_name": names.get(formula) if formula else None,
            "angle": angle, "trial": trial,
        })
    if trend_ids:
        notes.append(f"formulas from trends.json preferred: {', '.join(trend_ids[:5])}")
    if audit:
        notes.append("audit.json applied: " + (", ".join(f"{d}={v}" for d, v in sorted(more)) or "no MORE items")
                     + ("; avoiding " + ", ".join(f"{d}={v}" for d, v in sorted(stop)) if stop else ""))
    if not pillars:
        notes.append("no Pillars in voice.md, so slots have no theme. Add 3 to 5 there.")
    if any(s["trial"] for s in slots):
        notes.append("the trial slot goes out as a Trial Reel: shown to non-followers first, shared to followers only if it holds.")

    stories = []
    post_days = {s["day"] for s in slots}
    for d in DAYS:
        job = "question box: ask what they are stuck on" if d == "wed" else \
            "point back at today's post with one reason to go and watch it" if d in post_days else \
            "behind the scenes, one poll"
        stories.append({"day": d, "frames": "3-5", "job": job})

    engage = {g: [] for g in ENGAGE_TARGET}
    if accounts:
        wk = start.isocalendar()[1]
        for g, n in ENGAGE_TARGET.items():
            pool_g = accounts.get(g, [])
            if pool_g:
                off = (wk * n) % len(pool_g)
                rot = pool_g[off:] + pool_g[:off]
                engage[g] = rot[:n]
    else:
        notes.append("no --accounts file: engagement round left as slots to fill (5 reach, 3 peers, 2 buyers).")

    return {"week_start": start.isoformat(), "tz": tz, "posts": posts, "reels_min": reels_min,
            "slots": slots, "stories": stories, "engage": engage, "notes": notes}


def _no_repeats(seq: list[str]) -> list[str]:
    out: list[str] = []
    rest = list(seq)
    while rest:
        pick = next((x for x in rest if not out or x != out[-1]), rest[0])
        out.append(pick)
        rest.remove(pick)
    return out


def check(plan: dict, log: list[dict] | None = None) -> list[dict]:
    log = log or []
    slots = plan.get("slots", [])
    checks = []
    if not slots:
        return [core.Check(core.FAIL, "slots", "plan has no post slots")]
    rows = [s.get("pillar") for s in slots]
    pairs = [f"{s['day']}/{n['day']}" for s, n in zip(slots, slots[1:]) if s.get("pillar") == n.get("pillar")]
    checks.append(core.Check(core.WARN if pairs else core.PASS, "rotation",
                             f"same type back to back: {', '.join(pairs)}" if pairs else "no type twice in a row"))
    reels = sum(1 for s in slots if s.get("format") == "reel")
    need = plan.get("reels_min", 3 if len(slots) >= 3 else 1)
    checks.append(core.Check(core.WARN if reels < need else core.PASS, "reels",
                             f"{reels} reels, plan wants at least {need}. Reels are the format that reaches non-followers."
                             if reels < need else f"{reels} of {len(slots)} are reels"))
    start = plan.get("week_start", "")
    try:
        prev = (dt.date.fromisoformat(start) - dt.timedelta(days=7)).isoformat()
    except ValueError:
        prev = ""
    offer = "offer" in rows or any(r.get("pillar") == "offer" and r.get("date", "") >= prev for r in log)
    checks.append(core.Check(core.PASS if offer else core.WARN, "offer",
                             "an offer within the fortnight" if offer else "no offer this week or last. People cannot buy what you never mention."))
    days = [s.get("day") for s in slots]
    dup = sorted({d for d in days if days.count(d) > 1})
    checks.append(core.Check(core.WARN if dup else core.PASS, "spacing",
                             f"two posts on {', '.join(dup)}" if dup else "one post per day at most"))
    forms = [s.get("formula") for s in slots if s.get("formula")]
    rep = sorted({f for f in forms if forms.count(f) > 1})
    checks.append(core.Check(core.WARN if rep else core.PASS, "formulas",
                             f"repeated in one week: {', '.join(rep)}" if rep else f"{len(set(forms))} different hook formulas"))
    story_days = len(plan.get("stories", []))
    checks.append(core.Check(core.WARN if story_days < 5 else core.PASS, "stories",
                             f"stories on {story_days} days" + (". Followers decide to buy on stories; aim for daily." if story_days < 5 else "")))
    open_angles = sum(1 for s in slots if placeholders(s.get("angle") or "") or not s.get("angle"))
    checks.append(core.Check(core.WARN if open_angles else core.PASS, "angles",
                             f"{open_angles} slot(s) still need a real angle from this week" if open_angles else "every slot has an angle"))
    engage = plan.get("engage", {})
    filled = sum(len(v) for v in engage.values()) if isinstance(engage, dict) else 0
    checks.append(core.Check(core.PASS if filled >= 8 else core.WARN, "engagement",
                             f"{filled} accounts in the engagement round" + ("" if filled >= 8 else ", aim for 10")))
    return checks


def _ics_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> list[str]:
    out, cur, size = [], "", 0
    for ch in line:
        b = len(ch.encode("utf-8"))
        limit = 75 if not out else 74
        if size + b > limit:
            out.append(cur)
            cur, size = ch, b
        else:
            cur += ch
            size += b
    out.append(cur)
    return [out[0]] + [" " + x for x in out[1:]]


def _tz_offset(tz: str, when: dt.datetime) -> dt.timedelta | None:
    try:
        from zoneinfo import ZoneInfo
        return when.replace(tzinfo=ZoneInfo(tz)).utcoffset()
    except Exception:
        return None


def _fmt_offset(off: dt.timedelta) -> str:
    mins = int(off.total_seconds() // 60)
    sign = "+" if mins >= 0 else "-"
    mins = abs(mins)
    return f"{sign}{mins // 60:02d}{mins % 60:02d}"


def to_ics(plan: dict) -> str:
    tz = plan.get("tz") or "local"
    stamp = core.today().strftime("%Y%m%dT000000Z")
    events = []
    for s in plan["slots"]:
        h, m = (s.get("time") or DEFAULT_TIME).split(":")
        start = dt.datetime.fromisoformat(s["date"]).replace(hour=int(h), minute=int(m))
        events.append((s, start))
    offsets = {_tz_offset(tz, st) for _, st in events} if tz != "local" else {None}
    use_tzid = tz != "local" and None not in offsets and len(offsets) == 1
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//igkit//instagram plan//EN", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", f"X-WR-CALNAME:Instagram week of {plan['week_start']}"]
    if use_tzid:
        off = _fmt_offset(next(iter(offsets)))
        lines += ["BEGIN:VTIMEZONE", f"TZID:{tz}", "BEGIN:STANDARD", "DTSTART:19700101T000000",
                  f"TZOFFSETFROM:{off}", f"TZOFFSETTO:{off}", "END:STANDARD", "END:VTIMEZONE"]
    for k, (s, st) in enumerate(events):
        if use_tzid:
            dtstart = f"DTSTART;TZID={tz}:{st.strftime('%Y%m%dT%H%M%S')}"
        elif tz != "local" and None not in offsets:
            utc = st - _tz_offset(tz, st)
            dtstart = f"DTSTART:{utc.strftime('%Y%m%dT%H%M%SZ')}"
        else:
            dtstart = f"DTSTART:{st.strftime('%Y%m%dT%H%M%S')}"
        summary = f"Post {s['format']}: {s['pillar']}" + (" (trial reel)" if s.get("trial") else "")
        desc = [f"Angle: {s.get('angle')}"]
        if s.get("theme"):
            desc.append(f"Theme: {s['theme']}")
        if s.get("formula"):
            desc.append(f"Hook formula: {s['formula']}" + (f" ({s['formula_name']})" if s.get("formula_name") else ""))
        desc.append("Draft with ig-reel or ig-carousel, then ig-caption. 20 minutes of engagement before posting.")
        for ln in ("BEGIN:VEVENT", f"UID:{plan['week_start']}-{k}-{s['day']}@igkit", f"DTSTAMP:{stamp}", dtstart,
                   "DURATION:PT30M", f"SUMMARY:{_ics_escape(summary)}",
                   f"DESCRIPTION:{_ics_escape(chr(10).join(desc))}", "END:VEVENT"):
            lines += _fold(ln)
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def render(plan: dict) -> str:
    out = [f"WEEK OF {plan['week_start']}  ·  {plan['posts']} posts  ·  tz {plan['tz']}", core.rule(78)]
    by_day = {s["day"]: s for s in plan["slots"]}
    for d in DAYS:
        s = by_day.get(d)
        if not s:
            out.append(f"{d.upper()}  stories + engagement round")
            continue
        f = s["formula"] or ("-" if s["format"] != "reel" else "{{pick in ig-reel}}")
        name = f" {s['formula_name']}" if s.get("formula_name") else ""
        trial = "  TRIAL" if s["trial"] else ""
        out.append(f"{d.upper()}  {s['time']}  {s['format'].upper():<9} {s['pillar'].upper():<9} "
                   f"{f}{name}{trial}")
        out.append(f"     angle: {s['angle']}" + (f"   theme: {s['theme']}" if s.get("theme") else ""))
    out += ["", "STORIES  daily, 3 to 5 frames. Wednesday is a question box: the answers are next week's hooks."]
    eng = plan.get("engage", {})
    out.append("\nENGAGE  20 minutes a day, before you post")
    for g, n in ENGAGE_TARGET.items():
        names = ", ".join(a["handle"] for a in eng.get(g, [])) or f"{{{{{n} accounts}}}}"
        out.append(f"  {g:<7} {names}")
    if plan.get("notes"):
        out += ["", "NOTES"] + [f"  - {n}" for n in plan["notes"]]
    return "\n".join(out)


def to_markdown(plan: dict) -> str:
    lines = [f"# Instagram week of {plan['week_start']}", "", "| day | time | format | type | formula | angle |",
             "| --- | --- | --- | --- | --- | --- |"]
    for s in plan["slots"]:
        lines.append(f"| {s['day']} {s['date']} | {s['time']} | {s['format']}{' (trial)' if s['trial'] else ''} | "
                     f"{s['pillar']} | {s['formula'] or ''} | {s['angle']} |")
    lines += ["", "## Stories", ""] + [f"- **{x['day']}**: {x['job']}" for x in plan["stories"]]
    lines += ["", "## Engagement round", ""]
    for g in ENGAGE_TARGET:
        lines.append(f"- **{g}**: " + (", ".join(a["handle"] for a in plan["engage"].get(g, [])) or "to fill"))
    if plan.get("notes"):
        lines += ["", "## Notes", ""] + [f"- {n}" for n in plan["notes"]]
    return "\n".join(lines) + "\n"


def cmd_build(args) -> int:
    ws = core.workspace()
    week = dt.date.fromisoformat(args.week) if args.week else core.today() + dt.timedelta(days=7 - core.today().weekday())
    voice = ws / "voice.md"
    pillars = parse_pillars(voice.read_text(encoding="utf-8")) if voice.exists() else []
    from .workspace import load_log
    angles = [ln.strip() for ln in core.read_input(args.angles).splitlines() if ln.strip()] if args.angles else None
    accounts = parse_accounts(core.read_input(args.accounts)) if args.accounts else None
    plan = build(week, posts=args.posts, reels_min=args.reels_min, tz=args.tz, times=parse_times(args.times),
                 angles=angles, accounts=accounts, pillars=pillars, log=load_log(),
                 trends=_read_json(ws / "trends.json"), audit=_read_json(ws / "audit.json"))
    if args.save:
        (ws / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
        (ws / "plan.md").write_text(to_markdown(plan), encoding="utf-8")
        with open(ws / "plan.ics", "w", encoding="utf-8", newline="") as fh:
            fh.write(to_ics(plan))
        plan["saved"] = [str(ws / n) for n in ("plan.json", "plan.md", "plan.ics")]
    core.emit(plan, args.json, lambda p: render(p) + ("\n\nsaved " + ", ".join(p["saved"]) if p.get("saved") else ""))
    return 0


def cmd_show(args) -> int:
    p = core.workspace() / "plan.json"
    if not p.exists():
        raise SystemExit("error: no saved plan. Run `ig plan build --save`.")
    plan = json.loads(p.read_text(encoding="utf-8"))
    core.emit(plan, args.json, render)
    return 0


def cmd_check(args) -> int:
    path = args.file or str(core.workspace() / "plan.json")
    plan = json.loads(core.read_input(path))
    from .workspace import load_log
    checks = check(plan, load_log())
    core.emit(checks, args.json, lambda c: "PLAN CHECK\n" + core.rule(60) + "\n" + core.render_checks(c)
              + f"\n\n{core.verdict(c)}")
    return core.exit_code(checks)


def cmd_ics(args) -> int:
    path = args.file or str(core.workspace() / "plan.json")
    plan = json.loads(core.read_input(path))
    ics = to_ics(plan)
    if args.out:
        with open(Path(args.out).expanduser(), "w", encoding="utf-8", newline="") as fh:
            fh.write(ics)
        print(f"wrote {args.out}")
    else:
        print(ics, end="")
    return 0


def register(sub) -> None:
    p = sub.add_parser("plan", help="build, check and export the week")
    ps = p.add_subparsers(dest="plan_cmd", metavar="<action>")

    b = ps.add_parser("build", help="lay out the week from voice, log, trends and audit")
    b.add_argument("--week", help="any date in the target week (YYYY-MM-DD). Default: next week")
    b.add_argument("--posts", type=int, default=4)
    b.add_argument("--reels-min", type=int, default=3)
    b.add_argument("--tz", default="local", help="IANA zone of the AUDIENCE, e.g. America/New_York")
    b.add_argument("--times", help='per-day posting times, e.g. "tue 19:30, thu 07:15"')
    b.add_argument("--angles", help="file with one angle per line, in slot order")
    b.add_argument("--accounts", help="CSV: handle,group,note with group reach|peer|buyer")
    b.add_argument("--save", action="store_true", help="write plan.json, plan.md, plan.ics to the workspace")
    b.add_argument("--json", action="store_true")
    b.set_defaults(func=cmd_build)

    s = ps.add_parser("show", help="print the saved plan")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_show)

    c = ps.add_parser("check", help="lint a plan, including one you edited by hand")
    c.add_argument("file", nargs="?", help="plan.json (default: the saved one)")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_check)

    i = ps.add_parser("ics", help="export a plan as an .ics calendar")
    i.add_argument("file", nargs="?")
    i.add_argument("--out", "-o")
    i.set_defaults(func=cmd_ics)

    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
