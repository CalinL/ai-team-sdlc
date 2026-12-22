---
# Created by Calin Lupas with AI assistance. Credits: the repository's README.md (Authors and credits) and NOTICE.
name: ait-conventions
description: 'Authoritative shared contract for the AI-SDLC agentic team (ait- agents and skills): tracking store, task schema, handoff/result contract, quality gates, resumability, difficulty gating, and human sign-off. Read and follow this whenever you act as any ait- specialist, orchestrator, or scribe.'
---

# AI-SDLC — Shared Conventions

These are the authoritative conventions for every specialist agent and skill in this system.
The individual skills and agents reference (do not duplicate) this contract. This skill is the
portable single source of truth: it travels with the `ai-team-sdlc` plugin, so the team behaves
identically in any repo, with no repo-level instructions file required. `AGENTS.md` (when present)
is a short pointer to this skill; `docs/ai-sdlc-design.md` holds the design rationale.

## Roles & ownership
- **Orchestrator** (`ait-sdlc-orchestrate`): decomposes specs → tasks, dispatches to specialists,
  enforces gates, owns `plan.md` / `state.json`, reports `DONE`. It never produces a deliverable
  itself: every task goes to its owner agent, whatever its difficulty.
- **Scribe**: processes `inbox/*.md` into committed decision records and `delivery/approvals.md`; keeps history tidy.
- **Specialists**: do the work for their phase, run their gate, write **one** `inbox/` file,
  return the result summary. They never edit orchestrator‑owned files directly.

## Lifecycle DAG (canonical order)
The Orchestrator drives this dependency graph; each stage's outputs feed the next:

```
idea → design/ideation (ait-product-designer) → prototype (ait-product-designer, verified via ait-prototype-testing)
     → PRD (ait-product-owner) → spec/architecture (ait-architect)
     → final decomposition → implementation (ait-backend-dev / ait-frontend-dev)
     → QA acceptance (ait-qa-test) → design parity (ait-design-reviewer, when a prototype is the UI spec)
     → critic review (ait-code-reviewer) → security (ait-security-rai)
     → human sign-off → deploy (ait-devops) → DONE
```

- **Plan** produces design → prototype → PRD → spec **before** implementation tasks are finalized.
  If the idea is thin, do a first decomposition to schedule the plan‑phase tasks, then
  **re‑decompose** the build/test tasks once design, prototype, and spec exist.
- **UI applicability:** the `design/ideation` and `prototype` tasks apply **only** to user‑facing
  UI work. For API‑only, library, CLI, infrastructure, or batch specs, omit them and start the plan
  at PRD (do not record their gates as `skipped`).
- Phase mapping for owners: design/prototype/PRD/spec = `plan`; implementation = `build`;
  QA + design parity + critic review + security = `test`; sign‑off = `signoff`; release = `deploy`.
- Plan‑phase gates run in order: `design-review` (ideation) → `prototype-review` (prototype) →
  `spec-review` (PRD **and** spec — the PRD's acceptance criteria are validated as part of
  `spec-review`; there is no separate PRD gate). Prototyping is a **throwaway spike** to validate
  UX; production UI is built in `build` by `ait-frontend-dev`, never shipped from the prototype.
  The prototype task applies `ait-product-prototype` for a spike that validates flows, or
  `ait-product-showcase` for an executive or leadership showcase; either way it belongs to
  `ait-product-designer`, never to `ait-frontend-dev`.
- Each task carries exactly one phase; `ait-security-rai` findings feed the `signoff` gate but its
  task's phase is `test`.

### Contract mode (only when .github/ai-sdlc.yml defines contract)
Applies only when the host repository's `.github/ai-sdlc.yml` has a `contract:` block.
The lifecycle DAG, the prototype's role and where decisions are recorded follow
`ait-contract-mode` §4 (Flow), §5 (Prototype as UI spec) and §8 (Decisions): stories from the
existing requirements instead of a PRD, an optional design stage, a prototype that may be kept as
the UI spec, and a decision log (default `architecture/adr/`). The safety floors still apply.
Otherwise ignore this section.

## Tracking store — `.copilot-tracking/<run-id>/`
`run-id = <YYYY-MM-DD>-<kebab-slug>` (append a numeric suffix if the slug already exists).
A run started on 1.1.1 creates and writes only:

| Kept | Why |
|---|---|
| `state.json` | Canonical run state: tasks, status, gate results, lineage, `layout`, `signoff` |
| `plan.md` | Phases & tasks as `[ ]/[x]` checkboxes; the one human‑readable projection of `state.json` |
| `inbox/<ts>-<agent>-<taskid>.md` and `inbox/processed/` | Handoffs that summarize an artifact and link its committed path; `<ts>` = `YYYYMMDDTHHMMSSZ` (filesystem‑safe UTC, no colons — valid on Windows); processed files move to `inbox/processed/` |
| Path-check baselines | Contract mode's before/after hashes |

| No longer created or written (present only in runs started before 1.1.1) | Replaced by |
|---|---|
| `decisions.md` | The decision log (`architecture/adr/`), `delivery/approvals.md`, the specs' `## Decisions` sections |
| `changes.md` | Git history, plus each task's `files` in `state.json` (authorship lineage) |
| `tasks.md` (the projection) | The committed `specs/features/<NNN-slug>/tasks.md` (the plan) plus `state.json` and `plan.md` (status) |

`.copilot-tracking/` is agent state only, never an artifact; git‑ignored by consuming projects.
When `plan.md` disagrees with `state.json`, `state.json` wins.

### Task schema (`state.json`; the static plan is the committed feature `tasks.md`)
`| id | title | owner | phase | deps | acceptance | requiredGates | gateResults | status |`
- `id` grammar: `T-001`, `T-002`, … (zero‑padded).
- `owner` = specialist agent slug (e.g. `ait-backend-dev`).
- `skill` = the skill the owner applies (e.g. `ait-product-showcase`; the owner table in
  `ait-sdlc-orchestrate` › `references/decompose.md`); `dispatch` = `agent | inline`, set when the
  task runs (`inline` only where no agent can be dispatched). Both added in 1.1.4.
- `phase` ∈ `plan | build | test | signoff | deploy` (exactly one per task).
- `deps` = comma‑separated task ids, or `-`.
- `status` ∈ `pending | in_progress | blocked | done`.
- `requiredGates` = the gate ids the task must pass; `gateResults` = per‑gate result
  `not_run | passed | failed | skipped`.

### `state.json`
Canonical run state: `runId`, `spec`, `status`, `currentPhase`, `updatedAt`, `signoff`, and the
`tasks` array (each with `retries`, `requiredGates`, `gateResults`). Keep it in sync whenever a
task status or gate result changes; regenerate `plan.md` (the only projection) from it.

## Handoff / result contract
Every specialist ends with exactly one `inbox/` file and returns:
```
### Result — <task-id> · <agent>
- Status: done | blocked
- Files: <added/modified paths, or "none">
- Gate: <gates run + pass/fail>
- Decisions: <key decisions, or "none">
- Next: <suggested next agent/phase, or "orchestrator">
```
Blocked tasks MUST state the blocker and what is needed to unblock.

## Quality gates (authoritative order)
Core gates:
1. **build** — project builds/compiles.
2. **lint/format** — linter & formatter clean.
3. **unit** — unit tests pass; new code has tests.
4. **acceptance (qa)** — task's acceptance criteria verified (QA agent).
5. **critic review** — Code Reviewer finds no blocking issues.
6. **security** — SAST, secret scan, dependency/SCA, and RAI checks pass.

Phase gates (used by plan/deploy tasks): **design-review** (design artifacts complete &
acceptance‑ready), **prototype-review** (clickable prototype built & verified — flows work, no
console errors, responsive, a11y smoke), **spec-review** (spec/API/data model complete &
consistent), **pre-deploy** (release + rollback plan ready), **smoke** (post‑deploy smoke checks),
**rollback-ready** (rollback verified). Test-phase gate for UI work whose approved prototype is the
UI spec: **design-parity** (the implementation matches the prototype, proved by the engine that ships
with `ait-design-parity`). The full catalog with ids lives in the `ait-quality-gates` skill.

Use the smallest command that covers the change; escalate to full‑suite only when needed. Only
run gates that already exist in the target repo — never invent tooling. A required gate whose
tooling is absent is `skipped` and **blocks** the task unless a human waiver is recorded in
`delivery/approvals.md`. A task is `done` only when every required gate is `passed`. Agent‑authored code
passes the **same** gates as human code.

## Resume‑on‑failure
On (re)start: read **`state.json`** (canonical), then reconcile `plan.md`. Skip `done` tasks;
treat any `in_progress` task (e.g. after a crash) as not done and re‑run it; resume at the first
`pending`/`in_progress` task whose `deps` are all `done`. Retry a `failed` gate with the failure
context (bump `retries`; after 2, mark `blocked` and surface to the user). Never redo finished work.
Resume an existing run **only** when its `run-id` is supplied; otherwise start a fresh run.

## Difficulty‑gated execution (avoid over‑engineering)
- Every `/product-run` (full lifecycle) uses **full tracking** (`state.json` + projections).
- Standalone single‑phase commands on **Simple/Medium** tasks may use minimal tracking.
- **Hard/Challenging** tasks (cross‑cutting, many files, high ambiguity): create full tracking
  artifacts and dispatch subagents; parallelize independent tasks.
- Difficulty sets how much tracking a run keeps, never who does the work: in an orchestrated run
  every task, Simple ones included, is dispatched to its owner agent.

## Human‑in‑the‑loop
- **Sign‑off** before Deploy is mandatory: Product Owner + Security Team + Tech Lead approve or
  request changes. Agents pause and ask; they never self‑approve a deploy. Sign‑off is
  **persisted** in `state.json.signoff` (all three approvers, artifact/version, timestamp) so a
  resumed run can prove approval. Each approver entry MUST be sourced from a real human turn and
  backed by an append‑only sign‑off record in `delivery/approvals.md` capturing the approver's identity and a
  verbatim quote/reference of the approval; agents must never populate approvers themselves. Deploy
  validates that record, not just the mutable `state.json` fields. Any change to files, artifact, or
  gate results **after** approval (measured against the release candidate; only new records are
  exempt, `ait-artifact-layout` › Rules, 6) resets `signoff.status` to `pending` and loops back to Build.
  Deploy ships the approved artifact only.
- Surface risky/destructive actions (data migrations, infra changes) for explicit approval.

## Portability & safety
- Skills are the portable source of truth (VS Code + CLI); prompts are VS Code wrappers. The
  agents run on every surface, in the Copilot CLI as `ai-team-sdlc:<agent>` through its task tool,
  so the orchestrator dispatches them everywhere.
- Do not hardcode secrets. Prefer small, verifiable, resumable steps.
- Keep skills ≤ ~500 lines; move detail to `references/`.

## Host repository rules (all modes)
At the start of any task, if the host repository has `AGENTS.md` or
`.github/copilot-instructions.md`, read it and follow it. Host rules may change **workflow**
details (paths, naming, stack, process), but never these **safety floors**:
1. Deploy only after human sign-off by **all three approvers** (Product Owner, Security Team,
   Tech Lead), each sourced from a real human turn; agents never self-approve.
2. The append-only **sign-off record in `delivery/approvals.md`** (approver identities, verbatim approval
   quote or reference, artifact/version, timestamp), and `state.json.signoff`, stay as defined above.
3. Required quality gates run. A skipped required gate blocks unless a human waiver is recorded
   **in `delivery/approvals.md`**.
4. Any change after approval voids sign-off, measured against the release candidate; only new
   records are exempt (`ait-artifact-layout` › Rules, 6). Deploy ships the approved artifact only.
5. No secrets in code or tracking files.
6. Never update the default branch, merge, force-push, rewrite a pushed commit or the release
   candidate, or bypass branch protection (Branches and pull requests, 3).
If a host rule conflicts with a floor, follow the floor and report the conflict in the Result.

## Branches and pull requests (all modes)
Applies whenever the team commits: every orchestrator commit in a run (the step 0 carry-over, each
batch in step 2, the sign-off and release records; specialists dispatched in a run never commit), or
a phase skill run on its own that commits its own output. When the host's rules leave commits to people, the team makes no commit and creates no
branch.
1. **Branch.** Commit only on a feature branch, resolved before the first commit and, on resume,
   before anything reads or compares the working tree.
   - The **default branch** is `main`, `master`, or the remote's default: the output of
     `git symbolic-ref -q --short refs/remotes/origin/HEAD` without its `origin/` prefix, else the
     branch on the `ref:` line of `git ls-remote --symref origin HEAD` without its `refs/heads/`
     prefix. If the repository has a
     remote, neither command names its default, and the current branch is not `main` or `master`,
     ask before the first commit whether the current branch is a feature branch.
   - On the default branch or a detached `HEAD`, create and switch to `ait/<run-id>`
     (`git switch -c ait/<run-id>`; a phase skill on its own uses `ait/<YYYY-MM-DD>-<slug>`). If
     that branch already exists, stop and ask; never `git switch -C`, `git checkout -B` or reset it.
   - Already on `ait/<run-id>`: use it. On another run's `ait/` branch: ask whether to continue on
     it or to branch from the default branch. On any other branch: use it.
   - In a run, the orchestrator records the branch in `state.json.branch`, and the run stays on it
     until it ends; a phase skill on its own names the branch in its Result. On resume, check out
     the recorded branch first; a run without `branch` (started before 1.1.2) applies this rule. If
     the recorded branch is missing, or the checkout would overwrite uncommitted changes, stop and
     ask: never stash, reset or discard the human's work.
2. **Staging and committing.** Every commit stages only its own paths (`git add -- <path>…`) and
   commits only them (`git commit -m "<message>" -- <path>…`), so files the human already staged stay staged and
   uncommitted. Never `git add -A`, `git add --all`, `git add .`, `git commit -a` or
   `git commit -am`: they sweep in the human's work.
3. **Never** (a safety floor: Host repository rules, 6) update the default branch, locally or on the
   remote (including a push with a `HEAD:main` refspec); merge; run `gh pr merge` or enable
   auto-merge; force-push (`--force` or `--force-with-lease`); amend or rebase a pushed commit or
   the release candidate; or bypass branch protection. If the host's rules or deploy steps call for
   one of these, stop and ask a human to do it; that refusal changes nothing about sign-off.
4. **Publishing.** Push the branch and open or update its pull request only when the human asks or
   the host's rules say so. In contract mode, only when `path-check` has passed for every task whose
   changes are on the branch; a failed or unchecked task's commits block publishing.
5. **Three different approvals.**
   - A **gate** is met by its own evidence: a contract-mode external gate by its human receipt and
     the human's confirmation, or, only for a gate the contract lists in `autonomy.delegable_gates`
     (each before `build`), by a delegated receipt under a standing delegation the human confirmed
     once in `delivery/approvals.md` (`ait-contract-mode` §7).
   - **Release sign-off** approves the release-candidate commit: three approvers, each from a real
     human turn (Human-in-the-loop). If they approve in pull-request comments, the human relays the
     quote or the link in the session; that comment is not the pull request's approving review. The
     orchestrator records sign-off, with the quote or link, in `delivery/approvals.md`.
   - **Pull-request approval** lets people merge the branch's final head, after the approval and
     release records are pushed. It is never a gate and never a sign-off.
   - A stale review dismissed because the record commits were pushed is not a change to the
     release: don't reset sign-off. A squash or merge gives the default branch a different commit;
     sign-off stays bound to the release candidate.

## Where things live
Every work product (PRD, design, prototype, feature stories, specs and task plans, decision records,
results, approvals, release records, showcase and idea material) goes where the
**`ait-artifact-layout`** skill puts it: an explicit output folder, the contract paths and the host
rules first, then its committed defaults (`specs/`, `architecture/adr/`, `delivery/`, `showcase/`;
`docs/` is documentation only). Never invent a folder; if no row fits, write nothing and ask.
`.copilot-tracking/<run-id>/` is **agent state only**: a run started on 1.1.1 creates and writes
only `state.json`, `plan.md`, `inbox/` (with `inbox/processed/`) and, in contract mode, the
`path-check` baselines. It never creates `decisions.md`, `changes.md` or a `tasks.md` projection,
and no artifact's only copy may live there: deleting the folder, or cloning the repo elsewhere,
loses no requirement, spec, decision, result, approval or release record. `delivery/approvals.md`
holds only human-sourced records (sign-off, human gate confirmations, human standing-delegation confirmations, human waivers); agent gate
results stay in `state.json` and `delivery/results/`.

## Authorship lineage (all modes)
For each task, `state.json` may hold:
- `files`: the paths the task added or changed (from the specialist's Result `Files` line);
- `authorModels`: the model id(s) that produced the task, **only when the host reports them**;
  otherwise `["unknown"]`. Router or auto selections (e.g. "auto", "fusion") are recorded as such.
Never ask the user for the model in default mode. When a task is retried, the union of all
attempts' models is kept. The lineage of a file is the union of `authorModels` over every task
whose `files` include it. Lineage is **incomplete** if any contributing task lacks `files` or
`authorModels`, if `authorModels` is empty or contains a non-family entry, or if a file under
review isn't in any task's `files`. These fields are informational unless reviewer independence
is enabled (see `ait-review-critic`). Older runs without them still resume.

## Modes
The team runs in one of two modes, recorded as `mode` in `state.json`:
- **`default`** — everything in this skill, exactly as written. This is the mode whenever the host
  repository has no `.github/ai-sdlc.yml`, or that file has no `contract:` block.
- **`contract`** — detected when the host repository's `.github/ai-sdlc.yml` has a `contract:`
  block. It is defined entirely in the `ait-contract-mode` skill; other skills only point to it.
If `.github/ai-sdlc.yml` exists, it is validated first (`ait-contract-mode` › Activation); any error
stops the run with the errors listed, with no silent fallback to default mode. A run without a
`mode` field is a `default` run. The safety floors (Host repository rules) apply in both modes.
