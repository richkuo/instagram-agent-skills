from __future__ import annotations

import csv
import io
import re
from functools import lru_cache

from . import core
from . import text as T

STOPWORDS = set("""
a an the and or but if then so to of in on at for with from by as is are was were be been
am do does did doing have has had i me my we our you your he she they them it its this that
these those there here what which who whom how why when where can could should would will
just really very too also not no yes any some all more most much many about into over than
get got go going make made like one dont im ive youre whats thats its isnt cant wont
""".split())

_HANDLE = re.compile(r"^@?([A-Za-z0-9_][A-Za-z0-9_.]{0,29})$")
_INLINE_LIKES = re.compile(r"\s*(?:[·|,-]\s*)?\(?(\d[\d,]*)\s+likes?\)?\s*$", re.I)
_AGE = re.compile(r"^(\d+)\s*(s|m|h|d|w|y)$", re.I)
_AGE_MIN = {"s": 1 / 60, "m": 1, "h": 60, "d": 1440, "w": 10080, "y": 525600}


@lru_cache(maxsize=None)
def _rules() -> dict:
    data = core.load_data("reply_rules")
    compiled = {b: [re.compile(p, re.I) for p in pats] for b, pats in data["rules"].items()}
    noise = [re.compile(p, re.I) for p in data["noise_lines"]]
    lint = {k: re.compile(v, re.I) for k, v in data["lint"].items()}
    return {"data": data, "rules": compiled, "noise": noise, "lint": lint}


def _reset_cache() -> None:
    _rules.cache_clear()


def _is_noise(line: str) -> bool:
    return any(p.match(line.strip()) for p in _rules()["noise"])


def _looks_like_handle(tok: str) -> bool:
    if tok.startswith("@"):
        return bool(_HANDLE.match(tok))
    return bool(_HANDLE.match(tok)) and bool(re.search(r"[_.\d]", tok)) and not re.fullmatch(r"[\d.,]+", tok)


def _split_handle(line: str) -> tuple[str, str]:
    m = re.match(r"^@?([A-Za-z0-9_][A-Za-z0-9_.]{0,29})\s*:\s+(.+)$", line)
    if m and " " not in m.group(1):
        return m.group(1), m.group(2).strip()
    first, _, rest = line.partition(" ")
    if rest and _looks_like_handle(first):
        return first.lstrip("@"), rest.strip()
    return "", line.strip()


def parse_comments(raw: str) -> list[dict]:
    head = raw.lstrip().splitlines()[0].lower() if raw.strip() else ""
    if "," in head and ("text" in head or "comment" in head):
        return _parse_csv(raw)
    out: list[dict] = []
    pending_handle = ""
    pending_age = None
    for ln in raw.splitlines():
        line = ln.strip()
        if not line:
            pending_handle, pending_age = "", None
            continue
        age = _AGE.match(line)
        likes_only = re.fullmatch(r"(\d[\d,]*)\s+likes?", line, re.I)
        if likes_only and out:
            out[-1]["likes"] = int(likes_only.group(1).replace(",", ""))
            continue
        if age:
            minutes = int(age.group(1)) * _AGE_MIN[age.group(2).lower()]
            if pending_handle:
                pending_age = minutes
            elif out and out[-1]["age_min"] is None:
                out[-1]["age_min"] = minutes
            continue
        if _is_noise(line):
            continue
        if " " not in line and _HANDLE.match(line) and (line.startswith("@") or _looks_like_handle(line)):
            pending_handle = line.lstrip("@")
            continue
        likes = 0
        m = _INLINE_LIKES.search(line)
        if m and m.start() > 0:
            likes = int(m.group(1).replace(",", ""))
            line = line[: m.start()].rstrip()
        handle, body = _split_handle(line)
        if not handle and pending_handle:
            handle = pending_handle
        if body:
            out.append({"handle": handle, "text": body, "likes": likes, "age_min": pending_age})
        pending_handle, pending_age = "", None
    return out


def _parse_csv(raw: str) -> list[dict]:
    out = []
    for row in csv.DictReader(io.StringIO(raw.strip())):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        body = row.get("text") or row.get("comment") or ""
        if not body:
            continue
        likes = row.get("likes") or "0"
        age = None
        t = row.get("time") or row.get("age") or ""
        m = _AGE.match(t)
        if m:
            age = int(m.group(1)) * _AGE_MIN[m.group(2).lower()]
        elif re.fullmatch(r"\d+(?:\.\d+)?", t):
            age = float(t)
        out.append({
            "handle": (row.get("handle") or row.get("username") or row.get("user") or "").lstrip("@"),
            "text": body,
            "likes": int(re.sub(r"[^\d]", "", likes) or 0),
            "age_min": age,
        })
    return out


def content_tokens(s: str) -> set[str]:
    toks = re.findall(r"[a-z0-9']+", s.lower())
    return {t.replace("'", "") for t in toks if len(t) > 2 and t.replace("'", "") not in STOPWORDS}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def overlap(a: set[str], b: set[str]) -> float:
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


def classify(body: str, keyword: str | None = None, offer: str | None = None) -> tuple[str, str]:
    r = _rules()
    stripped = T.strip_emoji(body).strip()
    words = T.words(stripped)

    if keyword and re.search(r"(?<![\w])" + re.escape(keyword) + r"(?![\w])", body, re.I):
        return "KEYWORD", f'contains the keyword "{keyword}"'
    if not words or re.fullmatch(r"[\W_]*", stripped):
        return "PRAISE", "emoji or punctuation only"

    if offer:
        offer_toks = content_tokens(offer)
        hit = offer_toks & content_tokens(body)
        if hit and ("?" in body or re.search(r"\b(?:need|want|looking|help|price|cost|offer)\b", body, re.I)):
            return "LEAD", f"asks about what you sell ({', '.join(sorted(hit))})"

    for bucket in r["data"]["order"]:
        for pat in r["rules"].get(bucket, []):
            m = pat.search(body)
            if m:
                hit = m.group(0).strip()
                if hit in ("?", ""):
                    return bucket, "asks a question"
                return bucket, f'matched "{T.shorten(hit, 30)}"'
    return "OTHER", "no rule matched"


def triage(raw: str, keyword: str | None = None, offer: str | None = None,
           post: str | None = None) -> dict:
    data = _rules()["data"]
    buckets = data["buckets"]
    vr = data["video_reply"]
    comments = parse_comments(raw)
    post_toks = content_tokens(post) if post else set()

    seen: dict[tuple[str, str], int] = {}
    per_handle: dict[str, int] = {}
    for i, c in enumerate(comments):
        bucket, reason = classify(c["text"], keyword, offer)
        meta = buckets[bucket]
        c.update(n=i + 1, bucket=bucket, reason=reason, priority=meta["priority"],
                 action=meta["action"], reply_words=meta["reply_words"],
                 duplicate_of=None, cluster=None, video_reply=False)
        key = (c["handle"].lower(), " ".join(c["text"].lower().split()))
        if key in seen:
            c["duplicate_of"] = seen[key]
        else:
            seen[key] = c["n"]
        if c["handle"]:
            per_handle[c["handle"].lower()] = per_handle.get(c["handle"].lower(), 0) + 1
        if post_toks and bucket in ("QUESTION", "LEAD"):
            shared = content_tokens(c["text"]) & post_toks
            c["answered_in_post"] = len(shared) >= 2 and jaccard(content_tokens(c["text"]), post_toks) > 0.08
        else:
            c["answered_in_post"] = False

    clusters: list[dict] = []
    for c in comments:
        if c["bucket"] not in ("QUESTION", "LEAD") or c["duplicate_of"]:
            continue
        toks = content_tokens(c["text"])
        best = None
        for cl in clusters:
            sim = max(overlap(toks, content_tokens(comments[m - 1]["text"])) for m in cl["members"])
            if sim >= vr["overlap"] and (best is None or sim > best[0]):
                best = (sim, cl)
        if best:
            best[1]["members"].append(c["n"])
        else:
            clusters.append({"id": len(clusters) + 1, "members": [c["n"]]})
    video = []
    for cl in clusters:
        members = [comments[m - 1] for m in cl["members"]]
        handles = {m["handle"].lower() or f"#{m['n']}" for m in members}
        likes = sum(m["likes"] for m in members)
        for m in members:
            m["cluster"] = cl["id"]
        if len(handles) >= vr["min_cluster"] or likes >= vr["min_likes"]:
            why = []
            if len(handles) >= vr["min_cluster"]:
                why.append(f"{len(handles)} people asked")
            if likes >= vr["min_likes"]:
                why.append(f"{likes} likes")
            top = max(members, key=lambda m: (m["likes"], -m["n"]))
            for m in members:
                m["video_reply"] = True
            video.append({"cluster": cl["id"], "question": top["text"], "handle": top["handle"],
                          "asked_by": len(handles), "likes": likes, "why": ", ".join(why),
                          "comments": cl["members"]})
    video.sort(key=lambda v: (-v["asked_by"], -v["likes"]))

    counts = {b: 0 for b in sorted(buckets, key=lambda b: buckets[b]["priority"])}
    for c in comments:
        counts[c["bucket"]] += 1
    counts = {b: n for b, n in counts.items() if n}

    plan = []
    for b in counts:
        items = [c["n"] for c in comments if c["bucket"] == b and not c["duplicate_of"]]
        items.sort(key=lambda n: (-comments[n - 1]["likes"], n))
        plan.append({"bucket": b, "count": counts[b], "action": buckets[b]["action"],
                     "reply_words": buckets[b]["reply_words"], "comments": items})

    aged = [c for c in comments if c["age_min"] is not None]
    if aged:
        fresh = [c for c in aged if c["age_min"] <= 60 and c["bucket"] not in ("SPAM", "HOSTILE")]
        first_hour = (f"{len(fresh)} worth answering are under an hour old. Answer those first, "
                      "in bucket order: early replies keep the thread active while the post is still being tested."
                      if fresh else "Nothing is under an hour old. Work in bucket order and stop when value stops.")
    else:
        first_hour = ("No timestamps given. If the post is under an hour old, clear KEYWORD, LEAD and "
                      "QUESTION now and leave PRAISE for later.")

    repeat = sorted(h for h, n in per_handle.items() if n > 2)
    skip = counts.get("SPAM", 0) + counts.get("HOSTILE", 0)
    return {
        "total": len(comments),
        "counts": counts,
        "plan": plan,
        "video_replies": video,
        "duplicates": [c["n"] for c in comments if c["duplicate_of"]],
        "repeat_commenters": repeat,
        "first_hour": first_hour,
        "skip": skip,
        "comments": comments,
    }


def render_triage(r: dict) -> str:
    if not r["total"]:
        return "No comments found. Paste them one per line, '@handle: text' or as CSV."
    head = "  ".join(f"{n} {b}" for b, n in r["counts"].items())
    out = [f"REPLY TRIAGE  ·  {r['total']} comments", core.rule(76), head, ""]
    by_n = {c["n"]: c for c in r["comments"]}
    for step, p in enumerate(r["plan"], 1):
        lo, hi = p["reply_words"]
        length = "no reply" if hi == 0 else f"{lo}-{hi} words"
        out.append(f"{step}. {p['bucket']} ({p['count']})  reply: {length}")
        out.append(f"   {p['action']}")
        show = p["comments"][:6] if p["bucket"] not in ("PRAISE", "TAG_A_FRIEND", "SPAM", "HOSTILE") else p["comments"][:3]
        for n in show:
            c = by_n[n]
            who = "@" + c["handle"] if c["handle"] else f"#{n}"
            flags = []
            if c["likes"]:
                flags.append(f"{c['likes']} likes")
            if c["video_reply"]:
                flags.append("VIDEO REPLY")
            if c.get("answered_in_post"):
                flags.append("already covered in post")
            tail = f"  [{', '.join(flags)}]" if flags else ""
            out.append(f"   {who:<18} {T.shorten(c['text'], 50)}{tail}")
            out.append(f"   {'':<18} why: {c['reason']}")
        if len(p["comments"]) > len(show):
            out.append(f"   ... {len(p['comments']) - len(show)} more")
        out.append("")
    if r["video_replies"]:
        out.append("ANSWER WITH A VIDEO REPLY")
        for v in r["video_replies"]:
            out.append(f"  \"{T.shorten(v['question'], 60)}\"  ({v['why']})")
        out.append("  Reply with a Reel to the most-liked version. The asker is notified and the")
        out.append("  hook is already written for you. Hand it to ig-reel.")
        out.append("")
    if r["duplicates"]:
        out.append(f"DUPLICATES  comments {', '.join(map(str, r['duplicates']))}: answer once.")
    if r["repeat_commenters"]:
        out.append("REGULARS  " + ", ".join("@" + h for h in r["repeat_commenters"]) +
                   ": three or more comments. Worth a warm DM later (ig-dm, kind warm).")
    out.append(f"FIRST HOUR  {r['first_hour']}")
    if r["skip"]:
        out.append(f"SKIP  {r['skip']} spam or hostile. No reply. Hide or restrict if abusive.")
    return "\n".join(out)


def parse_drafts(raw: str) -> list[dict]:
    if not re.search(r"^\s*>", raw, re.M):
        return [{"original": None, "reply": p.strip()} for p in re.split(r"\n\s*\n", raw) if p.strip()]
    items: list[dict] = []
    cur: dict | None = None
    for ln in raw.splitlines():
        if ln.strip().startswith(">"):
            body = ln.strip()[1:].strip()
            if cur and not cur["reply"]:
                cur["original"] = (cur["original"] + " " + body).strip()
            else:
                cur = {"original": body, "reply": ""}
                items.append(cur)
        elif ln.strip():
            if cur is None:
                cur = {"original": None, "reply": ""}
                items.append(cur)
            cur["reply"] = (cur["reply"] + "\n" + ln.strip()).strip()
    for it in items:
        if it["original"]:
            _, it["original"] = _split_handle(it["original"])
    return [i for i in items if i["reply"]]


def _slop(text: str) -> list[dict]:
    try:
        from . import polish
        return list(polish.find_slop(text))
    except Exception:
        return []


def lint_reply(reply: str, original: str | None = None, keyword: str | None = None) -> list[dict]:
    lint = _rules()["lint"]
    checks: list[dict] = []
    rw = len(T.words(reply))
    bucket = classify(original, keyword)[0] if original else None

    ph = T.placeholders(reply)
    if ph:
        checks.append(core.Check(core.FAIL, "PLACEHOLDER", f"fill in {', '.join(ph)} before posting"))

    if bucket in ("SPAM", "HOSTILE"):
        checks.append(core.Check(core.WARN, "DO NOT REPLY", f"the comment reads as {bucket.lower()}. A reply gives it reach."))

    if original:
        ow = len(T.words(original))
        if rw > max(4 * ow, ow + 30):
            checks.append(core.Check(core.WARN, "LENGTH", f"{rw} words answering {ow}. Match their energy."))
        elif "?" in original and rw < 6:
            checks.append(core.Check(core.WARN, "LENGTH", f"they asked a question and got {rw} words. Answer it."))
        else:
            checks.append(core.Check(core.PASS, "LENGTH", f"{rw} words for a {ow}-word comment"))
    elif rw > 70:
        checks.append(core.Check(core.WARN, "LENGTH", f"{rw} words. Comment replies get collapsed past a few lines."))

    if lint["pitch"].search(reply):
        hit = lint["pitch"].search(reply).group(0)
        checks.append(core.Check(core.FAIL, "PITCH", f'"{hit}" in a public reply. Answer, then offer help once, plainly.'))

    dm = lint["dm_push"].search(reply)
    if dm:
        rest = len(T.words(lint["dm_push"].sub("", reply)))
        asked = bool(original and ("?" in original or bucket in ("QUESTION", "LEAD")))
        if asked and rest < 10:
            checks.append(core.Check(core.FAIL, "DM PUSH", "sends them to DMs without answering. Answer in public; the next reader needs it too."))
        else:
            checks.append(core.Check(core.WARN, "DM PUSH", f'"{dm.group(0)}". Fine after a real answer, never instead of one.'))

    d = lint["defensive"].search(reply)
    if d:
        status = core.FAIL if bucket == "PUSHBACK" else core.WARN
        checks.append(core.Check(status, "DEFENSIVE", f'"{d.group(0).strip(" ,")}" reads as a fight. Concede the true part first.'))

    if reply.count("!") > 1:
        checks.append(core.Check(core.WARN, "EXCLAMATIONS", f"{reply.count('!')} exclamation marks. One, at most."))

    if lint["generic_thanks"].match(reply.strip()):
        checks.append(core.Check(core.WARN, "GENERIC", "a thank-you that fits under any comment. Name what they said, or just like it."))

    slop = _slop(reply)
    if slop:
        checks.append(core.Check(core.WARN, "SLOP", ", ".join(s.get("term", "?") for s in slop[:4])))

    if not any(c["status"] in (core.FAIL, core.WARN) for c in checks):
        checks.append(core.Check(core.PASS, "TONE", "no pitch, no DM push, no defensiveness"))
    return checks


def lint(raw: str, keyword: str | None = None) -> dict:
    items = parse_drafts(raw)
    seen: dict[str, int] = {}
    results = []
    for i, it in enumerate(items, 1):
        checks = lint_reply(it["reply"], it["original"], keyword)
        norm = " ".join(it["reply"].lower().split())
        if norm in seen:
            checks.append(core.Check(core.WARN, "COPY-PASTE", f"identical to reply {seen[norm]}. Vary it; repeats look automated."))
        else:
            seen[norm] = i
        results.append({"n": i, "original": it["original"], "reply": it["reply"],
                        "verdict": core.verdict(checks), "checks": checks})
    all_checks = [c for r in results for c in r["checks"]]
    return {"replies": results, "verdict": core.verdict(all_checks) if results else "EMPTY",
            "fails": sum(c["status"] == core.FAIL for c in all_checks)}


def render_lint(r: dict) -> str:
    if not r["replies"]:
        return "No replies found. Use '> their comment' then your reply, blank line between pairs."
    out = [f"REPLY LINT  ·  {len(r['replies'])} replies  ·  {r['verdict']}", core.rule(72)]
    for it in r["replies"]:
        out.append("")
        if it["original"]:
            out.append(f"  > {T.shorten(it['original'], 64)}")
        out.append(f"  {T.shorten(it['reply'], 66)}")
        out.append(core.render_checks(it["checks"], width=14))
    return "\n".join(out)


def cmd_triage(args) -> int:
    raw = core.read_input(args.file, args.text)
    post = core.read_input(args.post) if args.post else None
    r = triage(raw, args.keyword, args.offer, post)
    core.emit(r, args.json, render_triage)
    return 0


def cmd_lint(args) -> int:
    r = lint(core.read_input(args.file, args.text), args.keyword)
    core.emit(r, args.json, render_lint)
    return 1 if r["fails"] else 0


def register(sub) -> None:
    p = sub.add_parser("replies", help="triage comments on your own post and lint your replies")
    s = p.add_subparsers(dest="replies_cmd", metavar="<action>")

    t = s.add_parser("triage", help="sort comments into buckets and order the work")
    t.add_argument("file", nargs="?", help="pasted comments or CSV (handle,text,likes,time); '-' for stdin")
    t.add_argument("--text")
    t.add_argument("--keyword", help="the comment-to-DM keyword the post asked for")
    t.add_argument("--offer", help="what you sell, so buying questions are spotted")
    t.add_argument("--post", help="file with the post's caption or script, to spot questions it already answers")
    t.add_argument("--json", action="store_true")
    t.set_defaults(func=cmd_triage)

    li = s.add_parser("lint", help="check drafted replies before posting them")
    li.add_argument("file", nargs="?", help="'> their comment' then your reply, blank line between pairs")
    li.add_argument("--text")
    li.add_argument("--keyword")
    li.add_argument("--json", action="store_true")
    li.set_defaults(func=cmd_lint)

    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
