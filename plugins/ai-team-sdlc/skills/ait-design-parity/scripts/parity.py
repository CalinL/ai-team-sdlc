#!/usr/bin/env python3
"""Design parity engine: prove a running web UI matches its approved prototype, page by page.

Product-agnostic. One config (parity.yml or .json) describes both sides: how a route opens (hash, query or
path routing), how to sign in as each persona (query, storage, init script or a Playwright storage state),
the theme, and the page pairs. The engine captures each pair, inventories every control, clicks every
prototype control on both sides and compares what happened, diffs the visible text, audits contrast per
theme, and writes one evidence file per cell (persona x page x theme x viewport). `report` turns the
evidence into a proof: every difference is matched, classified by the departures register, or left open.

Parity is look and feel and behaviour, not content: text inside data items (rows, list items, cards) and every
number and date are content, and the product's real data wins over the prototype's mock data. Structure, item
templates, UI copy, computed styles and click outcomes are compared.

  python parity.py init -c parity.yml          # starter config (JSON when the name ends in .json)
  python parity.py all -c parity.yml           # capture + audit + clicks + report, every persona
  python parity.py all -c parity.yml --persona viewer --pages home --theme dark   # a slice: never PASS
  python parity.py sweep -c parity.yml --workers 4      # personas in parallel processes, then report
  python parity.py review -c parity.yml --visual-review review.yml    # template: one entry per cell
  python parity.py report -c parity.yml --visual-review review.yml --proof delivery/results/x.md
Exit codes: 0 PASS, 1 FAIL (anything open: a difference, missing/stale/partial evidence, a changed product),
2 usage/setup error, 3 PENDING (automated checks pass; the visual review is not complete for this evidence).
Requires Python 3.9+ and Playwright with Chromium. Optional: PyYAML (YAML configs), Pillow (pixel ratio).
"""
import argparse
import difflib
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

ENGINE_VERSION = "2"
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

SILENT_JS = r"""(() => { try { const ss = window.speechSynthesis; if (ss) {
  ss.speak = (u) => setTimeout(() => { try { u.onend && u.onend(); } catch (e) {} }, 30);
  ss.cancel = () => {}; ss.pause = () => {}; ss.resume = () => {}; ss.getVoices = () => []; } } catch (e) {} })();"""

# Shared helpers injected before each snippet: the compared roots (the scope plus any open overlay rendered
# outside it, e.g. a portal), visibility and the accessible name.
HELPERS_JS = r"""
const __vis = (e) => { if (!e) return false; const r = e.getBoundingClientRect(), s = getComputedStyle(e);
  return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
const __overlaySel = '[role=dialog],[role=alertdialog],[aria-modal=true],dialog[open],[role=menu],[role=listbox]';
const __overlays = () => { let list = [...document.querySelectorAll(__overlaySel)];
  try { list = list.concat([...document.querySelectorAll(':popover-open')]); } catch (e) {}
  return [...new Set(list)].filter(__vis); };
const __roots = (scope, exclude) => { const root = document.querySelector(scope) || document.body;
  const extra = __overlays().filter(o => !root.contains(o) && !exclude.some(x => o.closest(x)));
  return [root, ...extra.filter(o => !extra.some(p => p !== o && p.contains(o)))]; };
const __txt = (s) => (s || '').replace(/\s+/g, ' ').trim();
const __name = (e) => {
  const lb = e.getAttribute('aria-labelledby');
  if (lb) { const t = __txt(lb.split(/\s+/).map(id => document.getElementById(id)).filter(Boolean).map(x => x.innerText || x.textContent).join(' ')); if (t) return t; }
  if (e.getAttribute('aria-label')) return __txt(e.getAttribute('aria-label'));
  if (e.labels && e.labels.length) { const t = __txt([...e.labels].map(l => l.innerText).join(' ')); if (t) return t; }
  if (e.tagName === 'INPUT' && ['button', 'submit', 'reset'].includes(e.type)) return __txt(e.value);
  if (!['INPUT', 'SELECT', 'TEXTAREA'].includes(e.tagName)) { const t = __txt(e.innerText); if (t) return t;
    const c = e.querySelector('img[alt],[aria-label],svg title'); if (c) { const t2 = __txt(c.getAttribute('alt') || c.getAttribute('aria-label') || c.textContent); if (t2) return t2; } }
  return __txt(e.getAttribute('title') || e.getAttribute('placeholder') || '');
};
"""

DATA_HELPERS_JS = r"""
// Data items: rows, list items, cards. Their text is content (real data wins over the prototype's mock
// data); their layout and controls are still compared. Items inside navigation, tabs or menus are UI.
const __item = (e, dataSel, dataNot) => { if (!dataSel) return null; let it = null;
  // The outermost data item outside UI containers: a card with an inner list is one item.
  for (let x = e.closest(dataSel); x; x = x.parentElement ? x.parentElement.closest(dataSel) : null) if (!(dataNot && x.closest(dataNot))) it = x;
  return it; };
const __kind = (e) => e.getAttribute('role') || e.tagName.toLowerCase();
const __cv = document.createElement('canvas'); __cv.width = __cv.height = 1;
const __cx = __cv.getContext('2d', { willReadFrequently: true });
// Any CSS colour (rgb, hex, oklch, color()) to one canonical rgba() string, so styles compare by what renders.
const __rgba = (c) => { __cx.clearRect(0, 0, 1, 1); __cx.fillStyle = '#000'; __cx.fillStyle = c; __cx.fillRect(0, 0, 1, 1);
  const d = __cx.getImageData(0, 0, 1, 1).data; return `rgba(${d[0]}, ${d[1]}, ${d[2]}, ${+(d[3] / 255).toFixed(2)})`; };
const __style = (e, props) => { const cs = getComputedStyle(e);
  return Object.fromEntries(props.map(p => { const v = cs.getPropertyValue(p); return [p, p.endsWith('color') && v ? __rgba(v) : v]; })); };
"""

CONTROL_SEL = ("a[href], button, [role=button], [role=tab], [role=radio], [role=checkbox], [role=switch], [role=menuitem], "
               "[role=link], [role=option], summary, input:not([type=hidden]), select, textarea")

INVENTORY_JS = "([scope, exclude, pairAttrs, dataSel, dataNot, styleProps]) => {" + HELPERS_JS + DATA_HELPERS_JS + r"""
  const sel = '""" + CONTROL_SEL + r"""';
  const style = (e) => __style(e, styleProps);
  const roots = __roots(scope, exclude);
  // Number every data item once, in document order, before anything else: list ordinals then never depend
  // on which lists carry controls or on how many rows the data has.
  const conts = new Map(), itemOf = new Map();
  if (dataSel) for (const root of roots) for (const it of root.querySelectorAll(dataSel)) {
    if (!__vis(it) || exclude.some(x => it.closest(x)) || __item(it, dataSel, dataNot) !== it) continue;
    const p = it.parentElement;
    if (!conts.has(p)) conts.set(p, { cont: conts.size, tag: p.tagName.toLowerCase(), items: [] });
    const c = conts.get(p); itemOf.set(it, [c.cont, c.items.length]); c.items.push(it);
  }
  const out = []; let i = 0;
  for (const root of roots) {
    for (const e of [root, ...root.querySelectorAll(sel)]) {
      if (!e.matches || !e.matches(sel) || !__vis(e) || exclude.some(x => e.closest(x)) || e.hasAttribute('data-parity-i')) continue;
      e.setAttribute('data-parity-i', String(i));
      const nm = __name(e);
      const tid = pairAttrs.map(a => e.getAttribute(a)).find(Boolean) || '';
      const pos = itemOf.get(__item(e, dataSel, dataNot)) || null;
      out.push({ i, tag: e.tagName.toLowerCase(), type: (e.getAttribute('type') || '').toLowerCase(), role: e.getAttribute('role') || '', kind: __kind(e),
        name: nm || `(unnamed ${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''})`, unnamed: !nm, tid, href: e.getAttribute('href') || '',
        disabled: e.disabled === true || e.getAttribute('aria-disabled') === 'true',
        data: !!pos, cont: pos ? pos[0] : null, item: pos ? pos[1] : null, style: style(e) });
      i++;
    }
  }
  // The page's skeleton outside data items: headings (with their style), tables and forms, in order.
  const skel = [], heads = [];
  for (const root of roots) for (const e of [...root.querySelectorAll('h1,h2,h3,h4,h5,h6,table,form,[role=table],[role=grid]')]) {
    if (!__vis(e) || exclude.some(x => e.closest(x)) || __item(e, dataSel, dataNot)) continue;
    const k = /^H\d$/.test(e.tagName) ? e.tagName.toLowerCase() : (e.getAttribute('role') || e.tagName.toLowerCase());
    skel.push(k);
    if (k[0] === 'h') heads.push({ level: k, text: __txt(e.innerText).slice(0, 120), style: style(e) });
  }
  // Each list: how many items, the controls every item carries (its template, item by item), and the
  // first item's own style (a card's background, border and radius are design even without controls).
  const tmpl = (it) => (it.matches(sel) ? [it] : []).concat([...it.querySelectorAll(sel)].filter(__vis)).map(e => [__kind(e), __name(e)]);
  const hs = roots.flatMap(r => [...r.querySelectorAll('h1,h2,h3,h4,h5,h6')]).filter(h => __vis(h) && !__item(h, dataSel, dataNot));
  const headingOf = (el) => { let k = ''; for (const h of hs) if (h.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING) k = __txt(h.innerText).slice(0, 80); return k; };
  const lists = [...conts.values()].map(c => ({ cont: c.cont, tag: c.tag, count: c.items.length, heading: headingOf(c.items[0]),
    templates: c.items.map(tmpl), style: style(c.items[0]) }));
  return { items: out, heads, skeleton: skel, lists, height: document.documentElement.scrollHeight, title: document.title };
}"""

TEXT_JS = "([scope, exclude, dataSel, dataNot]) => {" + HELPERS_JS + DATA_HELPERS_JS + r"""
  // Two texts: the UI copy (everything outside data items) and the data (the items' own text).
  const read = (node, width) => { const keep = document.createElement('div');
    keep.style.cssText = 'position:absolute;left:-99999px;top:0;width:' + Math.max(width, 320) + 'px';
    keep.appendChild(node); document.body.appendChild(keep); const t = keep.innerText; keep.remove(); return t; };
  const copy = [], data = [];
  for (const root of __roots(scope, exclude)) {
    const items = dataSel ? [...root.querySelectorAll(dataSel)].filter(it => __item(it, dataSel, dataNot) === it && !exclude.some(x => it.closest(x))) : [];
    items.forEach(it => it.setAttribute('data-parity-d', ''));
    const clone = root.cloneNode(true);
    items.forEach(it => it.removeAttribute('data-parity-d'));
    exclude.forEach(x => clone.querySelectorAll(x).forEach(n => n.remove()));
    clone.querySelectorAll('[data-parity-d]').forEach(n => n.remove());
    copy.push(read(clone, root.clientWidth));
    items.filter(it => !items.some(o => o !== it && o.contains(it))).forEach(it => data.push(__txt(it.innerText)));
  }
  return { copy: copy.join('\n'), data: data.join('\n') };
}"""

STATE_JS = "([i, mode, routeParam, basePath, scope, exclude, tid, name, pairAttrs]) => {" + HELPERS_JS + r"""
  let route;
  if (mode === 'hash') route = decodeURIComponent(location.hash.replace(/^#/, '')) || '/';
  else if (mode === 'query') { const q = new URLSearchParams(location.search); route = q.get(routeParam) || '/'; q.delete(routeParam); const rest = q.toString(); if (rest) route += '?' + rest; }
  else { let p = location.pathname; if (basePath && p.startsWith(basePath)) p = p.slice(basePath.length); route = (p || '/') + location.search; }
  let el = i == null ? null : document.querySelector(`[data-parity-i="${i}"]`);
  if (!el && (tid || name)) {
    // The control was re-rendered (a new node): find it again by test id, then by accessible name.
    const all = __roots(scope, exclude).flatMap(r => [r, ...r.querySelectorAll('*')]).filter(__vis);
    el = (tid && all.find(e => pairAttrs.some(a => e.getAttribute(a) === tid))) || (name && all.find(e => e.matches('a[href],button,[role],summary,input,select,textarea') && __name(e) === name)) || null;
  }
  const status = [...document.querySelectorAll('[role=status],[role=alert],[aria-live]')].filter(e => { const r = e.getBoundingClientRect(); return __vis(e) && r.width > 2 && r.height > 2; }).map(e => __txt(e.innerText)).filter(Boolean).join(' | ');
  const text = __roots(scope, exclude).map(r => r.innerText).join('\n');
  const h1 = document.querySelector('h1');
  return { route, origin: location.origin, href: location.href,
    overlays: __overlays().map(o => __txt(o.getAttribute('aria-label') || (o.querySelector('h1,h2,h3,[role=heading]') || {}).innerText || '').slice(0, 80) || o.tagName.toLowerCase()),
    expanded: document.querySelectorAll('[aria-expanded=true],details[open]').length, status, text: text.slice(0, 200000), h1: h1 ? __txt(h1.innerText).slice(0, 120) : '',
    // Native checked state and ARIA state read as one: a native checkbox and an ARIA switch compare alike.
    self: el ? ['aria-selected', 'aria-pressed', 'aria-checked', 'aria-current', 'aria-expanded', 'value'].map(a =>
      a === 'value' ? (['checkbox', 'radio'].includes(el.type) ? '' : (el.value || ''))
      : a === 'aria-checked' && ['checkbox', 'radio'].includes(el.type) ? String(el.checked) : (el.getAttribute(a) || '')).join('|') : null };
}"""

# Contrast through every ancestor (backgrounds composited, opacity faded) onto the canvas, any CSS colour
# syntax via a 1x1 canvas; text over an image or gradient is counted as unverifiable. From check-prototype.py.
AUDIT_JS = "([scope, exclude]) => {" + HELPERS_JS + r"""
  const cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', { willReadFrequently: true });
  const rgba = c => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (top, bot) => { const a = top[3] + bot[3] * (1 - top[3]); if (!a) return [0, 0, 0, 0]; return [0, 1, 2].map(i => (top[i] * top[3] + bot[i] * bot[3] * (1 - top[3])) / a).concat(a); };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const canvas = getComputedStyle(document.documentElement).colorScheme.includes('dark') && !rgba(getComputedStyle(document.body).backgroundColor)[3] ? [18, 18, 18, 1] : [255, 255, 255, 1];
  const out = { checked: 0, unverifiable: 0, failures: [], keys: {} }; const seen = new Set();
  for (const root of __roots(scope, exclude)) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const el = n.parentElement; if (!el || seen.has(el) || !n.textContent.trim()) continue; seen.add(el);
      if (exclude.some(x => el.closest(x)) || el.closest("script,style,noscript,[aria-hidden='true'],[hidden]") || el.closest(':disabled')) continue;
      const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
      if (!r.width || !r.height || cs.visibility !== 'visible' || +cs.opacity === 0) continue;
      const clipped = cs.overflow !== 'visible' || cs.clip !== 'auto' || cs.clipPath !== 'none';
      if (r.width <= 1 && r.height <= 1 && clipped) continue;
      const svg = el.closest('svg');
      let tp = rgba(svg && cs.fill && !cs.fill.startsWith('url') ? cs.fill : cs.color), bp = [0, 0, 0, 0], unknown = false, gone = false;
      const mx = r.left + r.width / 2, my = r.top + r.height / 2;
      for (let e = el; e; e = e.parentElement) {
        const s = getComputedStyle(e);
        if (+s.opacity === 0) { gone = true; break; }
        if (e !== el && e !== document.body && e !== document.documentElement) {
          const a = e.getBoundingClientRect();
          if (mx < a.left || mx > a.right || my < a.top || my > a.bottom) { const o = +s.opacity; if (o < 1) { tp[3] *= o; bp[3] *= o; } continue; }
        }
        if (s.backgroundImage !== 'none' && bp[3] < 0.999) { unknown = true; break; }
        const b = rgba(s.backgroundColor); tp = over(tp, b); bp = over(bp, b);
        const o = +s.opacity; if (o < 1) { tp[3] *= o; bp[3] *= o; }
      }
      if (gone) continue;
      if (unknown) { out.unverifiable++; continue; }
      tp = over(tp, canvas); bp = over(bp, canvas);
      const c = ratio(tp, bp), size = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 700;
      const need = size >= 24 || (bold && size >= 18.66) ? 3 : 4.5; out.checked++;
      const where = el.tagName.toLowerCase() + (el.id ? '#' + el.id : (typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\s+/)[0] : ''));
      const text = __txt(n.textContent).slice(0, 80);
      const nth = out.keys[text + '|' + where] = (out.keys[text + '|' + where] || 0) + 1;
      if (c < need) out.failures.push({ text, ratio: +c.toFixed(2), need, where, nth });
    }
  }
  return out;
}"""

STARTER = {
    "prototype": {"base": "specs/ui/prototype-v1.html", "route": "hash", "query": "", "init": [], "after": [], "ready": "", "wait_ms": 800},
    "app": {"base": "http://localhost:5173/", "route": "path", "storage": {"local": {}, "session": {}}, "storage_state": "",
            "init": [], "after": [], "ready": "main", "guard": "", "wait_ms": 1500},
    "personas": {"viewer": {"prototype": {}, "app": {}}},
    "themes": ["light", "dark"],
    "viewports": [[1280, 800]],
    "scope": "main",
    "exclude": ["footer", "[data-demo-only]"],
    "volatile": [r"\d+d \d\d:\d\d:\d\d", r"\b\d\d:\d\d(:\d\d)?\b"],
    "pair_by": ["data-testid"],
    "skip_clicks": ["^(Sign out|Log out)$"],
    "discover": {},
    "pages": {"home": {"prototype": "/", "app": "/"}},
    "routes": [],
    "aliases": {},
    "departures": "parity-departures.yml",
    "out": ".parity/out",
}
STARTER_YAML = """# Design parity config: see the ait-design-parity skill, references/config.md for every key.
# Strings may use {persona}, {theme}, {page}, persona variables and placeholders resolved by `discover`.
prototype:
  base: specs/ui/prototype-v1.html      # a file path (relative to this file) or a URL
  route: hash                           # hash | query | path
  query: ""                             # added on every load, e.g. "persona={persona}&theme={theme}"
  init: []                              # JS before the page's own scripts
  after: []                             # JS after load (put the page in a state)
  ready: ""                             # selector to wait for
  wait_ms: 800
app:
  base: http://localhost:5173/
  route: path
  storage: { local: {}, session: {} }   # e.g. a mock sign-in or the theme key
  storage_state: ""                     # Playwright storage state (real sign-in), e.g. .parity/auth/{persona}.json (git-ignored)
  init: []
  after: []
  ready: "main"
  guard: ""                             # selector that only appears when NOT signed in, e.g. "form#sign-in"
  wait_ms: 1500
personas:
  viewer: { prototype: {}, app: {} }    # per-side template variables (letters, digits, _ only)
themes: [light, dark]
viewports: [[1280, 800]]
scope: main
exclude: ["footer", "[data-demo-only]"]
volatile: ['\\d+d \\d\\d:\\d\\d:\\d\\d', '\\b\\d\\d:\\d\\d(:\\d\\d)?\\b']
pair_by: [data-testid]
skip_clicks: ['^(Sign out|Log out)$']   # paired, never clicked; each is open until a `manual` entry records the hand check
discover: {}                            # ITEM: { from: ["/items"], pattern: "^/items/([^/?#]+)$" }
pages:
  home: { prototype: "/", app: "/" }    # or { prototype: { route: "/", after: ["..."] }, app: { route: "/" } }
routes: []                              # [{ prototype: "^/x/(.*)$", app: "^/y/(.*)$" }]
aliases: {}                             # prototype control name: implementation name
departures: parity-departures.yml
out: .parity/out
"""

KEY = re.compile(r"^[A-Za-z0-9_-]+$")
DATA_DEFAULT = ("tbody tr, [role=row], li, [role=listitem], [role=article], article, [role=feed] > *, "
                "[data-parity-data]")
DATA_NOT_DEFAULT = "nav, [role=navigation], [role=tablist], [role=menu], [role=menubar], header, footer, [data-parity-ui]"
STYLE_PROPS = ["font-family", "font-size", "font-weight", "color", "background-color", "border-top-width",
               "border-top-color", "border-radius", "text-transform"]
# A path segment that names a record: all digits, hex or UUID-like, a code with a separator and a digit (P-1,
# R-77, cal-t1-run-9f), or very long. Words and versions (view, new, v2, step1) are part of the route.
ROUTE_ID = re.compile(r"^(\d+|[0-9a-fA-F-]{8,}|[A-Za-z0-9]+[-_][A-Za-z0-9_-]*\d[A-Za-z0-9_-]*|.{24,})$")
ACTION_LABELS = (r"^(open|edit|delete|remove|view|details|more|approve|reject|download|share|archive|restore|select|add|save|cancel|"
                 r"copy|duplicate|rename|move|assign|close|retry|resume|pause|start|stop|sign|send|export|import|print)\b")
MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?"


class SetupError(Exception):
    pass


# ------------------------------------------------------------------------------------------- config
def read_data(path):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    if str(path).endswith((".yml", ".yaml")):
        try:
            import yaml
        except ImportError:
            raise SetupError("a YAML file needs PyYAML: pip install pyyaml (or use a .json config)")
        return yaml.safe_load(text)
    return json.loads(text)


def load_config(path):
    if not pathlib.Path(path).exists():
        raise SetupError(f"config not found: {path} (run: parity.py init -c {path})")
    cfg = read_data(path) or {}
    for side in ("prototype", "app"):
        if side not in cfg or not cfg[side].get("base"):
            raise SetupError(f"config: '{side}.base' is required")
        cfg[side].setdefault("route", "path")
        if cfg[side]["route"] not in ("hash", "query", "path"):
            raise SetupError(f"config: {side}.route must be hash, query or path")
    defaults = {"themes": ["light"], "viewports": [[1280, 800]], "scope": "body", "exclude": [], "volatile": [],
                "pair_by": ["data-testid"], "skip_clicks": ["^(Sign out|Log out)$"], "discover": {}, "routes": [], "aliases": {},
                "personas": {"default": {}}, "fuzzy": 0.6,
                # Look and feel, not content: what counts as data, and the styles compared.
                "data": DATA_DEFAULT, "data_not": DATA_NOT_DEFAULT, "mask_numbers": True,
                "style": True, "style_props": STYLE_PROPS, "style_tolerance_px": 1, "style_tolerance_color": 24,
                "data_clicks": 2}
    for k, v in defaults.items():
        cfg.setdefault(k, v)
    for name in list(cfg["personas"]) + list(cfg["themes"]) + list(cfg.get("pages") or {}):
        if not KEY.match(str(name)):
            raise SetupError(f"config: '{name}': persona, theme and page names use letters, digits, _ and - only")
    if not cfg.get("pages"):
        raise SetupError("config: 'pages' is empty")
    for name, pair in cfg["pages"].items():
        for side in ("prototype", "app"):
            v = pair.get(side)
            if v is None:
                raise SetupError(f"config: page '{name}' has no '{side}' route")
            pair[side] = {"route": v} if isinstance(v, str) else dict(v)
    cfg["_dir"] = str(pathlib.Path(path).resolve().parent)
    cfg["_file"] = pathlib.Path(path).name
    cfg["_digest"] = hashlib.sha256(json.dumps({k: v for k, v in cfg.items() if not k.startswith("_") and k != "out"},
                                               sort_keys=True, default=str).encode()).hexdigest()[:16]
    cfg["out"] = os.environ.get("PARITY_OUT") or str(pathlib.Path(cfg["_dir"], cfg.get("out", ".parity/out")))
    return cfg


def tpl(value, env):
    if isinstance(value, str):
        return re.sub(r"\{(\w+)\}", lambda m: str(env[m.group(1)]) if m.group(1) in env else m.group(0), value)
    if isinstance(value, list):
        return [tpl(v, env) for v in value]
    if isinstance(value, dict):
        return {k: tpl(v, env) for k, v in value.items()}
    return value


def unresolved(s):
    return re.findall(r"\{(\w+)\}", s) if isinstance(s, str) else []


def mask(text, cfg):
    for rx in cfg["volatile"]:
        text = re.sub(rx, "#", text)
    if cfg.get("mask_numbers", True):
        # Numbers and dates are data (counts, IDs, amounts, dates): the design is the words around them.
        text = re.sub(r"\d+(?:[.,:/-]\d+)*", "#", text)
        text = re.sub(r"\b[A-Za-z]{1,4}[-_]?#", "#", text)  # short codes and IDs (c001, VA-2, T1) are data too
        text = re.sub(r"#(\s+)" + MONTHS, r"#\1Mon", text)
        text = re.sub(MONTHS + r"(\s+)#", r"Mon\1#", text)
    return re.sub(r"\s+", " ", text).strip()


def mask_error(text, cfg):
    """Errors keep their numbers (a 500 is not a 404); only IDs inside paths and the volatile patterns are masked."""
    for rx in cfg["volatile"]:
        text = re.sub(rx, "#", text)
    text = re.sub(r"/[^/\s?#]*\d[^/\s?#]*", "/:id", text)
    return re.sub(r"\s+", " ", text).strip()

def inventory(pg, cfg):
    return pg.evaluate(INVENTORY_JS, [cfg["scope"], cfg["exclude"], cfg["pair_by"], cfg["data"] or "", cfg["data_not"] or "",
                                      cfg["style_props"] if cfg["style"] else []])


def page_text(pg, cfg):
    t = pg.evaluate(TEXT_JS, [cfg["scope"], cfg["exclude"], cfg["data"] or "", cfg["data_not"] or ""])
    lines = lambda s: [m for m in (mask(l, cfg) for l in s.splitlines()) if m]  # noqa: E731
    return lines(t["copy"]), lines(t["data"])


def env_for(cfg, side, persona, theme, ids, page=""):
    env = {"persona": persona, "theme": theme, "side": side, "page": page}
    env.update(ids)
    env.update((cfg["personas"].get(persona) or {}).get(side) or {})
    return env


# ------------------------------------------------------------------------------------------- browser
def is_url(s):
    return bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]+://", s)) or s.startswith(("file:", "data:", "about:"))


class Side:
    def __init__(self, cfg, name):
        self.cfg, self.name, self.s = cfg, name, cfg[name]
        self.mode = self.s["route"]

    def base(self, env):
        b = tpl(self.s["base"], env)
        return b if is_url(b) else pathlib.Path(self.cfg["_dir"], b).resolve().as_uri()

    def base_path(self, env):
        return urlsplit(self.base(env)).path.rstrip("/") if self.mode == "path" else ""

    def url(self, route, env):
        parts = urlsplit(self.base(env))
        params = parse_qsl(parts.query, keep_blank_values=True) + parse_qsl(tpl(self.s.get("query", ""), env), keep_blank_values=True)
        if self.mode == "hash":
            return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(params, safe="{}:/,"), route))
        if self.mode == "query":
            params.append((self.s.get("route_param", "route"), route))
            return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(params, safe="{}:/,"), ""))
        rpath, _, rquery = route.partition("?")
        params += parse_qsl(rquery, keep_blank_values=True)
        return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/") + rpath, urlencode(params, safe="{}:/,"), ""))

    def page(self, browser, env, viewport, theme):
        opts = dict(viewport={"width": viewport[0], "height": viewport[1]}, device_scale_factor=1,
                    color_scheme="dark" if theme == "dark" else "light", reduced_motion="reduce",
                    locale=self.cfg.get("locale", "en-US"), timezone_id=self.cfg.get("timezone", "UTC"), accept_downloads=True)
        state = tpl(self.s.get("storage_state") or "", env)
        if state:
            full = pathlib.Path(self.cfg["_dir"], state)
            if not full.exists():
                raise SetupError(f"{self.name}: storage_state file not found: {full}")
            opts["storage_state"] = str(full)
        ctx = browser.new_context(**opts)
        ctx.add_init_script(SILENT_JS)
        store = tpl(self.s.get("storage") or {}, env)
        if store.get("local") or store.get("session"):
            ctx.add_init_script("(() => { try { const s = %s; for (const [k, v] of Object.entries(s.local || {})) localStorage.setItem(k, v);"
                                " for (const [k, v] of Object.entries(s.session || {})) sessionStorage.setItem(k, v); } catch (e) {} })();" % json.dumps(store))
        for js in tpl(self.s.get("init") or [], env):
            ctx.add_init_script(f"(() => {{ try {{ {js} }} catch (e) {{}} }})();")
        pg = ctx.new_page()
        pg.errs, pg.events = [], []
        pg.on("pageerror", lambda e: pg.errs.append(str(e)[:240]))
        pg.on("console", lambda m: pg.errs.append(m.text[:240]) if m.type == "error" and not m.text.startswith("Failed to load resource") else None)
        pg.on("response", lambda r: pg.errs.append(f"HTTP {r.status} {r.request.method} {urlsplit(r.url).path}"[:240]) if r.status >= 400 else None)
        pg.on("download", lambda d: pg.events.append("download"))
        ctx.on("page", lambda p: pg.events.append("popup"))
        return pg

    def goto(self, pg, page_spec, env):
        """Open a page entry ({route, after, ready, wait_ms}); return (ok, reason)."""
        route = tpl(page_spec["route"], env)
        if unresolved(route):
            return False, f"unresolved placeholder(s) {unresolved(route)} in route {route}"
        last = ""
        for attempt in (1, 2):  # one retry: a transient network failure is not a parity result
            try:
                resp = pg.goto(self.url(route, env), wait_until="load")
                try:  # the served document's identity: binds a URL prototype (or app shell) to the evidence
                    pg.doc_digest = hashlib.sha256(resp.body()).hexdigest()[:16] if resp else None
                except Exception:  # noqa: BLE001
                    pg.doc_digest = None
                ready = page_spec.get("ready", self.s.get("ready"))
                if ready:
                    pg.wait_for_selector(ready, timeout=self.s.get("ready_timeout_ms", 15000))
                pg.wait_for_timeout(page_spec.get("wait_ms", self.s.get("wait_ms", 800)))
                guard = tpl(self.s.get("guard") or "", env)
                if guard and pg.locator(guard).first.is_visible():
                    return False, f"sign-in guard '{guard}' is visible: not signed in"
                for js in tpl((self.s.get("after") or []) + (page_spec.get("after") or []), env):
                    pg.evaluate(js)
                    pg.wait_for_timeout(250)
                return True, ""
            except Exception as e:  # noqa: BLE001
                last = str(e).splitlines()[0][:200]
                time.sleep(1.5)
        return False, f"page did not load: {last}"


def launch(p):
    return p.chromium.launch(args=["--mute-audio", "--autoplay-policy=user-gesture-required"])


def discover(cfg, browser, persona):
    """Resolve run-time IDs from the implementation's own links (in order, so one may build on another)."""
    ids = {}
    side = Side(cfg, "app")
    for name, d in cfg["discover"].items():
        env = env_for(cfg, "app", persona, cfg["themes"][0], ids)
        pg = side.page(browser, env, cfg["viewports"][0], cfg["themes"][0])
        try:
            for route in d.get("from", ["/"]):
                ok, why = side.goto(pg, {"route": tpl(route, env)}, env)
                if not ok:
                    raise SetupError(f"discover {name}: {why}")
                hrefs = pg.eval_on_selector_all("a[href]", """(els, [mode, routeParam, basePath]) => els.map(e => { try {
                    const u = new URL(e.getAttribute('href'), location.href);
                    if (mode === 'hash') return decodeURIComponent(u.hash.replace(/^#/, '')) || '/';
                    if (mode === 'query') return u.searchParams.get(routeParam) || '/';
                    let p = u.pathname; if (basePath && p.startsWith(basePath)) p = p.slice(basePath.length); return (p || '/') + u.search; } catch (x) { return ''; } })""",
                                            [side.mode, side.s.get("route_param", "route"), side.base_path(env)])
                for h in hrefs:
                    m = re.match(d["pattern"], h)
                    if m:
                        ids[name] = m.group(1) if m.groups() else m.group(0)
                        break
                if name in ids:
                    break
        finally:
            pg.context.close()
        if name not in ids:
            raise SetupError(f"discover {name}: no link matched {d['pattern']} on {d.get('from', ['/'])} as {persona}")
    return ids


# ------------------------------------------------------------------------------------------- evidence
def cell_name(persona, page, theme, vp):
    # "~" never occurs in persona, page or theme names (see KEY), so the name maps back to one tuple.
    return f"{persona}~{page}~{theme}~{vp[0]}x{vp[1]}"


def cell_path(cfg, cell):
    return pathlib.Path(cfg["out"], f"cell-{cell}.json")


def repo_root(cfg):
    base = pathlib.Path(cfg["_dir"], cfg.get("repo", "."))
    try:
        return subprocess.run(["git", "-C", str(base), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip() or str(base)
    except Exception:
        return str(base)


def reviewer_paths(cfg, extra=()):
    """The reviewer's own files (evidence folder, config, register, proof, visual review, and any listed in
    `reviewer_files`); changing them never makes the product's tree dirty. Nothing else is exempt."""
    paths = [cfg["out"], str(pathlib.Path(cfg["_dir"], cfg["_file"]))]
    paths += [str(pathlib.Path(cfg["_dir"], p)) for p in cfg.get("reviewer_files") or []]
    root = repo_root(cfg)
    paths += [os.path.join(root, ".copilot-tracking"), os.path.join(root, "delivery", "results")]  # agent state; review records
    if cfg.get("departures"):
        paths.append(str(pathlib.Path(cfg["_dir"], cfg["departures"])))
    return [os.path.normcase(os.path.realpath(p)) for p in list(paths) + [p for p in extra if p]]


def _allowed(path, allow):
    p = os.path.normcase(os.path.realpath(path))
    return any(p == a or p.startswith(a.rstrip("\\/") + os.sep) for a in allow)


def git_identity(cfg, extra=()):
    """(short HEAD, dirty) where dirty counts tracked and untracked changes outside the reviewer's own files."""
    root = repo_root(cfg)
    try:
        head = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        lines = subprocess.run(["git", "-C", root, "status", "--porcelain", "--untracked-files=normal"], capture_output=True, text=True).stdout.splitlines()
        allow = reviewer_paths(cfg, extra)
        dirty = any(not _allowed(os.path.join(root, l[3:].strip().strip('"').split(" -> ")[-1]), allow) for l in lines if l.strip())
        return head, dirty
    except Exception:
        return "unknown", None


def changed_since(cfg, commit, extra=()):
    """Product files changed between the evidence's commit and HEAD (the reviewer's own files excluded)."""
    root = repo_root(cfg)
    try:
        names = subprocess.run(["git", "-C", root, "diff", "--name-only", commit, "HEAD"], capture_output=True, text=True, check=True).stdout.splitlines()
    except Exception:
        return ["(cannot compare commits)"]
    allow = reviewer_paths(cfg, extra)
    return [n for n in names if n.strip() and not _allowed(os.path.join(root, n), allow)]


def register_digest(cfg):
    p = cfg.get("departures")
    full = pathlib.Path(cfg["_dir"], p) if p else None
    return hashlib.sha256(full.read_bytes()).hexdigest()[:16] if full and full.exists() else "none"


def file_digest(cfg, side, env):
    b = tpl(cfg[side]["base"], env)
    if b.startswith("file:"):
        from urllib.request import url2pathname
        full = pathlib.Path(url2pathname(urlsplit(b).path))
    elif is_url(b):
        return None
    else:
        full = pathlib.Path(cfg["_dir"], b)
    return hashlib.sha256(full.read_bytes()).hexdigest()[:16] if full.is_file() else None


def update_cell(cfg, cell, stage, data, meta):
    path = cell_path(cfg, cell)
    cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if cur.get("meta", {}).get("config") != meta["config"] or cur.get("meta", {}).get("commit") != meta["commit"]:
        cur = {}  # a new config or commit starts a fresh cell; stages never mix runs
    cur.setdefault("meta", {}).update({"cell": meta["cell"], "config": meta["config"], "commit": meta["commit"]})
    # Each stage keeps its own provenance, so a later clean stage never hides an earlier dirty one.
    cur["meta"].setdefault("stages", {})[stage] = {k: v for k, v in meta.items() if k not in ("cell", "config")} | {"at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    cur[stage] = data
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cur, indent=1, ensure_ascii=False), encoding="utf-8")


def run_meta(cfg, persona, extra=()):
    head, dirty = git_identity(cfg, extra)
    return {"engine": ENGINE_VERSION, "config": cfg["_digest"], "commit": head, "dirty": dirty, "persona": persona,
            "prototype_digest": file_digest(cfg, "prototype", env_for(cfg, "prototype", persona, cfg["themes"][0], {}))}


def cell_meta(meta, persona, page, theme, vp):
    return dict(meta, cell=[persona, page, theme, vp[0], vp[1]])


def served_ids(cfg, pages, side=None):
    """What each stage actually loaded: the prototype document's digest and the implementation's build id
    (or, with `side`, that side's `build_id` value alone)."""
    def build(name):
        pg = pages.get(name)
        if pg is None or not cfg[name].get("build_id"):
            return None
        try:
            return str(pg.evaluate(cfg[name]["build_id"]))[:80]
        except Exception:  # noqa: BLE001
            return None
    if side:
        return build(side)
    return {"prototype_served": getattr(pages.get("prototype"), "doc_digest", None), "app_build": build("app")}


def is_local(url):
    return url.startswith("file:") or urlsplit(url).hostname in ("localhost", "127.0.0.1", "::1")


# ------------------------------------------------------------------------------------------- selection
def selection(cfg, args):
    personas = args.persona.split(",") if args.persona else list(cfg["personas"])
    themes = args.theme.split(",") if args.theme else list(cfg["themes"])
    pages = args.pages.split(",") if args.pages else list(cfg["pages"])
    vps = [tuple(map(int, v.lower().split("x"))) for v in args.viewport.split(",")] if args.viewport else [tuple(v) for v in cfg["viewports"]]
    for label, got, known in (("persona", personas, cfg["personas"]), ("page", pages, cfg["pages"]), ("theme", themes, cfg["themes"])):
        bad = [x for x in got if x not in known]
        if bad:
            raise SetupError(f"unknown {label}(s) {bad}; known: {list(known)}")
    return personas, themes, pages, vps


# ------------------------------------------------------------------------------------------- pairing
def pair_items(p_items, a_items, cfg, cont_map=None):
    """Pair controls. UI controls: shared test id, then exact name (after aliases), then best similarity
    (reported as renamed). Data controls (inside rows, list items, cards): test id or name, then the same
    position (list, item, kind, order in the item), because their names are data."""
    alias = {mask(k, cfg): mask(v, cfg) for k, v in (cfg.get("aliases") or {}).items()}
    pn = [mask(x["name"], cfg) for x in p_items]
    an = [mask(x["name"], cfg) for x in a_items]
    free_a, pairs, left = set(range(len(a_items))), [], []
    for i, x in enumerate(p_items):
        j = None
        if x.get("tid"):
            j = next((j for j in sorted(free_a) if a_items[j].get("tid") == x["tid"]), None)
        if j is None and not x.get("unnamed"):
            want = alias.get(pn[i], pn[i])
            j = next((j for j in sorted(free_a) if an[j] == want and not a_items[j].get("unnamed") and bool(a_items[j].get("data")) == bool(x.get("data"))), None)
        if j is None:
            left.append(i)
        else:
            free_a.discard(j)
            # A shared test id pairs the controls; a different accessible name is still reported as renamed
            # (for UI controls; a data control's name is data).
            same = pn[i] == an[j] or alias.get(pn[i]) == an[j] or x.get("data")
            pairs.append((i, j, 1.0 if same else 0.99))

    back = {a: p for p, a in (cont_map or {}).items()}

    def pos(items, remap=None):
        seen, out = {}, {}
        for k, x in enumerate(items):
            if x.get("data"):
                c = x["cont"] if remap is None else remap.get(x["cont"], ("unpaired", x["cont"]))
                key = (c, x["item"], x["kind"])
                seen[key] = seen.get(key, 0) + 1
                out[k] = key + (seen[key],)
        return out
    ppos, apos = pos(p_items), pos(a_items, back if cont_map is not None else None)
    by_pos = {v: k for k, v in apos.items()}
    still = []
    for i in left:
        j = by_pos.get(ppos.get(i))
        if j is not None and j in free_a:
            free_a.discard(j)
            pairs.append((i, j, 1.0))
        else:
            still.append(i)
    cands = sorted(((difflib.SequenceMatcher(None, pn[i], an[j]).ratio(), i, j) for i in still for j in free_a
                    if not p_items[i].get("unnamed") and not a_items[j].get("unnamed") and not p_items[i].get("data") and not a_items[j].get("data")),
                   reverse=True)
    taken_p = set()
    for r, i, j in cands:
        if r < cfg.get("fuzzy", 0.6):
            break
        if i in taken_p or j not in free_a:
            continue
        taken_p.add(i)
        free_a.discard(j)
        pairs.append((i, j, r))
    return pairs, [i for i in still if i not in taken_p], sorted(free_a)


def action_labels(*lists_of_rows, cfg):
    """Labels that repeat across a list's rows (Edit, Open #) are actions: design. A label that varies from row
    to row (a linked person or product name) is data, whatever its length."""
    labels = set()
    for rows in lists_of_rows:
        if len(rows) < 2:
            continue
        counts = {}
        for row in rows:
            for kind, name in {(k, mask(n or "", cfg)) for k, n in row}:
                counts[(kind, name)] = counts.get((kind, name), 0) + 1
        labels |= {k for k, n in counts.items() if n >= 2 and k[1]}
    # A list with a single row can't show repetition: known action words count as actions there too.
    verbs = re.compile(cfg.get("action_labels") or ACTION_LABELS, re.I)
    labels |= {(k, mask(n or "", cfg)) for rows in lists_of_rows for row in rows for k, n in row if verbs.match(mask(n or "", cfg))}
    return labels


def template_of(controls, cfg, actions):
    """A data item's template: the kind of each control, with its label when that label is an action."""
    out = []
    for kind, name in controls:
        m = mask(name or "", cfg)
        out.append(f"{kind}:{m}" if (kind, m) in actions else kind)
    return ", ".join(sorted(out))


def pair_lists(lp, la, cfg):
    """Pair lists by the heading above them (then by order): ({prototype cont: implementation cont}, unpaired)."""
    key = lambda x: mask(x.get("heading") or "", cfg)  # noqa: E731
    pairs, free = {}, list(la)
    for x in lp:
        y = next((y for y in free if key(y) == key(x)), None)
        if y is not None:
            free.remove(y)
            pairs[x["cont"]] = y["cont"]
    left_p = [x for x in lp if x["cont"] not in pairs]
    for x, y in zip(left_p, list(free)):
        free.remove(y)
        pairs[x["cont"]] = y["cont"]
    return pairs, [x for x in lp if x["cont"] not in pairs], free


def _px(v):
    m = re.match(r"^\s*(-?[\d.]+)px", v or "")
    return float(m.group(1)) if m else None


def _rgb(v):
    m = re.match(r"rgba?\(([^)]+)\)", v or "")
    if not m:
        return None
    parts = [float(x) for x in re.split(r"[ ,/]+", m.group(1).strip()) if x]
    return parts[:3] + [parts[3] if len(parts) > 3 else 1.0]


def style_diff(sp, sa, cfg):
    """The computed-style properties that differ beyond the tolerances (look and feel, independent of data)."""
    out = []
    for prop in cfg["style_props"]:
        a, b = (sp or {}).get(prop, ""), (sa or {}).get(prop, "")
        if a == b:
            continue
        if prop == "font-family":
            if a.split(",")[0].strip(" '\"").lower() == b.split(",")[0].strip(" '\"").lower():
                continue
        elif _rgb(a) and _rgb(b):
            ca, cb = _rgb(a), _rgb(b)
            if ca[3] == 0 and cb[3] == 0:
                continue
            if sum(abs(x - y) for x, y in zip(ca[:3], cb[:3])) <= cfg["style_tolerance_color"] and abs(ca[3] - cb[3]) < 0.1:
                continue
        elif _px(a) is not None and _px(b) is not None:
            if abs(_px(a) - _px(b)) <= cfg["style_tolerance_px"]:
                continue
        out.append(f"{prop} {a} vs {b}")
    return out


# ------------------------------------------------------------------------------------------- stages
def side_by_side(browser, a, b, out):
    """Both captures next to each other, full height (no crop). Pillow when present, else the browser composes."""
    ratio = None
    try:
        from PIL import Image, ImageChops
        A, B = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
        W, H = max(A.width, B.width), max(A.height, B.height)
        pa, pb = Image.new("RGB", (W, H), (255, 0, 255)), Image.new("RGB", (W, H), (255, 0, 255))
        pa.paste(A, (0, 0))
        pb.paste(B, (0, 0))
        diff = ImageChops.difference(pa, pb).convert("L").point(lambda v: 255 if v > 24 else 0)
        ratio = round(diff.histogram()[255] / float(W * H), 4)
        c = Image.new("RGB", (W * 2 + 16, H), (128, 128, 128))
        c.paste(A, (0, 0))
        c.paste(B, (W + 16, 0))
        scale = min(1.0, 2600 / c.width)
        c.resize((max(1, int(c.width * scale)), max(1, int(c.height * scale)))).save(out)
        return ratio
    except ImportError:
        pass
    import base64

    def data_url(p):
        return "data:image/png;base64," + base64.b64encode(pathlib.Path(p).read_bytes()).decode()
    pg = browser.new_page(viewport={"width": 2600, "height": 800})
    pg.set_content(f"""<body style="margin:0;background:#888;display:flex;gap:16px;align-items:flex-start">
      <figure style="margin:0"><figcaption style="background:#c22;color:#fff;font:12px sans-serif;padding:2px 6px">PROTOTYPE</figcaption><img src="{data_url(a)}" style="width:1284px"></figure>
      <figure style="margin:0"><figcaption style="background:#c22;color:#fff;font:12px sans-serif;padding:2px 6px">IMPLEMENTATION</figcaption><img src="{data_url(b)}" style="width:1284px"></figure></body>""")
    pg.wait_for_function("[...document.images].every(i => i.complete && i.naturalWidth > 0)", timeout=10000)
    pg.screenshot(path=str(out), full_page=True)
    pg.close()
    return ratio


def stage_capture(cfg, args, b, persona, theme, vp, page, ids, meta):
    out = pathlib.Path(cfg["out"])
    res = {"route": {}, "load": {}}
    shots = {}
    served = {"prototype_served": None, "app_build": None}
    empty = {"items": [], "heads": [], "skeleton": [], "lists": [], "height": 0, "title": ""}
    for name in ("prototype", "app"):
        side = Side(cfg, name)
        env = env_for(cfg, name, persona, theme, ids, page)
        spec = cfg["pages"][page][name]
        res["route"][name] = tpl(spec["route"], env)
        pg = side.page(b, env, vp, theme)
        ok, why = side.goto(pg, spec, env)
        res["load"][name] = why or "ok"
        inv = inventory(pg, cfg) if ok else dict(empty)
        inv["copy"], inv["data"] = page_text(pg, cfg) if ok else ([], [])
        inv["errors"] = sorted({mask_error(e, cfg) for e in pg.errs})
        if ok:
            build = (cfg[name].get("build_id") or "")
            inv["build"] = str(pg.evaluate(build))[:80] if build else None
            shot = out / f"{'proto' if name == 'prototype' else 'app'}-{cell_name(persona, page, theme, vp)}.png"
            pg.screenshot(path=str(shot), full_page=True)
            shots[name] = shot
        if ok and name == "prototype":
            served["prototype_served"] = getattr(pg, "doc_digest", None)
            served["prototype_url"] = side.url(tpl(spec["route"], env), env)
            served["prototype_build"] = served_ids(cfg, {"prototype": pg}, "prototype")
        if ok and name == "app":
            served["app_build"] = served_ids(cfg, {"app": pg})["app_build"]
        res[name] = inv
        pg.context.close()
    P, A = res["prototype"]["items"], res["app"]["items"]
    cont_map, lists_only_p, lists_only_a = pair_lists(res["prototype"]["lists"], res["app"]["lists"], cfg)
    pairs, lp, la = pair_items(P, A, cfg, cont_map)
    res["renamed"] = [[P[i]["name"], A[j]["name"], round(r, 2)] for i, j, r in pairs if r < 1]
    res["disabled_differs"] = [P[i]["name"] for i, j, _ in pairs if P[i]["disabled"] != A[j]["disabled"]]
    # A UI control without a partner is missing or extra; a data control without one is a different number
    # of rows (real data), reported for transparency only.
    res["only_prototype"] = [P[i]["name"] for i in lp if not P[i].get("data")]
    res["only_app"] = [A[j]["name"] for j in la if not A[j].get("data")]
    res["data_unpaired"] = [sum(1 for i in lp if P[i].get("data")), sum(1 for j in la if A[j].get("data"))]
    res["new_errors"] = [e for e in res["app"]["errors"] if e not in res["prototype"]["errors"]]
    # Structure: the page's skeleton (headings, tables, forms) and every list's item template.
    sp, sa = res["prototype"]["skeleton"], res["app"]["skeleton"]
    res["structure"] = [] if sp == sa else [f"outline {' '.join(sp) or '(none)'} vs {' '.join(sa) or '(none)'}"]
    lists_a = {x["cont"]: x for x in res["app"]["lists"]}
    name = lambda x: f"'{x['heading']}'" if x.get("heading") else f"{x['cont'] + 1}"  # noqa: E731
    for x in lists_only_p:
        res["structure"].append(f"list {name(x)} ({x['tag']}, {x['count']} items) only in the prototype (an empty list in the product is data: classify it as (b))")
    for y in lists_only_a:
        res["structure"].append(f"list {name(y)} ({y['tag']}, {y['count']} items) only in the implementation")
    for x in res["prototype"]["lists"]:
        y = lists_a.get(cont_map.get(x["cont"]))
        if not y:
            continue
        # Every row that exists on both sides must carry the same controls (action labels compared, data not).
        actions = action_labels(x["templates"], y["templates"], cfg=cfg)
        tp = [template_of(c, cfg, actions) for c in x["templates"]]
        ta = [template_of(c, cfg, actions) for c in y["templates"]]
        bad = [k for k in range(min(len(tp), len(ta))) if tp[k] != ta[k]]
        if bad:
            k = bad[0]
            res["structure"].append(f"list {name(x)} item {k + 1} carries [{tp[k] or 'no controls'}] vs [{ta[k] or 'no controls'}]"
                                    + (f" ({len(bad)} items differ)" if len(bad) > 1 else ""))
        if cfg["style"]:
            d = style_diff(x.get("style"), y.get("style"), cfg)
            if d:
                res.setdefault("list_style", []).append(f"list {name(x)} item: {'; '.join(d)}")
    res["data_lists"] = [[x["count"] for x in res["prototype"]["lists"]], [x["count"] for x in res["app"]["lists"]]]
    # Look and feel: computed styles of every paired UI control, the first item of every list, and headings.
    res["style"] = list(res.pop("list_style", []))
    if cfg["style"]:
        for i, j, _ in pairs:
            if P[i].get("data") and P[i].get("item"):
                continue
            d = style_diff(P[i].get("style"), A[j].get("style"), cfg)
            if d:
                res["style"].append(f"'{P[i]['name']}': {'; '.join(d)}")
        for hp, ha in zip(res["prototype"]["heads"], res["app"]["heads"]):
            if hp["level"] == ha["level"]:
                d = style_diff(hp["style"], ha["style"], cfg)
                if d:
                    res["style"].append(f"{hp['level']} '{hp['text'][:60]}': {'; '.join(d)}")
    if len(shots) == 2:
        res["pixel_ratio"] = side_by_side(b, shots["prototype"], shots["app"], out / f"sbs-{cell_name(persona, page, theme, vp)}.png")
    diff = list(difflib.unified_diff(res["prototype"]["copy"], res["app"]["copy"], "prototype", "implementation", lineterm="", n=0))
    (out / f"text-{cell_name(persona, page, theme, vp)}.diff").write_text("\n".join(diff), encoding="utf-8")
    res["text_removed"] = [l[1:] for l in diff if l.startswith("-") and not l.startswith("---") and l[1:].strip()]
    res["text_added"] = [l[1:] for l in diff if l.startswith("+") and not l.startswith("+++") and l[1:].strip()]
    ddiff = list(difflib.unified_diff(res["prototype"]["data"], res["app"]["data"], "prototype", "implementation", lineterm="", n=0))
    (out / f"data-{cell_name(persona, page, theme, vp)}.diff").write_text("\n".join(ddiff), encoding="utf-8")
    res["data_changed"] = sum(1 for l in ddiff if l[:1] in "+-" and not l.startswith(("---", "+++")))
    meta = cell_meta(dict(meta, **served), persona, page, theme, vp)
    update_cell(cfg, cell_name(persona, page, theme, vp), "capture", res, meta)
    print(f"capture {cell_name(persona, page, theme, vp)}: controls {len(P)}/{len(A)} · missing {len(res['only_prototype'])} · extra {len(res['only_app'])}"
          f" · renamed {len(res['renamed'])} · copy -{len(res['text_removed'])}/+{len(res['text_added'])} · structure {len(res['structure'])}"
          f" · style {len(res['style'])} · new errors {len(res['new_errors'])} · data lines changed {res['data_changed']} (not a defect)"
          + ("" if res["load"]["prototype"] == "ok" and res["load"]["app"] == "ok" else f" · LOAD {res['load']}"))


def stage_audit(cfg, args, b, persona, theme, vp, page, ids, meta):
    r = {}
    served = {"prototype_served": None, "app_build": None}
    for name in ("prototype", "app"):
        side = Side(cfg, name)
        env = env_for(cfg, name, persona, theme, ids, page)
        pg = side.page(b, env, vp, theme)
        ok, why = side.goto(pg, cfg["pages"][page][name], env)
        r[name] = pg.evaluate(AUDIT_JS, [cfg["scope"], cfg["exclude"]]) if ok else {"failures": [], "checked": 0, "unverifiable": 0, "error": why}
        if ok and name == "prototype":
            served["prototype_served"] = getattr(pg, "doc_digest", None)
            served["prototype_build"] = served_ids(cfg, {"prototype": pg}, "prototype")
        if ok and name == "app":
            served["app_build"] = served_ids(cfg, {"app": pg})["app_build"]
        pg.context.close()
    # A failure is new unless the prototype fails the same text on the same kind of element at least as
    # badly (matched one occurrence each); a failure that moved to another element stays new.
    # The same occurrence (text, element kind, n-th in document order) must fail in the prototype too: a failure
    # that moved to another instance of a repeated label is new.
    key = lambda f: (mask(f["text"], cfg), f.get("where", ""), f.get("nth", 1))  # noqa: E731
    pool = {}
    for f in r["prototype"]["failures"]:
        pool.setdefault(key(f), []).append(f["ratio"])
    new = []
    for f in sorted(r["app"]["failures"], key=lambda x: x["ratio"]):
        ratios = sorted(pool.get(key(f), []))
        k = next((k for k, p in enumerate(ratios) if p <= f["ratio"] + 0.05), None)
        if k is None:
            new.append(f)
        else:
            ratios.pop(k)
            pool[key(f)] = ratios
    r["new_failures"] = new
    for side in ("prototype", "app"):
        r[side].pop("keys", None)
    update_cell(cfg, cell_name(persona, page, theme, vp), "audit", r, cell_meta(dict(meta, **served), persona, page, theme, vp))
    print(f"audit {cell_name(persona, page, theme, vp)}: implementation failures {len(r['app']['failures'])}, new {len(new)}, unverifiable {r['app'].get('unverifiable', 0)}")


def route_key(cfg, side, state, env_by_side, bases):
    if state["origin"] != bases[side] and not state["href"].startswith("file:"):
        return "external:" + state["href"]
    route = state["route"]
    path, _, query = route.partition("?")
    drop = cfg.get("ignore_query") or []
    if drop == "*" or drop is True:
        route = path
    elif query:
        # The engine's own load parameters (base and side query, e.g. persona or theme) are not part of a route.
        s = cfg[side]
        own = {k for k, _ in parse_qsl(urlsplit(tpl(s["base"], env_by_side[side])).query)} | {k for k, _ in parse_qsl(tpl(s.get("query", ""), env_by_side[side]))}
        kept = [(k, v) for k, v in parse_qsl(query, keep_blank_values=True) if k not in set(drop) | own]
        route = path + ("?" + urlencode(kept) if kept else "")
    for page, pair in cfg["pages"].items():
        if route == tpl(pair[side]["route"], env_by_side[side]):
            return f"page:{page}"
    for i, pair in enumerate(cfg["routes"]):
        m = re.match(tpl(pair[side], env_by_side[side]), route)
        if m:
            return f"route:{i}:" + "|".join(g or "" for g in m.groups())
    return f"raw:{route}"


def route_class(key, cfg=None):
    """A route key without its data: an equivalence pair's number, a page, or a raw path's first segment and depth."""
    def norm(s):
        # An ID-like segment (with a digit, or long) is the record; a word (view, delete, new) is the operation.
        path, _, query = (s or "").partition("?")
        rid = re.compile(cfg["route_id_segments"]) if cfg and cfg.get("route_id_segments") else ROUTE_ID
        segs = [":id" if rid.match(x) else x for x in path.split("/") if x]
        keys = sorted(k for k, _ in parse_qsl(query, keep_blank_values=True))
        return ("/" if path.startswith("/") else "") + "/".join(segs) + ("?" + "&".join(keys) if keys else "")
    kind, _, rest = key.partition(":")
    if kind == "route":
        num, _, groups = rest.partition(":")
        return f"route:{num}:" + "|".join(norm(g) for g in groups.split("|"))
    if kind == "raw":
        return "raw:" + norm(rest)
    return key

def stage_clicks(cfg, args, b, persona, theme, vp, page, ids, meta):
    env = {n: env_for(cfg, n, persona, theme, ids, page) for n in ("prototype", "app")}
    sides = {n: Side(cfg, n) for n in ("prototype", "app")}
    bases = {n: urlsplit(sides[n].base(env[n])).scheme + "://" + urlsplit(sides[n].base(env[n])).netloc for n in sides}
    probe, load, lists = {}, {}, {}
    served = {"prototype_served": None, "app_build": None}
    for n in sides:
        pg = sides[n].page(b, env[n], vp, theme)
        ok, why = sides[n].goto(pg, cfg["pages"][page][n], env[n])
        load[n] = why or "ok"
        inv_n = inventory(pg, cfg) if ok else {"items": [], "lists": []}
        probe[n], lists[n] = inv_n["items"], inv_n["lists"]
        if ok and n == "prototype":
            served["prototype_served"] = getattr(pg, "doc_digest", None)
            served["prototype_build"] = served_ids(cfg, {"prototype": pg}, "prototype")
        if ok and n == "app":
            served["app_build"] = served_ids(cfg, {"app": pg})["app_build"]

        bases[n] = pg.evaluate("location.origin") if ok else bases[n]
        pg.context.close()
    pairs, _, _ = pair_items(probe["prototype"], probe["app"], cfg, pair_lists(lists["prototype"], lists["app"], cfg)[0])
    partner = {i: (probe["app"][j], r) for i, j, r in pairs}
    skip = [re.compile(x, re.I) for x in cfg["skip_clicks"]]
    rows = []
    limit = args.max_clicks or 10 ** 9
    sampled, per_list = 0, {}
    click_builds = {"prototype": set(), "app": set()}
    for k, item in enumerate(probe["prototype"][:limit] if all(v == "ok" for v in load.values()) else []):
        row = {"page": page, "name": item["name"]}
        if item.get("data"):
            # Rows of real data behave alike: click the first few items of each list, not every row.
            seen = per_list.setdefault(item["cont"], set())
            if item["item"] not in seen and len(seen) >= cfg["data_clicks"]:
                sampled += 1
                continue
            if k not in partner:
                sampled += 1  # the implementation's list has fewer rows here: real data, not a missing control
                continue
            seen.add(item["item"])
            row["data"] = True
        if any(x.search(item["name"]) for x in skip):
            row.update(result="skipped", why="listed in skip_clicks: check by hand")
        elif k not in partner:
            row.update(result="missing", why="no matching control in the implementation")
        elif item["disabled"] or partner[k][0]["disabled"]:
            row.update(result="match" if item["disabled"] == partner[k][0]["disabled"] else "differs",
                       why="disabled on both sides" if item["disabled"] == partner[k][0]["disabled"] else "disabled in one side only")
        elif item["unnamed"] and not item["tid"]:
            row.update(result="unverified", why="unnamed control without a test id: give it an accessible name")
        elif item["tag"] in ("input", "textarea", "select") and item.get("type") not in ("button", "submit", "reset", "checkbox", "radio", "image"):
            a = partner[k][0]
            same = (a["tag"], a.get("type")) == (item["tag"], item.get("type"))
            row.update(result="match" if same else "differs",
                       why="field of the same kind (focus only; values are not typed)" if same else f"field kind {item['tag']}/{item.get('type')} vs {a['tag']}/{a.get('type')}")
        else:
            app_item, ratio = partner[k]
            if ratio < 1:
                row["renamed"] = app_item["name"]
            o = {n: click_outcome(cfg, b, sides[n], env[n], vp, theme, cfg["pages"][page][n], el) for n, el in (("prototype", item), ("app", app_item))}
            row.update(judge(cfg, o, env, bases, data=bool(item.get("data"))))
            for side_name in ("prototype", "app"):
                if cfg[side_name].get("build_id") and o[side_name].get("after"):
                    click_builds[side_name].add(str(o[side_name]["after"].get("build")))  # "None" when unreadable: open
        rows.append(row)
    served["click_builds"] = sorted(click_builds["app"])
    served["prototype_click_builds"] = sorted(click_builds["prototype"])
    data = {"load": load, "inventory": len(probe["prototype"]), "clicked": len(rows), "data_sampled": sampled,
            "truncated": max(0, len(probe["prototype"]) - len(rows) - sampled) if all(v == "ok" for v in load.values()) else 0, "rows": rows}
    update_cell(cfg, cell_name(persona, page, theme, vp), "clicks", data, cell_meta(dict(meta, **served), persona, page, theme, vp))
    counts = {}
    for r in rows:
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    print(f"clicks {cell_name(persona, page, theme, vp)}: {counts}" + (f" · truncated {data['truncated']}" if data["truncated"] else "")
          + ("" if all(v == "ok" for v in load.values()) else f" · LOAD {load}"))


def click_outcome(cfg, b, side, env, vp, theme, spec, item):
    pg = side.page(b, env, vp, theme)
    try:
        ok, why = side.goto(pg, spec, env)
        if not ok:
            return {"error": why}
        items = inventory(pg, cfg)["items"]
        want = mask(item["name"], cfg)
        same = lambda x: (item["tid"] and x["tid"] == item["tid"]) or (not item["tid"] and mask(x["name"], cfg) == want)  # noqa: E731
        target = item["i"] if item["i"] < len(items) and same(items[item["i"]]) else next((x["i"] for x in items if same(x)), None)
        if target is None:
            return {"error": "control not found after reload (the page changed between loads)"}
        found = items[target] if target < len(items) and items[target]["i"] == target else item
        args = [target, side.mode, side.s.get("route_param", "route"), side.base_path(env), cfg["scope"], cfg["exclude"],
                item["tid"], "" if item["unnamed"] else found["name"], cfg["pair_by"]]
        before = pg.evaluate(STATE_JS, args)
        n_events, n_errs = len(pg.events), len(pg.errs)
        try:
            pg.locator(f'[data-parity-i="{target}"]').first.click(timeout=cfg.get("click_timeout_ms", 4000))
        except Exception as e:  # noqa: BLE001  never forced: an obstructed control is a finding
            lines = str(e).splitlines()
            why = next((l.strip() for l in lines if re.search(r"intercepts pointer events|not visible|not stable|not enabled|outside of the viewport|detached", l)), "")
            return {"error": "not clickable: " + (why or lines[0])[:160]}
        pg.wait_for_timeout(cfg.get("settle_ms", 700))
        after = pg.evaluate(STATE_JS, args)
        after["events"] = sorted(set(pg.events[n_events:]))
        after["build"] = served_ids(cfg, {side.name: pg}, side.name)
        after["errors"] = sorted({mask_error(e, cfg) for e in pg.errs[n_errs:]})
        for s in (before, after):
            s["lines"] = [m for m in (mask(l, cfg) for l in s.pop("text").splitlines()) if m]
            s["status"] = mask(s["status"], cfg)
        return {"before": before, "after": after}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e).splitlines()[0][:160]}
    finally:
        pg.context.close()


STATE_ATTRS = ("aria-selected", "aria-pressed", "aria-checked", "aria-current", "aria-expanded", "value")


def judge(cfg, o, env, bases, data=False):
    """Compare what the click produced on each side: the resulting values, not only whether something changed.
    For a control inside a data item, texts the click shows (an overlay's title, a status) carry that item's
    data, so only the kind of outcome is compared."""
    P, A = o["prototype"], o["app"]
    if P.get("error") or A.get("error"):
        return {"result": "differs" if A.get("error") and not P.get("error") else "unverified",
                "why": f"prototype: {P.get('error') or 'ok'}; implementation: {A.get('error') or 'ok'}"}
    pb, pa, ab, aa = P["before"], P["after"], A["before"], A["after"]
    diffs, effects = [], []
    new_err = [e for e in aa["errors"] if e not in pa["errors"]]
    if new_err:
        diffs.append(f"console error after the click: {new_err[0][:120]}")
    moved_p = pa["href"] != pb["href"] and (pa["route"] != pb["route"] or pa["origin"] != pb["origin"])
    moved_a = aa["href"] != ab["href"] and (aa["route"] != ab["route"] or aa["origin"] != ab["origin"])
    if moved_p or moved_a:
        effects.append("navigation")
        kp, ka = route_key(cfg, "prototype", pa, env, bases), route_key(cfg, "app", aa, env, bases)
        if data:  # a row's link carries that row's ID: compare where it leads, not which record
            kp, ka = route_class(kp, cfg), route_class(ka, cfg)
        if moved_p != moved_a or kp != ka:
            diffs.append(f"route {pa['route'] if moved_p else '(stays)'} vs {aa['route'] if moved_a else '(stays)'}")
    else:
        ov_p = [mask(x, cfg) for x in pa["overlays"] if x not in pb["overlays"]]
        ov_a = [mask(x, cfg) for x in aa["overlays"] if x not in ab["overlays"]]
        closed_p, closed_a = len(pa["overlays"]) < len(pb["overlays"]), len(aa["overlays"]) < len(ab["overlays"])
        sign = lambda x, y: (y > x) - (y < x)  # noqa: E731
        st_p, st_a = pa["status"] != pb["status"], aa["status"] != ab["status"]
        delta = lambda b_, a_: sorted(set(a_["lines"]) - set(b_["lines"])) + ["-" + l for l in sorted(set(b_["lines"]) - set(a_["lines"]))]  # noqa: E731
        d_p, d_a = delta(pb, pa), delta(ab, aa)
        checks = [
            ("overlay opened", bool(ov_p), bool(ov_a)),
            ("overlay closed", closed_p, closed_a),
            ("expanded state", sign(pb["expanded"], pa["expanded"]), sign(ab["expanded"], aa["expanded"])),
            ("status message", st_p, st_a),
            ("content changed", bool(d_p), bool(d_a)),
            ("popup or download", tuple(pa.get("events", [])), tuple(aa.get("events", []))),
        ]
        self_known = None not in (pb["self"], pa["self"], ab["self"], aa["self"])
        if self_known:
            sp = dict(zip(STATE_ATTRS, pa["self"].split("|"))), dict(zip(STATE_ATTRS, pb["self"].split("|")))
            sa = dict(zip(STATE_ATTRS, aa["self"].split("|"))), dict(zip(STATE_ATTRS, ab["self"].split("|")))
            checks.append(("control state", sp[0] != sp[1], sa[0] != sa[1]))
            # Where both sides expose the same state attribute, the resulting value must agree too.
            for k in STATE_ATTRS[:-1]:
                if sp[0][k] and sa[0][k] and sp[0][k] != sa[0][k]:
                    diffs.append(f"{k} after the click: prototype {sp[0][k]} vs implementation {sa[0][k]}")
        for label, xp, xa in checks:
            if xp or xa:
                effects.append(label)
            if xp != xa:
                diffs.append(f"{label}: prototype {xp} vs implementation {xa}")
        if ov_p and ov_a and ov_p != ov_a and not data:
            diffs.append(f"different overlay: {ov_p} vs {ov_a}")
        if st_p and st_a and pa["status"] != aa["status"] and not data:
            diffs.append(f"status message: '{pa['status'][:80]}' vs '{aa['status'][:80]}'")
        if d_p and d_a:
            # Compare the shape of the change (lines added, removed or both, and how many), not its text:
            # the two sides usually render different data, so the words differ even when the behaviour agrees.
            shape = lambda d: (sum(not l.startswith("-") for l in d), sum(l.startswith("-") for l in d))  # noqa: E731
            (ap, rp), (aa_, ra) = shape(d_p), shape(d_a)
            factor = cfg.get("content_size_factor", 4)
            size_off = max(len(d_p), len(d_a)) >= 3 and max(len(d_p), len(d_a)) > factor * min(len(d_p), len(d_a))
            if (ap > 0) != (aa_ > 0) or (rp > 0) != (ra > 0) or size_off:
                diffs.append(f"content changed differently: prototype +{ap}/-{rp} lines vs implementation +{aa_}/-{ra}")
        if not diffs and not self_known and set(effects) <= {"content changed"}:
            return {"result": "unverified", "why": "the control was re-rendered and could not be found again; only a content change was seen"}
    if diffs:
        return {"result": "differs", "why": "; ".join(diffs)}
    if not effects:
        return {"result": "unverified", "why": "no observable effect on either side"}
    return {"result": "match", "why": ", ".join(effects)}


# ------------------------------------------------------------------------------------------- register
KINDS = ("departure", "data", "no-effect", "manual")


def load_register(cfg):
    p = cfg.get("departures")
    full = pathlib.Path(cfg["_dir"], p) if p else None
    if not full or not full.exists():
        return [], []
    data = read_data(full) or []
    data = data if isinstance(data, list) else data.get("departures", [])
    valid, invalid = [], []
    for d in data:
        problems = [k for k in ("id", "kind", "match", "reason") if not d.get(k)]
        if d.get("kind") not in KINDS:
            problems.append("kind must be departure, data, no-effect or manual")
        if d.get("kind") in ("departure", "manual"):
            rec = str(d.get("record") or "").split("#")[0].strip()
            if not rec:
                problems.append(f"a {d.get('kind')} needs its record (a file in the repository)")
            elif not any(pathlib.Path(b, rec).is_file() for b in (cfg["_dir"], repo_root(cfg))):
                problems.append(f"record file not found: {rec}")
        try:
            re.compile(d.get("match") or "")
        except re.error as e:
            problems.append(f"match is not a valid regex ({e})")
        (invalid if problems else valid).append(d if not problems else {**d, "problems": problems})
    return valid, invalid


def allowed_kinds(text):
    """A register kind closes only the findings it can honestly close."""
    if ": unverified:" in text:
        return ("no-effect",) if "no observable effect on either side" in text else ()
    if ": skipped:" in text:
        return ("manual",)
    return ("departure", "data")


def classify(text, page, persona, register):
    kinds = allowed_kinds(text)
    for d in register:
        if d["kind"] not in kinds:
            continue
        if d.get("pages") and not any(fnmatch.fnmatchcase(page, p) for p in d["pages"]):
            continue
        if d.get("personas") and persona not in d["personas"]:
            continue
        if re.search(d["match"], text, re.I):
            return d
    return None


# ------------------------------------------------------------------------------------------- visual review
def expected_cells(cfg):
    return [(p, g, t, tuple(v)) for p in cfg["personas"] for g in cfg["pages"] for t in cfg["themes"] for v in cfg["viewports"]]


def evidence_commit(cfg):
    commits = set()
    for p, g, t, v in expected_cells(cfg):
        path = cell_path(cfg, cell_name(p, g, t, v))
        if path.exists():
            meta = json.loads(path.read_text(encoding="utf-8")).get("meta", {})
            if meta.get("config") == cfg["_digest"]:
                commits.add(meta.get("commit"))
    return sorted(commits, key=str)


def screens_digest(cfg, cell):
    """The reviewed images' identity: a recapture (same commit and config, new screenshots) needs a new look."""
    h = hashlib.sha256()
    for kind in ("proto", "app", "sbs"):
        p = pathlib.Path(cfg["out"], f"{kind}-{cell}.png")
        h.update(p.read_bytes() if p.exists() else b"missing")
    return h.hexdigest()[:16]

def cmd_review(cfg, args):
    """Write the visual-review template for the current evidence: one entry per expected cell."""
    if not args.visual_review:
        raise SetupError("review needs --visual-review <file.yml|file.json>")
    target = pathlib.Path(args.visual_review)
    if target.exists():
        print(f"{target} exists; not overwritten")
        return 2
    commits = evidence_commit(cfg)
    out = pathlib.Path(cfg["out"])
    gone = [f"{k}-{cell_name(*c)}.png" for c in expected_cells(cfg) for k in ("proto", "app", "sbs") if not (out / f"{k}-{cell_name(*c)}.png").exists()]
    if gone:
        raise SetupError(f"capture every cell first; missing screenshots: {', '.join(gone[:6])}")
    doc = {"commit": commits[0] if len(commits) == 1 else None, "config": cfg["_digest"], "verdict": "pending",
           "cells": {cell_name(p, g, t, v): {"side_by_side": str(out / f"sbs-{cell_name(p, g, t, v)}.png"), "screens": screens_digest(cfg, cell_name(p, g, t, v)),
                                               "reviewed": False, "findings": []}
                     for p, g, t, v in expected_cells(cfg)},
           "notes": "Look at every side-by-side. Set reviewed: true per cell, list anything that differs under findings "
                    "(each stays open until fixed or registered), then set verdict: pass."}
    if str(target).endswith((".yml", ".yaml")):
        import yaml
        target.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    else:
        target.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {target}: {len(doc['cells'])} cells to review")
    return 0


def check_review(cfg, path, commit, open_items):
    """(passing, why not): a current, complete, passing visual review covers every expected cell.
    An incomplete or outdated review leaves the verdict PENDING; its findings are open differences."""
    if not path:
        return False, "no visual review given"
    p = pathlib.Path(path)
    if not p.exists():
        return False, f"visual review file not found: {p}"
    try:
        doc = read_data(p) or {}
    except Exception as e:  # noqa: BLE001
        return False, f"visual review file unreadable: {e}"
    if doc.get("commit") != commit or doc.get("config") != cfg["_digest"]:
        return False, f"the visual review is for other evidence (commit {doc.get('commit')}, config {doc.get('config')}); write a new one with `review`"
    cells = doc.get("cells") or {}
    for name, c in cells.items():
        for f in (c or {}).get("findings") or []:
            open_items.append((name, f"visual: {f}"))
    missing = [cell_name(*c) for c in expected_cells(cfg) if not (cells.get(cell_name(*c)) or {}).get("reviewed")]
    if missing:
        return False, f"the visual review does not cover {len(missing)} cell(s) yet: {', '.join(missing[:6])}"
    stale = [cell_name(*c) for c in expected_cells(cfg) if (cells.get(cell_name(*c)) or {}).get("screens") != screens_digest(cfg, cell_name(*c))]
    if stale:
        return False, f"the screenshots changed since they were reviewed for {len(stale)} cell(s): {', '.join(stale[:6])}; write a new review"
    if doc.get("verdict") != "pass":
        return False, f"the visual review's verdict is '{doc.get('verdict')}', not 'pass'"
    return True, ""


# ------------------------------------------------------------------------------------------- report
def cmd_report(cfg, args):
    personas, themes, pages, vps = selection(cfg, args)
    register, invalid = load_register(cfg)
    reg_digest = register_digest(cfg)
    extra = [args.proof, args.visual_review]
    head, dirty = git_identity(cfg, extra)
    open_items, classified, rows, cells_meta = [], [], [], []
    totals = {"cells": 0, "clicks": 0, "match": 0, "unverified": 0}
    full = (set(personas), set(pages), set(themes), set(vps)) == (set(cfg["personas"]), set(cfg["pages"]), set(cfg["themes"]), {tuple(v) for v in cfg["viewports"]})
    if not full:
        open_items.append(("all", "partial selection: a proof covers every configured persona, page, theme and viewport"))
    if head == "unknown":
        open_items.append(("all", "not bound to a commit: run the engine inside the product's git repository"))
    elif dirty:
        open_items.append(("all", "the working tree has uncommitted product changes"))
    proto_digest = {p: file_digest(cfg, "prototype", env_for(cfg, "prototype", p, cfg["themes"][0], {})) for p in personas}

    def note(text, page, persona, where):
        d = classify(text, page, persona, register)
        if d:
            classified.append((where, text, d))
        else:
            open_items.append((where, text))

    for persona in personas:
        for page in pages:
            for theme in themes:
                for vp in vps:
                    cell = cell_name(persona, page, theme, vp)
                    where = cell
                    path = cell_path(cfg, cell)
                    if not path.exists():
                        open_items.append((where, "missing evidence: run capture, audit and clicks for this cell"))
                        continue
                    ev = json.loads(path.read_text(encoding="utf-8"))
                    meta = ev.get("meta", {})
                    if meta.get("cell") != [persona, page, theme, vp[0], vp[1]]:
                        open_items.append((where, f"evidence belongs to another cell {meta.get('cell')}"))
                        continue
                    if meta.get("config") != cfg["_digest"]:
                        open_items.append((where, "stale evidence: the config changed since this cell was captured"))
                        continue
                    cells_meta.append((cell, meta))
                    for s in ("capture", "audit", "clicks"):
                        sm = (meta.get("stages") or {}).get(s)
                        if s not in ev or not isinstance(sm, dict):
                            open_items.append((where, f"incomplete evidence: no {s}"))
                            continue
                        if sm.get("engine") != ENGINE_VERSION:
                            open_items.append((where, f"{s} ran on engine v{sm.get('engine')}, not v{ENGINE_VERSION}"))
                        if sm.get("dirty") is not False:
                            open_items.append((where, f"{s} ran on a working tree with uncommitted product changes (or outside git)"))
                        if sm.get("prototype_digest") != proto_digest[persona]:
                            open_items.append((where, f"{s} ran against another version of the prototype"))
                    totals["cells"] += 1
                    for kind in ("proto", "app", "sbs"):
                        if not pathlib.Path(cfg["out"], f"{kind}-{cell}.png").exists():
                            open_items.append((where, f"missing screenshot {kind}-{cell}.png: rerun capture"))
                    c, a = ev.get("capture", {}), ev.get("audit", {})
                    k = ev.get("clicks") or {}
                    k = k if isinstance(k, dict) else {"rows": k}
                    for side, why in (c.get("load") or {}).items():
                        if why != "ok":
                            open_items.append((where, f"{side} did not load for capture: {why}"))
                    for side in ("prototype", "app"):
                        if (a.get(side) or {}).get("error"):
                            open_items.append((where, f"{side} did not load for the contrast audit: {a[side]['error']}"))
                    for side, why in (k.get("load") or {}).items():
                        if why != "ok":
                            open_items.append((where, f"{side} did not load for the click-through: {why}"))
                    if k.get("truncated"):
                        open_items.append((where, f"click-through capped: {k['truncated']} of {k.get('inventory')} controls not clicked (rerun without --max-clicks)"))
                    for kind, items in (("missing in implementation", c.get("only_prototype", [])), ("only in implementation", c.get("only_app", [])),
                                        ("disabled state differs", c.get("disabled_differs", [])), ("new console error", c.get("new_errors", [])),
                                        ("copy removed", c.get("text_removed", [])), ("copy added", c.get("text_added", [])),
                                        ("structure differs", c.get("structure", [])), ("style differs", c.get("style", []))):
                        for x in items:
                            note(f"{kind}: {x}", page, persona, where)
                    for p_name, a_name, _ in c.get("renamed", []):
                        note(f"renamed: '{p_name}' -> '{a_name}'", page, persona, where)
                    for f in a.get("new_failures", []):
                        note(f"contrast {f['ratio']}:1 < {f['need']}:1 on '{f['text']}' ({f['where']})", page, persona, where)
                    rws = k.get("rows", [])
                    ok = sum(r["result"] == "match" for r in rws)
                    unv = [r for r in rws if r["result"] == "unverified"]
                    totals["clicks"] += len(rws)
                    totals["match"] += ok
                    totals["unverified"] += len(unv)
                    for r in rws:
                        if r["result"] != "match":
                            note(f"click '{r['name']}': {r['result']}: {r.get('why', '')}", page, persona, where)
                    rows.append(f"| {cell} | {len(c.get('prototype', {}).get('items', []))}/{len(c.get('app', {}).get('items', []))} | {ok}/{len(rws)} ({len(unv)} unverified{', capped' if k.get('truncated') else ''}) | "
                                f"{len(c.get('only_prototype', []))}/{len(c.get('only_app', []))}/{len(c.get('renamed', []))} | "
                                f"-{len(c.get('text_removed', []))}/+{len(c.get('text_added', []))} | {len(c.get('structure', []))}/{len(c.get('style', []))} | "
                                f"{c.get('data_changed', 0)} | {len(c.get('new_errors', []))} | {len(a.get('new_failures', []))} | "
                                f"{c.get('prototype', {}).get('height', '–')}/{c.get('app', {}).get('height', '–')} | "
                                f"{'' if c.get('pixel_ratio') is None else format(c['pixel_ratio'], '.1%')} | {meta.get('commit')} |")
    commits = sorted({m.get("commit") for _, m in cells_meta}, key=str)
    if len(commits) > 1:
        open_items.append(("all", f"mixed commits: evidence from {commits}; rerun every cell on one commit"))
    elif commits and commits[0] != "unknown" and head != "unknown" and commits[0] != head:
        moved = changed_since(cfg, commits[0], extra)
        if moved:
            open_items.append(("all", f"the product changed since the evidence's commit {commits[0]}: {', '.join(moved[:6])}"))
    stage_metas = [sm for _, m in cells_meta for sm in (m.get("stages") or {}).values() if isinstance(sm, dict)]
    # What every stage, and every click, actually loaded: one implementation build for the whole proof.
    builds = sorted({str(sm.get("app_build")) for sm in stage_metas} | {str(b_) for sm in stage_metas for b_ in sm.get("click_builds") or []})
    app_base = Side(cfg, "app").base(env_for(cfg, "app", personas[0], themes[0], {}))
    if cfg["app"].get("build_id"):
        if len(builds) > 1 or "None" in builds:
            open_items.append(("all", f"implementation build ids differ or are missing across stages, clicks and cells: {builds}"))
        elif cfg["app"].get("expect_build") and commits:
            want = tpl(cfg["app"]["expect_build"], {"commit": commits[0]})
            if want not in builds[0]:
                open_items.append(("all", f"the implementation serves build {builds[0]}, not the evidence's commit ({want})"))
    if not is_local(app_base) and not (cfg["app"].get("build_id") and cfg["app"].get("expect_build")):
        open_items.append(("all", "a deployed implementation needs `app.build_id` and `app.expect_build` (e.g. \"{commit}\") so the proof shows it saw the evidence's commit"))
    # The prototype: each cell's stages saw one document (or one prototype build); a URL prototype is checked again.
    proto_base = Side(cfg, "prototype").base(env_for(cfg, "prototype", personas[0], themes[0], {}))
    proto_url = proto_base.startswith(("http:", "https:"))
    all_pbuilds = set()
    for cell, m in cells_meta:
        sms = [sm for sm in (m.get("stages") or {}).values() if isinstance(sm, dict)]
        docs = {str(sm.get("prototype_served")) for sm in sms}
        pbuilds = {str(sm.get("prototype_build")) for sm in sms} | {str(b_) for sm in sms for b_ in sm.get("prototype_click_builds") or []}
        all_pbuilds.update(pbuilds)
        if cfg["prototype"].get("build_id"):
            if "None" in pbuilds:
                open_items.append((cell, "the prototype build id is missing in this cell"))
        elif len(docs) > 1:
            open_items.append((cell, "the prototype document changed between this cell's stages"))
        cap = (m.get("stages") or {}).get("capture") or {}
        if proto_url and not cfg["prototype"].get("build_id"):
            url, digest = cap.get("prototype_url"), cap.get("prototype_served")
            try:
                import urllib.request
                with urllib.request.urlopen(url, timeout=20) as r:
                    now = hashlib.sha256(r.read()).hexdigest()[:16]
                if now != digest:
                    open_items.append((cell, "the prototype at its URL changed since the evidence was captured (or needs sign-in: set `prototype.build_id`)"))
            except Exception as e:  # noqa: BLE001
                open_items.append((cell, f"cannot re-check the prototype at {url}: {e} (set `prototype.build_id` for a signed-in prototype)"))
    if cfg["prototype"].get("build_id") and len(all_pbuilds - {"None"}) > 1:
        open_items.append(("all", f"the prototype served several builds during the run: {sorted(all_pbuilds - {'None'})}"))
    provenance = (f"implementation build {', '.join(b_ for b_ in builds if b_ != 'None') or '(no build_id)'}; prototype "
                  + (f"build {', '.join(sorted(all_pbuilds - {'None'})) or '(missing)'}" if cfg["prototype"].get("build_id")
                     else f"documents {len({str(sm.get('prototype_served')) for sm in stage_metas})} (digest per cell)"))
    for d in invalid:
        open_items.append(("register", f"invalid entry {d.get('id', '?')}: {'; '.join(d['problems'])}"))
    findings = []
    reviewed, review_why = check_review(cfg, args.visual_review, commits[0] if len(commits) == 1 else None, findings)
    for where, text in findings:  # visual findings close only by a fix or a registered decision, like the rest
        tup = where.split("~")
        note(text, tup[1] if len(tup) > 1 else "", tup[0], where)
    verdict = "FAIL" if open_items else ("PASS" if reviewed else "PENDING VISUAL REVIEW")
    by_kind = {}
    for _, _, d in classified:
        by_kind[d["kind"]] = by_kind.get(d["kind"], 0) + 1
    out = pathlib.Path(cfg["out"])
    try:
        evid = os.path.relpath(out, cfg["_dir"])
    except ValueError:
        evid = str(out)
    stamps = sorted(st.get("at", "") for _, m in cells_meta for st in (m.get("stages") or {}).values() if isinstance(st, dict))
    label = {"departure": "(a)", "data": "(b)", "no-effect": "no effect", "manual": "checked by hand"}
    lines = [
        "# Design parity proof", "",
        f"**Verdict: {verdict}.** {totals['match']} of {totals['clicks']} clicks give the prototype's outcome ({totals['unverified']} unverified) "
        f"across {totals['cells']} of {len(personas) * len(pages) * len(themes) * len(vps)} expected cells. "
        f"Classified: {by_kind.get('departure', 0)} accepted departures (a), {by_kind.get('data', 0)} run data (b), "
        f"{by_kind.get('no-effect', 0)} confirmed no-effect clicks, {by_kind.get('manual', 0)} checked by hand; **{len(open_items)} open**.", "",
        f"- Scope: {'every configured cell' if full else 'PARTIAL selection (not a proof)'}; personas {personas}, pages {len(pages)}, themes {themes}, viewports {[f'{w}x{h}' for w, h in vps]}.",
        f"- Evidence: commit {', '.join(f'`{c}`' for c in commits) or 'none'} (report run at `{head}`{', dirty' if dirty else ''}); config digest `{cfg['_digest']}`; "
        f"register digest `{reg_digest}`; engine v{ENGINE_VERSION}; captured {stamps[0] if stamps else '–'} → {stamps[-1] if stamps else '–'}.",
        f"- Served: {provenance}.",
        f"- Visual review: {'complete and passing in `' + str(args.visual_review) + '`' if reviewed else '**not complete**: ' + review_why + ' (write it with `review --visual-review <file>`, look at every side-by-side, then report with it)'}.", "",
        "## Matrix", "",
        "Parity is look and feel and behaviour, not content: where the implementation renders real data and the prototype a mock, the real data wins. "
        "Data lines (text inside rows, list items and cards; numbers and dates everywhere) are counted for transparency and never fail the gate.", "",
        "| cell (persona~page~theme~viewport) | controls proto/impl | clicks matching | missing/extra/renamed | copy -/+ | structure/style | data lines changed (not a defect) | new errors | new contrast failures | height proto/impl | pixels differing | commit |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|", *rows, "",
        "## Open (fix as a defect (c), or classify with the owner's decision)", "",
        "| where | difference |", "|---|---|", *([f"| {w} | {t} |" for w, t in open_items] or ["| – | none |"]), "",
        "## Classified", "",
        "| where | difference | class | id | reason | record |", "|---|---|---|---|---|---|",
        *([f"| {w} | {t} | {label[d['kind']]} | {d['id']} | {d['reason']} | {d.get('record', '')} |" for w, t, d in classified] or ["| – | none | | | | |"]), "",
        "## Reproduce", "",
        f"`python <ait-design-parity>/scripts/parity.py all -c {os.path.basename(args.config)}`, then `review` and `report --visual-review <file>`; "
        f"evidence (screenshots, side-by-sides, per-cell JSON) in `{evid}`, not committed.",
    ]
    target = pathlib.Path(args.proof) if args.proof else out / "proof.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"report: {target} · {verdict} · open {len(open_items)} · classified {len(classified)}")
    return {"PASS": 0, "FAIL": 1}.get(verdict, 3)


# ------------------------------------------------------------------------------------------- commands
def run_stages(cfg, args, stages):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SetupError("Playwright is required: pip install playwright && python -m playwright install chromium")
    personas, themes, pages, vps = selection(cfg, args)
    pathlib.Path(cfg["out"]).mkdir(parents=True, exist_ok=True)
    fns = {"capture": stage_capture, "audit": stage_audit, "clicks": stage_clicks}
    with sync_playwright() as p:
        b = launch(p)
        try:
            for persona in personas:
                ids = discover(cfg, b, persona)
                for stage in stages:
                    meta = run_meta(cfg, persona, [args.proof, args.visual_review])  # measured per stage
                    for theme in themes:
                        for vp in vps:
                            for page in pages:
                                fns[stage](cfg, args, b, persona, theme, vp, page, ids, meta)
        finally:
            b.close()


def cmd_sweep(cfg, args):
    personas = args.persona.split(",") if args.persona else list(cfg["personas"])
    base = [sys.executable, os.path.abspath(__file__), "all", "-c", args.config, "--no-report"]
    for k in ("theme", "pages", "viewport"):
        if getattr(args, k):
            base += [f"--{k}", getattr(args, k)]
    if args.max_clicks:
        base += ["--max-clicks", str(args.max_clicks)]
    procs, queue, failed = [], list(personas), []
    while queue or procs:
        while queue and len(procs) < max(1, args.workers):
            persona = queue.pop(0)
            log = open(pathlib.Path(cfg["out"], f"sweep-{persona}.log"), "w", encoding="utf-8")
            procs.append((persona, subprocess.Popen(base + ["--persona", persona], stdout=log, stderr=subprocess.STDOUT,
                                                    env={**os.environ, "PYTHONIOENCODING": "utf-8"}), log))
        for item in list(procs):
            if item[1].poll() is not None:
                item[2].close()
                procs.remove(item)
                print(f"sweep {item[0]}: exit {item[1].returncode}")
                if item[1].returncode != 0:
                    failed.append(item[0])
        time.sleep(1)
    code = cmd_report(cfg, args)
    if failed:
        print(f"sweep: worker(s) failed: {failed} (see sweep-<persona>.log); their cells are reported as missing")
        return 1
    return code


def main():
    ap = argparse.ArgumentParser(description="Design parity: approved prototype vs implementation (web UI)")
    ap.add_argument("command", choices=["init", "capture", "audit", "clicks", "report", "review", "all", "sweep"])
    ap.add_argument("-c", "--config", default="parity.yml")
    ap.add_argument("--persona")
    ap.add_argument("--theme")
    ap.add_argument("--pages")
    ap.add_argument("--viewport", help="e.g. 1280x800,1920x1080")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--max-clicks", type=int, default=0, help="per page, for a quick pass")
    ap.add_argument("--proof", help="where to write the proof (default <out>/proof.md)")
    ap.add_argument("--visual-review", help="the structured visual review (written by `review`, filled in by the reviewer); needed for PASS")
    ap.add_argument("--no-report", action="store_true")
    args = ap.parse_args()
    try:
        if args.command == "init":
            target = pathlib.Path(args.config)
            if target.exists():
                print(f"{target} exists; not overwritten")
                return 2
            target.write_text(json.dumps(STARTER, indent=2) if str(target).endswith(".json") else STARTER_YAML, encoding="utf-8")
            print(f"wrote {target}: describe both sides, the personas and the page pairs")
            return 0
        cfg = load_config(args.config)
        pathlib.Path(cfg["out"]).mkdir(parents=True, exist_ok=True)
        if args.command == "report":
            return cmd_report(cfg, args)
        if args.command == "review":
            return cmd_review(cfg, args)
        if args.command == "sweep":
            return cmd_sweep(cfg, args)
        stages = ["capture", "audit", "clicks"] if args.command == "all" else [args.command]
        run_stages(cfg, args, stages)
        if args.command == "all" and not args.no_report:
            return cmd_report(cfg, args)
        return 0
    except SetupError as e:
        print(f"parity: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
