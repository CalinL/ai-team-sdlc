# Contract mode — configuration and receipts

Reference for `ait-contract-mode` §1, §7 and §8. The rules live in `SKILL.md`; this file holds the
long-form example and schemas.

## `.github/ai-sdlc.yml` (annotated example)
All paths are the host repo's choice and are relative to the repo root.

```yaml
# .github/ai-sdlc.yml
contract:
  brief: delivery/brief.md                  # REQUIRED. The run's brief, owned outside this team
  requirements: specs/prd.md                # OPTIONAL. An existing PRD: slice it, never rewrite it
  stages: { design: false, prototype: ui-spec }
  paths:                                    # OPTIONAL. Defaults shown (runs started on 1.1.1)
    stories: "specs/features/{feature}/stories.md"   # {feature} = the feature folder's name
    prototype: specs/ui/
    specs: specs/features/
    results: delivery/results/
  decisions: { dir: architecture/adr/, proposed_status: Proposed, accepted_status: Accepted }
  protected: [architecture/]                # the decisions.dir exception below still lets the team add a new Proposed record
  frozen: []                                # add the evaluation set when it is accepted; frozen binds every agent
  external_gates:
    - { id: prototype-accepted, before: specs, file: "specs/ui/ACCEPTED.md" }
    - { id: spec-conformance, before: build, file: "delivery/conformance/{spec}.md" }
    - { id: release-acceptance, before: signoff, file: "delivery/results/acceptance-{version}.md" }
  autonomy:                                 # OPTIONAL (1.2.0). Omit it and every gate stays human-confirmed
    delegation: .github/delegation.yml      # the host's standing-delegation file (written by the human only)
    delegable_gates: [spec-conformance]     # only gates with before: build; never release acceptance
review:
  independence: required
```

## Validation checklist (§1)
Run every check and report **all** errors together; any error stops the run.

| # | Check | Applies when |
|---|-------|--------------|
| 1 | The file parses as YAML | the file exists |
| 2 | `brief` is present and readable | `contract:` exists |
| 3 | Every listed path is relative to the repo root and has no `..` (`brief`, `requirements`, `paths.*`, `decisions.dir`, `protected[]`, `frozen[]`, `path_check`, `external_gates[].file`) | `contract:` exists |
| 4 | `stages.prototype` ∈ {`spike`, `ui-spec`} | it is set |
| 5 | `paths.prototype` is set (a new run defaults it to `specs/ui/`) | `stages.prototype: ui-spec` on a resumed run started on 1.1.0 |
| 5b | `{feature}` appears only in `paths.stories`, and that path resolves under the effective `paths.specs` | `paths.stories` contains `{feature}` |
| 6 | every `external_gates[].before` ∈ {`stories`, `prototype`, `specs`, `build`, `signoff`} | gates are listed |
| 7 | `external_gates[].id` values are unique | gates are listed |
| 8 | `review.independence` ∈ {`off`, `warn`, `required`} | `review:` exists |
| 9 | `autonomy.delegation` is relative with no `..`; every `autonomy.delegable_gates[]` is an existing gate `id` whose `before` is `build` | `contract.autonomy:` exists |
| — | Unknown keys → **warning** only, then ignored | always |

Example error report:
```
.github/ai-sdlc.yml is invalid — the run is stopped (no fallback to default mode):
- contract.brief: missing
- contract.external_gates[1].before: "deploy" is not one of stories | prototype | specs | build | signoff
- contract.paths.stories: "stories/{feature}.md" uses {feature} but does not resolve under contract.paths.specs (specs/features/)
```

## Acceptance receipt schema (§7)
Written by a **human**, never by the team. One file per gate, at the gate's `file` path with the
placeholders filled (`{spec}`, `{version}`: see `SKILL.md` §13).

```markdown
---
status: accepted            # accepted | rejected
accepted_by: <name>         # a human
accepted_at: <ISO date>
artifact: <path accepted>
digest: <digest of the accepted artifact, computed as in SKILL.md §13>
---
<free text: conditions, notes>
```

A gate is met only when the receipt exists, says `status: accepted`, its `digest` equals the
artifact's **current** digest, **and** `delivery/approvals.md` holds the human's confirmation of that gate
id and digest. Record that confirmation the first time the human gives it, for example:

```markdown
### External gate confirmed — prototype-accepted
- Gate: prototype-accepted · Artifact: specs/ui/ · Digest: <sha256>
- Confirmed by: <human name> · <ISO timestamp>
- Quote: "<verbatim confirmation from the human turn>"
```

### Delegated receipt (1.2.0, only a gate in `autonomy.delegable_gates`)
Written by the host's own recorder under the host's checks, never by the team. Same schema, with
`accepted_by` naming the delegation, for example:

```markdown
---
status: accepted
accepted_by: "ma-software-factory (delegated, DLG-1): clean renewal, no new condition"
accepted_at: 2026-12-08
artifact: specs/features/001-x/001-x.md
digest: <sha256>
verdict: conforms
new_conditions: none
guarded_changes: none
t3_escalation: none
card_digest: <sha256, the same as digest>
---
```

A **class-D** receipt (1.3.0, only when the delegation file's `classes.D` matches its path) replaces the
clean-renewal declaration with the review fields the host's path check verified, and keeps its conditions
(new or changed ones are allowed):

```markdown
---
status: accepted
accepted_by: "ma-software-factory (delegated, DLG-2): class D, stop check clear, panel cleared"
accepted_at: 2026-12-20
artifact: specs/features/002-x/002-x.md
digest: <sha256>
card_digest: <sha256, the same as digest>
review_files: delivery/conformance/002-x.md specs/features/002-x/002-x.md
review_digest: <the full digest: 64 hex for the manifest of review_files, or the 40-hex blob id for one file>
lineage: <the model families that wrote the reviewed files>
---

## Stop check
- S1: no — <evidence>
- …
- S11: no — <evidence>
```

The delegation file then lists records by class:

```yaml
classes:
  R: [delivery/conformance/*.md]          # clean renewals (1.2.0's `delegable` list means class R)
  D: [delivery/conformance/*.md]          # delegated decisions (1.3.0)
```

Either class meets §7 item 4 only when the receipt renews a gate a human confirmed before for the same
`artifact`, and while the delegation file is `status: active` with its `id`, `accepted_by`
and `accepted_at`, lists the receipt's path for its class (`classes`, or `delegable` for class R), and
`delivery/approvals.md` holds the human's one-time confirmation of that delegation and the file's current
digest:

```markdown
### Standing delegation confirmed — DLG-1
- Delegation: .github/delegation.yml · Digest: <sha256> · Gates: spec-conformance
- Confirmed by: <human name> · <ISO timestamp>
- Quote: "<verbatim confirmation from the human turn>"
```

## `decisions.md` link lines (§8; historical, 1.1.0)
Under 1.1.0, one line per record in `decisions.dir` was added to the run's `decisions.md`. From
1.1.1 on, nothing is appended: a resumed 1.1.0 run keeps that file read-only, and a run started on
1.1.1 has no `decisions.md`. The format, for reading older runs:

```
[ADR-012](architecture/adr/ADR-012-cache-layer.md) — Proposed — Add a read-through cache for catalog queries
```

## `state.json` fields used in contract mode
- Run: `"mode": "contract"`; `signoff.artifact` = the release candidate commit SHA (§13).
- Task: `kind` (§4); `spec` for `build` tasks (§7); `blockedBy` (`external:<id>` or
  `decision:<id>`) while blocked (§7, §9); `path-check` in `requiredGates` (§10).
- Older runs and default-mode runs without these fields still resume.
