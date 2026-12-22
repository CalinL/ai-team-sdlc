# AI-Team SDLC — Agentic Software Delivery System

![From idea to production, delivered by an agentic team](docs/demo/ai-team-idea-to-prod.png)

> **▶ [View the live executive presentation](https://calinl.github.io/ai-team-sdlc/demo/ai-sdlc-lifecycle.html)** — an interactive, animated walkthrough of the whole agentic lifecycle (published via GitHub Pages). Prefer a static view? See the [high-resolution poster](docs/demo/ai-sdlc-lifecycle-poster.png).

A reusable, spec-agnostic **agentic SDLC**, packaged as a **GitHub Copilot plugin**: a master
orchestrator turns any product idea or spec into shipped software by decomposing the work into
verifiable tasks, dispatching each to the right specialist AI agent, enforcing quality gates,
keeping a resumable record of progress, and reporting `DONE` only when every task passes its
gate — with one human governance sign-off.

It is **portable** across VS Code Copilot and the Copilot CLI. The team ships as `ait-` specialist
agents and skills; their shared operating contract travels with them in the `ait-conventions`
skill, so the system behaves identically in any repo that installs the plugin.

Created by **Calin Lupas, Sr Cloud Solution Architect**, with AI assistance: the human guides and decides; AI drafts, critiques and executes. See [NOTICE](NOTICE).

## The Art of the Possible: Bring Business Ideas to Life with GitHub Copilot

**What if your next executive conversation started with an interactive experience—not a slide deck?**
Reusable GitHub Copilot skills turn business challenges into polished showcase prototypes, with
company-aligned branding, realistic scenarios, peer review, and voice-narrated demos. Bridge the
gap between "imagine if" and "click here," making ideas tangible while clearly distinguishing
simulated capabilities from working functionality.

**Purpose and value:** For product teams, technical practitioners, and innovation leaders, these
skills bring the art of the possible into executive briefings, discovery workshops, and live demos.
Let stakeholders explore how work could change—not just hear about it. Spark curiosity, uncover
what matters, test assumptions, and build alignment before investing in production development.
Turn "What could we do?" into "Is this worth pursuing?"

**Try the [Art of the Possible Accelerator](docs/accelerator/README.md):** a public,
step-by-step guide from two business opportunities to one reviewed executive showcase.
Prefer a visual walkthrough? [View the Accelerator on GitHub Pages](https://calinl.github.io/ai-team-sdlc/accelerator/),
or download its [self-contained HTML guide](docs/accelerator/index.html) for offline use.

## The lifecycle

```
ideate → prototype (UI only) → PRD → spec → implement
       → test (QA + design parity with the approved prototype + critic + security)
       → human sign-off → deploy
```

Every stage is owned by an AI agent (namespaced `ait-`) with humans in the loop, and a single
mandatory human governance sign-off before deploy.

![The agentic team: idea → orchestrator → plan / build / test → sign-off / deploy → production, with AI agents and humans at every stage](docs/demo/ai-team-agents.png)

## Install (Copilot plugin)

Install from the marketplace, then enable the plugin:

```bash
copilot plugin marketplace add CalinL/ai-team-sdlc
copilot plugin install ai-team-sdlc@ai-team-sdlc
```

Already installed? Pull the latest agents, skills, and prompts:

```bash
copilot plugin update ai-team-sdlc@ai-team-sdlc
```

That's it — the team works immediately. The orchestrator auto-creates its runtime tracking store
on the first run, so **no setup step is required**.

Optionally, make adoption explicit in a repo with the one-time `ait-init` skill (it enables the
plugin declaratively, drops a thin `AGENTS.md` pointer, and git-ignores the tracking store — it
never copies the agents or skills into your repo):

```bash
copilot -p "Use the ait-init skill to set up this repo"
```

> **The path:** install the plugin → *(optional)* run `ait-init` → the repo is an agentic SDLC workspace.

## Why it wins

- **One team, idea to production.** A single orchestrator drives ideation, prototyping, specs, build, test, sign-off, and deploy — no hand-offs lost between tools.
- **Quality gates on every task.** AI-authored code passes the *same* build, lint, unit, acceptance, critic-review, and security gates as human code, and UI work built from an approved prototype passes `design-parity`. A task is `DONE` only when every required gate passes.
- **Resumable by design.** Runs persist canonical state, skip finished work, recover from crashes, and never redo what's done — so long jobs survive interruptions.
- **One human governance sign-off.** Product Owner, Security, and Tech Lead approve before deploy; agents never self-approve. Control without micromanaging.
- **Portable.** Install once; it works across VS Code Copilot and the Copilot CLI, in any repo, with zero in-repo duplication.
- **Transparent.** Every decision and file change is tracked in an auditable, append-only history.
- **Contract mode:** deliver under your own architecture governance (opt-in).

## The AI agents at a glance

| Agent | Role | Phase | Invoke via |
|---|---|---|---|
| `ait-sdlc-orchestrator` | Decomposes work, dispatches specialists, enforces gates, reports `DONE` | All | `/product-run` |
| `ait-product-designer` | User journeys, UX flows, wireframes, clickable prototype | Plan | `/product-design`, `/product-prototype`, `/product-showcase` |
| `ait-product-owner` | PRD, acceptance criteria, scope and priorities | Plan | `/product-specs` |
| `ait-architect` | Architecture, API contracts, data models, technical specs | Plan | `/product-specs` |
| `ait-backend-dev` | Server logic, APIs, data, persistence, backend tests | Build | `/product-implement` |
| `ait-frontend-dev` | UI, client state, routes, accessibility, frontend tests | Build | `/product-implement` |
| `ait-qa-test` | Test plans, acceptance verification, regression evidence | Test | `/product-qa` |
| `ait-design-reviewer` | Proves the built UI matches the approved prototype, page by page, persona by persona, light and dark | Test | `/product-parity` |
| `ait-code-reviewer` | Critical review for blocking correctness and maintainability defects | Test | `/product-review` |
| `ait-security-rai` | Secrets, SAST, dependency/SCA, and Responsible-AI validation | Test | `/product-security` |
| `ait-devops` | Release, deployment, rollback planning (after sign-off) | Deploy | `/product-deploy` |
| `ait-scribe` | Consolidates decisions and file-change history | All | *(automatic)* |

Two more skills underpin the team: **`ait-conventions`** (the shared contract — tracking store,
task schema, gates, resumability, sign-off) and **`ait-quality-gates`** (the reusable gate library).

The opt-in **`ait-contract-mode`** skill lets the team deliver under your own requirements and architecture governance when the host repo has a `.github/ai-sdlc.yml` with a `contract:` block (see [`docs/ai-sdlc-usage.md`](docs/ai-sdlc-usage.md#contract-mode)).

## Commands (phases → skills)

| Command | Skill | Specialist agent |
|---|---|---|
| `/product-idea` | `ait-idea` | Default agent (web research) |
| `/product-design` | `ait-product-design` | Product Designer |
| `/product-prototype` | `ait-product-prototype` | Product Designer |
| `/product-showcase` | `ait-product-showcase` | Product Designer |
| `/product-specs` | `ait-tech-specs` | Product Owner, Architect |
| `/product-implement` | `ait-implementation` | Backend / Frontend Dev |
| `/product-qa` | `ait-qa-validation` | QA / Test |
| `/product-parity` | `ait-design-parity` | Design Reviewer |
| `/product-review` | `ait-review-critic` | Code Reviewer / Critic |
| `/product-security` | `ait-security` | Security / RAI |
| `/product-deploy` | `ait-deploy` | DevOps |
| `/product-run` | `ait-sdlc-orchestrate` | Orchestrator + Scribe |

The `/product-*` commands are VS Code Copilot slash-command wrappers. In the Copilot CLI, invoke
the underlying `ait-*` skill directly (below).

## Building prototypes

The Plan phase has two complementary prototyping stages, both driven by the Product Designer.
Every prototype is a **static, self-contained HTML site with vanilla CSS/JS** — no framework and
no build step — so it opens in any browser and is easy to share.

| Stage | Command · skill | Use it to |
|---|---|---|
| Use-case ideas | `/product-idea` · `ait-idea` | Research a company and produce one-page HTML use cases plus build-ready prototype briefs to feed the stages below. |
| Lightweight spike | `/product-prototype` · `ait-product-prototype` | De-risk a UX flow with a quick clickable spike before writing a spec. |
| Executive showcase | `/product-showcase` · `ait-product-showcase` | Produce a polished, presentation-ready prototype — generated from text/specs, or faithfully reproduced from an existing visual design. |

The showcase stage composes more skills as needed: `ait-wireframe-to-frontend` (faithfully reproduce
wireframes, mockups, a Figma export, or a PDF), plus `frontend-design` and `theme-factory` for visual
craft. Reach for a framework only on explicit request — the default output stays static HTML.

### Copilot CLI

```bash
# Find 3 high-impact business use cases for a company, with prototype briefs
copilot -p "Use the ait-idea skill to find 3 business use cases for Contoso from https://www.contoso.com"

# Quick clickable spike to de-risk a flow (static HTML + vanilla CSS/JS)
copilot -p "Use the ait-product-prototype skill to prototype the onboarding flow in ./specs/onboarding.md"

# Executive showcase generated from a written spec
copilot -p "Use the ait-product-showcase skill to build an executive showcase prototype from ./specs/checkout.md"

# Faithfully reproduce an existing visual design as a clickable frontend
copilot -p "Use the ait-wireframe-to-frontend skill to reproduce ./design/dashboard.png as a static HTML prototype"
```

### VS Code Copilot

```text
/product-prototype                                → clickable spike (uses ${file}/${selection})
/product-showcase   ./specs/checkout.md           → executive showcase from a spec
/product-showcase   reproduce ./design/dashboard.png  → faithful reproduction of a visual design
```

## Proving the product matches the prototype

Once a prototype is approved it is the UI spec. `/product-parity` (skill `ait-design-parity`, agent `ait-design-reviewer`) proves the built product matches its look and feel and behaviour: every page paired, every UI control clicked on both sides and its outcome compared (rows of data sampled per list, destructive controls checked by hand), the structure, UI copy and computed styles compared, contrast audited per theme, for every persona, in light and dark. Content is not the test: the product's real data wins over the prototype's mock data. Each difference ends as an accepted departure, honest run data or a defect, and the gate `design-parity` passes only when nothing is open. In fix mode the reviewer writes the lane briefs and the orchestrator runs parallel frontend and backend lanes until it does. The engine is one config-driven script that knows nothing about your product.

```bash
copilot -p "Use the ait-design-parity skill: does the app at http://localhost:5173 match the approved prototype in ./specs/ui/prototype/index.html? Review only."
```

## Using the team

The same `ait-*` skills and agents power all three surfaces — only the invocation gesture differs.

### Copilot CLI

```bash
# One-time: install the plugin
copilot plugin marketplace add CalinL/ai-team-sdlc
copilot plugin install ai-team-sdlc@ai-team-sdlc

# Full lifecycle from a spec (folder, file, or pasted idea)
copilot -p "Use the ait-sdlc-orchestrate skill. Specs: ./specs/. Run the full SDLC and report DONE."

# Resume an interrupted run (nothing finished is redone)
copilot -p "Use the ait-sdlc-orchestrate skill. Resume run .copilot-tracking/2026-07-22-checkout/."

# Single phase — call the matching skill directly
copilot -p "Use the ait-product-design skill to shape UX flows for ./specs/checkout.md"
copilot -p "Use the ait-product-prototype skill to build and verify a clickable prototype from ./specs/checkout.md"
copilot -p "Use the ait-tech-specs skill to turn the approved prototype into API contracts + acceptance criteria"
copilot -p "Use the ait-implementation skill to build task 001-3 from specs/features/001-checkout/tasks.md"
copilot -p "Use the ait-qa-validation skill to verify acceptance criteria for the checkout feature"

# Optional: wire the plugin into a fresh repo (settings + AGENTS.md pointer + gitignored tracking)
copilot -p "Use the ait-init skill to set up this repo"
```

### VS Code Copilot

Run a `/product-*` slash command in Copilot Chat; each is a thin router that loads the matching
skill and persona. Input comes from the text after the command, the current selection
(`${selection}`), or the open file (`${file}`).

```text
/product-run        ./specs/checkout.md         → full lifecycle, pauses for sign-off
/product-design     a mobile checkout flow      → ideation: journeys, UX flows, tokens
/product-prototype                              → clickable prototype (uses ${file}/${selection})
/product-specs                                  → PRD + API contracts + acceptance criteria
/product-implement                              → build the next ready task
/product-qa    ·    /product-review    ·    /product-security
/product-parity                                 → built UI vs the approved prototype (look and feel)
/product-deploy                                 → release (after human sign-off)
```

Or open the agent picker and choose a persona directly (e.g. **ait-sdlc-orchestrator**,
**ait-product-designer**, **ait-backend-dev**) and describe the task in your own words.

### Copilot app / coding agent

Enable the plugin once — from the plugin manager (add marketplace `CalinL/ai-team-sdlc`, then
install), or declaratively in `.github/copilot/settings.json`:

```json
{ "enabledPlugins": ["ai-team-sdlc@ai-team-sdlc"] }
```

Then just describe the goal in a session — skills activate by description, no slash command needed:

```text
Take ./specs/checkout.md through the full SDLC and stop for sign-off before deploy.
Prototype the onboarding screen, then review it for accessibility issues.
```

## Executive presentation

`docs/demo/ai-sdlc-lifecycle.html` is a self-contained, animated executive walkthrough of the
agentic lifecycle. It is published to **GitHub Pages** and linked at the top of this README:

- Live: <https://calinl.github.io/ai-team-sdlc/demo/ai-sdlc-lifecycle.html>
- Static poster: [`docs/demo/ai-sdlc-lifecycle-poster.png`](docs/demo/ai-sdlc-lifecycle-poster.png)

> The workflow (`.github/workflows/deploy-pages.yml`) auto-enables GitHub Pages (`enablement: true`)
> and publishes `docs/` on every push to `main`. If your org blocks automatic enablement, set
> **Settings → Pages → Source: GitHub Actions** once, then re-run the workflow from the **Actions** tab.

## Folder layout

The team writes its work products to committed, spec-driven folders, never to `docs/`
(documentation only) or the git-ignored `.copilot-tracking/` (agent state only):

| Folder | What goes there |
|---|---|
| `specs/` | The PRD (`prd.md`), design, the prototype (`ui/`), one folder per feature (`features/<NNN-slug>/`: stories, spec, task plan) |
| `architecture/adr/` | Decision records (proposed by the team, accepted by humans) |
| `delivery/` | Results, `approvals.md` (human records only: sign-off, gate confirmations, waivers), release records |
| `showcase/` | Showcase and idea material |

An explicit output folder, the contract paths and your repo's rules come first, and existing files
are never moved. Full rules: [`ait-artifact-layout`](plugins/ai-team-sdlc/skills/ait-artifact-layout/SKILL.md).

## Repo layout

| Path | What |
|---|---|
| `plugins/ai-team-sdlc/plugin.json` | Plugin manifest |
| `plugins/ai-team-sdlc/skills/` | 22 skills, incl. `ait-conventions` (the contract) and `ait-init` (setup) |
| `plugins/ai-team-sdlc/agents/` | 12 specialist agent personas |
| `plugins/ai-team-sdlc/prompts/` | `/product-*` slash commands (VS Code convenience) |
| `.github/plugin/marketplace.json` | Marketplace registration |
| `.github/workflows/deploy-pages.yml` | Publishes the executive demo to GitHub Pages |
| `AGENTS.md` | Portable onboarding / CLI entry (points at the `ait-conventions` skill) |
| `docs/` | Design, usage, and bootstrap docs |
| `docs/demo/ai-sdlc-lifecycle.html` | Self-contained animated executive demo |
| `docs/demo/ai-sdlc-lifecycle-poster.png` | High-resolution poster export of the demo |

See `docs/ai-sdlc-design.md` for the full design and diagrams, and `docs/ai-sdlc-usage.md`
for command usage.

## Authors and credits

- **Author:** Calin Lupas, Sr Cloud Solution Architect. He guided and decided the design and every
  release.
- **AI assistance:** AI tools drafted, critiqued and executed the work under his direction.
- **Vendored skills:** `frontend-design`, `theme-factory` and `web-artifacts-builder` are vendored,
  and `ait-prototype-testing` is adapted, from Anthropic's agent-skills under the Apache License
  2.0; see [`plugins/ai-team-sdlc/skills/NOTICE.md`](plugins/ai-team-sdlc/skills/NOTICE.md).

## License

This project is licensed under the **Apache License 2.0** — see [`LICENSE`](LICENSE) for the full
text. First-party `ait-` agents and skills are Apache-2.0. A few skills are vendored from third
parties under their own Apache-2.0 terms (`frontend-design`, `theme-factory`, `web-artifacts-builder`)
or adapted from them (`ait-prototype-testing`); each keeps its upstream `LICENSE.txt`, and
`plugins/ai-team-sdlc/skills/NOTICE.md` records the attribution.
