#!/usr/bin/env python3
"""build_report_html.py: render a Titan report as ONE self-contained HTML file (Phase 4 render).

Markdown -> HTML. Every chart image in the report (`![alt](path/to/<id>.png)` or `.svg`) whose SVG
sits beside it is swapped for the inline SVG (hover = the <title> tooltips titan_charts.py writes),
followed by a collapsible "Table view" built from that folder's data.json. Images without an SVG
stay as images. Front matter is stripped; the page title is the report's first H1.

Usage:
  build_report_html.py <report.md> [--out <file.html>] [--screenshot] [--note "<line>"]
    --screenshot   also write $TMPDIR/titan-report-screens/<report>.screenshot.png: headless Chrome, 1280 wide, of every embedded
                   chart as the HTML shows it (a charts-only preview page, sized to fit), so the
                   orchestrator can LOOK at the embed before filing. No charts: the page's first 2400 px.
Exit: 0 ok · 1 error. Warnings (stale charts, missing SVG) go to stderr.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CSS = """
:root { color-scheme: light; }
body { font: 16px/1.55 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color:#191919; background:#fff;
       max-width: 1180px; margin: 0 auto; padding: 32px 28px 80px; }
h1 { font-size: 28px; line-height:1.25; } h2 { margin-top: 2.2em; border-top:1px solid #e6e6e6; padding-top:1em; }
table { border-collapse: collapse; font-size: 13.5px; margin: 12px 0; }
th, td { border: 1px solid #e6e6e6; padding: 6px 8px; vertical-align: top; text-align:left; }
th { background:#f7f7f7; }
.tw { overflow-x:auto; }
figure.chart { margin: 24px 0 8px; }
figure.chart svg { width:100%; height:auto; display:block; }
details.tv summary { cursor:pointer; color:#2370cd; font-size:14px; margin:6px 0; }
code { background:#f3f3f3; padding:1px 4px; border-radius:3px; font-size: 0.92em; }
pre code { display:block; padding:10px; overflow-x:auto; }
blockquote { color:#555; border-left:3px solid #cce3fd; margin-left:0; padding-left:14px; }
img { max-width:100%; }
.note { color:#666; font-size:13px; }
"""


def warn(msg: str) -> None:
    print(f"WARN: {msg}", file=sys.stderr)


def table_view(rows) -> str:
    if not rows:
        return ""
    cols: list[str] = []
    for r in rows:
        for k in r:
            if k not in cols and not str(k).startswith("_"):
                cols.append(k)
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in cols)
    body = ""
    for r in rows:
        cells = []
        for c in cols:
            v = r.get(c, "")
            if isinstance(v, list):
                v = ", ".join(map(str, v))
            cells.append(f"<td>{html.escape('' if v is None else str(v))}</td>")
        body += "<tr>" + "".join(cells) + "</tr>"
    return (f"<details class='tv'><summary>Table view ({len(rows)} rows)</summary>"
            f"<div class='tw'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></details>")


def _stale(svg: Path) -> bool:
    """A chart is stale when its spec, overrides or data are newer than the SVG (rebuild after a 3b fix)."""
    t = svg.stat().st_mtime
    return any(p.exists() and p.stat().st_mtime > t + 1 for p in (svg.parent / "charts.json", svg.parent / "overrides.json"))


FIGURES: list[tuple[str, float]] = []  # (figure html, rendered height at 1124 px content width)


ITEM = re.compile(r"^( *)([-*+]|\d{1,3}\.) +(?=\S)")


def tidy_lists(text: str) -> str:
    """Python's `markdown` wants a blank line before a list and four spaces per level; reports are written with neither."""
    out, levels, fence, loose, sources = [], [], "", False, False
    for line in text.split("\n"):
        mark = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if mark and mark.group(1).startswith(fence) and not mark.group(2).strip():
                fence = ""
            out.append(line)
            continue
        if mark or not line.strip():
            fence, sources = mark.group(1) if mark else "", False
            out.append(line)
            continue
        m, last = ITEM.match(line), out[-1] if out else ""
        indent = len(line) - len(line.lstrip(" "))
        if m and (levels or indent < 4):
            if not levels and last.strip():
                if m.group(2)[0].isdigit() and m.group(2) != "1.":       # "12. " at the start of a wrapped line is not a list
                    out.append(line)
                    continue
                out.append("")
            elif loose and last.strip():                                 # a new item right after a second paragraph
                out.append("")
            loose = False
            while len(levels) > 1 and indent < levels[-1] and indent <= levels[-2] + 1:
                levels.pop()
            if not levels or indent > levels[-1] + 1:
                levels.append(indent)
            line = "    " * (len(levels) - 1) + line.lstrip(" ")
        elif levels and not last.strip():
            if indent:
                line, loose = "    " * len([x for x in levels if x < indent]) + line.lstrip(" "), True
            else:
                levels, loose = [], False
        elif line.startswith("#"):
            levels = []
        if re.match(r"^\[\d+\] ", line):                                 # one source per line
            if sources:
                out[-1] = last.rstrip() + "  "
            sources = True
        out.append(line)
    return "\n".join(out)


def render(md_path: Path, out: Path, note: str | None) -> tuple[str, int]:
    try:
        import markdown
    except ImportError:
        raise SystemExit("ERROR: the Python 'markdown' package is missing: pip3 install markdown")
    text = md_path.read_text(encoding="utf-8")
    fm = re.match(r"^---\n(.*?)\n---\n", text, flags=re.S)
    text = text[fm.end():] if fm else text
    h1 = re.search(r"^#\s+(.+)$", text, flags=re.M)
    title = h1.group(1).strip() if h1 else md_path.stem
    text = tidy_lists(text)
    data_cache: dict[Path, dict] = {}
    embedded = 0
    FIGURES.clear()

    def swap(m):
        nonlocal embedded
        alt, src = m.group(1), m.group(2)
        img = (md_path.parent / src).resolve()
        svg = img.with_suffix(".svg")
        if not svg.exists():
            if not img.exists():
                warn(f"image not found and no SVG beside it: {src}")
            return m.group(0)
        if _stale(svg):
            warn(f"{svg.name} is older than charts.json/overrides.json: re-run titan_charts.py build before filing")
        s = svg.read_text(encoding="utf-8")
        s = re.sub(r"""\swidth=['"][\d.]+['"]\s+height=['"][\d.]+['"](?=\s+viewBox)""", "", s, count=1)
        # Natural width, shrink only: every chart keeps the same type size (an 800 px chart is never
        # blown up to the 1124 px column beside a 1100 px one).
        vbw = re.search(r"viewBox=['\"][\d.]+ [\d.]+ ([\d.]+)", s)
        if vbw:
            s = s.replace("<svg ", f"<svg style='max-width:{float(vbw.group(1)):.0f}px' ", 1)
        s = re.sub(r"<\?xml[^>]*\?>", "", s)
        dj = svg.parent / "data.json"
        if dj not in data_cache:
            data_cache[dj] = json.loads(dj.read_text()) if dj.exists() else {}
        embedded += 1
        fig = (f"<figure class='chart' role='img' aria-label='{html.escape(alt, quote=True)}'>{s}"
               f"{table_view(data_cache[dj].get(svg.stem))}</figure>")
        vb = re.search(r"viewBox=['\"][\d.]+ [\d.]+ ([\d.]+) ([\d.]+)['\"]", s)
        FIGURES.append((fig, float(vb.group(2)) * min(1.0, 1124 / float(vb.group(1))) if vb else 800))
        return f"\n\n{fig}\n\n"

    for m in re.finditer(r"!\[[^\]]*\]\(([^)]*\s[^)]*\.(?:png|svg))\)", text):
        warn(f"image path has a space, so it is linked, not built into the page; rename the folder: {m.group(1)}")
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+\.(?:png|svg))\)", swap, text)
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    meta = ""
    if fm:
        d = re.search(r"^date:\s*(\S+)", fm.group(1), flags=re.M)
        v = re.search(r"^version:\s*(\S+)", fm.group(1), flags=re.M)
        meta = ", ".join(x for x in [f"v{v.group(1)}" if v else "", d.group(1) if d else ""] if x)
    lead = note or ("Research report" + (f", {meta}" if meta else "") + "."
                    + (" Hover any mark in a chart for its source detail; open \"Table view\" under a chart for the numbers." if embedded else ""))
    page = (f"<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">\n"
            f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{html.escape(title)}</title>\n<style>{CSS}</style></head><body>\n"
            f"<p class=\"note\">{html.escape(lead)}</p>\n{body}\n</body></html>")
    out.write_text(page, encoding="utf-8")
    return str(out), embedded


def chrome() -> str | None:
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium", "chrome"):
        if Path(c).exists() or shutil.which(c):
            return c
    return None


def screenshot(page: Path) -> Path | None:
    exe = chrome()
    if not exe:
        warn("no Chrome found for --screenshot; open the HTML and look at it by hand")
        return None
    # A working file for the orchestrator's eyes, never committed: it goes to the temp dir.
    shots = Path(tempfile.gettempdir()) / "titan-report-screens"
    shots.mkdir(exist_ok=True)
    shot = shots / f"{page.stem}.screenshot.png"
    target, height = page, 2400
    if FIGURES:
        target = shots / f"{page.stem}.charts-preview.html"
        target.write_text(f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>"
                          + "".join(f for f, _ in FIGURES) + "</body></html>", encoding="utf-8")
        height = int(sum(h + 70 for _, h in FIGURES) + 120)
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={shot}",
                    f"--window-size=1280,{height}", target.as_uri()], check=False, capture_output=True, timeout=120)
    if target != page:
        target.unlink(missing_ok=True)
    if not shot.exists():
        warn("headless Chrome wrote no screenshot")
        return None
    return shot


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report")
    ap.add_argument("--out")
    ap.add_argument("--note")
    ap.add_argument("--screenshot", action="store_true")
    a = ap.parse_args(argv)
    md = Path(a.report).resolve()
    if not md.exists():
        print(f"ERROR: {md} not found", file=sys.stderr)
        return 1
    out = Path(a.out).resolve() if a.out else md.with_suffix(".html")
    path, n = render(md, out, a.note)
    res = {"html": path, "charts_embedded": n}
    if a.screenshot:
        s = screenshot(out)
        res["screenshot"] = str(s) if s else None
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
