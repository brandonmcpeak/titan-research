#!/usr/bin/env python3
"""titan_charts.py: build a Titan report's own charts from the run's evidence (Phase 3a).

Reads a chart spec (`<run_dir>/charts/charts.json`), loads the data rows the pillars wrote
(fenced ```json blocks at the end of pillar files, per the brief's `## Data rows` contract),
applies hand overrides (each with a reason), and renders each chart as SVG (+ PNG via
rsvg-convert). Writes beside the spec:
  <id>.svg / <id>.png   one per chart
  data.json             the exact rows each chart used (the HTML table view)
  claims.json           each chart's resolved title / subtitle / note + every computed stat,
                        so the Phase 3b claim audit can check the words against the numbers

Method: pick the form by the data's job, a fixed-order palette checked for colour-blind readers, thin marks,
direct labels or a legend, hover text on every mark, a table view. Slots 2 to 4 are light on white, so every
mark is labelled or legended and the HTML ships a table view.

Chart types (generic; the spec names fields, never this script):
  dot_matrix  entity x categorical fields (full / half / none)       e.g. what each app can do
  dot_strip   several points per entity on one scale, by sub-field    e.g. ratings by platform
  bar         magnitude per entity; one outlier is clipped + labelled e.g. yearly price
  scatter     two dimensions per entity; log/linear x, ordinal/linear y
  heatmap     share of a state by group x field (one-hue ramp)

Usage:
  titan_charts.py build <charts.json> [--no-png]      exit 0 ok, 1 spec/data error; warnings on stderr
  titan_charts.py check <charts.json>                 Phase 2 exit: rows vs the contract (parse, required, types,
                                                      duplicates, overrides without a reason); exit 1 on any problem
  titan_charts.py rows <charts.json>                  print the loaded rows (debug the contract)
Spec format and the full procedure: references/report-visuals.md.
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import math
import re
import shutil
import string
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------- palette (light)
SURFACE = "#ffffff"
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
STRIPE = "#f7f7f7"
NONE_MARK = "#c4c4c4"
GRAY = "#9c9c9c"
CATEGORICAL = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # fixed order, never cycled
SEQUENTIAL = ["#f2f2f2", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#0f4a96"]
FONT = "font-family='-apple-system, Segoe UI, Helvetica, Arial, sans-serif'"

WARNINGS: list[str] = []


def warn(msg: str) -> None:
    WARNINGS.append(msg)
    print(f"WARN: {msg}", file=sys.stderr)


class SpecError(Exception):
    pass


def esc(s) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def text_w(s: str, size: float, bold: bool = False) -> float:
    """Rough rendered width of a label in px (system sans:
    about 0.5 em per character regular, 0.55 bold). Enough for layout and collision checks."""
    return len(str(s)) * size * (0.55 if bold else 0.5)


class _Safe(string.Formatter):
    def get_value(self, key, args, kwargs):
        if isinstance(key, int):
            return args[key] if key < len(args) else "?"
        return kwargs.get(key, "?")

    def format_field(self, value, spec):
        try:
            return super().format_field(value, spec)
        except (ValueError, TypeError):
            return str(value)


def fmt(template: str | None, **ctx) -> str:
    if not template:
        return ""
    try:
        return _Safe().format(template, **ctx)
    except (IndexError, KeyError, AttributeError) as e:
        warn(f"format failed for {template!r}: {e}")
        return template


def get_path(row: dict, path: str):
    cur = row
    for part in path.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


def wrap(s: str, size: float, maxw: float, bold: bool = False) -> list[str]:
    words, lines, cur = str(s).split(), [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if cur and text_w(cand, size, bold) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines or [""]


def clip_label(s: str, n: int) -> str:
    s = str(s)
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


# ---------------------------------------------------------------- rows
def _short_name(name: str, rspec: dict) -> str:
    low = name.lower()
    for prefix, short in (rspec.get("short_names") or {}).items():
        if low.startswith(prefix.lower()):
            return short
    if rspec.get("strip_parenthetical", True):
        name = re.split(r"\s*\(", name)[0].strip() or name
    return name


def _normalize(row: dict, rules: list[dict]):
    """Ordered rules; the first that matches wins; a rule with no condition is the default."""
    for rule in rules:
        field = rule.get("match")
        val = str(get_path(row, field) or "").lower() if field else ""
        if "prefix" in rule and not val.startswith(rule["prefix"].lower()):
            continue
        if "contains" in rule and not any(c.lower() in val for c in rule["contains"]):
            continue
        if "equals" in rule and val not in [str(x).lower() for x in rule["equals"]]:
            continue
        return rule["value"]
    return None


def load_rows(spec: dict, run_dir: Path) -> list[dict]:
    rspec = spec.get("rows") or {}
    key = rspec.get("key", "name")
    required = rspec.get("required", [key])
    rows: dict[str, dict] = {}
    files: list[str] = []
    for pattern in rspec.get("sources", ["pillars/*.md"]):
        files += sorted(glob.glob(str(run_dir / pattern)))
    if not files:
        raise SpecError(f"no row source files match {rspec.get('sources')} under {run_dir}")
    for f in files:
        text = Path(f).read_text(encoding="utf-8")
        for block in re.findall(r"```json[^\n]*\n(.*?)\n```", text, flags=re.S):
            try:
                obj = json.loads(block)
            except json.JSONDecodeError as e:
                if any(f'"{k}"' in block for k in required):
                    warn(f"{Path(f).name}: a JSON block that looks like a row does not parse ({e.msg}, line {e.lineno}); skipped")
                continue
            for o in obj if isinstance(obj, list) else [obj]:
                if not (isinstance(o, dict) and all(k in o for k in required)):
                    continue
                o = dict(o)
                o["full_name"] = str(o[key])
                o[key] = _short_name(str(o[key]), rspec)
                o["_source"] = Path(f).name
                for field, rules in (rspec.get("normalize") or {}).items():
                    v = _normalize(o, rules)
                    if v is not None:
                        o[field] = v
                if o[key] in rows:
                    warn(f"duplicate row {o[key]!r} in {rows[o[key]]['_source']} and {o['_source']}; the later file wins")
                rows[o[key]] = o
    ov_path = rspec.get("overrides")
    if ov_path and (run_dir / ov_path).exists():
        for name, patch in json.loads((run_dir / ov_path).read_text()).items():
            if name.startswith("_"):
                continue
            if "_override_note" not in patch:
                warn(f"override for {name!r} has no _override_note (every hand correction needs its reason)")
            if name in rows:
                rows[name].update(patch)
                rows[name]["_overridden"] = [k for k in patch if not k.startswith("_")]
            else:
                rows[name] = dict(patch, **{key: name, "_source": "overrides", "_overridden": []})
    elif ov_path:
        warn(f"overrides file {ov_path} not found; continuing without it")
    if not rows:
        raise SpecError(f"no rows with required keys {required} in {len(files)} source files")
    return sorted(rows.values(), key=lambda r: str(r[key]).lower())


def check_types(rows: list[dict], types: dict) -> list[str]:
    """Row-contract types from the spec's rows.types: int | number | string | bool | enum:a,b,c.
    null is always allowed (unknown is never guessed); a number written as text ("$1,500") is an error."""
    issues = []
    for r in rows:
        if r.get("_source") == "overrides":
            continue
        for field, t in (types or {}).items():
            v = get_path(r, field)
            if v is None:
                continue
            ok = True
            if t == "int":
                ok = isinstance(v, int) and not isinstance(v, bool)
            elif t == "number":
                ok = isinstance(v, (int, float)) and not isinstance(v, bool)
            elif t == "string":
                ok = isinstance(v, str)
            elif t == "bool":
                ok = isinstance(v, bool)
            elif t.startswith("enum:"):
                ok = v in [x.strip() for x in t[5:].split(",")]
            elif t == "list":
                ok = isinstance(v, list)
            if not ok:
                issues.append(f"{r.get('_source')}: {r.get('full_name')!r} {field} = {v!r} is not {t}")
    return issues


def is_starred(row: dict, field: str) -> bool:
    """A plotted value that came from a hand override (not from a pillar) is marked '*'."""
    return field in (row.get("_overridden") or [])


# ---------------------------------------------------------------- groups (categorical colour)
class Groups:
    def __init__(self, gspec: dict | None):
        g = gspec or {}
        self.field = g.get("field")
        self.labels = g.get("labels", {})
        self.neutral = set(g.get("neutral", []))
        self.highlight = g.get("highlight")
        self.order = list(g.get("order", []))
        slots = [v for v in self.order if v not in self.neutral and v != self.highlight]
        if len(slots) > len(CATEGORICAL):
            raise SpecError(f"{len(slots)} colour groups; the palette has {len(CATEGORICAL)} slots. Fold the rest into 'Other' or use small multiples.")
        self.color = {v: CATEGORICAL[i] for i, v in enumerate(slots)}
        for v in self.neutral:
            self.color[v] = GRAY
        if self.highlight:
            self.color[self.highlight] = TEXT
        self._warned: set = set()

    def of(self, row: dict):
        return get_path(row, self.field) if self.field else None

    def col(self, row_or_value) -> str:
        v = self.of(row_or_value) if isinstance(row_or_value, dict) else row_or_value
        if v is None or not self.field:
            return CATEGORICAL[0]
        if v not in self.color:
            if v not in self._warned:
                warn(f"group value {v!r} ({self.field}) has no colour slot: drawn gray. Add it to groups.order, groups.neutral or normalize.")
                self._warned.add(v)
            return GRAY
        return self.color[v]

    def label(self, v) -> str:
        return self.labels.get(v, str(v))

    def present(self, rows: list[dict]) -> list:
        seen = {self.of(r) for r in rows}
        return [v for v in self.order + ([self.highlight] if self.highlight else []) if v in seen] + \
               sorted(v for v in seen if v is not None and v not in self.order and v != self.highlight)


# ---------------------------------------------------------------- stats (titles are computed, never typed)
def _match(row: dict, cond: dict) -> bool:
    for path, want in cond.items():
        v = get_path(row, path)
        if isinstance(want, dict):  # {"gte": 4} · {"lt": 3} · {"ne": "none"} · {"in": [...]}
            num = isinstance(v, (int, float)) and not isinstance(v, bool)
            for op, ref in want.items():
                if op == "ne":
                    if v == ref:
                        return False
                elif op == "in":
                    if v not in ref:
                        return False
                elif not num or not {"gte": v >= ref, "gt": v > ref, "lte": v <= ref, "lt": v < ref}.get(op, False):
                    return False
        elif isinstance(want, list):
            if v not in want:
                return False
        elif v != want:
            return False
    return True


def compute_stats(sdefs: dict, rows: list[dict]) -> dict:
    out = {"n": len(rows)}
    for name, d in (sdefs or {}).items():
        if d == "count":
            out[name] = len(rows)
        elif "count_where" in d:
            out[name] = sum(1 for r in rows if _match(r, d["count_where"]))
        elif "share_where" in d:
            out[name] = round(100 * sum(1 for r in rows if _match(r, d["share_where"])) / len(rows)) if rows else 0
        elif "min_by" in d or "max_by" in d:
            f = d.get("min_by") or d.get("max_by")
            vals = [r for r in rows if isinstance(get_path(r, f), (int, float))]
            pick = (min if "min_by" in d else max)(vals, key=lambda r: get_path(r, f)) if vals else {}
            out[name] = {k: v for k, v in pick.items() if not isinstance(v, (dict, list))}
        elif "distinct" in d:
            out[name] = len({get_path(r, d["distinct"]) for r in rows} - {None})
        else:
            raise SpecError(f"unknown stat {name!r}: {d}")
    return out


def _lint_title(cid: str, template: str, ok: str | None) -> None:
    literal = re.sub(r"\{[^}]*\}", "", template or "")
    if re.search(r"\d", literal) and not ok:
        warn(f"{cid}: the title has a typed number ({template!r}); compute it from a stat, or set title_literal_ok with the reason")


# ---------------------------------------------------------------- SVG frame
class Frame:
    """Title block (wrapped), body offset, footer notes (wrapped). Every chart uses this frame."""

    def __init__(self, w: int, title: str, subtitle: str):
        self.w = w
        self.parts: list[str] = []
        self.tl = wrap(title, 19, w - 48, bold=True)
        self.sl = wrap(subtitle, 13, w - 48) if subtitle else []
        self.top = 30 + 24 * len(self.tl) + 18 * len(self.sl)

    def head(self) -> list[str]:
        out, y = [], 34
        for ln in self.tl:
            out.append(f"<text x='24' y='{y}' font-size='19' font-weight='600' fill='{TEXT}'>{esc(ln)}</text>")
            y += 24
        y -= 2
        for ln in self.sl:
            out.append(f"<text x='24' y='{y}' font-size='13' fill='{TEXT2}'>{esc(ln)}</text>")
            y += 18
        return out

    def finish(self, body_h: float, note: str | None, legend: list | None) -> str:
        foot, y = [], self.top + body_h + 18
        if legend:
            x = 24
            for item in legend:
                wdt = 22 + text_w(item["label"], 12) + 18
                if x + wdt > self.w - 16:
                    x, y = 24, y + 22
                foot.append(_legend_swatch(item, x, y))
                foot.append(f"<text x='{x + 18}' y='{y + 4}' font-size='12' fill='{TEXT}'>{esc(item['label'])}</text>")
                x += wdt
            y += 26
        for ln in wrap(note, 11, self.w - 48) if note else []:
            foot.append(f"<text x='24' y='{y}' font-size='11' fill='{TEXT2}'>{esc(ln)}</text>")
            y += 15
        h = int(y + 8)
        return "\n".join([f"<svg xmlns='http://www.w3.org/2000/svg' width='{self.w}' height='{h}' viewBox='0 0 {self.w} {h}' {FONT}>",
                          f"<rect width='{self.w}' height='{h}' fill='{SURFACE}'/>", *self.head(), *self.parts, *foot, "</svg>"])


def _legend_swatch(item: dict, x: float, y: float) -> str:
    c, kind = item.get("color", CATEGORICAL[0]), item.get("kind", "square")
    if kind == "dot":
        return f"<circle cx='{x + 6}' cy='{y}' r='6' fill='{c}'/>"
    if kind == "ring":
        return f"<circle cx='{x + 6}' cy='{y}' r='6' fill='{SURFACE}' stroke='{c}' stroke-width='3'/><circle cx='{x + 6}' cy='{y}' r='2' fill='{c}'/>"
    if kind == "half":
        return (f"<circle cx='{x + 6}' cy='{y}' r='6' fill='{SURFACE}' stroke='{c}' stroke-width='2'/>"
                f"<path d='M {x + 6} {y - 6} A 6 6 0 0 1 {x + 6} {y + 6} Z' fill='{c}'/>")
    if kind == "dash":
        return f"<line x1='{x}' y1='{y}' x2='{x + 12}' y2='{y}' stroke='{NONE_MARK}' stroke-width='2'/>"
    return f"<rect x='{x}' y='{y - 5}' width='11' height='11' rx='2' fill='{c}'/>"


def group_legend(groups: Groups, rows: list[dict], kind: str = "square") -> list[dict]:
    if not groups.field:
        return []
    out = []
    for v in groups.present(rows):
        k = "ring" if v == groups.highlight and kind == "dot" else kind
        out.append({"label": groups.label(v), "color": groups.col(v), "kind": k})
    return out if len(out) >= 2 else []


def _filter(rows: list[dict], f: dict | None) -> list[dict]:
    if not f:
        return list(rows)
    out = rows
    if "has" in f:
        out = [r for r in out if get_path(r, f["has"])]
    if "numeric" in f:
        out = [r for r in out if isinstance(get_path(r, f["numeric"]), (int, float))]
    if "positive" in f:
        out = [r for r in out if isinstance(get_path(r, f["positive"]), (int, float)) and get_path(r, f["positive"]) > 0]
    if "where" in f:
        out = [r for r in out if _match(r, f["where"])]
    if "exclude_groups" in f:
        out = [r for r in out if r.get("_group") not in f["exclude_groups"]]
    return out


# ---------------------------------------------------------------- dot_matrix
def chart_dot_matrix(c, rows, groups, key, ctx):
    cols = c["columns"]
    states = c.get("states", {})                      # raw value -> full | half
    slabels = c.get("state_labels", {"full": "Yes", "half": "Partial", "none": "No or not documented"})
    state = lambda r, col: states.get(get_path(r, col["field"]), "none")
    by = (c.get("sort") or {}).get("by_count_of", "full")
    rows.sort(key=lambda r: (-sum(1 for col in cols if state(r, col) == by), str(r[key]).lower()))
    label_w = max([text_w(clip_label(r[key], 28), 13) for r in rows] + [80])
    left, colw, rowh = 44 + label_w + 16, c.get("column_width", 108), 30
    vcol = c.get("value_column")
    w = int(left + colw * len(cols) + (110 if vcol else 24))
    fr = Frame(w, ctx["title"], ctx["subtitle"])
    head_h = 46
    top = fr.top + head_h
    p = fr.parts
    for i, col in enumerate(cols):
        x = left + colw * i + colw / 2
        for j, ln in enumerate(wrap(col["label"], 12, colw - 8)[:2]):
            p.append(f"<text x='{x}' y='{top - 30 + j * 15}' font-size='12' text-anchor='middle' fill='{TEXT}'>{esc(ln)}</text>")
    if vcol:
        p.append(f"<text x='{left + colw * len(cols) + 46}' y='{top - 15}' font-size='12' text-anchor='middle' fill='{TEXT}'>{esc(vcol['label'])}</text>")
    src_field = c.get("cell_source")
    table = []
    for ri, r in enumerate(rows):
        y = top + rowh * ri + rowh / 2
        if ri % 2 == 0:
            p.append(f"<rect x='16' y='{y - rowh / 2}' width='{w - 32}' height='{rowh}' fill='{STRIPE}'/>")
        name = clip_label(r[key], 28)
        p.append(f"<text x='{left - 14}' y='{y + 4}' font-size='13' text-anchor='end' fill='{TEXT}'><title>{esc(r.get('full_name', r[key]))}</title>{esc(name)}</text>")
        if groups.field:
            g = groups.of(r)
            p.append(f"<rect x='24' y='{y - 5}' width='10' height='10' rx='2' fill='{groups.col(r)}'><title>{esc(groups.label(g))}</title></rect>")
        trow = {key: r[key]}
        if groups.field:
            trow[groups.field] = groups.of(r)
        for ci, col in enumerate(cols):
            x = left + colw * ci + colw / 2
            raw = get_path(r, col["field"])
            st = state(r, col)
            tip = f"{r[key]} · {col['label']}: {raw if raw is not None else 'unknown'}"
            if src_field:
                src = get_path(r, f"{src_field}.{col['field'].split('.')[-1]}")
                if src:
                    tip += f" · {src}"
            if st == "full":
                p.append(f"<circle cx='{x}' cy='{y}' r='8' fill='{CATEGORICAL[0]}'><title>{esc(tip)}</title></circle>")
            elif st == "half":
                p.append(f"<g><title>{esc(tip)}</title><circle cx='{x}' cy='{y}' r='7' fill='{SURFACE}' stroke='{CATEGORICAL[0]}' stroke-width='2'/>"
                         f"<path d='M {x} {y - 7} A 7 7 0 0 1 {x} {y + 7} Z' fill='{CATEGORICAL[0]}'/></g>")
            else:
                p.append(f"<g><title>{esc(tip)}</title><rect x='{x - 9}' y='{y - 9}' width='18' height='18' fill='transparent'/>"
                         f"<line x1='{x - 6}' y1='{y}' x2='{x + 6}' y2='{y}' stroke='{NONE_MARK}' stroke-width='2'/></g>")
            trow[col["label"]] = raw
        if vcol:
            v = get_path(r, vcol["field"])
            if v is None:
                p.append(f"<text x='{left + colw * len(cols) + 46}' y='{y + 4}' font-size='13' text-anchor='middle' fill='{TEXT2}'><title>{esc(vcol['label'])}: not published</title>?</text>")
            else:
                p.append(f"<text x='{left + colw * len(cols) + 46}' y='{y + 4}' font-size='13' text-anchor='middle' fill='{TEXT}'>{esc(v)}</text>")
            trow[vcol["label"]] = v
        table.append(trow)
    legend = [{"label": slabels.get("full"), "kind": "dot", "color": CATEGORICAL[0]},
              {"label": slabels.get("half"), "kind": "half", "color": CATEGORICAL[0]},
              {"label": slabels.get("none"), "kind": "dash"}]
    if not any(state(r, col) == "half" for r in rows for col in cols):
        legend.pop(1)
    legend += group_legend(groups, rows, "square")
    return fr.finish(head_h + rowh * len(rows), ctx["note"], legend), table


# ---------------------------------------------------------------- dot_strip
def chart_dot_strip(c, rows, groups, key, ctx):
    pts = ctx["points"]
    series = c.get("series")
    order = c.get("series_order") or sorted({get_path(d, series) for d in pts} - {None})
    scol = {s: CATEGORICAL[i % len(CATEGORICAL)] for i, s in enumerate(order[: len(CATEGORICAL)])}
    names = sorted({d[key] for d in pts}, key=lambda n: (min(d[c["x"]] for d in pts if d[key] == n), n.lower()))
    label_w = max([text_w(clip_label(n, 28), 13) for n in names] + [80])
    left, rowh, plotw = 24 + label_w + 16, 54, c.get("plot_width", 560)
    w = int(left + plotw + 60)
    fr = Frame(w, ctx["title"], ctx["subtitle"])
    top = fr.top + 24
    p = fr.parts
    x0, x1 = c.get("domain") or [min(d[c["x"]] for d in pts), max(d[c["x"]] for d in pts)]
    sx = lambda v: left + (v - x0) / ((x1 - x0) or 1) * plotw
    for t in c.get("ticks") or _nice_ticks(x0, x1):
        p.append(f"<line x1='{sx(t)}' y1='{top - 8}' x2='{sx(t)}' y2='{top + rowh * len(names)}' stroke='{GRID}'/>")
        p.append(f"<text x='{sx(t)}' y='{top + rowh * len(names) + 18}' font-size='12' text-anchor='middle' fill='{TEXT2}'>{esc(fmt(c.get('tick_format', '{v}'), v=t))}</text>")
    for i, n in enumerate(names):
        y = top + rowh * i + rowh / 2
        p.append(f"<text x='{left - 14}' y='{y + 4}' font-size='13' text-anchor='end' fill='{TEXT}'>{esc(clip_label(n, 28))}</text>")
        mine = sorted([d for d in pts if d[key] == n], key=lambda d: d[c["x"]])
        if len(mine) > 1:
            p.append(f"<line x1='{sx(mine[0][c['x']])}' y1='{y}' x2='{sx(mine[-1][c['x']])}' y2='{y}' stroke='{NONE_MARK}' stroke-width='2'/>")
        above_end = -1e9  # right edge of the last label placed above the dots in this row
        for j, d in enumerate(mine):
            col = scol.get(get_path(d, series), GRAY)
            px = sx(d[c['x']])
            p.append(f"<circle cx='{px}' cy='{y}' r='7' fill='{col}' stroke='{SURFACE}' stroke-width='2'><title>{esc(fmt(c.get('tooltip'), **d))}</title></circle>")
            if c.get("point_label"):
                lab = fmt(c['point_label'], **d)
                half = text_w(lab, 10) / 2 + 3
                nxt = sx(mine[j + 1][c['x']]) if j + 1 < len(mine) else 1e9
                if px - half >= above_end:
                    tx, ty, anchor, above_end = px, y - 12, "middle", px + half
                elif px + 10 + 2 * half <= nxt - 8:      # clear space to the right of the dot
                    tx, ty, anchor = px + 10, y + 4, "start"
                else:
                    tx, ty, anchor = px, y + 22, "middle"
                p.append(f"<text x='{tx}' y='{ty}' font-size='10' text-anchor='{anchor}' fill='{TEXT2}'>{esc(lab)}</text>")
    legend = [{"label": s, "kind": "dot", "color": scol[s]} for s in order if s in scol and any(get_path(d, series) == s for d in pts)]
    table = [{k: v for k, v in d.items() if not k.startswith("_")} for d in sorted(pts, key=lambda d: (names.index(d[key]), d[c["x"]]))]
    return fr.finish(24 + rowh * len(names) + 30, ctx["note"], legend), table


def _nice_ticks(lo, hi, n=6):
    span = (hi - lo) or 1
    step = next(m * 10 ** e for e in range(int(math.floor(math.log10(span))) - 1, 12) for m in (1, 2, 2.5, 5) if span / (m * 10 ** e) <= n)
    start = math.floor(lo / step) * step
    return [round(start + step * i, 10) for i in range(int((hi - start) / step) + 1) if start + step * i >= lo - 1e-9]


# ---------------------------------------------------------------- bar
def chart_bar(c, rows, groups, key, ctx):
    vf = c["value"]
    rows.sort(key=lambda r: get_path(r, vf), reverse=c.get("sort", "asc") == "desc")
    vals = sorted(get_path(r, vf) for r in rows)
    cap_src = vals[-1] if vals else 1
    if c.get("clip_outlier", True) and len(vals) > 1 and vals[-2] > 0 and vals[-1] > 4 * vals[-2]:
        cap_src = vals[-2]
    vmax = next(m * 10 ** e for e in range(0, 12) for m in (1, 1.25, 1.5, 2, 2.5, 5) if m * 10 ** e >= cap_src)
    label_w = max([text_w(clip_label(r[key], 28), 13) for r in rows] + [80])
    left, rowh, plotw = 24 + label_w + 16, 28, c.get("plot_width", 560)
    w = int(left + plotw + 240)
    fr = Frame(w, ctx["title"], ctx["subtitle"])
    top = fr.top + 14
    p = fr.parts
    sx = lambda v: left + v / vmax * plotw
    vfmt = c.get("value_format", "{v}")
    for t in _nice_ticks(0, vmax):
        p.append(f"<line x1='{sx(t)}' y1='{top - 6}' x2='{sx(t)}' y2='{top + rowh * len(rows)}' stroke='{GRID}'/>")
        p.append(f"<text x='{sx(t)}' y='{top + rowh * len(rows) + 18}' font-size='12' text-anchor='middle' fill='{TEXT2}'>{esc(fmt(vfmt, v=t))}</text>")
    table, starred = [], False
    for i, r in enumerate(rows):
        y = top + rowh * i
        v = get_path(r, vf)
        star = is_starred(r, vf)
        starred |= star
        p.append(f"<text x='{left - 12}' y='{y + rowh / 2 + 4}' font-size='13' text-anchor='end' fill='{TEXT}'>{esc(clip_label(r[key], 28))}{' *' if star else ''}</text>")
        clipped = v > vmax
        bw = max(sx(min(v, vmax)) - left, 2)
        tip = fmt(c.get("tooltip", "{name}: {v}"), v=v, **{k: x for k, x in r.items() if not isinstance(x, (dict, list))})
        if star and r.get("_override_note"):
            tip += f" [{r['_override_note']}]"
        rr = min(4, bw / 2)
        p.append(f"<path d='M {left} {y + 5} H {left + bw - rr} Q {left + bw} {y + 5} {left + bw} {y + 5 + rr} V {y + rowh - 5 - rr} "
                 f"Q {left + bw} {y + rowh - 5} {left + bw - rr} {y + rowh - 5} H {left} Z' fill='{groups.col(r)}'><title>{esc(tip)}</title></path>")
        if clipped:
            zx = left + bw - 30
            p.append(f"<path d='M {zx} {y + 3} l 6 {rowh - 6} M {zx + 7} {y + 3} l 6 {rowh - 6}' stroke='{SURFACE}' stroke-width='3'/>")
        p.append(f"<text x='{left + bw + 6}' y='{y + rowh / 2 + 4}' font-size='12' fill='{TEXT}'>{esc(fmt(vfmt, v=v))}{' (bar cut, off scale)' if clipped else ''}</text>")
        trow = {key: r[key], "value": v}
        if groups.field:
            trow[groups.field] = groups.of(r)
        for extra in c.get("table_fields", []):
            trow[extra] = get_path(r, extra)
        if star and r.get("_override_note"):
            trow["override_note"] = r["_override_note"]
        table.append(trow)
    note = ctx["note"]
    if starred:
        note = (note + " " if note else "") + "* value set by hand from the source's words (reason in the table view)."
    return fr.finish(14 + rowh * len(rows) + 30, note, group_legend(groups, rows, "square")), table


# ---------------------------------------------------------------- scatter
def chart_scatter(c, rows, groups, key, ctx):
    xf, yf = c["x"], c["y"]
    plotw, ploth = c.get("plot_width", 640), c.get("plot_height", 360)
    left = 40
    ylev = c.get("y_levels")
    right_w = max([text_w(lab, 12) for _, lab in ylev] + [40]) + 24 if ylev else 60
    w = int(left + plotw + right_w + 20)
    fr = Frame(w, ctx["title"], ctx["subtitle"])
    top = fr.top + 18
    p = fr.parts
    xs = [get_path(r, xf) for r in rows]
    lo, hi = c.get("x_domain") or [min(xs), max(xs)]
    if c.get("x_scale") == "log":
        sx = lambda v: left + (math.log10(v) - math.log10(lo)) / ((math.log10(hi) - math.log10(lo)) or 1) * plotw
    else:
        sx = lambda v: left + (v - lo) / ((hi - lo) or 1) * plotw
    if ylev:
        lvals = [v for v, _ in ylev]
        sy = lambda a: top + ploth - (a - min(lvals) + 0.5) / (len(lvals)) * ploth
        for v, lab in ylev:
            p.append(f"<line x1='{left}' y1='{sy(v)}' x2='{left + plotw}' y2='{sy(v)}' stroke='{GRID}'/>")
            p.append(f"<text x='{left + plotw + 10}' y='{sy(v) + 4}' font-size='12' fill='{TEXT2}'>{esc(lab)}</text>")
    else:
        ylo, yhi = c.get("y_domain") or [min(get_path(r, yf) for r in rows), max(get_path(r, yf) for r in rows)]
        sy = lambda a: top + ploth - (a - ylo) / ((yhi - ylo) or 1) * ploth
        for t in _nice_ticks(ylo, yhi):
            p.append(f"<line x1='{left}' y1='{sy(t)}' x2='{left + plotw}' y2='{sy(t)}' stroke='{GRID}'/>")
            p.append(f"<text x='{left + plotw + 10}' y='{sy(t) + 4}' font-size='12' fill='{TEXT2}'>{esc(fmt(c.get('y_tick_format', '{v}'), v=t))}</text>")
    for t, lab in c.get("x_ticks") or [(t, fmt(c.get("x_tick_format", "{v}"), v=t)) for t in _nice_ticks(lo, hi)]:
        p.append(f"<line x1='{sx(t)}' y1='{top}' x2='{sx(t)}' y2='{top + ploth}' stroke='{GRID}'/>")
        p.append(f"<text x='{sx(t)}' y='{top + ploth + 18}' font-size='12' text-anchor='middle' fill='{TEXT2}'>{esc(lab)}</text>")
    if c.get("x_label"):
        p.append(f"<text x='{left + plotw / 2}' y='{top + ploth + 40}' font-size='12' text-anchor='middle' fill='{TEXT}'>{esc(c['x_label'])}</text>")
    # overlap groups: same y, x within 10 px -> stack vertically
    placed = []
    for r in sorted(rows, key=lambda r: (get_path(r, yf), get_path(r, xf), str(r[key]).lower())):
        x, y = sx(get_path(r, xf)), sy(get_path(r, yf))
        stack = [q for q in placed if abs(q["x"] - x) < 10 and q["y0"] == y]
        placed.append({"r": r, "x": x, "y0": y, "k": len(stack)})
    for grp in {(round(q["y0"]), round(q["x"] / 10)) for q in placed}:
        members = [q for q in placed if (round(q["y0"]), round(q["x"] / 10)) == grp]
        for q in members:
            q["y"] = q["y0"] + (q["k"] - (len(members) - 1) / 2) * 15
    boxes = [(q["x"] - 7, q["y"] - 7, q["x"] + 7, q["y"] + 7) for q in placed]
    collisions, starred = 0, False
    for q in placed:
        r, x, y = q["r"], q["x"], q["y"]
        hl = groups.highlight is not None and groups.of(r) == groups.highlight
        star = (is_starred(r, xf) or is_starred(r, yf)) and r.get("_source") != "overrides"
        starred |= star
        label = clip_label(r[key], 26) + (" *" if star else "")
        tip = fmt(c.get("tooltip", "{name}"), **{k: v for k, v in r.items() if not isinstance(v, (dict, list))})
        if r.get("_override_note"):
            tip += f" [{r['_override_note']}]"
        if hl:
            p.append(f"<circle cx='{x}' cy='{y}' r='9' fill='{SURFACE}' stroke='{TEXT}' stroke-width='3'><title>{esc(tip)}</title></circle><circle cx='{x}' cy='{y}' r='3' fill='{TEXT}'/>")
        else:
            p.append(f"<circle cx='{x}' cy='{y}' r='6' fill='{groups.col(r)}' stroke='{SURFACE}' stroke-width='2'><title>{esc(tip)}</title></circle>")
        size, lw = (12, text_w(label, 12, bold=hl))
        gap = 16 if hl else 11
        cands = [(x + gap, y + 4, "start", (x + gap - 1, y - 7, x + gap + lw, y + 6)),
                 (x - gap, y + 4, "end", (x - gap - lw, y - 7, x - gap + 1, y + 6)),
                 (x, y - 12, "middle", (x - lw / 2, y - 22, x + lw / 2, y - 9)),
                 (x, y + 21, "middle", (x - lw / 2, y + 10, x + lw / 2, y + 24))]
        own = (x - 7, y - 7, x + 7, y + 7)
        best = None
        for tx, ty, anchor, bb in cands:
            inside = bb[0] >= 4 and bb[2] <= w - 4
            if inside and not any(_overlap(bb, o) for o in boxes if o != own):
                best = (tx, ty, anchor, bb)
                break
        if best is None:
            collisions += 1
            best = cands[0]
        boxes.append(best[3])
        weight = " font-weight='700'" if hl else ""
        p.append(f"<text x='{best[0]}' y='{best[1]}' font-size='{size if hl else 11}'{weight} text-anchor='{best[2]}' fill='{TEXT}'>{esc(label)}</text>")
    if collisions:
        warn(f"{ctx['id']}: {collisions} label(s) could not be placed without overlap; check the screenshot (widen plot_width or shorten names)")
    table = []
    for q in placed:
        r = q["r"]
        trow = {key: r[key]}
        if groups.field:
            trow[groups.field] = groups.of(r)
        trow[xf] = get_path(r, xf)
        trow[yf] = get_path(r, yf)
        for extra in c.get("table_fields", []):
            trow[extra] = get_path(r, extra)
        if r.get("_override_note"):
            trow["override_note"] = r["_override_note"]
        table.append(trow)
    note = ctx["note"]
    if starred and "*" not in (note or ""):
        note = (note + " " if note else "") + "* value set by hand from the source's words (reason in the table view)."
    return fr.finish(18 + ploth + (48 if c.get("x_label") else 26), note, group_legend(groups, rows, "dot")), table


def _overlap(a, b) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


# ---------------------------------------------------------------- heatmap
def chart_heatmap(c, rows, groups, key, ctx):
    cols, want = c["columns"], c["state"]
    want = want if isinstance(want, list) else [want]
    fams = [g for g in groups.present(rows) if g != groups.highlight or c.get("include_highlight")]
    label_w = max([text_w(f"{groups.label(g)} (99)", 13) for g in fams] + [80])
    left, colw, rowh = 24 + label_w + 16, c.get("column_width", 150), 64
    w = int(left + colw * len(cols) + 40)
    fr = Frame(w, ctx["title"], ctx["subtitle"])
    top = fr.top + 34
    p = fr.parts
    for ci, col in enumerate(cols):
        p.append(f"<text x='{left + colw * ci + colw / 2}' y='{top - 14}' font-size='13' text-anchor='middle' fill='{TEXT}'>{esc(col['label'])}</text>")
    table = []
    for ri, g in enumerate(fams):
        rs = [r for r in rows if groups.of(r) == g]
        y = top + rowh * ri
        p.append(f"<text x='{left - 14}' y='{y + rowh / 2 + 4}' font-size='13' text-anchor='end' fill='{TEXT}'>{esc(groups.label(g))} ({len(rs)})</text>")
        for ci, col in enumerate(cols):
            does = [r[key] for r in rs if get_path(r, col["field"]) in want]
            share = len(does) / len(rs) if rs else 0
            fill = SEQUENTIAL[min(int(round(share * (len(SEQUENTIAL) - 1))), len(SEQUENTIAL) - 1)]
            ink = "#ffffff" if share >= 0.6 else TEXT
            tip = f"{groups.label(g)} · {col['label']}: {len(does)} of {len(rs)}" + (f" ({', '.join(does)})" if does else "")
            x = left + colw * ci
            p.append(f"<rect x='{x + 2}' y='{y + 2}' width='{colw - 4}' height='{rowh - 4}' rx='4' fill='{fill}'><title>{esc(tip)}</title></rect>")
            p.append(f"<text x='{x + colw / 2}' y='{y + rowh / 2 + 5}' font-size='15' font-weight='600' text-anchor='middle' fill='{ink}'>{len(does)} / {len(rs)}</text>")
            table.append({"group": g, "column": col["label"], "count": len(does), "of": len(rs), "who": does})
    return fr.finish(34 + rowh * len(fams), ctx["note"], None), table


RENDERERS = {"dot_matrix": chart_dot_matrix, "dot_strip": chart_dot_strip, "bar": chart_bar,
             "scatter": chart_scatter, "heatmap": chart_heatmap}


# ---------------------------------------------------------------- build
def build(spec_path: Path, png: bool = True) -> dict:
    WARNINGS.clear()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out_dir = spec_path.parent
    run_dir = (out_dir / spec.get("run_dir", "..")).resolve()
    key = (spec.get("rows") or {}).get("key", "name")
    rows = load_rows(spec, run_dir)
    for issue in check_types(rows, (spec.get("rows") or {}).get("types")):
        warn(f"row contract: {issue}")
    groups = Groups(spec.get("groups"))
    for r in rows:
        if groups.field:
            groups.col(r)  # surfaces unmapped group values once, up front
    gstats = compute_stats(spec.get("stats"), rows)
    charts = spec.get("charts") or []
    if not charts:
        raise SpecError("the spec has no charts; a run with nothing to chart writes 'No charts: <reason>' in the report instead")
    have_png = png and shutil.which("rsvg-convert")
    if png and not have_png:
        warn("rsvg-convert not found: SVG only (brew install librsvg); the report HTML embeds the SVG either way")
    data, claims = {"rows_used": len(rows), "names": [r[key] for r in rows]}, {}
    for c in charts:
        cid, ctype = c.get("id"), c.get("type")
        if not cid or ctype not in RENDERERS:
            raise SpecError(f"chart needs an id and a type in {sorted(RENDERERS)}: {c}")
        crow = _filter(rows, c.get("filter"))
        ctx = {"id": cid}
        if ctype == "dot_strip":
            pts = []
            for r in crow:
                for pnt in get_path(r, c["points"]) or []:
                    if not isinstance(pnt, dict) or not isinstance(pnt.get(c["x"]), (int, float)):
                        continue
                    if c.get("series_order") and pnt.get(c.get("series")) not in c["series_order"]:
                        continue
                    pts.append({key: r[key], **{k: v for k, v in pnt.items()}})
            ctx["points"] = pts
            stat_rows = pts
        else:
            stat_rows = crow
        if not stat_rows:
            warn(f"{cid}: no rows pass this chart's filter; chart skipped")
            continue
        stats = {**gstats, **compute_stats(c.get("stats"), stat_rows), "n_entities": len({r[key] for r in stat_rows})}
        for fld in ("title", "subtitle", "note"):
            ctx[fld] = fmt(c.get(fld), **stats)
        _lint_title(cid, c.get("title", ""), c.get("title_literal_ok"))
        svg, table = RENDERERS[ctype](c, crow, groups, key, ctx)
        (out_dir / f"{cid}.svg").write_text(svg, encoding="utf-8")
        if have_png:
            subprocess.run(["rsvg-convert", "-z", "2", "-o", str(out_dir / f"{cid}.png"), str(out_dir / f"{cid}.svg")], check=True)
        data[cid] = table
        claims[cid] = {"type": ctype, "title": ctx["title"], "subtitle": ctx["subtitle"], "note": ctx["note"],
                       "title_template": c.get("title"), "stats": stats, "rows_plotted": len(table)}
    (out_dir / "data.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    (out_dir / "claims.json").write_text(json.dumps(claims, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"charts": list(claims), "rows": len(rows), "warnings": list(WARNINGS), "out_dir": str(out_dir)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("spec")
    b.add_argument("--no-png", action="store_true")
    r = sub.add_parser("rows")
    r.add_argument("spec")
    ck = sub.add_parser("check", help="Phase 2 exit: validate the pillars' rows against the contract; exit 1 on any problem")
    ck.add_argument("spec")
    a = ap.parse_args(argv)
    try:
        sp = Path(a.spec).resolve()
        if a.cmd == "check":
            spec = json.loads(sp.read_text())
            WARNINGS.clear()
            rows = load_rows(spec, (sp.parent / spec.get("run_dir", "..")).resolve())
            problems = list(WARNINGS) + check_types(rows, (spec.get("rows") or {}).get("types"))
            key = (spec.get("rows") or {}).get("key", "name")
            print(json.dumps({"rows": len(rows), "names": [r[key] for r in rows], "problems": problems}, indent=1, ensure_ascii=False))
            return 1 if problems else 0
        if a.cmd == "rows":
            spec = json.loads(sp.read_text())
            print(json.dumps(load_rows(spec, (sp.parent / spec.get("run_dir", "..")).resolve()), indent=1, ensure_ascii=False))
            return 0
        res = build(sp, png=not a.no_png)
        print(json.dumps(res, indent=1, ensure_ascii=False))
        return 0
    except (SpecError, FileNotFoundError, json.JSONDecodeError, KeyError) as e:
        print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
