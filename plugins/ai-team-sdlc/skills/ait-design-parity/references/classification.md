# Classifying differences

Every difference the engine or a reviewer finds ends as exactly one class. The proof lists the class
next to each, and the gate fails while any is open.

| Class | Meaning | Evidence it needs |
|---|---|---|
| **(a) accepted departure** | The implementation differs on purpose | A decision record and the owner's word; a register entry pointing at it |
| **(b) run data** | Rendered correctly from the product's data, which differs from the prototype's fixture: **the real data wins** | Mostly automatic (text in data items, numbers and dates are content and never open); register only data the engine saw as UI copy, naming the field |
| **(c) defect** | Everything else | Fixed and rerun; never explained away |

## What never counts as (a) or (b)
- "The API doesn't return it": first look for the value in reads the product already makes; if it
  is stored but not served, it is a data defect for the backend lane, not run data.
- "The prototype is wrong": only when the truth (Phase 0.2) says so; otherwise implement the prototype.
- "An earlier decision allowed it": check that the decision covers this exact difference. A
  departure recorded for one screen is not a licence for the next.
- Layout, spacing, colour, wrapping, clipping, contrast and icon rendering: these are defects unless
  a recorded decision names them (for example a contrast fix the prototype itself failed).
- A control or action the prototype has and the implementation lacks for a persona allowed to use it.

## What usually is (a)
- Prototype-only devices: a presenter pill, a persona switch, a demo key, a review overlay.
- An operation the product keeps that the prototype omits (a reject or dismiss action the
  requirements demand).
- Wording changed for honesty: the product must not overstate what its data says.
- Accessibility fixes where the prototype fails a contrast or keyboard rule.
- Platform boundaries: data a role may not see in the product even though the prototype shows it.

## The register
YAML or JSON, committed beside the proof (the classification must be rerunnable):
```yaml
- id: DEP-01                 # cite it in the proof and the decision record
  kind: departure            # departure (a) | data (b) | no-effect (a confirmed no-op click) | manual (a skipped control checked by hand)
  pages: [settings, "detail*"]   # optional; glob on page names
  personas: [editor]         # optional
  match: "only in implementation: Reject|click 'Reject'"   # regex on the difference text
  reason: "Kept by decision 012: the requirement needs a reject path"
  record: architecture/adr/012-reject-kept.md   # required for departure and manual: an existing file
```
`id`, `kind`, `match` and `reason` are required; an entry that fails validation is listed as open
and ignored. A kind closes only what it honestly can: `no-effect` only a click with no observable
effect on either side, `manual` only a skipped control, `departure` and `data` everything else except
unverified clicks. Evidence problems (missing, stale, partial or dirty evidence, load failures) are
never classifiable. The engine's difference texts are: `missing in implementation: <name>`,
`only in implementation: <name>`, `renamed: '<prototype name>' -> '<implementation name>'`,
`disabled state differs: <name>`, `copy removed: <line>`, `copy added: <line>`,
`structure differs: outline … | list N items carry …`, `style differs: '<name>': <property> <a> vs <b>`,
`new console error: <message>`, `click '<name>': missing|differs|unverified|skipped: <why>`,
`contrast <ratio>:1 < <min>:1 on '<text>' (<where>)`, and `visual: <finding>` from the visual review.

Add an entry only with the owner's decision on record. An entry that matches too broadly hides
defects: match the specific control or text, not a whole page.

## The proof
The engine binds it to the evidence's commit and puts the verdict first: clicks matching out of
total (and how many unverified), cells evidenced out of expected, classified counts, open count.
Then the matrix (persona × page × theme × viewport), the open list, and the classified list with each
entry's id, reason and record. Never round a partial result up: "2,134 of 2,146 match; the 12 are run
data, named" is a result; "parity achieved" is not.
