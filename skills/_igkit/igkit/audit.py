from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re

from . import core
from .text import shorten


ALIASES = {
    "id": ("id", "postid", "mediaid", "reelid"),
    "permalink": ("permalink", "url", "link", "posturl"),
    "date": ("publishtime", "published", "publishdate", "date", "posted", "postedat",
             "timestamp", "createdtime", "created", "time", "datetime"),
    "hook": ("description", "caption", "hook", "title", "text", "firstline"),
    "format": ("posttype", "type", "mediatype", "format", "mediaproducttype"),
    "views": ("views", "plays", "videoviews", "reelplays", "initialplays", "impressions"),
    "reach": ("reach", "accountsreached", "uniqueaccountsreached"),
    "nonfollower_reach_pct": ("nonfollowerreach", "nonfollowers", "reachnonfollowers",
                              "nonfollowerreachpct", "nonfollowerspct", "fromnonfollowers"),
    "hold_3s_pct": ("hold3s", "hold3spct", "3secondhold", "skiprateinverse", "retention3s",
                    "3sretention", "viewers3s", "holdat3s"),
    "avg_watch_s": ("averagewatchtime", "avgwatchtime", "avgwatchtimes", "averagewatchtimeseconds"),
    "likes": ("likes", "like"),
    "comments": ("comments", "comment"),
    "saves": ("saves", "saved", "save"),
    "sends": ("shares", "sends", "share", "send", "sharedbydm"),
    "follows": ("follows", "newfollowers", "followsgained", "followers"),
    "profile_visits": ("profilevisits", "profileactivity", "visits"),
    "length_s": ("duration", "durationsec", "durationseconds", "length", "lengths", "videoduration"),
    "formula": ("formula", "hookformula"),
    "pillar": ("pillar", "contenttype", "category"),
}
_LOOKUP = {alias: field for field, names in ALIASES.items() for alias in names}
NUMERIC = ("views", "reach", "nonfollower_reach_pct", "hold_3s_pct", "avg_watch_s", "likes",
           "comments", "saves", "sends", "follows", "profile_visits", "length_s")

LENGTH_BUCKETS = ((15, "under 15s"), (30, "15-30s"), (60, "30-60s"), (10**9, "over 60s"))
HOUR_BUCKETS = ((5, "late night"), (11, "morning"), (15, "midday"), (18, "afternoon"),
                (22, "evening"), (24, "late night"))
DIMENSIONS = ("formula", "pillar", "format", "length", "hour", "weekday")


def _norm(h: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (h or "").lower())


def parse_number(raw) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    s = str(raw).strip().lower().replace(",", "").replace("%", "")
    if s in ("", "-", "n/a", "na", "--"):
        return None
    mult = 1.0
    if s.endswith("k"):
        mult, s = 1e3, s[:-1]
    elif s.endswith("m") and not s.endswith("ms"):
        mult, s = 1e6, s[:-1]
    elif s.endswith("s"):
        s = s[:-1]
    if ":" in s:
        parts = [p for p in s.split(":") if p]
        try:
            secs = 0.0
            for p in parts:
                secs = secs * 60 + float(p)
            return secs
        except ValueError:
            return None
    try:
        return float(s) * mult
    except ValueError:
        return None


_DATE_FORMATS = ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                 "%Y-%m-%d", "%m/%d/%Y %H:%M", "%m/%d/%Y %I:%M %p", "%m/%d/%Y", "%d/%m/%Y %H:%M",
                 "%b %d, %Y %H:%M", "%b %d, %Y", "%B %d, %Y")


def parse_date(raw) -> dt.datetime | None:
    if not raw:
        return None
    s = str(raw).strip().replace("Z", "")
    s = re.sub(r"[+-]\d{2}:?\d{2}$", "", s) if "T" in s else s
    for fmt in _DATE_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt)
        except ValueError:
            continue
    try:
        return dt.datetime.fromisoformat(s)
    except ValueError:
        return None


def _norm_format(raw: str | None) -> str | None:
    if not raw:
        return None
    r = raw.lower()
    for key, name in (("reel", "reel"), ("video", "reel"), ("clips", "reel"), ("carousel", "carousel"),
                      ("album", "carousel"), ("story", "story"), ("image", "image"), ("photo", "image")):
        if key in r:
            return name
    return r


def rows_from_csv(content: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(content.lstrip("\ufeff")))
    posts = []
    for i, raw in enumerate(reader):
        post: dict = {}
        for header, value in raw.items():
            field = _LOOKUP.get(_norm(header or ""))
            if not field or field in post and post[field] not in (None, ""):
                continue
            post[field] = value
        posts.append(_finish(post, i))
    return posts


def rows_from_log(records: list[dict]) -> list[dict]:
    posts = []
    for i, rec in enumerate(records):
        if not rec.get("metrics"):
            continue
        post = {k: rec.get(k) for k in ("id", "hook", "format", "formula", "pillar")}
        post["date"] = rec.get("posted_at") or rec.get("date")
        post.update(rec["metrics"])
        posts.append(_finish(post, i))
    return posts


def _finish(post: dict, index: int) -> dict:
    for f in NUMERIC:
        post[f] = parse_number(post.get(f))
    post["when"] = parse_date(post.get("date"))
    post["format"] = _norm_format(post.get("format"))
    post["id"] = str(post.get("id") or post.get("permalink") or f"post{index + 1}")
    post["hook"] = " ".join((post.get("hook") or "").split())
    if post.get("views") is None and post.get("reach") is not None:
        post["views"] = post["reach"]
    if post.get("reach") is None and post.get("views") is not None:
        post["reach_estimated"] = True
        post["reach"] = post["views"]
    if not post.get("formula"):
        post["formula"] = _classify(post["hook"])
    return post


def _classify(hook: str) -> str | None:
    if not hook:
        return None
    try:
        from . import hooks
        return hooks.classify(hook.split("\n")[0])
    except Exception:
        return None


def percentile_ranks(values: list[float | None]) -> list[float | None]:
    present = sorted(v for v in values if v is not None)
    if not present:
        return [None] * len(values)
    out = []
    for v in values:
        if v is None:
            out.append(None)
            continue
        below = sum(1 for p in present if p < v)
        equal = sum(1 for p in present if p == v)
        out.append((below + 0.5 * equal) / len(present))
    return out


def cliffs_delta(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    gt = sum(1 for x in a for y in b if x > y)
    lt = sum(1 for x in a for y in b if x < y)
    return (gt - lt) / (len(a) * len(b))


def effect_label(d: float) -> str:
    ad = abs(d)
    return "negligible" if ad < 0.147 else "small" if ad < 0.33 else "medium" if ad < 0.474 else "large"


def per_k(n: float | None, reach: float | None) -> float | None:
    if n is None or not reach:
        return None
    return 1000.0 * n / reach


WEIGHTS = {"multiple": 0.40, "sends_k": 0.30, "saves_k": 0.15, "follows_k": 0.15}


def analyse(posts: list[dict], min_n: int = 8, group_min: int = 3) -> dict:
    posts = [p for p in posts if p.get("views") is not None]
    dated = all(p["when"] for p in posts)
    if dated:
        posts.sort(key=lambda p: p["when"])
    overall = core.median([p["views"] for p in posts]) if posts else 0.0

    for i, p in enumerate(posts):
        prior = [q["views"] for q in posts[max(0, i - 15):i]] if dated else []
        base = core.median(prior) if len(prior) >= 5 else overall
        p["baseline"] = base
        p["baseline_kind"] = "rolling" if len(prior) >= 5 else "overall"
        p["multiple"] = round(p["views"] / base, 2) if base else None
        p["sends_k"] = per_k(p.get("sends"), p.get("reach"))
        p["saves_k"] = per_k(p.get("saves"), p.get("reach"))
        p["follows_k"] = per_k(p.get("follows"), p.get("reach"))
        p["length"] = _bucket(p.get("length_s"), LENGTH_BUCKETS)
        p["hour"] = _bucket(p["when"].hour if p["when"] else None, HOUR_BUCKETS)
        p["weekday"] = p["when"].strftime("%a") if p["when"] else None

    ranks = {k: percentile_ranks([p.get(k) for p in posts]) for k in WEIGHTS}
    for i, p in enumerate(posts):
        num = den = 0.0
        for k, w in WEIGHTS.items():
            r = ranks[k][i]
            if r is not None:
                num += w * r
                den += w
        p["composite"] = round(100 * num / den, 1) if den else None

    _diagnose(posts)
    ranked = sorted(posts, key=lambda p: (p["composite"] or 0), reverse=True)
    groups = _groups(posts, min_n, group_min)
    findings, more, stop, test = _conclude(posts, groups, min_n, group_min)

    return {
        "n": len(posts),
        "enough": len(posts) >= min_n,
        "min_n": min_n,
        "median_views": overall,
        "baseline": "rolling median of the previous 15 posts" if dated else "median of all posts",
        "span": [posts[0]["when"].date().isoformat(), posts[-1]["when"].date().isoformat()]
        if dated and posts else None,
        "posts": [_public(p) for p in ranked],
        "groups": groups,
        "diagnosis_counts": _count(p["diagnosis"] for p in posts),
        "findings": findings,
        "more": more,
        "stop": stop,
        "test": test,
    }


def _bucket(v, buckets):
    if v is None:
        return None
    for limit, name in buckets:
        if v < limit:
            return name
    return buckets[-1][1]


def _diagnose(posts: list[dict]) -> None:
    def med(key):
        vals = [p[key] for p in posts if p.get(key) is not None]
        return core.median(vals) if vals else None

    m_hold = med("hold_3s_pct")
    m_follow = med("follows_k")
    for p in posts:
        vals = [v for v in (p.get("sends_k"), p.get("saves_k")) if v is not None]
        p["_value"] = sum(vals) if vals else None
    m_value = med("_value")

    for p in posts:
        reasons = []
        mult = p.get("multiple") or 0
        hold = p.get("hold_3s_pct")
        nonf = p.get("nonfollower_reach_pct")
        if p["composite"] is not None and p["composite"] >= 75:
            diag = "WORKING"
            reasons.append("top quarter on the composite")
        elif hold is not None and m_hold and (hold < 0.8 * m_hold or hold < 40):
            diag = "HOOK"
            reasons.append(f"hold at 3s {hold:.0f}% vs your median {m_hold:.0f}%")
        elif hold is None and mult < 0.7 and (nonf is None or nonf < 30):
            diag = "HOOK"
            reasons.append(f"{mult:.1f}x your baseline and it never left your followers")
        elif mult >= 1.5 and m_follow and p.get("follows_k") is not None and p["follows_k"] <= 0.5 * m_follow:
            diag = "PROFILE"
            reasons.append(f"{mult:.1f}x reach but {p['follows_k']:.1f} follows per 1k reach vs {m_follow:.1f} typical")
        elif mult >= 1.0 and m_value and p["_value"] is not None and p["_value"] <= 0.5 * m_value:
            diag = "PAYOFF"
            reasons.append(f"watched ({mult:.1f}x) but {p['_value']:.1f} sends+saves per 1k vs {m_value:.1f} typical")
        else:
            diag = "NORMAL"
        p["diagnosis"] = diag
        p["why"] = "; ".join(reasons)


def _count(items) -> dict:
    out: dict = {}
    for it in items:
        out[it] = out.get(it, 0) + 1
    return out


def _groups(posts, min_n, group_min) -> list[dict]:
    out = []
    for dim in DIMENSIONS:
        values = {p.get(dim) for p in posts if p.get(dim)}
        if len(values) < 2:
            continue
        for v in sorted(values):
            inside = [p["multiple"] for p in posts if p.get(dim) == v and p.get("multiple") is not None]
            rest = [p["multiple"] for p in posts if p.get(dim) != v and p.get(dim) and p.get("multiple") is not None]
            d = cliffs_delta(inside, rest)
            thin = len(inside) < group_min or len(rest) < group_min or len(posts) < min_n
            out.append({
                "dimension": dim,
                "value": v,
                "n": len(inside),
                "n_rest": len(rest),
                "median_multiple": round(core.median(inside), 2) if inside else None,
                "median_multiple_rest": round(core.median(rest), 2) if rest else None,
                "cliffs_delta": round(d, 2),
                "effect": effect_label(d),
                "confidence": "too few posts" if thin else effect_label(d),
            })
    return out


def _conclude(posts, groups, min_n, group_min):
    findings, more, stop, test = [], [], [], []
    solid = [g for g in groups if g["confidence"] != "too few posts" and abs(g["cliffs_delta"]) >= 0.33]
    solid.sort(key=lambda g: (DIMENSIONS.index(g["dimension"]), -abs(g["cliffs_delta"])))
    for g in solid:
        direction = "beats" if g["cliffs_delta"] > 0 else "trails"
        findings.append({
            "claim": f"{g['dimension']} = {g['value']} {direction} the rest",
            "evidence": (f"median {g['median_multiple']}x vs {g['median_multiple_rest']}x, "
                         f"n={g['n']} vs {g['n_rest']}, Cliff's d={g['cliffs_delta']:+.2f} ({g['effect']})"),
            "dimension": g["dimension"],
            "value": g["value"],
        })
        (more if g["cliffs_delta"] > 0 else stop).append({"dimension": g["dimension"], "value": g["value"],
                                                          "evidence": findings[-1]["evidence"]})
    for g in groups:
        if g["n"] < group_min and g["median_multiple"] and g["median_multiple"] >= 1.5:
            test.append({"dimension": g["dimension"], "value": g["value"],
                         "evidence": f"{g['n']} post(s) at median {g['median_multiple']}x. Promising, unproven."})

    counts = _count(p["diagnosis"] for p in posts)
    n = len(posts) or 1
    holds = [p for p in posts if p.get("hold_3s_pct") is not None]
    if len(holds) >= 6:
        top = sorted(holds, key=lambda p: p["composite"] or 0, reverse=True)
        k = max(2, len(top) // 3)
        hi = core.median([p["hold_3s_pct"] for p in top[:k]])
        lo = core.median([p["hold_3s_pct"] for p in top[-k:]])
        if hi - lo >= 15:
            findings.insert(0, {"claim": "the first three seconds separate your best from your worst",
                                "evidence": f"hold at 3s: top third {hi:.0f}%, bottom third {lo:.0f}% (n={k} each)",
                                "dimension": "hook", "value": None})
    if counts.get("PROFILE", 0) / n >= 0.2:
        findings.append({"claim": "reach is converting badly into follows",
                         "evidence": f"{counts['PROFILE']} of {n} posts travelled and did not convert. Fix the profile before the hooks (ig-profile).",
                         "dimension": "profile", "value": None})
    if counts.get("PAYOFF", 0) / n >= 0.2:
        findings.append({"claim": "people watch and do not act",
                         "evidence": f"{counts['PAYOFF']} of {n} posts got watched with few sends or saves. The payoff or the ask is weak.",
                         "dimension": "payoff", "value": None})
    if len(posts) < min_n:
        findings.insert(0, {"claim": "not enough posts for patterns",
                            "evidence": f"{len(posts)} posts, need {min_n}. Per-post diagnosis below is still useful; group findings are not.",
                            "dimension": "sample", "value": None})
    return findings, more, stop, test


def _public(p: dict) -> dict:
    keep = ("id", "date", "hook", "format", "formula", "pillar", "views", "reach", "multiple", "baseline",
            "baseline_kind", "sends_k", "saves_k", "follows_k", "hold_3s_pct", "nonfollower_reach_pct",
            "length_s", "composite", "diagnosis", "why", "permalink")
    out = {k: p.get(k) for k in keep}
    for k in ("sends_k", "saves_k", "follows_k"):
        if out[k] is not None:
            out[k] = round(out[k], 2)
    if p.get("when"):
        out["date"] = p["when"].isoformat(timespec="minutes")
    return out


def _fmt(v, spec="{:.1f}", none="-"):
    return none if v is None else spec.format(v)


def render(r: dict) -> str:
    out = [f"AUDIT  ·  {r['n']} posts" + (f"  ·  {r['span'][0]} to {r['span'][1]}" if r["span"] else "")
           + f"  ·  median views {r['median_views']:,.0f}",
           f"baseline: {r['baseline']}", core.rule(78)]
    posts = r["posts"]
    k = min(5, max(1, len(posts) // 2))

    def row(p):
        return [_fmt(p["multiple"], "{:.1f}x"), _fmt(p["composite"], "{:.0f}"), p["diagnosis"],
                f"{p['views']:,.0f}", _fmt(p["sends_k"]), _fmt(p["saves_k"]), _fmt(p["follows_k"]),
                _fmt(p["hold_3s_pct"], "{:.0f}%"), p["formula"] or "-", shorten(p["hook"] or p["id"], 34)]

    hdr = ["mult", "score", "diag", "views", "send/k", "save/k", "fol/k", "hold3", "formula", "hook"]
    out += ["TOP", core.table([row(p) for p in posts[:k]], hdr, "rrlrrrrrll"), ""]
    if len(posts) > k:
        out += ["BOTTOM", core.table([row(p) for p in posts[-k:]], hdr, "rrlrrrrrll"), ""]
    dc = r["diagnosis_counts"]
    out.append("DIAGNOSIS  " + "  ".join(f"{k}:{dc[k]}" for k in ("WORKING", "HOOK", "PROFILE", "PAYOFF", "NORMAL") if k in dc))
    for p in posts:
        if p["diagnosis"] in ("HOOK", "PROFILE", "PAYOFF") and p["why"]:
            out.append(f"  {p['diagnosis']:<8} {shorten(p['hook'] or p['id'], 40):<40}  {p['why']}")
    out += ["", "WHAT THE DATA SAYS"]
    if not r["findings"]:
        out.append("  Nothing separates cleanly. That is a finding: no pattern here is worth chasing yet.")
    for i, f in enumerate(r["findings"], 1):
        out.append(f"  {i}. {f['claim']}")
        out.append(f"     {f['evidence']}")
    for label, key in (("MORE", "more"), ("STOP", "stop"), ("TEST", "test")):
        items = r[key]
        out.append(f"\n{label}  " + ("; ".join(f"{i['dimension']}={i['value']}" for i in items) if items else "-"))
    return "\n".join(out)


def cmd_audit(args) -> int:
    if args.log or not args.file:
        from .workspace import load_log
        posts = rows_from_log(load_log())
        source = "log"
    else:
        posts = rows_from_csv(core.read_input(args.file))
        source = args.file
    if not posts:
        raise SystemExit("error: no posts with metrics. Give an Insights CSV, or add metrics with `ig log update`.")
    result = analyse(posts, min_n=args.min_n)
    result["source"] = source
    if args.save:
        path = core.workspace() / "audit.json"
        saved = {k: result[k] for k in ("n", "enough", "median_views", "findings", "more", "stop", "test",
                                         "diagnosis_counts", "span", "source")}
        saved["generated"] = core.today().isoformat()
        path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
        result["saved"] = str(path)
    core.emit(result, args.json, lambda r: render(r) + (f"\n\nsaved {r['saved']}" if r.get("saved") else ""))
    return 0


def register(sub) -> None:
    p = sub.add_parser("audit", help="post-mortem: rank past posts against your own baseline and find what separates them")
    p.add_argument("file", nargs="?", help="Insights CSV export. Omit, or pass --log, to use the workspace log")
    p.add_argument("--log", action="store_true", help="read metrics from log.jsonl")
    p.add_argument("--min-n", type=int, default=8, help="posts needed before group findings are reported (default 8)")
    p.add_argument("--save", action="store_true", help="write audit.json to the workspace for ig plan")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_audit)
