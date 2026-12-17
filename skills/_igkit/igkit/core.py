from __future__ import annotations

import datetime as _dt
import json
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Iterable

KIT = Path(__file__).resolve().parent.parent
DATA = KIT / "data"
TEMPLATES = KIT / "templates"

PASS, WARN, FAIL, INFO = "PASS", "WARN", "FAIL", "INFO"


@lru_cache(maxsize=None)
def load_data(name: str) -> Any:
    override = workspace(create=False) / "overrides" / f"{name}.json"
    path = override if override.exists() else DATA / f"{name}.json"
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def fact(key: str) -> Any:
    node: Any = load_data("platform")["facts"]
    for part in key.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


def workspace(create: bool = True) -> Path:
    root = Path(os.environ.get("IG_HOME") or Path.home() / ".claude" / "instagram")
    if create:
        root.mkdir(parents=True, exist_ok=True)
    return root


def today() -> _dt.date:
    env = os.environ.get("IG_TODAY")
    return _dt.date.fromisoformat(env) if env else _dt.date.today()


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.strip()
            if ln:
                out.append(json.loads(ln))
    return out


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_input(source: str | None, text: str | None = None) -> str:
    if text is not None:
        return text
    if source in (None, "-"):
        if sys.stdin.isatty():
            raise SystemExit("error: give a file, '-' for stdin, or --text")
        return sys.stdin.read()
    p = Path(source).expanduser()
    if not p.exists():
        raise SystemExit(f"error: no such file: {source}")
    return p.read_text(encoding="utf-8")


def read_json_input(source: str | None) -> Any:
    return json.loads(read_input(source))


def write_output(path: str | None, content: str) -> Path | None:
    if not path:
        return None
    p = Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


def emit(result: Any, as_json: bool, render: Callable[[Any], str]) -> None:
    if as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    else:
        print(render(result))


def bar(score: float, width: int = 24) -> str:
    filled = max(0, min(width, round(score / 100 * width)))
    return "#" * filled + "." * (width - filled)


def rule(width: int = 72, ch: str = "=") -> str:
    return ch * width


def band(score: float, strong: float = 75, ok: float = 50) -> str:
    return "STRONG" if score >= strong else "OK" if score >= ok else "WEAK"


def box(body_lines: Iterable[str], width: int, footer: str = "") -> str:
    inner = width - 4
    top = "+" + "-" * (width - 2) + "+"
    rows = [f"| {ln:<{inner}} |" for ln in body_lines]
    if footer:
        bottom = "+" + "-" * (width - 3 - len(footer)) + " " + footer + "+"
    else:
        bottom = top
    return "\n".join([top, *rows, bottom])


def table(rows: list[list[Any]], headers: list[str] | None = None, align: str = "") -> str:
    data = [[str(c) for c in r] for r in rows]
    if headers:
        data = [headers] + data
    if not data:
        return ""
    widths = [max(len(r[i]) for r in data if i < len(r)) for i in range(len(data[0]))]
    out = []
    for n, r in enumerate(data):
        cells = []
        for i, c in enumerate(r):
            a = align[i] if i < len(align) else "l"
            cells.append(c.rjust(widths[i]) if a == "r" else c.ljust(widths[i]))
        out.append("  ".join(cells).rstrip())
        if headers and n == 0:
            out.append("  ".join("-" * w for w in widths))
    return "\n".join(out)


class Check(dict):

    def __init__(self, status: str, name: str, detail: str, **extra: Any):
        super().__init__(status=status, name=name, detail=detail, **extra)


def render_checks(checks: list[dict], width: int = 18) -> str:
    return "\n".join(f"  {c['status']:<5} {c['name']:<{width}} {c['detail']}" for c in checks)


def verdict(checks: list[dict]) -> str:
    statuses = {c["status"] for c in checks}
    return "FIX FIRST" if FAIL in statuses else "REVIEW" if WARN in statuses else "READY"


def exit_code(checks: list[dict]) -> int:
    return 1 if any(c["status"] == FAIL for c in checks) else 0


def median(xs: list[float]) -> float:
    s = sorted(xs)
    if not s:
        return 0.0
    mid = len(s) // 2
    return float(s[mid]) if len(s) % 2 else (s[mid - 1] + s[mid]) / 2.0


def pct(n: float, d: float) -> float:
    return 0.0 if not d else 100.0 * n / d
