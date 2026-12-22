#!/usr/bin/env python3
"""Design parity engine tests (free tier): a clean pair passes, every planted defect is caught, the proof fails closed.

One fixture app (tests/parity/fixture.html) plays both sides in three routing modes (hash, query, and path over a
local HTTP server). `mut=none` is the prototype; `mut=broken` plants one defect of each kind.
  A. hash <-> hash, personas `same` and `broken`, light and dark: every defect caught, the register applied
     (departure, no-effect, manual, invalid entry, missing record), the proof FAILs and lists classified rows.
  B. hash <-> path in a scratch git repo, persona `same`: nothing open; PENDING until the structured visual
     review is complete, then PASS; FAIL on a partial selection, uncommitted product changes, a product
     commit after the evidence, a missing cell, and evidence from an older config.
  C. hash <-> query in a scratch git repo: nothing open; FAIL when the click-through is capped.
Usage: python tests/parity/run_parity.py      Requires: Python 3.9+, git, playwright (chromium), pyyaml (init check only).
"""
import http.server
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import threading

HERE = pathlib.Path(__file__).resolve().parent
ENGINE = HERE.parents[1] / "plugins" / "ai-team-sdlc" / "skills" / "ait-design-parity" / "scripts" / "parity.py"
FIXTURE = HERE / "fixture.html"
NO_EFFECT = {"id": "N-1", "kind": "no-effect", "match": r"click '(Refresh|Cards)': unverified", "reason": "no visible effect in the prototype either"}
MANUAL = {"id": "M-1", "kind": "manual", "match": r"click 'Sign out': skipped", "reason": "signed out by hand on both sides", "record": "decisions/M-1.md"}
CLEAN_OK = {("unverified", "Refresh"), ("unverified", "Cards"), ("skipped", "Sign out")}


def run(args, cwd):
    p = subprocess.run([sys.executable, str(ENGINE)] + args, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return p.returncode, p.stdout + p.stderr


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=parity", "-c", "user.email=parity@example.invalid", *args], cwd=cwd, check=True, capture_output=True)


def scratch_repo(d):
    """A product repository: committed, with the evidence folder ignored."""
    git(d, "init", "-q")
    (d / ".gitignore").write_text("out/\n", encoding="utf-8")
    (d / "product.txt").write_text("v1\n", encoding="utf-8")
    git(d, "add", "-A")
    git(d, "commit", "-qm", "product v1")


def serve():
    body = FIXTURE.read_bytes()

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            ok = self.path.startswith("/app")
            self.send_response(200 if ok else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body if ok else b"not found")

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def config(app, personas, themes, register):
    return {
        "prototype": {"base": FIXTURE.as_uri(), "route": "hash", "query": "mut=none&theme={theme}", "ready": "h1", "wait_ms": 120},
        "app": {**app, "ready": "h1", "wait_ms": 120},
        "personas": personas, "themes": themes, "viewports": [[900, 700]],
        "scope": "main", "exclude": ["footer"], "skip_clicks": ["^Sign out$"],
        "pages": {"home": {"prototype": "/", "app": "/"}, "details": {"prototype": "/details", "app": "/details"},
                  "help": {"prototype": {"route": "/", "after": ["document.getElementById('help').click()"]},
                           "app": {"route": "/", "after": ["document.getElementById('help').click()"]}}},
        "departures": register, "out": "out", "settle_ms": 250,
    }


def cell(o, name):
    p = o / f"cell-{name}~900x700.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def rows(ev):
    k = ev.get("clicks") or {}
    return k.get("rows", []) if isinstance(k, dict) else []


def clean_cell_problems(ev, label):
    c, a, k = ev.get("capture", {}), ev.get("audit", {}), rows(ev)
    if not c or "audit" not in ev or not k:
        return [f"{label}: missing stages"]
    out = []
    for key in ("only_prototype", "only_app", "renamed", "disabled_differs", "new_errors", "text_removed", "text_added", "structure", "style"):
        if c.get(key):
            out.append(f"{label}: clean pair reported {key} {c[key][:3]}")
    if a.get("new_failures"):
        out.append(f"{label}: clean pair reported contrast failures")
    bad = [(r["name"], r["result"], r.get("why")) for r in k if r["result"] != "match" and (r["result"], r["name"]) not in CLEAN_OK]
    if bad:
        out.append(f"{label}: clean clicks not matching: {bad[:3]}")
    return out


def proof_of(d):
    p = d / "out" / "proof.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def fill_review(path, verdict="pass", finding=None):
    doc = json.loads(path.read_text(encoding="utf-8"))
    for name, c in doc["cells"].items():
        c["reviewed"] = True
    if finding:
        next(iter(doc["cells"].values()))["findings"] = [finding]
    doc["verdict"] = verdict
    path.write_text(json.dumps(doc), encoding="utf-8")


def main():
    failures = []
    sys.path.insert(0, str(ENGINE.parent))
    import parity  # noqa: E402
    if parity.mask_error("HTTP 500 GET /api/items/42", {"volatile": []}) == parity.mask_error("HTTP 404 GET /api/items/7", {"volatile": []}):
        failures.append("a 500 and a 404 mask to the same error")
    srv = serve()
    port = srv.server_address[1]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        # init writes a starter config (YAML, or JSON for *.json) and refuses to overwrite it.
        code, out = run(["init", "-c", "starter.yml"], tmp)
        if code != 0 or not (tmp / "starter.yml").exists():
            failures.append(f"init did not write starter.yml: {out[-300:]}")
        if run(["init", "-c", "starter.yml"], tmp)[0] == 0:
            failures.append("init overwrote an existing config")
        if run(["init", "-c", "starter.json"], tmp)[0] != 0 or "prototype" not in json.loads((tmp / "starter.json").read_text(encoding="utf-8")):
            failures.append("init did not write a JSON starter for a .json name")
        try:
            import yaml
            if not {"prototype", "app", "pages", "personas"} <= set(yaml.safe_load((tmp / "starter.yml").read_text(encoding="utf-8"))):
                failures.append("starter config lacks a required section")
        except ImportError:
            pass

        # ---------------------------------------------------------------- A. hash <-> hash, clean and broken
        a = tmp / "a"
        (a / "decisions").mkdir(parents=True)
        (a / "decisions" / "D-1.md").write_text("# D-1 accepted\n", encoding="utf-8")
        (a / "register.json").write_text(json.dumps([
            {"id": "D-1", "kind": "departure", "pages": ["home"], "match": "only in implementation: Debug", "reason": "debug aid kept", "record": "decisions/D-1.md"},
            NO_EFFECT,
            {"id": "N-2", "kind": "no-effect", "match": r"click 'Help'", "reason": "a no-effect entry must not close a differing click"},
            {"id": "X-1", "kind": "bogus", "match": "x", "reason": "invalid kind"},
            {"id": "D-2", "kind": "departure", "match": "never-matches", "reason": "record missing", "record": "decisions/missing.md"},
            {"id": "D-3", "kind": "departure", "match": "never-matches", "reason": "record is not a file", "record": "ADR-012"},
        ]), encoding="utf-8")
        (a / "parity.json").write_text(json.dumps(config(
            {"base": FIXTURE.as_uri(), "route": "hash", "query": "mut={mut}&theme={theme}"},
            {"same": {"app": {"mut": "none"}}, "broken": {"app": {"mut": "broken"}}}, ["light", "dark"], "register.json")), encoding="utf-8")
        code, out = run(["all", "-c", "parity.json"], a)
        print(out)
        if code != 1:
            failures.append(f"A: report exit {code}, expected 1 (FAIL)")
        o = a / "out"
        for theme in ("light", "dark"):
            for page in ("home", "details", "help"):
                failures += clean_cell_problems(cell(o, f"same~{page}~{theme}"), f"A same/{page}/{theme}")

        ev = cell(o, "broken~home~dark")
        c, au = ev.get("capture", {}), ev.get("audit", {})
        by = {r["name"]: r for r in rows(ev)}
        hp = cell(o, "broken~help~dark")

        def why(name, result="differs"):
            r = by.get(name, {})
            return r.get("why", "") if r.get("result") == result else ""

        expect = {
            "missing control (Settings)": "Settings" in c.get("only_prototype", []),
            "extra control (Debug)": "Debug" in c.get("only_app", []),
            "wrong route (Open details)": "route" in why("Open details"),
            "dead overlay (Help, portaled outside main)": "overlay" in why("Help"),
            "stuck tab (Table)": "state" in why("Table"),
            "lost status message (Save)": "status" in why("Save"),
            "different status value (Publish: Published vs Permission denied)": "'Published' vs 'Permission denied'" in why("Publish"),
            "console error raised by a click (Publish)": "console error after the click" in why("Publish"),
            "content changed differently (Load more)": "content changed differently" in why("Load more"),
            "disabled differs (Archive)": "Archive" in c.get("disabled_differs", []) and by.get("Archive", {}).get("result") == "differs",
            "missing in click-through (Settings)": by.get("Settings", {}).get("result") == "missing",
            "changed copy (Welcome back)": "Welcome back" in " ".join(c.get("text_removed", [])),
            "new console error": any("broken build" in e for e in c.get("new_errors", [])),
            "dark-only contrast failure": any("Low contrast note" in f["text"] for f in au.get("new_failures", [])),
            "renamed control paired (Export 12 items -> Export all 14 items)": any(p == "Export 12 items" and q == "Export all 14 items" for p, q, _ in c.get("renamed", []))
            and by.get("Export 12 items", {}).get("result") == "match",
            "real data is not a defect (Item 1 vs Order 7781, Ada vs Zed, one row vs two)": c.get("data_changed", 0) > 0
            and not any(re.search(r"Item|Order|Ada|Zed", x) for x in c.get("only_prototype", []) + c.get("only_app", []) + c.get("text_removed", []) + c.get("text_added", []))
            and not any("Item" in p or "Order" in q for p, q, _ in c.get("renamed", [])),
            "a data control pairs by position and clicks (Open)": by.get("Open", {}).get("result") == "match",
            "row action renamed and a later row lost its action (Edit -> Delete, row 2 empty)":
                any("item 1 carries [a, a:Edit] vs [a, a:Delete]" in s and "(2 items differ)" in s for s in c.get("structure", [])),
            "short linked record names are data, not actions (Ada Lovelace vs Zed Quill)": not any("Ada" in s or "Zed" in s for s in c.get("structure", [])),
            "a list only in the prototype (Tags)": any("'Tags'" in s and "only in the prototype" in s for s in c.get("structure", [])),
            "a restyled card with no control inside (list item background, radius)": any(s.startswith("list") and "background-color" in s and "border-radius" in s for s in c.get("style", [])),
            "a data row's link to another record is the same outcome (Edit)": by.get("Edit", {}).get("result") == "match",
            "style differs (Save: colour, background, radius)": any(s.startswith("'Save'") and "background-color" in s and "border-radius" in s for s in c.get("style", [])),
            "renamed under a shared test id (Pin -> Keep)": any(p == "Pin" and q == "Keep" for p, q, _ in c.get("renamed", [])),
            "aria-labelledby name (Zoom in) clicks and matches": by.get("Zoom in", {}).get("result") == "match",
            "label-for name (Search) pairs as a field": by.get("Search", {}).get("result") == "match",
            "a native checkbox that won't check (Notify me)": by.get("Notify me", {}).get("result") == "differs" and "state" in by.get("Notify me", {}).get("why", ""),
            "no effect on either side is unverified (Refresh)": by.get("Refresh", {}).get("result") == "unverified",
            "skip_clicks is skipped, not clicked (Sign out)": by.get("Sign out", {}).get("result") == "skipped",
            "page-level after state: portaled Close missing": "Close" in hp.get("capture", {}).get("only_prototype", []),
            "untouched page matches (details)": not cell(o, "broken~details~dark").get("capture", {}).get("only_prototype"),
            "light theme has no dark-only contrast failure": not cell(o, "broken~home~light").get("audit", {}).get("new_failures"),
        }
        failures += [f"A broken: not caught: {k}" for k, ok in expect.items() if not ok]
        proof = proof_of(a)
        for label, needle in (("FAIL verdict", "**Verdict: FAIL.**"),
                              ("classified departure row with its record", "| only in implementation: Debug | (a) | D-1 | debug aid kept | decisions/D-1.md |"),
                              ("classified no-effect row", "| no effect | N-1 |"),
                              ("invalid register entry listed", "invalid entry X-1"),
                              ("missing record file listed", "invalid entry D-2: record file not found"),
                              ("non-file record refused", "invalid entry D-3: record file not found: ADR-012"),
                              ("open: missing Settings", "missing in implementation: Settings"),
                              ("open: copy change", "copy removed: Welcome back"),
                              ("open: style", "style differs: 'Save'"),
                              ("open: structure", "structure differs: list"),
                              ("look-and-feel principle stated", "the real data wins"),
                              ("open: console error", "new console error"),
                              ("open: renamed", "renamed: 'Export 12 items' -> 'Export all 14 items'"),
                              ("open: skipped control without a manual check", "click 'Sign out': skipped"),
                              ("open: not bound to a commit", "not bound to a commit")):
            if needle not in proof:
                failures.append(f"A proof: no {label}")
        open_part = proof.split("## Open", 1)[-1].split("## Classified", 1)[0]
        if re.search(r"\| broken~home~[^|]+ \| only in implementation: Debug \|", open_part):
            failures.append("A proof: the registered departure (Debug, scoped to home) was left open on home")
        if not re.search(r"\| broken~help~[^|]+ \| only in implementation: Debug \|", open_part):
            failures.append("A proof: the departure's page scope leaked to the help page")
        # A contrast failure names its text to say where it is; any other open line naming row data is a leak.
        if any(re.search(r"Ada Lovelace|Zed Quill|Order 778", l) and "| contrast " not in l for l in open_part.splitlines()):
            failures.append("A proof: real data was reported as a defect")
        if not re.search(r"\| broken~home~[^|]+ \| click 'Help': differs", open_part):
            failures.append("A proof: a no-effect entry closed a differing click (Help)")

        # ---------------------------------------------------------------- B. hash <-> path (HTTP), in git
        b = tmp / "b"
        (b / "decisions").mkdir(parents=True)
        (b / "decisions" / "M-1.md").write_text("# Sign out checked by hand\n", encoding="utf-8")
        (b / "decisions" / "V-1.md").write_text("# Borderless cards accepted\n", encoding="utf-8")
        (b / "register.json").write_text(json.dumps([NO_EFFECT, MANUAL]), encoding="utf-8")
        cfg_b = config({"base": f"http://127.0.0.1:{port}/app/", "route": "path", "query": "mut=none&theme={theme}"},
                       {"same": {}}, ["light"], "register.json")
        (b / "parity.json").write_text(json.dumps(cfg_b), encoding="utf-8")
        scratch_repo(b)
        code, out = run(["all", "-c", "parity.json"], b)
        print(out)
        if code != 3 or "PENDING VISUAL REVIEW" not in out:
            failures.append(f"B: clean hash<->path pair exit {code}, expected 3 (PENDING VISUAL REVIEW): {out[-400:]}")
        for page in ("home", "details", "help"):
            failures += clean_cell_problems(cell(b / "out", f"same~{page}~light"), f"B same/{page}")
        if run(["review", "-c", "parity.json", "--visual-review", "review.json"], b)[0] != 0:
            failures.append("B: review did not write the template")
        code, _ = run(["report", "-c", "parity.json", "--visual-review", "review.json"], b)
        if code != 3:
            failures.append(f"B: an unfilled visual review gave exit {code}, expected 3")
        fill_review(b / "review.json", finding="the card border is missing in the implementation")
        code, _ = run(["report", "-c", "parity.json", "--visual-review", "review.json"], b)
        if code != 1 or "visual: the card border is missing" not in proof_of(b):
            failures.append(f"B: a visual finding did not FAIL (exit {code})")
        (b / "register.json").write_text(json.dumps([NO_EFFECT, MANUAL, {"id": "V-1", "kind": "departure", "match": "visual: the card border",
                                                                         "reason": "borderless cards", "record": "decisions/V-1.md"}]), encoding="utf-8")
        code, out = run(["report", "-c", "parity.json", "--visual-review", "review.json"], b)
        if code != 0 or "| visual: the card border is missing in the implementation | (a) | V-1 |" not in proof_of(b):
            failures.append(f"B: a registered visual departure did not close (exit {code}): {proof_of(b)[-900:]}")
        (b / "review.json").unlink()
        run(["review", "-c", "parity.json", "--visual-review", "review.json"], b)
        fill_review(b / "review.json")
        code, out = run(["report", "-c", "parity.json", "--visual-review", "review.json"], b)
        if code != 0:
            failures.append(f"B: a complete visual review gave exit {code}, expected 0 (PASS): {out[-300:]}\n{proof_of(b)[-1500:]}")
        if "| checked by hand | M-1 |" not in proof_of(b):
            failures.append("B: the manual check of the skipped control is not listed")
        shot = next((b / "out").glob("proto-same~home~*.png"))
        saved = shot.read_bytes()
        shot.write_bytes(saved + b"recaptured")
        code, _ = run(["report", "-c", "parity.json", "--visual-review", "review.json"], b)
        if code != 3 or "screenshots changed since they were reviewed" not in proof_of(b):
            failures.append(f"B: a review of older screenshots still counted (exit {code})")
        shot.write_bytes(saved)
        code, _ = run(["report", "-c", "parity.json", "--visual-review", "review.json", "--pages", "home"], b)
        if code != 1 or "partial selection" not in proof_of(b):
            failures.append(f"B: a partial selection did not FAIL (exit {code})")
        code, _ = run(["report", "-c", "parity.json", "--visual-review", "review.json", "--viewport", "1000x700"], b)
        if code != 1 or "missing evidence" not in proof_of(b):
            failures.append(f"B: a cell without evidence did not FAIL (exit {code})")
        (b / "product.txt").write_text("v2 uncommitted\n", encoding="utf-8")
        code, _ = run(["report", "-c", "parity.json", "--visual-review", "review.json"], b)
        if code != 1 or "uncommitted product changes" not in proof_of(b):
            failures.append(f"B: an uncommitted product change did not FAIL (exit {code})")
        git(b, "commit", "-qam", "product v2")
        code, _ = run(["report", "-c", "parity.json", "--visual-review", "review.json"], b)
        if code != 1 or "the product changed since the evidence's commit" not in proof_of(b):
            failures.append(f"B: a product commit after the evidence did not FAIL (exit {code})")
        cfg_b["volatile"] = ["changed"]
        (b / "parity.json").write_text(json.dumps(cfg_b), encoding="utf-8")
        code, _ = run(["report", "-c", "parity.json", "--visual-review", "review.json"], b)
        if code != 1 or "stale evidence" not in proof_of(b):
            failures.append(f"B: evidence from an older config did not FAIL (exit {code})")

        # ---------------------------------------------------------------- C. hash <-> query, in git
        cdir = tmp / "c"
        (cdir / "decisions").mkdir(parents=True)
        (cdir / "decisions" / "M-1.md").write_text("# Sign out checked by hand\n", encoding="utf-8")
        (cdir / "register.json").write_text(json.dumps([NO_EFFECT, MANUAL]), encoding="utf-8")
        (cdir / "parity.json").write_text(json.dumps(config(
            {"base": FIXTURE.as_uri(), "route": "query", "route_param": "route", "query": "mut=none&theme={theme}"},
            {"same": {}}, ["light"], "register.json")), encoding="utf-8")
        scratch_repo(cdir)
        code, out = run(["all", "-c", "parity.json"], cdir)
        print(out)
        if code != 3:
            failures.append(f"C: clean hash<->query pair exit {code}, expected 3: {proof_of(cdir)[-1200:]}")
        for page in ("home", "details", "help"):
            failures += clean_cell_problems(cell(cdir / "out", f"same~{page}~light"), f"C same/{page}")
        m = re.search(r"\*\*(\d+) open\*\*", proof_of(cdir))
        if not m or m.group(1) != "0":
            failures.append("C: proof shows open items for a clean pair")
        code, _ = run(["all", "-c", "parity.json", "--pages", "home", "--max-clicks", "2", "--no-report"], cdir)
        code, _ = run(["report", "-c", "parity.json"], cdir)
        if code != 1 or "click-through capped" not in proof_of(cdir):
            failures.append(f"C: a capped click-through did not FAIL (exit {code})")
    srv.shutdown()

    for f in failures:
        print(f"FAIL  {f}")
    print(f"\nparity: {'PASS' if not failures else 'FAIL'} ({len(failures)} failures)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
