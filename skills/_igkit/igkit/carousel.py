from __future__ import annotations

import html
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
from glob import glob
from pathlib import Path

from . import core
from . import text as T

ROLES = ("cover", "stake", "point", "recap", "cta")
_CTA_VERBS = re.compile(
    r"\b(comment|save|send|share|follow|dm|message me|tap|grab|download|join|book|"
    r"link in (?:my )?bio|reply)\b", re.I)
_ASK = re.compile(
    r"\b(comment\s+[\"']?[A-Z]{2,}|save (?:this|it|the post)|send (?:this|it) to|share (?:this|it)|"
    r"follow (?:me|for|@|along)|link in (?:my )?bio|dm me|message me|tap the link|grab (?:the|it)|"
    r"download (?:the|it)|book a)\b", re.I)
_RECAP_WORDS = re.compile(r"\b(recap|summary|cheat ?sheet|tl;?dr|in short|all \w+ (?:steps|rules|lines)|the whole)\b", re.I)
_SETUP_OPENERS = re.compile(
    r"^\s*(let'?s|in this (?:post|carousel)|here'?s what|before we|first,? some context|"
    r"swipe to|keep swiping|today (?:i|we)|so,? |welcome)", re.I)

DEFAULT_THEME = {
    "bg": "#F4F1EA",
    "fg": "#141414",
    "muted": "#5C5A55",
    "accent": "#D9480F",
    "cta_bg": "#141414",
    "cta_fg": "#F4F1EA",
    "font": "'Inter', 'Helvetica Neue', Helvetica, Arial, system-ui, sans-serif",
    "title_weight": 800,
}


def parse_markdown(src: str) -> dict:
    deck: dict = {"slides": []}
    cur: dict | None = None
    body: list[str] = []

    def close():
        if cur is not None:
            cur["body"] = "\n".join(body).strip()
            deck["slides"].append(cur)

    for raw in src.splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            close()
            head = line[3:].strip().lower()
            head = re.sub(r"^\d+\s*[.)/:-]?\s*", "", head)
            cur = {"role": head if head in ROLES else None, "title": ""}
            body = []
            continue
        if cur is None:
            m = re.match(r"^(handle|ratio)\s*:\s*(.+)$", line.strip(), re.I)
            if m:
                deck[m.group(1).lower()] = m.group(2).strip()
            continue
        if re.match(r"^\s*alt\s*:", line, re.I):
            cur["alt"] = line.split(":", 1)[1].strip()
        elif not cur["title"] and line.strip():
            cur["title"] = line.strip().lstrip("#").strip()
        else:
            body.append(line)
    close()
    return deck


def load_deck(src: str) -> dict:
    s = src.lstrip()
    deck = json.loads(s) if s.startswith("{") else parse_markdown(src)
    slides = deck.get("slides") or []
    for i, sl in enumerate(slides):
        sl.setdefault("title", "")
        sl.setdefault("body", "")
        if not sl.get("role"):
            sl["role"] = infer_role(sl, i, len(slides))
    return deck


def infer_role(slide: dict, i: int, n: int) -> str:
    joined = f"{slide.get('title', '')} {slide.get('body', '')}"
    if i == 0:
        return "cover"
    if i == n - 1 and _CTA_VERBS.search(joined):
        return "cta"
    if _RECAP_WORDS.search(slide.get("title", "")):
        return "recap"
    if i == 1:
        return "stake"
    return "point"


def lint(deck: dict) -> dict:
    slides = deck.get("slides") or []
    n = len(slides)
    max_items = core.fact("carousel.max_items")
    checks: list[dict] = []

    if n < 2 or n > max_items:
        checks.append(core.Check(core.FAIL, "SLIDE COUNT", f"{n} slides. Instagram takes 2 to {max_items}."))
    elif n < 6:
        checks.append(core.Check(core.WARN, "SLIDE COUNT", f"{n} slides. Under 6 rarely builds a swipe habit; is there a missing step?"))
    elif n > 10:
        checks.append(core.Check(core.WARN, "SLIDE COUNT", f"{n} slides. Past 10, completion falls. Cut or split into two decks."))
    else:
        checks.append(core.Check(core.PASS, "SLIDE COUNT", f"{n} slides, inside the 6 to 10 sweet spot"))

    if not slides:
        return {"slides": 0, "checks": checks, "verdict": core.verdict(checks)}

    cover = slides[0]
    cw = T.words(cover.get("title", ""))
    if not cw:
        checks.append(core.Check(core.FAIL, "COVER", "no title on the cover"))
    elif len(cw) > 10:
        checks.append(core.Check(core.FAIL, "COVER", f"{len(cw)} words. Nobody reads that at thumbnail size. Aim for 7 or fewer."))
    elif len(cw) > 7:
        checks.append(core.Check(core.WARN, "COVER", f"{len(cw)} words. 7 or fewer reads in one glance on the grid."))
    else:
        concrete = T.concrete_markers(cover.get("title", ""))
        detail = f"{len(cw)} words" + (f", concrete: {', '.join(concrete[:3])}" if concrete else ", nothing concrete. A number or a name makes covers travel")
        checks.append(core.Check(core.PASS if concrete else core.WARN, "COVER", detail))

    long_slides = []
    for i, sl in enumerate(slides, 1):
        bw = len(T.words(sl.get("body", "")))
        if sl["role"] != "recap" and bw > 30:
            long_slides.append((i, bw))
    if any(bw > 45 for _, bw in long_slides):
        worst = max(long_slides, key=lambda x: x[1])
        checks.append(core.Check(core.FAIL, "DENSITY", f"slide {worst[0]} has {worst[1]} body words. Split it; a slide is not a paragraph."))
    elif long_slides:
        checks.append(core.Check(core.WARN, "DENSITY", "over 30 words on slide " + ", ".join(str(i) for i, _ in long_slides)))
    else:
        checks.append(core.Check(core.PASS, "DENSITY", "every slide at 30 body words or fewer"))

    if n >= 2:
        s2 = slides[1]
        s2text = f"{s2.get('title', '')} {s2.get('body', '')}".strip()
        if _SETUP_OPENERS.search(s2text) or (not T.concrete_markers(s2text) and len(T.words(s2text)) < 6):
            checks.append(core.Check(core.WARN, "SLIDE 2", "reads as setup. Slide 2 is also shown as a second cover to people who skipped slide 1; it needs its own claim."))
        else:
            checks.append(core.Check(core.PASS, "SLIDE 2", "carries its own claim"))

    recap = [i for i, sl in enumerate(slides, 1) if sl["role"] == "recap"]
    checks.append(core.Check(core.PASS if recap else core.WARN, "RECAP",
                             f"slide {recap[0]}" if recap else "no recap slide. The recap is the one people screenshot and send."))

    ctas = [i for i, sl in enumerate(slides, 1)
            if sl["role"] == "cta" or (i > 1 and _ASK.search(f"{sl.get('title', '')} {sl.get('body', '')}") and sl["role"] != "recap")]
    if len(ctas) == 1:
        checks.append(core.Check(core.PASS, "ONE ASK", f"slide {ctas[0]}"))
    elif not ctas:
        checks.append(core.Check(core.WARN, "ONE ASK", "no ask. End on one: save, send, comment a keyword, or follow."))
    else:
        checks.append(core.Check(core.FAIL, "ONE ASK", f"asks on slides {', '.join(map(str, ctas))}. Pick one."))

    if deck.get("counter") is False:
        checks.append(core.Check(core.WARN, "NUMBERING", "slide counter turned off. Seeing '3/8' lifts completion."))
    else:
        checks.append(core.Check(core.PASS, "NUMBERING", "render adds 1/N to every slide"))

    checks.append(core.Check(core.PASS if cover.get("alt") else core.WARN, "ALT TEXT",
                             "cover has alt text" if cover.get("alt") else "add alt text to the cover at minimum (screen readers, and Instagram reads it)"))

    if not deck.get("handle"):
        checks.append(core.Check(core.WARN, "HANDLE", "no handle set. Screenshots travel without you."))

    alltext = "\n".join(f"{s.get('title', '')}\n{s.get('body', '')}" for s in slides)
    ph = T.placeholders(alltext)
    if ph:
        checks.append(core.Check(core.FAIL, "PLACEHOLDERS", f"{len(ph)} left to fill: {', '.join(ph[:3])}"))
    try:
        from . import polish
        slop = polish.find_slop(alltext)
        if slop:
            terms = sorted({s["term"] for s in slop})
            checks.append(core.Check(core.WARN, "SLOP", f"{len(slop)} stock phrases: {', '.join(terms[:4])}. Run `ig polish clean`."))
        else:
            checks.append(core.Check(core.PASS, "SLOP", "no stock phrases"))
    except (ImportError, AttributeError):
        pass

    return {
        "slides": n,
        "roles": [s["role"] for s in slides],
        "checks": checks,
        "verdict": core.verdict(checks),
    }


def render_lint(res: dict) -> str:
    out = [f"CAROUSEL LINT  ·  {res['slides']} slides", core.rule(72)]
    if res.get("roles"):
        out.append("  " + "  ".join(f"{i}:{r}" for i, r in enumerate(res["roles"], 1)))
        out.append("")
    out.append(core.render_checks(res["checks"], 14))
    out.append(core.rule(72, "-"))
    out.append(f"  {res['verdict']}")
    return "\n".join(out)


def fit_px(chars: int, box_w: float, box_h: float, lo: float, hi: float,
           char_w: float = 0.55, line_h: float = 1.12) -> int:
    if chars <= 0:
        return int(hi)
    s = math.sqrt(box_h * box_w / (chars * char_w * line_h))
    return int(max(lo, min(hi, s)))


def _body_html(body: str) -> str:
    lines = [ln.rstrip() for ln in body.strip().splitlines()]
    if lines and all(re.match(r"^\s*(?:[-*]|\d+[.)])\s+", ln) for ln in lines if ln.strip()):
        items = [re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", ln) for ln in lines if ln.strip()]
        tag = "ol" if re.match(r"^\s*\d", lines[0]) else "ul"
        return f"<{tag}>" + "".join(f"<li>{html.escape(i)}</li>" for i in items) + f"</{tag}>"
    paras = [p.strip() for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]
    return "".join(f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>" for p in paras)


def slide_html(slide: dict, idx: int, total: int, w: int, h: int, theme: dict,
               handle: str, counter: bool = True) -> str:
    role = slide.get("role", "point")
    pad = round(w * 0.09)
    inner_w = w - 2 * pad
    title = slide.get("title", "")
    body = slide.get("body", "")
    if role == "cover":
        t_px = fit_px(len(title), inner_w, h * 0.42, 64, w * 0.135)
    else:
        t_px = fit_px(len(title), inner_w, h * 0.22, 48, w * 0.085)
    body_area = h * (0.34 if role == "cover" else 0.52)
    b_px = fit_px(len(body), inner_w, body_area, 28, 46, line_h=1.4)
    is_cta = role == "cta"
    bg = theme["cta_bg"] if is_cta else theme["bg"]
    fg = theme["cta_fg"] if is_cta else theme["fg"]
    muted = theme["cta_fg"] if is_cta else theme["muted"]
    swipe = '<span class="swipe">Swipe &rarr;</span>' if role == "cover" and total > 1 else ""
    count = f'<span class="count">{idx}/{total}</span>' if counter else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Slide {idx}/{total}</title>
<style>
  html,body{{margin:0;padding:0;}}
  body{{width:{w}px;height:{h}px;overflow:hidden;background:{bg};color:{fg};
       font-family:{theme['font']};-webkit-font-smoothing:antialiased;}}
  .slide{{box-sizing:border-box;width:{w}px;height:{h}px;padding:{pad}px;
         display:flex;flex-direction:column;}}
  .top{{display:flex;justify-content:space-between;align-items:center;
       font-size:{round(w * 0.026)}px;color:{muted};letter-spacing:.02em;}}
  .mark{{width:{round(w * 0.07)}px;height:{round(w * 0.012)}px;background:{theme['accent']};}}
  .main{{flex:1;display:flex;flex-direction:column;justify-content:{'center' if role in ('cover', 'cta') else 'flex-start'};
        padding-top:{0 if role in ('cover', 'cta') else round(h * 0.1)}px;}}
  h1{{margin:0 0 {round(h * 0.03)}px 0;font-size:{t_px}px;line-height:1.08;
     font-weight:{theme['title_weight']};letter-spacing:-0.02em;}}
  .body{{font-size:{b_px}px;line-height:1.38;}}
  .body p{{margin:0 0 .6em 0;}}
  .body ul,.body ol{{margin:0;padding-left:1.1em;}}
  .body li{{margin:0 0 .45em 0;}}
  .body li::marker{{color:{theme['accent']};font-weight:700;}}
  .bottom{{display:flex;justify-content:space-between;align-items:center;
          font-size:{round(w * 0.024)}px;color:{muted};}}
  .swipe{{color:{theme['accent'] if not is_cta else fg};font-weight:700;}}
</style></head>
<body><div class="slide role-{role}">
  <div class="top"><span class="mark"></span>{count}</div>
  <div class="main"><h1>{html.escape(title)}</h1><div class="body">{_body_html(body)}</div></div>
  <div class="bottom"><span class="handle">{html.escape(handle)}</span>{swipe}</div>
</div></body></html>
"""


def index_html(files: list[dict], w: int, h: int) -> str:
    scale = 0.26
    cells = []
    for f in files:
        if f.get("png"):
            inner = f'<img src="{html.escape(Path(f["png"]).name)}" width="{round(w * scale)}" height="{round(h * scale)}">'
        else:
            inner = (f'<div style="width:{round(w * scale)}px;height:{round(h * scale)}px;overflow:hidden">'
                     f'<iframe src="{html.escape(Path(f["html"]).name)}" width="{w}" height="{h}" '
                     f'style="border:0;transform:scale({scale});transform-origin:0 0"></iframe></div>')
        cells.append(f'<figure>{inner}<figcaption>{f["index"]}</figcaption></figure>')
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><title>Carousel</title><style>"
            "body{font-family:system-ui,sans-serif;background:#ddd;margin:24px}"
            "main{display:flex;flex-wrap:wrap;gap:16px}figure{margin:0}"
            "img,iframe{box-shadow:0 1px 4px rgba(0,0,0,.25)}figcaption{font-size:12px;color:#444}"
            "</style></head><body><main>" + "".join(cells) + "</main></body></html>\n")


def find_chrome() -> str | None:
    env = os.environ.get("IG_CHROME")
    if env and Path(env).exists():
        return env
    for pattern in ("/opt/pw-browsers/chromium*/chrome-linux*/chrome",
                    "/opt/pw-browsers/chromium-*/chrome-linux/chrome"):
        hits = sorted(glob(pattern))
        if hits:
            return hits[-1]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(name)
        if p:
            return p
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    return mac if Path(mac).exists() else None


def png_size(path: str | Path) -> tuple[int, int] | None:
    with open(path, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def _raster_playwright(jobs: list[tuple[Path, Path]], w: int, h: int) -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            for src, dst in jobs:
                page.goto(src.resolve().as_uri())
                page.screenshot(path=str(dst), full_page=False)
            browser.close()
        return True
    except Exception:
        return False


def _raster_chrome(chrome: str, jobs: list[tuple[Path, Path]], w: int, h: int) -> list[str]:
    errors = []
    with tempfile.TemporaryDirectory() as profile:
        for src, dst in jobs:
            cmd = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                   "--force-device-scale-factor=1", f"--window-size={w},{h}",
                   f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
                   "--disable-component-update", "--disable-background-networking",
                   f"--screenshot={dst}", src.resolve().as_uri()]
            try:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90, check=False)
            except (OSError, subprocess.TimeoutExpired) as exc:
                errors.append(f"{src.name}: {exc}")
    return errors


def render(deck: dict, out_dir: str, ratio: str | None = None, rasterize: bool = True) -> dict:
    sizes = core.fact("carousel.sizes")
    ratio = ratio or deck.get("ratio") or core.fact("carousel.default_ratio")
    if ratio not in sizes:
        raise SystemExit(f"error: ratio {ratio!r} not one of {', '.join(sizes)}")
    w, h = sizes[ratio]
    theme = {**DEFAULT_THEME, **(deck.get("theme") or {})}
    handle = deck.get("handle", "")
    counter = deck.get("counter", True) is not False
    slides = deck.get("slides") or []
    out = Path(out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)

    files = []
    for i, sl in enumerate(slides, 1):
        p = out / f"slide-{i:02d}.html"
        p.write_text(slide_html(sl, i, len(slides), w, h, theme, handle, counter), encoding="utf-8")
        files.append({"index": i, "role": sl.get("role"), "html": str(p), "alt": sl.get("alt", "")})

    result = {"out": str(out), "ratio": ratio, "width": w, "height": h,
              "slides": files, "rasterizer": None, "warnings": []}
    if rasterize and files:
        jobs = [(Path(f["html"]), Path(f["html"]).with_suffix(".png")) for f in files]
        if _raster_playwright(jobs, w, h):
            result["rasterizer"] = "playwright"
        else:
            chrome = find_chrome()
            if chrome:
                result["warnings"] += _raster_chrome(chrome, jobs, w, h)
                result["rasterizer"] = f"chrome:{chrome}"
        for f, (_, png) in zip(files, jobs):
            if png.exists():
                size = png_size(png)
                f["png"] = str(png)
                f["png_size"] = list(size) if size else None
                if size and tuple(size) != (w, h):
                    result["warnings"].append(f"{png.name} is {size[0]}x{size[1]}, expected {w}x{h}")
        if not any(f.get("png") for f in files):
            result["rasterizer"] = None
            result["warnings"].append(
                "No browser found to make PNGs. Open each slide-NN.html in Chrome at "
                f"{w}x{h} and screenshot it, or set IG_CHROME to a Chrome binary.")
    (out / "index.html").write_text(index_html(files, w, h), encoding="utf-8")
    (out / "alt-text.txt").write_text(
        "\n".join(f"{f['index']}: {f['alt']}" for f in files if f["alt"]) + "\n", encoding="utf-8")
    result["index"] = str(out / "index.html")
    return result


def render_render(res: dict) -> str:
    out = [f"CAROUSEL FILES  ·  {len(res['slides'])} slides  ·  {res['width']}x{res['height']} ({res['ratio']})",
           core.rule(72)]
    for f in res["slides"]:
        made = Path(f["png"]).name if f.get("png") else Path(f["html"]).name
        out.append(f"  {f['index']:>2}  {f.get('role') or '':<6} {made}")
    out.append(core.rule(72, "-"))
    out.append(f"  folder:     {res['out']}")
    out.append(f"  preview:    {res['index']}")
    out.append(f"  rasterizer: {res['rasterizer'] or 'none (HTML only)'}")
    for wmsg in res["warnings"]:
        out.append(f"  WARN  {wmsg}")
    return "\n".join(out)


def cmd_lint(args) -> int:
    deck = load_deck(core.read_input(args.file))
    res = lint(deck)
    core.emit(res, args.json, render_lint)
    return core.exit_code(res["checks"])


def cmd_render(args) -> int:
    deck = load_deck(core.read_input(args.file))
    res = render(deck, args.out, args.ratio, rasterize=not args.html_only)
    core.emit(res, args.json, render_render)
    return 0


def register(sub) -> None:
    p = sub.add_parser("carousel", help="lint carousel copy and render 1080px slide files")
    csub = p.add_subparsers(dest="carousel_cmd", metavar="<action>")

    lt = csub.add_parser("lint", help="check a deck (JSON or Markdown) before it is designed")
    lt.add_argument("file", nargs="?", help="deck.json or deck.md, '-' for stdin")
    lt.add_argument("--json", action="store_true")
    lt.set_defaults(func=cmd_lint)

    rd = csub.add_parser("render", help="write one HTML per slide and, if a browser exists, PNGs")
    rd.add_argument("file", nargs="?", help="deck.json or deck.md, '-' for stdin")
    rd.add_argument("--out", required=True, help="folder for the slide files")
    rd.add_argument("--ratio", choices=("4:5", "3:4", "1:1"))
    rd.add_argument("--html-only", action="store_true", help="skip PNG export")
    rd.add_argument("--json", action="store_true")
    rd.set_defaults(func=cmd_render)

    p.set_defaults(func=lambda a: (p.print_help(), 2)[1])
