# Spec → Atomic Tasks

Turn a spec/PRD/idea into a set of **atomic, verifiable tasks** the orchestrator can dispatch.

## Procedure
1. **Extract intent** — read the spec; list the user‑visible outcomes and constraints. Once the
   product owner has sliced the PRD (or `contract.requirements`), read the committed feature folders
   `<feature root>/<NNN-slug>/`: the feature root recorded in `state.json.layout.paths`
   (`contract.paths.specs`, the host's rules, else `specs/features/`; `ait-artifact-layout`).
2. **Follow the lifecycle DAG** — plan (design/ideation → prototype → PRD → spec) precedes build;
   re‑decompose build/test tasks once design, prototype, and spec exist. Group work into
   `plan → build → test → signoff → deploy` (one phase per task).
   **UI‑applicability:** schedule the `design/ideation` and `prototype` tasks **only** when the
   spec has user‑facing UI. For API‑only, library, CLI, infrastructure, or batch work, **omit**
   both (do not schedule them and do not record their gates as `skipped`); start the plan at PRD.
3. **Cut atomic tasks** — each task is:
   - independently assignable to **one** specialist,
   - completable in a bounded change,
   - verifiable by explicit **acceptance criteria**,
   - small enough that its gates can pass or fail unambiguously.
4. **Assign owners** — pick the specialist whose domain matches (see table below).
5. **Wire dependencies** — set `deps` so shared files/contracts are built before consumers.
6. **Choose gates** — set `requiredGates` from the `ait-quality-gates` catalog ids.
7. **Emit** — import each committed feature `tasks.md` row into `state.json` (canonical) under a
   runtime id (`T-001`, `T-002`, …), storing its `ref`, `feature` and `story`, setting its `skill` (from
   the owner table below) and rewriting its `deps` from refs
   to runtime ids; then project `plan.md` checkboxes only.

### Contract mode (only when .github/ai-sdlc.yml defines contract)
Applies only when the host repository's `.github/ai-sdlc.yml` has a `contract:` block.
Use the task kinds and order in `ait-contract-mode` §4 (Flow): `stories` → `design` (only if
enabled) → `prototype` (UI work only) → `specs` → `build` → `test` → `signoff` → `deploy`, and
record each task's `kind`. There is **no PRD task**.
Otherwise ignore this section.

## Owner selection
Each task records its `owner` and the `skill` the owner applies; the orchestrator dispatches the
task to that owner agent and never does the work itself.

| Work | Owner slug | Skill | Phase |
|------|-----------|-------|-------|
| UX flows, wireframes, design direction, design tokens (ideation, UI work only) | `ait-product-designer` | `ait-product-design` | plan |
| Runnable clickable prototype + verification (throwaway spike that validates flows, UI work only) | `ait-product-designer` | `ait-product-prototype` | plan |
| Executive showcase: a polished clickable prototype for executives or leadership, a demo, a clickable end-to-end UI of the whole app (UI work only; a one-stage request needs no separate design task) | `ait-product-designer` | `ait-product-showcase` | plan |
| PRD, acceptance criteria, backlog, priorities | `ait-product-owner` | `ait-tech-specs` | plan |
| System/architecture, tech specs, API contracts, data model | `ait-architect` | `ait-tech-specs` | plan |
| Server logic, APIs, services, DB access | `ait-backend-dev` | `ait-implementation` | build |
| UI implementation, client state, accessibility (production UI from the spec, never a prototype) | `ait-frontend-dev` | `ait-implementation` | build |
| CI/CD, IaC, environments, release, rollback | `ait-devops` | `ait-deploy` | deploy |
| Test plans, automated tests, acceptance verification | `ait-qa-test` | `ait-qa-validation` | test |
| Built UI matches the approved prototype (pages, clicks, personas, themes) | `ait-design-reviewer` | `ait-design-parity` | test |
| Code review, correctness, maintainability | `ait-code-reviewer` | `ait-review-critic` | test |
| SAST/secret/SCA scans, threat model, RAI (feeds sign‑off) | `ait-security-rai` | `ait-security` | test |

A prototype or showcase is always a plan-phase task for `ait-product-designer`, gated by
`prototype-review`; it is never split into build tasks for `ait-frontend-dev`. When the purpose is
unclear, plan a spike and say so in the plan. In contract mode the prototype uses
`ait-product-prototype` (`ait-contract-mode` §5).

**Plan‑phase gate assignment:** ideation task → `design-review`; prototype task → `prototype-review`;
PRD task and spec task → `spec-review` (the PRD's acceptance criteria are validated as part of
`spec-review`). There is no separate PRD gate.

**Test‑phase parity:** when an approved prototype is the UI spec, add one test task for
`ait-design-reviewer` after the UI build tasks, gated by `design-parity` (deps: those build tasks).
Its defects route back to the owning `ait-frontend-dev` / `ait-backend-dev` task as rework.
## Task template (one row of a feature's committed `tasks.md`)
```
| ref   | story  | title                       | owner           | phase | deps  | acceptance                                                                       | requiredGates   |
| 001-3 | S001-2 | Implement POST /orders API  | ait-backend-dev | build | 001-2 | Returns 201 + persists order; 400 on invalid body; unit tests cover happy+error | build,lint,unit |
```
Status and gate results never go in this file; they live in `state.json` (and its `plan.md`
projection) under the runtime id.

## Sizing heuristics
- If a task touches > ~5 files or two specialists, split it.
- If acceptance criteria need "and" more than twice, split it.
- Prefer a vertical slice (one endpoint + its test) over a horizontal layer.

## Parallel safety
Tasks with no shared files and no dependency relationship may run in parallel. When file scope is
uncertain, add an optional `touches:` note (paths/globs the task will modify) so the orchestrator
can detect conflicts; if scope can't be bounded, dispatch the task serially.
