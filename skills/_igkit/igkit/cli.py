from __future__ import annotations

import argparse
import importlib
import sys

from . import __version__

MODULES = [
    "workspace", "doctor",
    "hooks", "beats", "trends",
    "polish", "caption", "comment",
    "carousel", "stories", "profile",
    "plan", "audit", "replies", "dm", "repurpose",
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ig",
        description="Instagram agent skills toolkit. Local, offline, nothing is posted.",
    )
    parser.add_argument("--version", action="version", version=f"igkit {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    for name in MODULES:
        try:
            mod = importlib.import_module(f"igkit.{name}")
        except ModuleNotFoundError as exc:
            if exc.name == f"igkit.{name}":
                continue
            raise
        mod.register(sub)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        rc = args.func(args)
    except BrokenPipeError:
        return 0
    return int(rc or 0)


if __name__ == "__main__":
    sys.exit(main())
