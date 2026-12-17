from __future__ import annotations

import datetime as dt
import json
import sys

from . import core


def run_checks() -> list[dict]:
    checks: list[dict] = []
    v = sys.version_info
    checks.append(core.Check(core.PASS if v >= (3, 9) else core.FAIL, "python",
                             f"{v.major}.{v.minor}.{v.micro}" + ("" if v >= (3, 9) else ", need 3.9+")))

    for f in sorted(core.DATA.glob("*.json")):
        try:
            json.loads(f.read_text(encoding="utf-8"))
            checks.append(core.Check(core.PASS, f"data/{f.name}", "parses"))
        except ValueError as exc:
            checks.append(core.Check(core.FAIL, f"data/{f.name}", f"broken JSON: {exc}"))

    plat = core.load_data("platform")
    reviewed = dt.date.fromisoformat(plat["last_reviewed"])
    age = (core.today() - reviewed).days
    limit = plat.get("review_every_days", 90)
    checks.append(core.Check(
        core.PASS if age <= limit else core.WARN, "platform facts",
        f"reviewed {age} days ago" + ("" if age <= limit else
            f". Older than {limit} days: recheck hashtag cap, safe zones and limits in data/platform.json")))

    ws = core.workspace(create=False)
    if not ws.exists():
        checks.append(core.Check(core.WARN, "workspace", f"{ws} missing. Run `ig init`."))
    else:
        checks.append(core.Check(core.PASS, "workspace", str(ws)))
        voice = ws / "voice.md"
        answered = 0
        if voice.exists():
            for ln in voice.read_text(encoding="utf-8").splitlines():
                if ln.strip().startswith("- **") and ":**" in ln:
                    ans = ln.split(":**", 1)[1].strip()
                    if ans and not ans.startswith("("):
                        answered += 1
        filled = answered >= 5
        checks.append(core.Check(core.PASS if filled else core.WARN, "voice.md",
                                 f"{answered} fields answered" if filled else f"{answered} fields answered. Drafts stay generic until it is filled in."))
        checks.append(core.Check(core.PASS if (ws / "voice.json").exists() else core.INFO, "voice.json",
                                 "measured fingerprint present" if (ws / "voice.json").exists()
                                 else "not measured yet. `ig voice learn samples.txt`"))
        overrides = sorted(p.name for p in (ws / "overrides").glob("*.json")) if (ws / "overrides").exists() else []
        if overrides:
            checks.append(core.Check(core.INFO, "overrides", ", ".join(overrides)))
    return checks


def cmd_doctor(args) -> int:
    checks = run_checks()
    core.emit(checks, args.json, lambda c: "IG DOCTOR\n" + core.rule(60) + "\n" + core.render_checks(c))
    return core.exit_code(checks)


def register(sub) -> None:
    p = sub.add_parser("doctor", help="check the kit, the data files and how stale the platform facts are")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_doctor)
