from __future__ import annotations

import csv
import io
import json
import math
import re

from . import core, hooks, text

ALIASES = {
    "handle": "account", "user": "account", "username": "account", "creator": "account",
    "plays": "views", "view_count": "views",
    "first_line": "hook", "opening": "hook",
    "account_median": "median", "baseline": "median", "median_views": "median",
    "length": "length_s", "seconds": "length_s", "duration": "length_s",
    "follower_count": "followers",
}
OUTLIER, ABOVE = 3.0, 1.5
SIZE_RATIO = 10


def parse_count(v) -> float | None:
    if v is None:
        return None
    s = str(v).strip().lower().replace(",", "").replace(" ", "")
    if not s:
        return None
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([km]?)", s)
    if not m:
        return None
    mult = {"": 1, "k": 1e3, "m": 1e6}[m.group(2)]
    return float(m.group(1)) * mult


def read_rows(raw: str) -> list[dict]:
    first = raw.splitlines()[0] if raw.strip() else ""
    delim = "\t" if "\t" in first else ","
    reader = csv.DictReader(io.StringIO(raw), delimiter=delim)
    rows = []
    for r in reader:
        row = {}
        for k, v in r.items():
            if k is None:
                continue
            key = k.strip().lower().replace(" ", "_")
            row[ALIASES.get(key, key)] = (v or "").strip()
        if row.get("account") or row.get("hook"):
            rows.append(row)
    return rows


def analyse(rows: list[dict], my_followers: float | None = None) -> dict:
    by_acct: dict[str, list[float]] = {}
    for r in rows:
        v = parse_count(r.get("views"))
        if v is not None:
            by_acct.setdefault(r.get("account", "?"), []).append(v)

    ranked, skipped = [], []
    for r in rows:
        views = parse_count(r.get("views"))
        acct = r.get("account", "?")
        base = parse_count(r.get("median"))
        source = "given"
        if not base and len(by_acct.get(acct, [])) >= 3:
            base, source = core.median(by_acct[acct]), "computed"
        if views is None or not base:
            skipped.append({"account": acct, "hook": r.get("hook", ""),
                            "reason": "no views" if views is None else "no baseline (give a median or 3+ rows for the account)"})
            continue
        mult = views / base
        h = r.get("hook", "")
        hs = hooks.score_hook(h) if h else None
        followers = parse_count(r.get("followers"))
        item = {
            "account": acct,
            "followers": followers,
            "views": views,
            "median": base,
            "median_source": source,
            "multiple": round(mult, 2),
            "log2": round(math.log2(mult), 2) if mult > 0 else None,
            "tier": "outlier" if mult >= OUTLIER else "above" if mult >= ABOVE else "normal",
            "hook": h,
            "formula": hs["formula"] if hs else None,
            "hook_score": hs["score"] if hs else None,
            "specificity": hs["checks"]["specificity"] if hs else None,
            "hook_words": text.spoken_words(h) if h else 0,
            "length_s": parse_count(r.get("length_s")),
            "format": r.get("format") or None,
            "url": r.get("url") or None,
            "posted": r.get("posted") or None,
        }
        if my_followers and followers and followers > my_followers * SIZE_RATIO:
            item["format_only"] = True
        ranked.append(item)
    ranked.sort(key=lambda x: -x["multiple"])

    n = len(ranked)
    third = n // 3 if n >= 6 else 0
    top, bottom = (ranked[:third], ranked[-third:]) if third else ([], [])
    comparison = _compare(top, bottom) if third else None
    accounts = sorted({r["account"] for r in ranked})
    return {
        "rows": n,
        "accounts": len(accounts),
        "outliers": sum(1 for r in ranked if r["tier"] == "outlier"),
        "ranked": ranked,
        "skipped": skipped,
        "comparison": comparison,
        "unclassified": [r["hook"] for r in ranked if not r["formula"] and r["hook"]],
        "confidence": confidence(n, len(accounts)),
        "my_followers": my_followers,
        "date": core.today().isoformat(),
    }


def _med(xs):
    xs = [x for x in xs if x is not None]
    return round(core.median(xs), 1) if xs else None


def _compare(top: list[dict], bottom: list[dict]) -> dict:
    def counts(group):
        c: dict[str, int] = {}
        for r in group:
            if r["formula"]:
                c[r["formula"]] = c.get(r["formula"], 0) + 1
        return c

    ct, cb = counts(top), counts(bottom)
    over = sorted(
        ({"formula": f, "top": n, "bottom": cb.get(f, 0)} for f, n in ct.items() if n >= 2 and n > cb.get(f, 0)),
        key=lambda x: (-(x["top"] - x["bottom"]), x["formula"]))
    under = sorted(
        ({"formula": f, "top": ct.get(f, 0), "bottom": n} for f, n in cb.items() if n >= 2 and n > ct.get(f, 0)),
        key=lambda x: (-(x["bottom"] - x["top"]), x["formula"]))

    def fmt(group):
        c: dict[str, int] = {}
        for r in group:
            if r["format"]:
                c[r["format"]] = c.get(r["format"], 0) + 1
        return c

    return {
        "size": len(top),
        "over_indexing": over,
        "under_indexing": under,
        "hook_words": {"top": _med([r["hook_words"] for r in top]), "bottom": _med([r["hook_words"] for r in bottom])},
        "length_s": {"top": _med([r["length_s"] for r in top]), "bottom": _med([r["length_s"] for r in bottom])},
        "specificity": {"top": _med([r["specificity"] for r in top]), "bottom": _med([r["specificity"] for r in bottom])},
        "hook_score": {"top": _med([r["hook_score"] for r in top]), "bottom": _med([r["hook_score"] for r in bottom])},
        "formats": {"top": fmt(top), "bottom": fmt(bottom)},
    }


def confidence(rows: int, accounts: int) -> dict:
    if rows < 20 or accounts < 4:
        level = "low"
        msg = (f"{rows} reels from {accounts} accounts is a sketch. It is too thin to prove anything. Use it to pick what to test, "
               "and collect to 40+ reels across 6+ accounts before calling anything a pattern.")
    elif rows < 50 or accounts < 8:
        level = "medium"
        msg = (f"{rows} reels from {accounts} accounts supports a working hypothesis. A formula that leads by "
               "3 or more in the top third is worth a test week. Smaller gaps are noise.")
    else:
        level = "high"
        msg = (f"{rows} reels from {accounts} accounts is a usable sample for this niche, this season. "
               "Formulas age; rerun in a month.")
    return {"level": level, "statement": msg}


def _fmt_n(x):
    return "-" if x is None else f"{int(x):,}"


def render(res: dict) -> str:
    out = [f"TRENDS  ·  {res['rows']} reels  ·  {res['accounts']} accounts  ·  {res['outliers']} outliers (>= {OUTLIER:.0f}x)",
           core.rule(78)]
    for r in res["ranked"][:25]:
        flag = "  [format only: >10x your size]" if r.get("format_only") else ""
        hs = "-" if r["hook_score"] is None else f"{r['hook_score']:.0f}"
        out.append(f"  {r['multiple']:6.1f}x  hook {hs:>3}  {(r['formula'] or '-'):<12} {r['account']:<16} {_fmt_n(r['views']):>10}{flag}")
        out.append(f"           \"{text.shorten(r['hook'], 64)}\"")
    if len(res["ranked"]) > 25:
        out.append(f"  ... {len(res['ranked']) - 25} more in --json")
    c = res["comparison"]
    if c:
        out.append("")
        out.append(f"TOP THIRD vs BOTTOM THIRD  ({c['size']} reels each)")
        if c["over_indexing"]:
            for o in c["over_indexing"]:
                out.append(f"  + {o['formula']:<14} {o['top']} in the top third, {o['bottom']} in the bottom")
        else:
            out.append("  no formula appears 2+ times more often at the top. No formula signal yet.")
        for u in c["under_indexing"]:
            out.append(f"  - {u['formula']:<14} {u['bottom']} in the bottom third, {u['top']} at the top")
        for key, label in (("hook_words", "hook length, words"), ("length_s", "reel length, s"),
                           ("specificity", "hook specificity"), ("hook_score", "hook panel score")):
            v = c[key]
            if v["top"] is not None or v["bottom"] is not None:
                out.append(f"  {label:<20} top {v['top']}   bottom {v['bottom']}")
    elif res["rows"]:
        out.append("\n  Fewer than 6 ranked reels: no top/bottom comparison.")
    if res["unclassified"]:
        out.append("")
        out.append(f"UNCLASSIFIED ({len(res['unclassified'])})  read these by hand: a repeated shape here is a formula worth adding")
        for h in res["unclassified"][:10]:
            out.append(f"  \"{text.shorten(h, 70)}\"")
    if res["skipped"]:
        out.append("")
        out.append(f"SKIPPED ({len(res['skipped'])})")
        for s in res["skipped"][:6]:
            out.append(f"  {s['account']}: {s['reason']}")
    out.append("")
    out.append(f"CONFIDENCE: {res['confidence']['level'].upper()}. {res['confidence']['statement']}")
    return "\n".join(out)


def to_markdown(res: dict) -> str:
    lines = [f"# Trends, {res['date']}", "",
             f"{res['rows']} reels, {res['accounts']} accounts, {res['outliers']} outliers. "
             f"Confidence: **{res['confidence']['level']}**. {res['confidence']['statement']}", "",
             "| multiple | formula | account | views | hook |", "| ---: | --- | --- | ---: | --- |"]
    for r in res["ranked"]:
        hook = r["hook"].replace("|", "/")
        lines.append(f"| {r['multiple']}x | {r['formula'] or '-'} | {r['account']} | {_fmt_n(r['views'])} | {hook} |")
    c = res["comparison"]
    if c and c["over_indexing"]:
        lines += ["", "## Over-indexing in the top third", ""]
        lines += [f"- `{o['formula']}`: {o['top']} top, {o['bottom']} bottom" for o in c["over_indexing"]]
    if res["unclassified"]:
        lines += ["", "## Unclassified hooks", ""] + [f"- {h}" for h in res["unclassified"]]
    return "\n".join(lines) + "\n"


TEMPLATE = "account,followers,median,views,hook,length_s,format,url\n"


def cmd_rank(args) -> int:
    rows = read_rows(core.read_input(args.file))
    res = analyse(rows, args.my_followers)
    if args.save:
        ws = core.workspace()
        (ws / "trends.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        (ws / "trends.md").write_text(to_markdown(res), encoding="utf-8")
        res["saved"] = [str(ws / "trends.json"), str(ws / "trends.md")]
    core.emit(res, args.json, render)
    if args.save and not args.json:
        print(f"\nsaved: {res['saved'][0]}")
    return 0 if res["rows"] else 1


def cmd_show(args) -> int:
    p = core.workspace() / "trends.json"
    if not p.exists():
        print("no saved trends yet. Run `ig trends rank captured.csv --save`.")
        return 1
    res = json.loads(p.read_text(encoding="utf-8"))
    core.emit(res, args.json, render)
    return 0


def cmd_template(args) -> int:
    print(TEMPLATE, end="")
    return 0


def register(sub) -> None:
    p = sub.add_parser("trends", help="rank captured reels by outlier multiple and name their formulas")
    ts = p.add_subparsers(dest="trends_cmd", metavar="<action>")

    r = ts.add_parser("rank", help="rank a CSV/TSV of captured reels")
    r.add_argument("file", nargs="?", help="CSV or TSV with a header row, or '-'")
    r.add_argument("--my-followers", type=float, help="your follower count, to flag accounts too big to copy cadence from")
    r.add_argument("--save", action="store_true", help="write trends.json and trends.md to the workspace")
    r.add_argument("--json", action="store_true")
    r.set_defaults(func=cmd_rank)

    s = ts.add_parser("show", help="print the last saved trends")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_show)

    t = ts.add_parser("template", help="print an empty capture sheet header")
    t.set_defaults(func=cmd_template)

    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
