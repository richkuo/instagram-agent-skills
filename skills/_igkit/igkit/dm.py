from __future__ import annotations

import datetime as dt
import re

from . import core
from . import text as T

KINDS = ("keyword", "warm", "collab", "followup")

LIMITS = {
    "keyword": (4, 420),
    "warm": (4, 450),
    "collab": (6, 700),
    "followup": (3, 320),
}

_CALENDAR = re.compile(r"\b(?:calendly|cal\.com|savvycal|tidycal|book (?:a|some) time|grab a (?:slot|time)|"
                       r"pick a time|my calendar|booking link|schedule a call here)\b", re.I)
_GATE = re.compile(r"\b(?:before i send(?: it| this| you)?|first,? (?:can|could) i ask|can i ask what you do|"
                   r"what do you do for work|tell me (?:a bit )?about (?:yourself|your business) (?:first|and i'?ll)|"
                   r"answer (?:a|these|this) (?:few )?questions? (?:first|and)|follow (?:me|my page) (?:first|to get)|"
                   r"once you (?:follow|reply|answer))\b", re.I)
_DELIVERABLE_MARK = re.compile(r"\[(?:attached|attachment|file|pdf|link|video|image)[^\]]*\]|\battached\b|\bhere(?:'s| is) (?:the|your)\b", re.I)
_ASK = re.compile(r"\b(?:let me know|would you be (?:open|up for|interested)|are you (?:open|up) (?:to|for)|"
                  r"can we|could we|shall we|want to (?:hop|jump|grab)|worth a (?:quick )?(?:chat|call)|"
                  r"hop on a call|jump on a call|interested\?)", re.I)
_QUICK_Q = re.compile(r"\bquick question\b", re.I)
_STALE_OPEN = re.compile(r"^\s*(?:hey+|hi+|hello)?[!,. ]*(?:hope (?:you(?:'re| are) (?:well|doing well)|this finds you well|all is well)|"
                         r"i know you(?:'re| are) (?:busy|super busy)|sorry to bother)", re.I)
_FAKE_FAMILIAR = re.compile(r"\b(?:as (?:we )?discussed|as per our (?:conversation|chat|call)|following up on our (?:chat|call|conversation)|"
                            r"great (?:chatting|connecting) (?:with you )?(?:earlier|yesterday|last week)|"
                            r"(?:loved|love|enjoyed|saw) your (?:latest|recent|last) (?:post|reel|video|content)|"
                            r"(?:been|i'?ve been) following (?:you|your (?:page|account|work)) for (?:a while|ages|years)|"
                            r"big fan of your (?:work|content|page))\b", re.I)
_GENERIC_COMPLIMENT = re.compile(r"\b(?:love your (?:content|page|feed|work|vibe)|big fan|huge fan|your content is (?:amazing|great|fire|so good)|"
                                 r"amazing (?:work|content|page)|you'?re (?:killing|crushing) it|love what you(?:'re| are) doing)\b", re.I)
_PITCH = re.compile(r"\b(?:collab(?:oration|orate)?|partner(?:ship)?|work together|feature (?:you|us)|sponsor|paid post|"
                    r"affiliate|my (?:service|offer|program|agency|course)|we (?:help|offer)|i (?:help|offer))\b", re.I)
_BUMP = re.compile(r"\b(?:just (?:bumping|checking in|following up|circling back|floating)|bumping this|circling back|"
                   r"following up on my (?:last|previous) (?:message|dm)|did you (?:see|get) my (?:last )?(?:message|dm)|any update)\b", re.I)
_NEW_VALUE = re.compile(r"\b(?:new|just (?:found|made|published|finished|shipped)|since (?:i|we) (?:last|messaged)|"
                        r"thought of you|this (?:might|could) help|here(?:'s| is)|update:|result|example)\b", re.I)
_SPECIFIC_REF = re.compile(r"\b(?:your (?:post|reel|story|video|carousel|comment|caption|reply) (?:about|on|where|with)|you (?:said|wrote|mentioned|asked|posted)|"
                           r"you commented|your comment|when you|the bit (?:about|where)|replied to my|voted|answered my)\b", re.I)


def split_messages(raw: str) -> list[str]:
    parts = re.split(r"^\s*-{3,}\s*$", raw.strip(), flags=re.M)
    return [p.strip() for p in parts if p.strip()]


def _asks(msg: str) -> int:
    qs = len(re.findall(r"\?", msg))
    imperative = len([m for m in _ASK.finditer(msg) if "?" not in msg[m.end(): m.end() + 40]])
    return qs + imperative


def _slop(msg: str) -> list[dict]:
    try:
        from . import polish
        return list(polish.find_slop(msg))
    except Exception:
        return []


def _sentence_has_detail(sentence: str) -> bool:
    return bool(T.numbers(sentence) or T.proper_nouns(sentence) or re.search(r"[\"“'‘].{4,}[\"”'’]", sentence)
                or re.search(r"\b(?:about|on|where|when) (?:the|your|how|why|what)\b", sentence, re.I))


def lint_message(msg: str, kind: str, index: int = 0, trigger: str | None = None) -> list[dict]:
    checks: list[dict] = []
    first = index == 0
    sents = T.sentences(msg)
    max_s, max_c = LIMITS[kind]

    ph = T.placeholders(msg)
    if ph:
        checks.append(core.Check(core.FAIL, "PLACEHOLDER", f"fill in {', '.join(ph)} first"))

    over = max(len(sents) / max_s, len(msg) / max_c)
    detail = f"{len(sents)} sentence{'' if len(sents) == 1 else 's'}, {len(msg)} chars (limit {max_s} / {max_c})"
    if over > 1.5:
        checks.append(core.Check(core.FAIL, "LENGTH", detail + ". A screen of text is a delete."))
    elif over > 1:
        checks.append(core.Check(core.WARN, "LENGTH", detail))
    else:
        checks.append(core.Check(core.PASS, "LENGTH", detail))

    links = T.urls(msg)
    cal = _CALENDAR.search(msg)
    if kind == "keyword" and first:
        gate = _GATE.search(msg)
        if gate:
            checks.append(core.Check(core.FAIL, "GATE", f'"{gate.group(0)}". They earned it by commenting. Send it first, ask after.'))
        if links or _DELIVERABLE_MARK.search(msg):
            checks.append(core.Check(core.PASS, "DELIVERS", "the promised thing is in message one"))
        else:
            checks.append(core.Check(core.FAIL, "DELIVERS", "no link or attachment. Message one must contain what the post promised."))
    elif first and kind in ("warm", "collab"):
        if links or cal:
            what = cal.group(0) if cal else links[0]
            checks.append(core.Check(core.FAIL, "LINK", f'"{T.shorten(what, 30)}" in message one reads as a funnel. Earn a reply first.'))
    elif kind == "followup" and cal:
        checks.append(core.Check(core.WARN, "LINK", "a booking link in a follow-up. Only if they asked for one."))

    n_asks = _asks(msg)
    if n_asks > 2:
        checks.append(core.Check(core.FAIL, "ASKS", f"{n_asks} asks. Pick one."))
    elif n_asks == 2:
        checks.append(core.Check(core.WARN, "ASKS", "two asks. The second one dilutes the first."))
    elif n_asks == 0 and kind in ("warm", "collab"):
        checks.append(core.Check(core.WARN, "ASKS", "no ask. End on one small question they can answer in a few words."))
    else:
        checks.append(core.Check(core.PASS, "ASKS", f"{n_asks} ask" + ("" if n_asks == 1 else "s")))

    if _QUICK_Q.search(msg) and "?" not in msg:
        checks.append(core.Check(core.FAIL, "QUICK QUESTION", '"quick question" with no question in it'))

    if _STALE_OPEN.search(msg):
        checks.append(core.Check(core.WARN, "OPENER", "a stock opener. Start with the specific thing."))

    for sent in sents:
        ff = _FAKE_FAMILIAR.search(sent)
        if not ff:
            continue
        if re.search(r"discussed|per our|our (?:chat|call|conversation)|chatting|connecting", ff.group(0), re.I) and kind != "followup":
            checks.append(core.Check(core.FAIL, "FAKE FAMILIARITY", f'"{ff.group(0)}" implies a conversation that did not happen.'))
        elif not _sentence_has_detail(sent):
            checks.append(core.Check(core.WARN, "FAKE FAMILIARITY", f'"{ff.group(0)}" with no detail. Name the post and what it said.'))

    if kind == "collab":
        for para in [p for p in re.split(r"\n\s*\n", msg) if p.strip()] or [msg]:
            gc, pitch = _GENERIC_COMPLIMENT.search(para), _PITCH.search(para)
            if gc and pitch:
                checks.append(core.Check(core.FAIL, "COMPLIMENT + PITCH",
                                         f'"{gc.group(0)}" then "{pitch.group(0)}" in one breath. Swap the compliment for a specific observation.'))
                break

    if kind in ("warm", "collab") and first:
        if trigger:
            shared = _tokens(trigger) & _tokens(msg)
            if shared:
                checks.append(core.Check(core.PASS, "TRIGGER", f"references it ({', '.join(sorted(shared)[:3])})"))
            else:
                checks.append(core.Check(core.WARN, "TRIGGER", f'nothing from "{T.shorten(trigger, 40)}" is in the message. Say why today.'))
        elif not _SPECIFIC_REF.search(msg):
            checks.append(core.Check(core.WARN, "TRIGGER", "no specific reason for messaging today. What did they do or say?"))

    if kind == "followup":
        bump = _BUMP.search(msg)
        if bump and not _NEW_VALUE.search(msg):
            checks.append(core.Check(core.FAIL, "NO NEW VALUE", f'"{bump.group(0)}" with nothing new. No new thing, no follow-up.'))
        elif not _NEW_VALUE.search(msg) and not re.search(r"\b(?:last (?:one|message|note)|close (?:the|this) loop|won'?t (?:message|bother)|leave it there)\b", msg, re.I):
            checks.append(core.Check(core.WARN, "NO NEW VALUE", "say what is new since the last message, or close the loop."))

    slop = _slop(msg)
    if slop:
        checks.append(core.Check(core.WARN, "SLOP", ", ".join(s.get("term", "?") for s in slop[:4])))
    return checks


def _tokens(s: str) -> set[str]:
    stop = {"the", "and", "you", "your", "with", "for", "that", "this", "about", "from", "they", "their",
            "what", "have", "has", "was", "were", "are", "on", "my", "me", "our", "who", "did"}
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2 and w not in stop}


def lint(raw: str, kind: str, trigger: str | None = None) -> dict:
    msgs = split_messages(raw)
    out = []
    for i, m in enumerate(msgs):
        k = kind if i == 0 or kind == "followup" else "followup"
        checks = lint_message(m, k, i, trigger)
        out.append({"n": i + 1, "kind": k, "chars": len(m), "text": m,
                    "verdict": core.verdict(checks), "checks": checks})
    if len(msgs) > 3:
        extra = core.Check(core.FAIL, "SEQUENCE", f"{len(msgs)} messages. Message one plus two follow-ups, then stop.")
        out[-1]["checks"].append(extra)
        out[-1]["verdict"] = core.verdict(out[-1]["checks"])
    allc = [c for m in out for c in m["checks"]]
    return {"kind": kind, "messages": out, "verdict": core.verdict(allc) if out else "EMPTY",
            "fails": sum(c["status"] == core.FAIL for c in allc)}


def render_lint(r: dict) -> str:
    if not r["messages"]:
        return "No message found."
    out = [f"DM LINT  ·  {r['kind']}  ·  {len(r['messages'])} message(s)  ·  {r['verdict']}", core.rule(72)]
    for m in r["messages"]:
        label = "message one" if m["n"] == 1 else f"follow-up {m['n'] - 1}"
        out.append(f"\n  [{label}, {m['kind']}]  {T.shorten(m['text'], 56)}")
        out.append(core.render_checks(m["checks"], width=18))
    return "\n".join(out)


def sequence(start: dt.date, gaps: tuple[int, int] = (4, 10)) -> dict:
    steps = [
        {"day": 0, "date": start.isoformat(), "step": "message one",
         "rule": "The trigger, the specific thing, one small ask. No link unless they asked."},
        {"day": gaps[0], "date": (start + dt.timedelta(days=gaps[0])).isoformat(), "step": "follow-up 1",
         "rule": "Only if you have something new: a result, an example, an answer to what they posted since. "
                 "No new thing means no follow-up."},
        {"day": gaps[1], "date": (start + dt.timedelta(days=gaps[1])).isoformat(), "step": "follow-up 2",
         "rule": "Close the loop. Say this is the last message, leave the door open, mean it."},
    ]
    return {"start": start.isoformat(), "steps": steps,
            "stop": "Stop after follow-up 2. If they reply at any point, the sequence ends and the conversation starts."}


def render_sequence(r: dict) -> str:
    out = ["DM SEQUENCE", core.rule(72)]
    for s in r["steps"]:
        out.append(f"  {s['date']}  +{s['day']:<3} {s['step'].upper()}")
        for ln in T.wrap(s["rule"], 56):
            out.append(f"  {'':<16}{ln}")
    out.append(f"\n  {r['stop']}")
    return "\n".join(out)


TEMPLATES = {
    "keyword": (
        "{{their first name}}, here you go: {{link or attachment}}\n\n"
        "{{one line on the fastest way to use it}}\n\n"
        "{{optional: one question answerable in a few words, about their situation}}"
    ),
    "warm": (
        "{{the specific thing they said or posted, in their words}}. {{your honest reaction or the one "
        "detail you would add}}.\n\n"
        "{{something useful for them: an answer, a number, a name, a resource, no strings}}\n\n"
        "{{one small question}}"
    ),
    "collab": (
        "{{a specific observation about their work, with the post or the detail}}.\n\n"
        "Idea: {{the collab in one sentence, format and topic}}. {{why their audience would care}}.\n\n"
        "You would get {{what they get}}. From you I would need {{the smallest ask, with time cost}}.\n\n"
        "{{one yes-or-no question}}"
    ),
    "followup": (
        "{{the new thing since your last message: a result, an example, an answer}}.\n\n"
        "{{one line on why it is relevant to them}}"
    ),
    "close": (
        "Last note from me on this. {{one line restating the offer or idea}}. If the timing is wrong, "
        "no problem at all, and the door stays open."
    ),
}


def cmd_lint(args) -> int:
    r = lint(core.read_input(args.file, args.text), args.kind, args.trigger)
    core.emit(r, args.json, render_lint)
    return 1 if r["fails"] else 0


def cmd_sequence(args) -> int:
    start = dt.date.fromisoformat(args.start) if args.start else core.today()
    gaps = tuple(int(g) for g in args.gaps.split(",")) if args.gaps else (4, 10)
    if len(gaps) != 2 or gaps[0] <= 0 or gaps[1] <= gaps[0]:
        raise SystemExit("error: --gaps takes two increasing day counts, e.g. 4,10")
    core.emit(sequence(start, gaps), args.json, render_sequence)
    return 0


def cmd_templates(args) -> int:
    names = [args.kind] if args.kind else list(TEMPLATES)
    if args.json:
        core.emit({n: TEMPLATES[n] for n in names}, True, str)
        return 0
    for n in names:
        print(f"--- {n} " + "-" * (60 - len(n)))
        print(TEMPLATES[n])
        print()
    return 0


def policy() -> dict:
    return {"allowed": core.fact("messaging.automation_allowed"),
            "forbidden": core.fact("messaging.automation_forbidden")}


def cmd_policy(args) -> int:
    core.emit(policy(), args.json,
              lambda p: "DM AUTOMATION POLICY\n" + core.rule(60) +
              f"\n  allowed:    {p['allowed']}\n  forbidden:  {p['forbidden']}\n\n"
              "  This kit drafts. You send, by hand or through an approved tool, and only to people who moved first.")
    return 0


def register(sub) -> None:
    epilog = ("Automation: only keyword replies and replies to people who messaged first, through "
              "Instagram's own tools or approved partners. Never bulk or cold automated DMs. See `ig dm policy`.")
    p = sub.add_parser("dm", help="lint DMs, schedule follow-ups, print skeletons", epilog=epilog)
    s = p.add_subparsers(dest="dm_cmd", metavar="<action>")

    li = s.add_parser("lint", help="check a DM (or a thread split by ---) before sending", epilog=epilog)
    li.add_argument("file", nargs="?")
    li.add_argument("--text")
    li.add_argument("--kind", required=True, choices=KINDS)
    li.add_argument("--trigger", help="what they did that makes today the day to message")
    li.add_argument("--json", action="store_true")
    li.set_defaults(func=cmd_lint)

    sq = s.add_parser("sequence", help="dates for message one and the two follow-ups")
    sq.add_argument("--start", help="YYYY-MM-DD, default today")
    sq.add_argument("--gaps", help="two day offsets, default 4,10")
    sq.add_argument("--json", action="store_true")
    sq.set_defaults(func=cmd_sequence)

    tp = s.add_parser("templates", help="skeletons to fill, never to send as-is")
    tp.add_argument("--kind", choices=tuple(TEMPLATES))
    tp.add_argument("--json", action="store_true")
    tp.set_defaults(func=cmd_templates)

    po = s.add_parser("policy", help="what DM automation Instagram allows")
    po.add_argument("--json", action="store_true")
    po.set_defaults(func=cmd_policy)

    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
