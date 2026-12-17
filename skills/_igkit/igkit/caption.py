from __future__ import annotations

import re

from . import core
from . import text as T

GENERIC_TAGS = {
    "fyp", "foryou", "foryoupage", "viral", "explore", "explorepage", "trending",
    "instagood", "instadaily", "photooftheday", "reels", "reelsinstagram",
    "reelitfeelit", "instagram", "follow", "followforfollow", "f4f", "like4like",
    "l4l", "likeforlikes", "love", "motivation", "inspiration", "success",
    "entrepreneur", "business", "contentcreator", "smallbusiness",
}

_GREETING = re.compile(r"^\s*(?:hey+|hi+|hello|hiya|good (?:morning|evening|afternoon)|happy (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|weekend)|welcome back|what'?s up)\b", re.I)
_PREAMBLE = re.compile(r"^\s*(?:in (?:this|today'?s) (?:post|reel|video|carousel)|today i want to|so today|let'?s talk about|a quick (?:post|reminder))\b", re.I)

_ASKS = [
    ("comment keyword", re.compile(
        r"\bcomment\s+(?:[\"'\u201c]([^\"'\u201d\n]{1,30})[\"'\u201d]"
        r"|(?!(?:below|if|your|with|on|and|the|a|what|here|down|this|it|me|for)\b)([A-Za-z0-9]+)\b)", re.I)),
    ("comment", re.compile(r"\b(?:comment below|let me know in the comments|tell me in the comments|drop (?:it|your \w+) (?:below|in the comments))\b", re.I)),
    ("save", re.compile(r"\bsave (?:this|it|the post)\b", re.I)),
    ("send", re.compile(r"\b(?:send|share) (?:this|it) (?:to|with)\b", re.I)),
    ("follow", re.compile(r"\bfollow (?:me|@\w+|for|along)\b", re.I)),
    ("dm", re.compile(r"\b(?:dm me|send me a dm|message me)\b", re.I)),
    ("link", re.compile(r"\b(?:link in (?:my )?bio|tap the link|click the link|sign up|grab it at|book a call)\b", re.I)),
]


def _asks(body: str) -> list[dict]:
    found = []
    for sent in T.sentences(body):
        names = []
        for name, pat in _ASKS:
            m = pat.search(sent)
            if m and not (name == "comment" and names and names[0] == "comment keyword"):
                names.append(name)
                kw = (m.group(1) or m.group(2)) if name == "comment keyword" else None
                found.append({"ask": name, "sentence": T.shorten(sent, 70), "keyword": kw})
    return found


def preview(caption: str) -> dict:
    limit = core.fact("caption.visible_chars")
    lines_limit = core.fact("caption.visible_lines")
    flat = caption.strip()
    shown_lines = flat.split("\n")[:lines_limit]
    shown = "\n".join(shown_lines)
    truncated = len(flat) > len(shown) or len(shown) > limit
    shown = shown[:limit]
    cut_mid_word = truncated and len(shown) == limit and len(flat) > limit and flat[limit:limit + 1].isalnum() and shown[-1:].isalnum()
    return {"visible": shown, "truncated": truncated, "hidden_chars": max(0, len(flat) - len(shown)),
            "cut_mid_word": bool(cut_mid_word), "limit": limit}


def _strip_tags_block(caption: str) -> str:
    return re.sub(r"(?<![\w&])#\w+", " ", caption)


def lint(caption: str, keywords: list[str] | None = None, job: str = "auto", fmt: str = "reel") -> dict:
    from . import polish

    checks: list[dict] = []
    max_chars = core.fact("caption.max_chars")
    tag_cap = core.fact("caption.hashtag_max")
    pv = preview(caption)
    body = caption.strip()
    first_line = body.split("\n", 1)[0]
    if job == "auto":
        job = "support" if fmt == "reel" else "hook"

    n = len(body)
    if n > max_chars:
        checks.append(core.Check(core.FAIL, "length", f"{n} / {max_chars} characters. Over the limit; Instagram will refuse it."))
    elif n > 1500:
        checks.append(core.Check(core.WARN, "length", f"{n} / {max_chars}. Long. Earn the tap, then deliver; most strong captions finish under 1,000."))
    else:
        checks.append(core.Check(core.PASS, "length", f"{n} / {max_chars} characters"))

    first_sentence = (T.sentences(body) or [""])[0]
    if pv["cut_mid_word"]:
        checks.append(core.Check(core.WARN, "the cut", f"the feed cuts mid-word at {pv['limit']} characters. End line one on a complete phrase that leaves a question open."))
    elif pv["truncated"] and len(first_sentence) > pv["limit"]:
        checks.append(core.Check(core.WARN, "the cut", f"first sentence is {len(first_sentence)} characters, so the point lands behind '... more'"))
    else:
        checks.append(core.Check(core.PASS, "the cut", "line one finishes inside the visible window" if pv["truncated"] else "whole caption visible"))

    stripped = first_line.strip()
    if stripped.startswith("#"):
        checks.append(core.Check(core.FAIL, "opener", "starts with a hashtag. The visible window is the most valuable text you own."))
    elif _GREETING.search(stripped):
        checks.append(core.Check(core.FAIL if job == "hook" else core.WARN, "opener", "opens with a greeting. Nobody opened the app to be greeted."))
    elif _PREAMBLE.search(stripped):
        checks.append(core.Check(core.WARN, "opener", "describes the post instead of starting it"))
    elif stripped[:1] and T.is_emoji(stripped[0]):
        checks.append(core.Check(core.WARN, "opener", "first character is an emoji. It eats the window and reads as decoration."))
    else:
        checks.append(core.Check(core.PASS, "opener", "starts on words"))

    visible_asks = _asks(pv["visible"])
    markers = T.concrete_markers(pv["visible"])
    if job == "hook":
        if markers:
            checks.append(core.Check(core.PASS, "window job", f"hook is concrete: {', '.join(markers[:3])}"))
        else:
            checks.append(core.Check(core.WARN, "window job", "hook has no number, name or date in the visible window"))
        try:
            from . import hooks
            hs = hooks.score_hook(first_sentence)
            checks.append(core.Check(core.INFO, "hook score", f"{hs['score']:.0f} {hs['band']} (ig hooks score for detail)"))
        except Exception:
            pass
    else:
        if visible_asks or markers:
            checks.append(core.Check(core.PASS, "window job", "the video carries the hook; the window carries " +
                                     ("the ask" if visible_asks else "context with something concrete")))
        else:
            checks.append(core.Check(core.WARN, "window job", "the reel carries the hook, so the window should carry the ask or the context that makes it worth tapping"))

    tags = T.hashtags(body)
    generic = [t for t in tags if t[1:].lower() in GENERIC_TAGS]
    if len(tags) > tag_cap:
        checks.append(core.Check(core.FAIL, "hashtags", f"{len(tags)} tags. The cap is {tag_cap} per post (data/platform.json)."))
    elif generic:
        checks.append(core.Check(core.WARN, "hashtags", f"generic tags describe nothing: {' '.join(generic)}"))
    else:
        checks.append(core.Check(core.PASS, "hashtags", f"{len(tags)} tag{'s' if len(tags) != 1 else ''}" + (f": {' '.join(tags)}" if tags else ", which is fine")))
    if T.hashtags(pv["visible"]):
        checks.append(core.Check(core.WARN, "tag placement", "hashtags inside the visible window. Move them to the end."))

    if keywords:
        plain = _strip_tags_block(body).lower()
        present, tag_only, missing = [], [], []
        tag_words = {t[1:].lower() for t in tags}
        for kw in keywords:
            k = kw.strip().lower()
            if not k:
                continue
            if re.search(r"(?<!\w)" + re.escape(k).replace("\\ ", r"\s+") + r"(?!\w)", plain):
                present.append(kw)
            elif k.replace(" ", "") in tag_words:
                tag_only.append(kw)
            else:
                missing.append(kw)
        total = len(present) + len(tag_only) + len(missing)
        detail = f"{len(present)}/{total} as phrases"
        if tag_only:
            detail += f"; only as hashtags: {', '.join(tag_only)}"
        if missing:
            detail += f"; missing: {', '.join(missing)}"
        status = core.PASS if len(present) == total else core.WARN if present else core.FAIL
        checks.append(core.Check(status, "search phrases", detail + ". Search reads sentences; write them as a person would type them."))

    asks = _asks(body)
    kinds = sorted({a["ask"] for a in asks})
    if not asks:
        checks.append(core.Check(core.WARN, "the ask", "no ask. Fine for a pure story post; otherwise pick one."))
    elif len(kinds) == 1:
        checks.append(core.Check(core.PASS, "the ask", f"one ask: {kinds[0]}"))
    else:
        checks.append(core.Check(core.FAIL if len(kinds) >= 3 else core.WARN, "the ask",
                                 f"{len(kinds)} different asks ({', '.join(kinds)}). They compete; keep one."))

    for a in asks:
        if a["ask"] == "comment keyword" and a["keyword"]:
            kw = a["keyword"]
            if " " in kw.strip():
                checks.append(core.Check(core.FAIL, "keyword", f"'{kw}' has a space. One word people can type without thinking."))
            elif len(kw) > 12:
                checks.append(core.Check(core.WARN, "keyword", f"'{kw}' is long. Short words get typed correctly; automations match exactly."))
            else:
                checks.append(core.Check(core.PASS, "keyword", f"comment {kw.upper()}. Say it out loud in the video too."))
            break

    links = T.urls(body)
    if links:
        checks.append(core.Check(core.WARN, "links", f"{len(links)} link(s) in the caption. They are not clickable; use the bio, a story link or the DM."))

    mcap = core.fact("caption.max_mentions")
    ments = T.mentions(body)
    if len(ments) > mcap:
        checks.append(core.Check(core.FAIL, "mentions", f"{len(ments)} mentions, cap is {mcap}"))

    emo = T.emoji_list(body)
    density = 100 * len(emo) / max(1, n)
    if density > 4:
        checks.append(core.Check(core.WARN, "emoji", f"{len(emo)} emoji, {density:.1f} per 100 characters. Use them only as punctuation."))

    long_paras = [p for p in re.split(r"\n\s*\n", body) if len(p) > 400 and "\n" not in p.strip()]
    if long_paras:
        checks.append(core.Check(core.WARN, "paragraphs", f"{len(long_paras)} paragraph(s) over 400 characters. Break them; the feed is a narrow column."))

    holes = T.placeholders(body)
    if holes:
        checks.append(core.Check(core.FAIL, "placeholders", f"still to fill: {', '.join(holes)}"))

    slop = polish.find_slop(body)
    tells = [t for t in polish.find_tells(body) if t["tell"] != "hashtag wall"]
    if slop or tells:
        bits = []
        if slop:
            bits.append(f"{len(slop)} stock phrase(s): " + ", ".join(h["term"] for h in slop[:4]))
        if tells:
            bits.append(f"{len(tells)} tell(s): " + ", ".join(sorted({t['tell'] for t in tells})))
        checks.append(core.Check(core.WARN, "polish", "; ".join(bits) + ". Run ig polish clean."))
    else:
        checks.append(core.Check(core.PASS, "polish", "no stock phrases or template shapes"))

    return {"preview": pv, "job": job, "format": fmt, "checks": checks,
            "verdict": core.verdict(checks), "asks": asks, "hashtags": tags}


def lint_alt(alt: str, has_text: bool = False) -> dict:
    checks: list[dict] = []
    a = alt.strip()
    n = len(a)
    if n < 25:
        checks.append(core.Check(core.WARN, "length", f"{n} characters. Too thin to picture. Say who, doing what, where."))
    elif n > 250:
        checks.append(core.Check(core.WARN, "length", f"{n} characters. Screen readers read all of it; put the important part first and trim."))
    else:
        checks.append(core.Check(core.PASS, "length", f"{n} characters"))
    if re.match(r"(?i)^\s*(?:an?\s+)?(?:image|picture|photo|photograph|graphic) (?:of|showing)\b", a):
        checks.append(core.Check(core.WARN, "opener", "screen readers already announce an image. Start with what is in it."))
    if T.hashtags(a) or T.emoji_list(a):
        checks.append(core.Check(core.WARN, "noise", "no hashtags or emoji in alt text. They are read aloud as symbols."))
    if has_text and not re.search(r"[\"'“].+?[\"'”]|\btext\b|\breads\b|\bsays\b", a, re.I):
        checks.append(core.Check(core.WARN, "on-image text", "the image has text on it. Quote it: 'Slide reads \"...\"'."))
    if T.placeholders(a):
        checks.append(core.Check(core.FAIL, "placeholders", ", ".join(T.placeholders(a))))
    if len(checks) == 1 and checks[0]["status"] == core.PASS:
        checks.append(core.Check(core.PASS, "content", "describes the image plainly"))
    return {"checks": checks, "verdict": core.verdict(checks)}


def render(res: dict) -> str:
    pv = res["preview"]
    width = 58
    body = []
    for ln in pv["visible"].split("\n"):
        body += T.wrap(ln, width - 4) or [""]
    footer = "... more" if pv["truncated"] else ""
    out = ["", "  WHAT THE FEED SHOWS" + (f"  ({pv['hidden_chars']} characters behind the tap)" if pv["truncated"] else "")]
    out += ["  " + ln for ln in core.box(body, width, footer).split("\n")]
    out.append("")
    out.append(core.render_checks(res["checks"], 16))
    out.append("")
    out.append(f"  job: {'line one is the hook' if res['job'] == 'hook' else 'the reel carries the hook; the caption carries the ask'}")
    out.append(f"  VERDICT  {res['verdict']}")
    return "\n".join(out)


def cmd_lint(args) -> int:
    raw = core.read_input(args.file, args.text)
    kws = [k for k in (args.keywords or "").split(",") if k.strip()]
    res = lint(raw, kws, args.job, args.format)
    core.emit(res, args.json, render)
    return core.exit_code(res["checks"])


def cmd_alt(args) -> int:
    raw = core.read_input(args.file, args.text)
    res = lint_alt(raw, args.has_text)
    core.emit(res, args.json, lambda r: "ALT TEXT\n" + core.render_checks(r["checks"], 14) + f"\n  VERDICT  {r['verdict']}")
    return core.exit_code(res["checks"])


def register(sub) -> None:
    p = sub.add_parser("caption", help="preview the feed cut and lint a caption or alt text")
    ps = p.add_subparsers(dest="caption_cmd", metavar="<action>")

    lt = ps.add_parser("lint", help="feed preview plus every caption check")
    lt.add_argument("file", nargs="?")
    lt.add_argument("--text")
    lt.add_argument("--keywords", help="comma-separated search phrases the caption should contain")
    lt.add_argument("--job", choices=("auto", "hook", "support"), default="auto",
                    help="hook: line one is the hook. support: the reel already hooked them. auto: by format")
    lt.add_argument("--format", choices=("reel", "carousel", "image"), default="reel")
    lt.add_argument("--json", action="store_true")
    lt.set_defaults(func=cmd_lint)

    al = ps.add_parser("alt", help="lint alt text for a photo or carousel slide")
    al.add_argument("file", nargs="?")
    al.add_argument("--text")
    al.add_argument("--has-text", action="store_true", help="the image has words on it")
    al.add_argument("--json", action="store_true")
    al.set_defaults(func=cmd_alt)
    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
