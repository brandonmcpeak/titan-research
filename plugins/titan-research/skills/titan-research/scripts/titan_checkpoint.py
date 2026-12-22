#!/usr/bin/env python3
"""titan_checkpoint.py: idempotent disk checkpoints for Titan research runs.

The file IS the checkpoint. A pillar (or any stage artifact) counts as done only
when it is on disk AND ends with a valid completion marker whose hash matches the
body. A file without the marker (a killed writer, a half-finished hand edit) is
"partial" and gets re-run, never trusted.

Subcommands
  init   --run-dir D --units P1:slug,P2:slug [--brief FILE] [--topic T] [--date YYYY-MM-DD] [--force]
         Write D/RUN_STATE.json (the unit list, plus the brief's path and hash).
         Same list again = no-op, except that a new --brief path is recorded.
  write  --run-dir D --unit P1 [--force] [--no-sources-check]   (body on stdin)
         Atomic write of D/pillars/<P1>_<slug>.md plus the marker. Refuses to
         overwrite a complete checkpoint unless --force.
  status --run-dir D [--json]
         done / partial / pending per unit, plus `stale`: done units sealed under
         a different brief hash than the brief has now (intact, maybe not
         current; the orchestrator decides whether to re-run). The brief's
         front-matter lines that filing changes (status, research_completed,
         research_report) are not part of the hash, so filing does not make sealed pillars stale. A brief renamed
         for its new status is found by itself; if it cannot be found, status says so
         and cannot judge what is stale. Always exit 0. Feed `pending` to the
         dispatcher (Agent tool) or pass `done` into a workflow via `args`.
  seal   FILE
         Append the marker to an existing finished artifact (report, harvest).
  check  FILE
         Exit 0 = complete, 1 = partial (no valid marker), 2 = missing.

Reference: references/idempotent-checkpoints.md. Stdlib only.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile

STATE_FILE = "RUN_STATE.json"
PILLAR_DIR = "pillars"
MARKER_RE = re.compile(r"^<!-- titan:checkpoint unit=(\S+) sha256=([0-9a-f]{12})(?: brief=([0-9a-f]{12}))? -->$")


def _digest(body):
    return hashlib.sha256(body.rstrip().encode("utf-8")).hexdigest()[:12]


def _split(text):
    """Return (body, marker_match or None). Marker must be the last non-empty line."""
    lines = text.rstrip().split("\n")
    if lines and MARKER_RE.match(lines[-1].strip()):
        return "\n".join(lines[:-1]), MARKER_RE.match(lines[-1].strip())
    return text, None


def file_state(path, with_brief=False):
    state, brief = "missing", None
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            body, m = _split(fh.read())
        if m and m.group(2) == _digest(body):
            state, brief = "complete", m.group(3)
        else:
            state = "partial"
    return (state, brief) if with_brief else state


# Filing the report changes these front-matter lines of the brief (report-standardization.md, Phase 4). That is
# bookkeeping, not a change to what the pillars were asked, so they are left out of the hash.
FM_FILING_RE = re.compile(r"^(?:status|research_completed|research_report):[^\n]*\n?", re.M)
FM_STATUS_RE = re.compile(r"^status:[^\n]*$", re.M)
# Older seals hashed the whole brief. Their status value is unknown, so
# a legacy seal is matched against the current brief with each of these values put back.
LEGACY_STATUSES = ("Draft", "Approved", "Active", "Titan-Ready", "TITAN-READY", "WIP",
                   "in-progress", "Research-Complete", "RESEARCH-COMPLETE", "Complete")


def _frontmatter_span(text):
    """(start, end) of the YAML front matter body, or None."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    return (4, end) if end != -1 else None


def _strip(text, lines=FM_FILING_RE):
    span = _frontmatter_span(text)
    if not span:
        return text
    a, b = span
    return text[:a] + lines.sub("", text[a:b]).rstrip("\n") + text[b:]


# The brief's file name carries its status, so filing renames it: BRIEF_topic_DRAFT_v1_... -> BRIEF_topic_VALIDATED_v1_...
NAME_STATUS_RE = re.compile(r"_(?:DRAFT|VALIDATED|TITAN-READY|RESEARCH-COMPLETE)(?=_)")


def _brief_path(state):
    """The brief as recorded, or the one file beside it that differs only in the status word of its name."""
    p = state.get("brief")
    if not p or os.path.isfile(p):
        return p or None
    folder, name = os.path.split(p)
    if not NAME_STATUS_RE.search(name) or not os.path.isdir(folder):
        return None
    same = [f for f in os.listdir(folder) if NAME_STATUS_RE.sub("_", f) == NAME_STATUS_RE.sub("_", name)]
    return os.path.join(folder, same[0]) if len(same) == 1 else None


def _brief_text(state):
    p = _brief_path(state)
    if not p:
        return None
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def _brief_sha(state):
    text = _brief_text(state)
    return None if text is None else _digest(_strip(text))


def _status_only_shas(text):
    """Hashes the brief would have had under a different front-matter status value,
    computed the older way (whole file). Lets a legacy seal survive a status flip."""
    shas = {_digest(text)}
    span = _frontmatter_span(text)
    if not span or not FM_STATUS_RE.search(text[span[0]:span[1]]):
        return shas
    a, b = span
    shas.add(_digest(text[:a] + re.sub(r"^status:[^\n]*\n?", "", text[a:b], flags=re.M) + text[b:]))      # sealed when only `status:` was left out
    for s in LEGACY_STATUSES:
        fm = FM_STATUS_RE.sub(f"status: {s}", text[a:b], count=1)
        shas.add(_digest(text[:a] + fm + text[b:]))
    return shas


def _atomic_write(path, text):
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp_", suffix=".md")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _with_marker(unit, body, brief=None):
    body = body.rstrip()
    tail = f" brief={brief}" if brief else ""
    return f"{body}\n\n<!-- titan:checkpoint unit={unit} sha256={_digest(body)}{tail} -->\n"


def _load_state(run_dir):
    p = os.path.join(run_dir, STATE_FILE)
    if not os.path.isfile(p):
        sys.exit(f"ERROR: no {STATE_FILE} in {run_dir}; run `init` first")
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def _unit_path(run_dir, unit):
    return os.path.join(run_dir, PILLAR_DIR, f"{unit['id']}_{unit['name']}.md")


def cmd_init(a):
    units = []
    for tok in [t for t in a.units.split(",") if t.strip()]:
        uid, _, name = tok.strip().partition(":")
        if not re.fullmatch(r"[A-Za-z0-9-]+", uid) or not re.fullmatch(r"[a-z0-9-]+", name or "x"):
            sys.exit(f"ERROR: bad unit '{tok}' (want ID:kebab-slug)")
        units.append({"id": uid, "name": name or uid.lower()})
    if len({u["id"] for u in units}) != len(units):
        sys.exit("ERROR: duplicate unit ids")
    brief = os.path.abspath(a.brief) if a.brief else None
    if brief and not os.path.isfile(brief):
        sys.exit(f"ERROR: brief {a.brief} not found")
    state = {"schema": 1, "topic": a.topic, "date": a.date, "units": units, "brief": brief}
    p = os.path.join(a.run_dir, STATE_FILE)
    if os.path.isfile(p) and not a.force:
        with open(p, encoding="utf-8") as fh:
            old = json.load(fh)
        if old.get("units") == units:
            if brief and old.get("brief") != brief:
                _atomic_write(p, json.dumps({**old, "brief": brief}, indent=2) + "\n")
                print(f"ok: {p} keeps its units and now points at {brief}")
                return 0
            print(f"ok: {p} already initialized with the same units (no-op)")
            return 0
        sys.exit(f"ERROR: {p} exists with a different unit list; pass --force to replace")
    os.makedirs(os.path.join(a.run_dir, PILLAR_DIR), exist_ok=True)
    _atomic_write(p, json.dumps(state, indent=2) + "\n")
    print(f"ok: initialized {p} ({len(units)} units)")
    return 0


NO_BRIEF = "warning: the brief is not at {}: cannot tell which finished units are stale. Run init again with --brief and its new path."


def cmd_write(a):
    state = _load_state(a.run_dir)
    unit = next((u for u in state["units"] if u["id"] == a.unit), None)
    if unit is None:
        sys.exit(f"ERROR: unit {a.unit} not in {STATE_FILE}")
    body = sys.stdin.read()
    if not body.strip():
        sys.exit("ERROR: empty body on stdin; nothing written")
    if not a.no_sources_check and not re.search(r"^##\s+Sources\b", body, re.M):
        sys.exit("ERROR: body has no '## Sources' section (pillar schema); nothing written")
    path = _unit_path(a.run_dir, unit)
    if file_state(path) == "complete" and not a.force:
        print(f"skip: {path} is already a complete checkpoint (use --force to replace)")
        return 0
    if state.get("brief") and not _brief_path(state):
        print(NO_BRIEF.format(state["brief"]), file=sys.stderr)
    _atomic_write(path, _with_marker(unit["id"], body, _brief_sha(state)))
    print(f"ok: wrote {path}")
    return 0


def cmd_status(a):
    state = _load_state(a.run_dir)
    out = {"run_dir": os.path.abspath(a.run_dir), "topic": state.get("topic"),
           "done": [], "partial": [], "pending": [], "stale": [], "files": {}}
    now = _brief_sha(state)
    out["brief_missing"] = bool(state.get("brief")) and now is None
    text = _brief_text(state)
    current = ({now} | _status_only_shas(text)) if now else set()
    for u in state["units"]:
        path = _unit_path(a.run_dir, u)
        s, sealed_under = file_state(path, with_brief=True)
        bucket = {"complete": "done", "partial": "partial", "missing": "pending"}[s]
        out[bucket].append(u["id"])
        out["files"][u["id"]] = path
        if s == "complete" and now and sealed_under and sealed_under not in current:
            out["stale"].append(u["id"])
        if s == "complete":
            out.setdefault("depth", {})[u["id"]] = pillar_depth(path)
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        print(f"run: {out['run_dir']}")
        for k in ("done", "partial", "pending"):
            print(f"  {k:8} {', '.join(out[k]) or '-'}")
        if out["brief_missing"]:
            print("  " + NO_BRIEF.format(state["brief"]))
        if out["stale"]:
            print(f"  stale    {', '.join(out['stale'])}  (sealed under an older brief; decide: keep or re-run)")
        if out["partial"]:
            print("  note: partial = file without a valid marker; re-run those units")
        short = {k: v for k, v in (out.get("depth") or {}).items() if v["flag"]}
        if out.get("depth"):
            print("  depth    " + ", ".join(f"{k} {v['searches_run'] if v['searches_run'] is not None else '?'}"
                                        for k, v in out["depth"].items()) + "  (searches_run per pillar)")
        if short:
            print("  shallow  " + ", ".join(f"{k} ({v['flag']})" for k, v in short.items())
                  + "  (search-angle floor: agent-allocation.md; say so in the Research Success Report)")
    return 0


def pillar_depth(path):
    """Read the search-angle floor fields a pillar reports. Never fails a status call."""
    try:
        with open(path, encoding="utf-8") as fh:
            head = fh.read(6000)
    except OSError:
        return {"searches_run": None, "angles_run": None, "floor_met": None, "flag": "unreadable"}
    def num(key):
        m = re.search(rf"^\s*{key}\s*:\s*(\d+)", head, re.M)
        return int(m.group(1)) if m else None
    fm = re.search(r"^\s*floor_met\s*:\s*(true|false)", head, re.M | re.I)
    d = {"searches_run": num("searches_run"), "angles_run": num("angles_run"),
         "floor_met": (fm.group(1).lower() == "true") if fm else None}
    if d["searches_run"] is None:
        d["flag"] = "no searches_run reported"
    elif d["floor_met"] is False:
        d["flag"] = "floor_met false"
    elif d["angles_run"] is not None and d["angles_run"] < 8:
        d["flag"] = f"{d['angles_run']} angles, floor is 8"
    else:
        d["flag"] = None
    return d


def cmd_seal(a):
    if not os.path.isfile(a.file):
        sys.exit(f"ERROR: {a.file} not found")
    with open(a.file, encoding="utf-8") as fh:
        body, m = _split(fh.read())
    unit = os.path.splitext(os.path.basename(a.file))[0][:60]
    unit = re.sub(r"\s+", "-", unit)
    _atomic_write(a.file, _with_marker(unit, body))
    print(f"ok: sealed {a.file}")
    return 0


def cmd_check(a):
    s = file_state(a.file)
    print(s)
    return {"complete": 0, "partial": 1, "missing": 2}[s]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("init"); p.add_argument("--run-dir", required=True); p.add_argument("--units", required=True)
    p.add_argument("--brief"); p.add_argument("--topic"); p.add_argument("--date"); p.add_argument("--force", action="store_true")
    p = sp.add_parser("write"); p.add_argument("--run-dir", required=True); p.add_argument("--unit", required=True)
    p.add_argument("--force", action="store_true"); p.add_argument("--no-sources-check", action="store_true")
    p = sp.add_parser("status"); p.add_argument("--run-dir", required=True); p.add_argument("--json", action="store_true")
    p = sp.add_parser("seal"); p.add_argument("file")
    p = sp.add_parser("check"); p.add_argument("file")
    a = ap.parse_args(argv)
    return {"init": cmd_init, "write": cmd_write, "status": cmd_status,
            "seal": cmd_seal, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
