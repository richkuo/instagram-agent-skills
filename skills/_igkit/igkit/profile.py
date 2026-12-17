from __future__ import annotations

import json
import re

from . import core
from . import text as T

TEMPLATE = {
    "name": "",
    "handle": "",
    "category": "",
    "bio": "",
    "links": [],
    "highlights": [],
    "pinned": [],
    "grid": [],
    "keywords": [],
}

_GENERIC_HIGHLIGHTS = {
    "random", "life", "me", "misc", "faves", "favorites", "favourites", "vibes", "stuff",
    "pics", "photos", "moments", "memories", "highlights", "new", "old", "fun", "daily",
    "mood", "etc", "other", "more", "\u2661", "\u2764",
}
_BUYER_HIGHLIGHTS = re.compile(
    r"\b(start here|start|about|results?|reviews?|testimonials?|wins|case stud(?:y|ies)|pricing|prices?|"
    r"rates|faq|questions|how it works|process|work with me|services?|shop|offer|free|book|"
    r"course|coaching|clients?|before ?/? ?after|portfolio|press|menu|hours|location)\b", re.I)
_IDENTITY_WORDS = re.compile(
    r"\b(lover|enthusiast|addict|junkie|dad|mom|mum|mama|papa|wife|husband|wanderer|dreamer|"
    r"believer|nerd|geek|fanatic|aficionado|explorer|creator|entrepreneur|ceo|founder|visionary|"
    r"multi-?passionate|blessed)\b", re.I)
_AUDIENCE = re.compile(r"\b(i help|helping|for (?:busy |new |small |first[- ]time )?\w+|you|your)\b", re.I)
_OUTCOME = re.compile(
    r"\b(get|grow|build|make|stop|start|land|earn|lose|cut|save|fix|find|book|sell|launch|"
    r"double|scale|ship|learn|write|hire|keep|turn|go from)\b", re.I)
_DIRECTION = re.compile(
    r"(\u2193|\U0001f447|\u2b07|below|link|tap|dm\b|message|comment|grab|get (?:the|my|your)|download|book|join|"
    r"free\b|start here|shop|apply)", re.I)
_LINK_HUBS = re.compile(r"(linktr\.ee|beacons\.ai|stan\.store|lnk\.bio|campsite\.bio|bio\.link|linkin\.bio|taplink|hoo\.be)", re.I)
_SEPARATORS = re.compile(r"\s[|/\u2022\u00b7\u2726\u2727\u2728~]\s|\s\|\s?|\s/\s")


def _bio_first_line(bio: str) -> str:
    lines = [ln.strip() for ln in bio.splitlines() if ln.strip()]
    if not lines:
        return ""
    first = lines[0]
    if len(lines) == 1:
        sents = T.sentences(first)
        first = sents[0] if sents else first
    return first


def _is_identity_list(line: str) -> bool:
    parts = [p for p in re.split(r"[|/\u2022\u00b7\u2726\u2727\u2728~]|,\s", line) if p.strip()]
    short_parts = [p for p in parts if len(T.words(p)) <= 3]
    if len(parts) >= 3 and len(short_parts) >= 3:
        return True
    return bool(len(_IDENTITY_WORDS.findall(line)) >= 2)


def _score_name(p: dict, item: dict, limit: int) -> tuple[float, str]:
    name = (p.get("name") or "").strip()
    kws = [k.lower() for k in p.get("keywords") or [] if k.strip()]
    if not name:
        return 0, "name field is empty"
    if len(name) > limit:
        return 0, f"{len(name)} characters; Instagram stops at {limit}"
    decoration = len(T.emoji_list(name))
    low = name.lower()
    if kws:
        if any(k in low for k in kws):
            score, why = item["points"], "contains a target search phrase"
        else:
            kw_words = {w for k in kws for w in re.findall(r"[a-z]+", k) if len(w) > 3}
            hits = [w for w in kw_words if w in low]
            score, why = (item["points"] * 0.5, f"partial keyword match: {', '.join(hits)}") if hits else \
                (3, "no target search phrase in the name field")
    else:
        parts = [x for x in re.split(r"\s*[|\u00b7,\-\u2013:]\s*", name) if x.strip()]
        if len(parts) >= 2 and any(len(T.words(x)) >= 2 or x[:1].islower() for x in parts[1:]):
            score, why = item["points"] - 2, "name plus a descriptor (pass --keywords to check it is the searched phrase)"
        else:
            score, why = 3, "a name alone. Searches for what you do will not find you"
    if decoration:
        score = max(0, score - 2)
        why += f"; {decoration} emoji using characters"
    return score, why


def _score_handle(p: dict, item: dict) -> tuple[float, str]:
    h = (p.get("handle") or "").lstrip("@")
    if not h:
        return 0, "no handle given"
    penalties = []
    if len(h) > 20:
        penalties.append(f"{len(h)} characters long")
    if h.count("_") + h.count(".") > 1:
        penalties.append("more than one . or _")
    if re.search(r"\d{2,}$", h):
        penalties.append("trailing digits")
    if re.search(r"(official|real|the_|__)", h, re.I):
        penalties.append("filler like 'official' or 'real'")
    score = max(0, item["points"] - len(penalties) * 1.5)
    return score, "easy to say and spell" if not penalties else "; ".join(penalties)


def _score_bio_promise(p: dict, item: dict, limit: int) -> tuple[float, str]:
    bio = p.get("bio") or ""
    first = _bio_first_line(bio)
    if not first:
        return 0, "no bio"
    if _is_identity_list(first):
        return 3, f"identity list: \"{T.shorten(first, 50)}\""
    aud, out = bool(_AUDIENCE.search(first)), bool(_OUTCOME.search(first))
    if aud and out:
        return item["points"], "names who it is for and what changes"
    if aud or out:
        return round(item["points"] * 0.6), ("names the audience but not the change" if aud else "names a change but not who for")
    return 4, "line one says neither who this is for nor what changes"


_NAMED = re.compile(r"\b(?:at|with|for|by|from|in|ex-?|featured (?:in|on)|clients?:?|as seen (?:in|on))\s+([A-Z][\w&'.-]+(?:\s[A-Z][\w&'.-]+)*)")


def _score_bio_proof(p: dict, item: dict) -> tuple[float, str]:
    bio = p.get("bio") or ""
    marks = T.numbers(bio) + T.mentions(bio) + [m.group(1) for m in _NAMED.finditer(bio)]
    if marks:
        return item["points"], "proof: " + ", ".join(marks[:3])
    return 2, "nothing checkable: no number, named client or result"


def _score_bio_direction(p: dict, item: dict) -> tuple[float, str]:
    lines = [ln.strip() for ln in (p.get("bio") or "").splitlines() if ln.strip()]
    if not lines:
        return 0, "no bio"
    last = lines[-1]
    if _DIRECTION.search(last):
        return item["points"], f"ends on a direction: \"{T.shorten(last, 40)}\""
    if any(_DIRECTION.search(ln) for ln in lines):
        return round(item["points"] * 0.6), "there is a direction. Move it to the last line"
    return 1, "the bio stops without telling a convinced visitor what to do"


def _score_link(p: dict, item: dict, limit: int) -> tuple[float, str]:
    links = [x for x in p.get("links") or [] if str(x).strip()]
    n = len(links)
    if n > limit:
        return 0, f"{n} links; Instagram allows {limit}"
    if n == 0:
        return 2, "no link. A convinced visitor has nowhere to go"
    hub = any(_LINK_HUBS.search(str(x)) for x in links)
    if n == 1:
        return (5, "one link, but it is a link hub; the visitor still has to choose") if hub else (item["points"], "one link, one door")
    if n == 2:
        return 6, "two links. Fine if they serve different visitors"
    return 3, f"{n} links is a menu. Menus convert worse than a door"


def _score_pinned(p: dict, item: dict, limit: int) -> tuple[float, str]:
    pins = [x for x in p.get("pinned") or [] if str(x).strip()]
    uniq = {str(x).strip().lower() for x in pins}
    if len(pins) > limit:
        return item["points"], f"{len(pins)} listed; only {limit} can be pinned"
    if not pins:
        return 0, "nothing pinned. The top row is whatever went out last"
    score = item["points"] * len(uniq) / limit
    why = f"{len(uniq)} of {limit} pin slots used"
    if len(uniq) < len(pins):
        why += "; duplicates listed"
    return round(score, 1), why + ". Check each pin does a different job"


def _score_highlights(p: dict, item: dict) -> tuple[float, str]:
    hs = [str(x).strip() for x in p.get("highlights") or [] if str(x).strip()]
    if not hs:
        return 0, "no highlights"
    generic = [h for h in hs if h.lower().strip(" .!") in _GENERIC_HIGHLIGHTS or re.fullmatch(r"(19|20)\d\d", h) or not T.words(h)]
    buyer = [h for h in hs if _BUYER_HIGHLIGHTS.search(h)]
    score = 2.0
    score += 2 if 3 <= len(hs) <= 6 else 0
    score += 4 * min(1.0, len(buyer) / 3)
    score -= 4 * len(generic) / len(hs)
    score = max(0.0, min(item["points"], score))
    bits = [f"{len(hs)} highlights"]
    if buyer:
        bits.append(f"buyer-facing: {', '.join(buyer[:4])}")
    if generic:
        bits.append(f"generic: {', '.join(generic[:4])}")
    if not 3 <= len(hs) <= 6:
        bits.append("aim for 3 to 6")
    return round(score, 1), "; ".join(bits)


def _score_grid(p: dict, item: dict) -> tuple[float, str]:
    grid = list(p.get("grid") or [])[:9]
    if not grid:
        return 0, "no grid covers given. List the cover text of the top nine tiles ('' for none)"
    good = sum(1 for g in grid if 1 <= len(T.words(str(g))) <= 6)
    wordy = sum(1 for g in grid if len(T.words(str(g))) > 6)
    share = (good + 0.5 * wordy) / len(grid)
    return round(item["points"] * share, 1), f"{good} of {len(grid)} tiles have short readable cover text" + (f", {wordy} too wordy" if wordy else "")


def hard_limits(p: dict) -> list[dict]:
    checks = []
    for key, fact_key, label in (("name", "profile.name_max_chars", "NAME LENGTH"),
                                 ("handle", "profile.username_max_chars", "HANDLE LENGTH"),
                                 ("bio", "profile.bio_max_chars", "BIO LENGTH")):
        val = (p.get(key) or "").lstrip("@") if key == "handle" else (p.get(key) or "")
        limit = core.fact(fact_key)
        status = core.FAIL if len(val) > limit else core.PASS
        checks.append(core.Check(status, label, f"{len(val)} / {limit} characters"))
    nlinks = len([x for x in p.get("links") or [] if str(x).strip()])
    lmax = core.fact("profile.links_max")
    checks.append(core.Check(core.FAIL if nlinks > lmax else core.PASS, "LINKS", f"{nlinks} / {lmax}"))
    npins = len([x for x in p.get("pinned") or [] if str(x).strip()])
    pmax = core.fact("profile.pinned_max")
    checks.append(core.Check(core.FAIL if npins > pmax else core.PASS, "PINS", f"{npins} / {pmax}"))
    ph = T.placeholders(json.dumps(p))
    if ph:
        checks.append(core.Check(core.FAIL, "PLACEHOLDERS", f"{len(ph)} left to fill: {', '.join(ph[:3])}"))
    return checks


def score(p: dict, review: dict | None = None) -> dict:
    rubric = core.load_data("profile_rubric")
    review = review or {}
    limits = {
        "name_field": core.fact("profile.name_max_chars"),
        "bio_promise": core.fact("profile.bio_max_chars"),
        "link": core.fact("profile.links_max"),
        "pinned": core.fact("profile.pinned_max"),
    }
    scorers = {
        "name_field": lambda it: _score_name(p, it, limits["name_field"]),
        "handle": lambda it: _score_handle(p, it),
        "bio_promise": lambda it: _score_bio_promise(p, it, limits["bio_promise"]),
        "bio_proof": lambda it: _score_bio_proof(p, it),
        "bio_direction": lambda it: _score_bio_direction(p, it),
        "link": lambda it: _score_link(p, it, limits["link"]),
        "pinned": lambda it: _score_pinned(p, it, limits["pinned"]),
        "highlights": lambda it: _score_highlights(p, it),
        "grid_covers": lambda it: _score_grid(p, it),
    }
    items = []
    for it in rubric["items"]:
        row = {"id": it["id"], "label": it["label"], "points": it["points"], "auto": it["auto"]}
        if it["id"] in review:
            row["score"] = max(0.0, min(float(review[it["id"]]), it["points"]))
            row["why"] = "scored on review"
            row["source"] = "review"
        elif it["auto"] and it["id"] in scorers:
            s, why = scorers[it["id"]](it)
            row["score"], row["why"], row["source"] = float(s), why, "auto"
        else:
            row["score"], row["why"], row["source"] = None, it.get("look_for", ""), "needs review"
        row["lost"] = None if row["score"] is None else round(it["points"] - row["score"], 1)
        row["fix"] = it.get("fix") or it.get("look_for", "")
        items.append(row)

    scored = [r for r in items if r["score"] is not None]
    pending = [r for r in items if r["score"] is None]
    total = round(sum(r["score"] for r in scored), 1)
    possible = sum(r["points"] for r in scored)
    fix_order = sorted((r for r in scored if r["lost"] and r["lost"] > 0), key=lambda r: -r["lost"])
    limits_checks = hard_limits(p)
    return {
        "total": total,
        "scored_out_of": possible,
        "complete": not pending,
        "pending": [r["id"] for r in pending],
        "pending_points": sum(r["points"] for r in pending),
        "items": items,
        "fix_order": [r["id"] for r in fix_order],
        "limits": limits_checks,
    }


def parse_review(s: str | None) -> dict:
    out = {}
    for pair in (s or "").split(","):
        if "=" in pair:
            k, v = pair.split("=", 1)
            out[k.strip()] = float(v)
    return out


def render_score(res: dict) -> str:
    head = f"PROFILE SCORE  {res['total']:g}/100" if res["complete"] else \
        f"PROFILE SCORE  {res['total']:g}/{res['scored_out_of']} scored  \u00b7  {res['pending_points']} points need review"
    out = [head, core.rule(72)]
    for r in res["items"]:
        sc = "  ? " if r["score"] is None else f"{r['score']:>4g}"
        out.append(f"  {r['label']:<26} {sc}/{r['points']:<3} {T.shorten(r['why'], 44) if r['score'] is not None else 'needs review'}")
    if res.get("before") is not None:
        out.append(core.rule(72, "-"))
        out.append(f"  before {res['before']:g}  ->  after {res['total']:g}   ({res['total'] - res['before']:+g})")
    out.append(core.rule(72, "-"))
    out.append("  HARD LIMITS")
    out.append(core.render_checks(res["limits"], 14))
    if res["fix_order"]:
        out.append("")
        out.append("  FIX IN THIS ORDER")
        by_id = {r["id"]: r for r in res["items"]}
        for n, fid in enumerate(res["fix_order"][:6], 1):
            r = by_id[fid]
            out.append(f"  {n}. {r['label']} (-{r['lost']:g})  {r['fix']}")
    if res["pending"]:
        out.append("")
        out.append("  NEEDS REVIEW (score these, then rerun with --review id=points,...)")
        by_id = {r["id"]: r for r in res["items"]}
        for pid in res["pending"]:
            out.append(f"  - {pid} ({by_id[pid]['points']}): {by_id[pid]['why']}")
    return "\n".join(out)


def cmd_score(args) -> int:
    prof = core.read_json_input(args.file)
    if args.keywords:
        prof["keywords"] = [k.strip() for k in args.keywords.split(",") if k.strip()]
    review = parse_review(args.review)
    res = score(prof, review)
    if args.before:
        before_prof = core.read_json_input(args.before)
        before_prof.setdefault("keywords", prof.get("keywords", []))
        res["before"] = score(before_prof, review)["total"]
    core.emit(res, args.json, render_score)
    return core.exit_code(res["limits"])


def cmd_template(args) -> int:
    print(json.dumps(TEMPLATE, indent=2))
    return 0


def register(sub) -> None:
    p = sub.add_parser("profile", help="score a profile out of 100 and order the fixes")
    psub = p.add_subparsers(dest="profile_cmd", metavar="<action>")

    sc = psub.add_parser("score", help="score profile.json against the rubric")
    sc.add_argument("file", nargs="?", help="profile.json, '-' for stdin")
    sc.add_argument("--keywords", help="comma-separated phrases you want to be found for")
    sc.add_argument("--review", help="judgement scores, e.g. photo=5,coherence=6,offer_clarity=4")
    sc.add_argument("--before", help="an older profile.json, to show the honest delta")
    sc.add_argument("--json", action="store_true")
    sc.set_defaults(func=cmd_score)

    tp = psub.add_parser("template", help="print an empty profile.json")
    tp.set_defaults(func=cmd_template)

    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
