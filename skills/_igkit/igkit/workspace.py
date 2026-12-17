from __future__ import annotations

import shutil
import uuid

from . import core
from .text import shorten

FORMATS = ("reel", "carousel", "image", "story", "live")
PILLARS = ("proof", "teach", "opinion", "story", "offer", "community")
METRICS = ("views", "reach", "nonfollower_reach_pct", "hold_3s_pct", "avg_watch_s",
           "likes", "comments", "saves", "sends", "follows", "profile_visits", "length_s")


def log_path():
    return core.workspace() / "log.jsonl"


def load_log() -> list[dict]:
    records: dict[str, dict] = {}
    order: list[str] = []
    for rec in core.read_jsonl(log_path()):
        rid = rec.get("id")
        if rec.get("_update") and rid in records:
            upd = {k: v for k, v in rec.items() if k not in ("_update", "id")}
            metrics = upd.pop("metrics", None)
            records[rid].update(upd)
            if metrics:
                records[rid].setdefault("metrics", {}).update(metrics)
        elif rid:
            records[rid] = dict(rec)
            order.append(rid)
    return [records[r] for r in order]


def cmd_init(args) -> int:
    ws = core.workspace()
    created = []
    for name in ("voice.md",):
        dest = ws / name
        if not dest.exists():
            shutil.copy(core.TEMPLATES / name, dest)
            created.append(name)
    (ws / "overrides").mkdir(exist_ok=True)
    print(f"workspace: {ws}")
    for c in created:
        print(f"  created  {c}")
    if not created:
        print("  already set up. Nothing overwritten.")
    print("\nNext: fill in voice.md, or give Claude three of your own captions or")
    print("transcripts and run `ig voice learn` on them.")
    return 0


def cmd_log_add(args) -> int:
    rec = {
        "id": args.id or uuid.uuid4().hex[:8],
        "date": args.date or core.today().isoformat(),
        "status": args.status,
        "format": args.format,
        "pillar": args.pillar,
        "formula": args.formula,
        "hook": args.hook,
        "topic": args.topic,
        "tags": [t.strip() for t in (args.tags or "").split(",") if t.strip()],
    }
    rec = {k: v for k, v in rec.items() if v not in (None, [], "")}
    core.append_jsonl(log_path(), rec)
    print(f"logged {rec['id']}  {rec.get('date')}  {rec.get('format', '')}  {rec.get('hook', '')}")
    return 0


def cmd_log_update(args) -> int:
    known = {r["id"] for r in load_log()}
    if args.id not in known:
        raise SystemExit(f"error: no post with id {args.id}. `ig log list` shows ids.")
    upd: dict = {"id": args.id, "_update": True}
    if args.status:
        upd["status"] = args.status
    if args.posted_at:
        upd["posted_at"] = args.posted_at
    metrics = {}
    for pair in args.metric or []:
        key, _, val = pair.partition("=")
        if key not in METRICS:
            raise SystemExit(f"error: unknown metric {key!r}. Known: {', '.join(METRICS)}")
        metrics[key] = float(val)
    if metrics:
        upd["metrics"] = metrics
    core.append_jsonl(log_path(), upd)
    print(f"updated {args.id}: " + ", ".join(f"{k}={v}" for k, v in upd.items() if k not in ("id", "_update")))
    return 0


def cmd_log_list(args) -> int:
    recs = load_log()
    if args.since:
        recs = [r for r in recs if r.get("date", "") >= args.since]
    if args.json:
        core.emit(recs, True, str)
        return 0
    if not recs:
        print("log is empty. Skills add to it when you approve a draft.")
        return 0
    rows = []
    for r in recs[-args.limit:]:
        m = r.get("metrics", {})
        rows.append([r["id"], r.get("date", ""), r.get("status", ""), r.get("format", ""),
                     r.get("pillar", ""), r.get("formula", ""),
                     f"{int(m['views']):,}" if "views" in m else "",
                     shorten(r.get("hook", ""), 48)])
    print(core.table(rows, ["id", "date", "status", "format", "pillar", "formula", "views", "hook"], "llllllrl"))
    return 0


def register(sub) -> None:
    p = sub.add_parser("init", help="create the workspace and the voice.md template")
    p.set_defaults(func=cmd_init)

    lg = sub.add_parser("log", help="the post log: what was drafted, posted and how it did")
    lsub = lg.add_subparsers(dest="log_cmd", metavar="<action>")

    a = lsub.add_parser("add", help="record a drafted or posted piece")
    a.add_argument("--id")
    a.add_argument("--date", help="YYYY-MM-DD, default today")
    a.add_argument("--status", default="drafted", choices=("idea", "drafted", "posted"))
    a.add_argument("--format", choices=FORMATS)
    a.add_argument("--pillar", choices=PILLARS)
    a.add_argument("--formula", help="hook formula id from hooks.json")
    a.add_argument("--hook", help="the first line")
    a.add_argument("--topic")
    a.add_argument("--tags", help="comma separated")
    a.set_defaults(func=cmd_log_add)

    u = lsub.add_parser("update", help="mark posted, or add metrics from Insights")
    u.add_argument("id")
    u.add_argument("--status", choices=("idea", "drafted", "posted"))
    u.add_argument("--posted-at", help="YYYY-MM-DDTHH:MM")
    u.add_argument("--metric", action="append", metavar="KEY=VALUE",
                   help=f"repeatable. Keys: {', '.join(METRICS)}")
    u.set_defaults(func=cmd_log_update)

    ls = lsub.add_parser("list", help="show the log")
    ls.add_argument("--since", help="YYYY-MM-DD")
    ls.add_argument("--limit", type=int, default=30)
    ls.add_argument("--json", action="store_true")
    ls.set_defaults(func=cmd_log_list)

    lg.set_defaults(func=lambda a: (lg.print_help(), 2)[1])
