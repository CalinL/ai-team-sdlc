# Engine configuration

One file (`parity.yml`, or `.json`) describes both sides. Strings can use `{persona}`, `{theme}`,
`{side}`, `{page}`, every variable of the persona for that side, and every placeholder resolved by
`discover`. A placeholder left unresolved in a route fails that page with a clear message.

## Contents
1. Sides
2. Personas, themes, viewports
3. What is compared
4. Pages, run-time IDs and route equivalences
5. The register, evidence and verdict
6. Recipes

## 1. Sides
Both `prototype` and `app` take the same keys.

| Key | Meaning |
|---|---|
| `base` | A file path (relative to the config; a Windows drive path works) or a URL; a query already on it is kept |
| `route` | `hash` (`base?query#/route`), `path` (`base` + `/route?query`; the base's path is the base path, stripped when routes are read back) or `query` (`base?query&route=/route`; parameter name in `route_param`) |
| `query` | Query string added on every load, e.g. `persona={persona}&theme={theme}`; its parameters are ignored when routes are compared |
| `storage` | `{local: {...}, session: {...}}` written before any page script runs: a mock sign-in, the theme |
| `storage_state` | A Playwright storage-state file (cookies and storage) saved once after a real, interactive sign-in, e.g. `.parity/auth/{persona}.json`; git-ignore it, never commit it |
| `init` | JavaScript run before page scripts on every load (flags, a stubbed clock) |
| `after` | JavaScript run after the page is ready, to put it in a state |
| `ready` | A selector to wait for that exists only when signed in (`main h1`); `ready_timeout_ms` (default 15000) |
| `guard` | A selector that exists only when signed **out** (a sign-in form); visible means the page fails, instead of a sign-in screen being compared |
| `wait_ms` | Extra settle time after ready (data reads, animations) |
| `build_id` | JavaScript expression returning the build's identity (`window.__BUILD__`), read in every stage and on every click's page. **The app needs it, with `expect_build` (e.g. `"{commit}"`, which must appear in it), when it is not local.** A prototype behind sign-in or served from several URLs uses it instead of document digests |

The browser is silent (speech stubbed, audio muted), uses reduced motion, a fixed `locale` and
`timezone` (top level), device scale 1, and never forces a click, so captures repeat and an obstructed
control is a finding.

## 2. Personas, themes, viewports
```yaml
personas:
  viewer: { prototype: { role: viewer }, app: { account: test-viewer } }
  editor: { prototype: { role: editor }, app: { account: test-editor } }
themes: [light, dark]
viewports: [[1280, 800], [1920, 1080]]
```
A persona is a set of template variables per side: whatever that side needs to sign in as that role.
Persona, theme and page names use letters, digits, `_` and `-`. The engine also sets the browser's
`prefers-color-scheme` from the theme, so an app that follows the system theme follows it.

## 3. What is compared
| Key | Default | Meaning |
|---|---|---|
| `scope` | `body` | The region compared (usually `main`); open overlays outside it (dialogs, menus, popovers rendered in a portal) are included automatically |
| `exclude` | `[]` | Selectors removed from the inventory and text (footer, prototype-only controls) |
| `volatile` | `[]` | Regexes masked before comparing names, text and errors (clocks, countdowns, timestamps) |
| `pair_by` | `[data-testid]` | Attributes that pair controls before names do |
| `aliases` | `{}` | `prototype name: implementation name` for a control whose words differ by decision |
| `fuzzy` | `0.6` | After exact pairing, controls pair by best similarity at or above this ratio and are reported as **renamed** (always open until classified); `1` turns it off |
| `skip_clicks` | `["^(Sign out|Log out)$"]` | Regexes on control names never clicked (destructive or external actions); they are still paired, and each is open until a `manual` entry records the hand check |
| `settle_ms`, `click_timeout_ms` | 700, 4000 | Click-through timing |
| `content_size_factor` | `4` | When both sides change the page's content, the changes must have the same shape (lines added, removed or both) and sizes within this factor; the words are not compared, because the two sides usually render different data |
| `ignore_query` | `[]` | Query parameters dropped when routes are compared (`"*"` drops the whole query) |
| `data` | rows, list items, cards (`tbody tr, [role=row], li, [role=listitem], [role=article], article, [role=feed] > *, [data-parity-data]`) | Data items: their text is content (counted, never a defect), their controls pair by position, their template is compared |
| `data_not` | `nav, [role=navigation], [role=tablist], [role=menu], [role=menubar], header, footer, [data-parity-ui]` | Containers whose items are UI, not data (menus, tabs, navigation) |
| `mask_numbers` | `true` | Numbers, dates and short ID codes (`c001`, `VA-2`) are data everywhere (copy, names, status messages); put other run-dependent words (a time-of-day greeting) in `volatile` |
| `style`, `style_props` | `true`; font family, size, weight, colour, background, border width and colour, radius, text transform | Style parity of paired controls, the first item of each list and headings; `false` turns it off |
| `style_tolerance_px`, `style_tolerance_color` | 1, 24 | Allowed difference in px values and in the sum of RGB channels |
| `data_clicks` | 2 | Items clicked per list (rows of real data behave alike) |
| `route_id_segments` | numbers, hex or UUIDs, codes with a separator and a digit (`P-1`), 24+ characters | Regex for the path segments of a data row's link that name its record; every other segment is part of where the link leads |
| `action_labels` | a regex of common action verbs (open, edit, delete, view, approve, …) | Row labels that are actions even in a single-row list; elsewhere a label is an action when it repeats across rows |

**Look and feel, not content.** The prototype's data is mock data; the product's is real, and the real
data wins. Text inside `data` items, every number and every date are content: counted in the proof
for transparency, never a defect. What the engine compares is design: the page outline, each list's
item template, the UI copy outside data items, the computed styles, and what every click does.

Accessible names come from `aria-labelledby`, `aria-label`, a `<label>`, a button input's value, the
visible text, a child image's `alt` or an SVG title, then `title` or `placeholder`. An unnamed control
is kept as `(unnamed tag#id)` and its click is unverified: give it a name or a test id.

A click's outcome is compared by value, not only by whether something changed: the route (when either
side navigates), the overlay opened or closed and its name, expanded state (`aria-expanded`,
`details[open]`), the visible status message's text, the shape of the content change (lines added,
removed or both, and roughly how many), a popup or
download, the control's own state values (`aria-selected|pressed|checked|current`, found again by test
id or name if the control was re-rendered), and console errors the click raised. Text fields pair by
kind and are not typed into. A re-rendered control that can't be found again, with only a content
change seen, is unverified. For a control inside a data item, texts its click shows (a dialog title,
a status) and the record its link opens are that item's data: only the kind of outcome and where the
link leads (its route pattern: record segments masked, i.e. numbers, hex or UUIDs, codes such as
`P-1`, very long slugs; words and versions such as `view`, `delete`, `new`, `v2` and query keys kept)
are compared. Errors keep their status codes (a 500 is not a 404); only
IDs in their paths are masked. A contrast failure the prototype shares is excused only for the same
occurrence (text, element kind, and n-th in document order); one that moves to another instance is new.

## 4. Pages, run-time IDs and route equivalences
```yaml
discover:
  ITEM: { from: ["/items"], pattern: "^/items/([^/?#]+)$" }      # first link on /items matching
pages:
  list:   { prototype: "/items",      app: "/items" }
  detail: { prototype: "/items/P-1",  app: "/items/{ITEM}" }
  edit:   { prototype: { route: "/items/P-1", after: ["document.querySelector('#edit').click()"] },
            app:       { route: "/items/{ITEM}", after: ["document.querySelector('[data-testid=edit]').click()"], wait_ms: 500 } }
routes:
  - { prototype: "^/items/P-1(/.*)?$", app: "^/items/{ITEM}(/.*)?$" }
```
- `discover` reads the implementation's own links (signed in as the persona), resolves each against
  the page and reads its route in the app's routing mode, so opaque per-run IDs never sit in the
  config. Entries run in order (a later `from` may use an earlier ID); no match fails the run.
- A page side is a route string or `{route, after, ready, wait_ms}`.
- Two routes are equivalent when they are the same `pages` entry, or match the same `routes` pair
  with the same captured groups; the two sides may use different routing modes.

## 5. The register, evidence and verdict
`departures:` names the register ([classification.md](classification.md)); an invalid entry is listed
as open and ignored. `out:` is the evidence folder (git-ignored; `PARITY_OUT` overrides it):
`cell-<persona>~<page>~<theme>~<w>x<h>.json` per cell (its tuple, and per stage the engine version,
commit, dirty flag, prototype digest, build id and time), `proto-*.png`, `app-*.png`, `sbs-*.png`,
`text-*.diff`, `proof.md`, `sweep-*.log`.

The report always expects every configured cell and every control: a slice or a capped click-through is
open. It also needs one commit with a clean product tree, unchanged product files since that commit,
the current engine, the same prototype document across each cell's stages (a URL prototype is fetched
again at that cell's URL at report time, or bound by `prototype.build_id`; a file prototype must match
its file), every screenshot, and one implementation build across stages and clicks (`build_id` and
`expect_build`, required when the implementation is not local). Exempt from the dirty check are only the reviewer's own files:
the evidence folder, config, register, proof, visual review, `delivery/results/`, `.copilot-tracking/`
and any path in `reviewer_files`.

The visual review is structured (`review` writes it): the evidence's commit and config digest, one entry
per cell with the digest of its screenshots, `reviewed` and `findings`, and a `verdict`. It must match
the evidence (a recapture needs a new look), cover every cell and say `pass`; each finding is a
difference like any other: open until fixed or registered. Verdict: FAIL (exit 1), PENDING VISUAL
REVIEW (3), PASS (0).

## 6. Recipes
- **A prototype with a persona switch and theme in the URL**: put both in `query`.
- **An implementation with a mock or test sign-in**: `storage` or `init`; never a real user's credentials.
- **Only interactive sign-in (OAuth, SSO)**: sign in once per persona in a Playwright browser, save
  `context.storage_state(path=...)`, point `storage_state` at it, and set `guard`. Re-record when it
  expires. Tokens held only in memory can't be replayed; use a test environment with a test sign-in.
- **A state reached by clicks** (a dialog, a selected tab): a page with an `after` script per side.
- **Same app, different routing** (prototype hash, product path): set `route` per side; pages and
  `routes` pairs make them equivalent.
- **A quick pass**: `--pages home --theme dark --max-clicks 20`, then the full run before the proof.
- **Not covered**: content inside iframes and closed shadow roots, canvas-drawn controls, hover-only
  menus and drag and drop. Check those by hand and record what you checked in the visual-review notes.
