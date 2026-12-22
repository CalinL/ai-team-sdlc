# AI‑SDLC — Reusable Agentic System (Design: Phases 1 & 2)

> A reusable, **spec‑agnostic** agentic SDLC system: phase **commands** (thin routers) drive per‑phase **skills** (the procedures) executed by specialist **agents** (personas), coordinated by a master **orchestrator** with resumable tracking and quality gates. Point it at any specs later and it decomposes → executes → verifies → reports `DONE`. Portable across VS Code Copilot and Copilot CLI.

---

## Executive Overview — Agentic SDLC for building new products

**The idea:** a single **AI Orchestrator** conducts a team of specialist **AI agents** that take a new product idea all the way to production — designing, building, testing, and shipping autonomously — while humans stay in control at one **governance sign‑off**. Work is fully tracked, so a run can pause or fail and resume without losing progress.

```mermaid
flowchart TB
    IDEA["💡 NEW IDEA<br/>product concept · PRD · specs"]

    ORCH["🎯 AI-SDLC ORCHESTRATOR<br/>decomposes work · dispatches AI Agents<br/>tracks progress · resumes on failure · reports DONE"]

    subgraph BUILDIT["PLAN → BUILD → TEST"]
        direction LR
        PLAN["🧭 PLAN<br/>🤖 AI Agents<br/>🎨 Product Designer AI Agent<br/>📋 Product Owner AI Agent<br/>🏛️ Architect AI Agent<br/>———<br/>👥 Humans<br/>Product Owner · Tech Lead / Architect"]
        BUILD["🔨 BUILD<br/>🤖 AI Agents<br/>💻 Backend Dev AI Agent<br/>🖥️ Frontend Dev AI Agent<br/>———<br/>👥 Humans<br/>Software Engineers · Tech Lead"]
        TEST["✅ TEST<br/>🤖 AI Agents<br/>🧪 QA AI Agent<br/>🎯 Design Reviewer AI Agent<br/>🔎 Code Critic AI Agent<br/>🛡️ Security / RAI AI Agent<br/>———<br/>👥 Humans<br/>QA / Test Lead · Tech Lead · Security Team"]
        PLAN --> BUILD --> TEST
    end

    subgraph SHIPIT["SIGN-OFF → DEPLOY"]
        direction LR
        SIGN["🔐 SIGN-OFF<br/>👥 Humans approve<br/>📋 Product Owner<br/>🛡️ Security Team<br/>🏛️ Tech Lead / Architect"]
        DEPLOY["🚀 DEPLOY<br/>🤖 AI Agents<br/>⚙️ DevOps AI Agent<br/>———<br/>👥 Humans<br/>DevOps / SRE"]
        SIGN --> DEPLOY
    end

    PROD["📦 PRODUCTION<br/>shipped · traceable · governed"]

    IDEA --> ORCH
    ORCH --> BUILDIT
    BUILDIT --> SHIPIT
    SHIPIT --> PROD

    style BUILDIT fill:#f1f5f9,stroke:#94a3b8,color:#0f172a
    style SHIPIT  fill:#f1f5f9,stroke:#94a3b8,color:#0f172a
    classDef idea   fill:#0ea5e9,stroke:#0369a1,color:#fff
    classDef orch   fill:#0f172a,stroke:#000,color:#fff
    classDef plan   fill:#6366f1,stroke:#4338ca,color:#fff
    classDef build  fill:#f59e0b,stroke:#b45309,color:#111
    classDef test   fill:#0d9488,stroke:#0f766e,color:#fff
    classDef sign   fill:#a855f7,stroke:#7e22ce,color:#fff
    classDef deploy fill:#ef4444,stroke:#b91c1c,color:#fff
    classDef prod   fill:#16a34a,stroke:#15803d,color:#fff

    class IDEA idea
    class ORCH orch
    class PLAN plan
    class BUILD build
    class TEST test
    class SIGN sign
    class DEPLOY deploy
    class PROD prod
```

> **Rendering note:** the `PLAN → BUILD → TEST` and `SIGN-OFF → DEPLOY` boxes stay horizontal because the flow connects at the *box* level (`ORCH → BUILDIT → SHIPIT → PROD`). Linking an outside node straight to an inner node (e.g. `ORCH → PLAN`) makes Mermaid override the box's `direction LR` and stack it vertically.

**Why it matters:** faster idea‑to‑market, consistent quality gates on every change, security & responsible‑AI checks built in, one human approval before anything ships, and full traceability of what each AI Agent did — **with humans still in the loop at every phase.**

| Phase | 🤖 AI Agents | 👥 Humans in the loop | Outcome |
|---|---|---|---|
| 🧭 **Plan** | Product Designer · Product Owner · Architect | Product Owner · Tech Lead/Architect | Design direction + verified prototype + agreed spec |
| 🔨 **Build** | Backend Dev · Frontend Dev | Software Engineers · Tech Lead | Working code |
| ✅ **Test** | QA · Design Reviewer · Code Critic · Security/RAI AI Agents | QA / Test Lead · Product Owner · Tech Lead · Security Team | Reviewed, secure, validated against acceptance criteria, and matching the approved prototype's look and feel (UI work) |
| 🔐 **Sign‑off** | *(humans decide)* | Product Owner · Security Team · Tech Lead | Governance approval to ship |
| 🚀 **Deploy** | DevOps AI Agent | DevOps / SRE | Released safely, with rollback |

*(Engineering detail — commands, skills, file paths, tracking schema — follows in Phase 2 below.)*

### How it works — end to end

1. **Kick off with an idea.** A human points the system at a new product idea, PRD, or spec — no need to break it down first.
2. **The Orchestrator takes over.** The AI‑SDLC Orchestrator reads the idea, **decomposes it into small, ordered tasks** with clear acceptance criteria, and writes them to a tracking file so nothing is lost.
3. **Plan.** The Product Designer, Product Owner, and Architect AI Agents turn the idea into a **verified prototype (for UI work), a PRD, and an agreed technical spec**. Humans (Product Owner, Tech Lead) review and steer.
4. **Build.** The Backend and Frontend Dev AI Agents **write the code**. Every change must pass automated **quality gates** (build, tests, lint) — the same gates a human's code would.
5. **Test.** The QA, Code Critic, and Security/RAI AI Agents **validate the work against the acceptance criteria, review it for blocking defects, and run security/RAI checks**. For UI work with an approved prototype, the Design Reviewer AI Agent **proves the built UI matches the prototype's look and feel and behaviour**, page by page, in light and dark, with the product's real data in place of the prototype's mock data. If something fails, the Orchestrator sends it back to Build automatically.
6. **Human sign‑off (governance gate).** Nothing ships on AI's say‑so. **Product Owner, Security Team, and Tech Lead review and approve** — or request changes, which loop back to Build.
7. **Deploy.** Once approved, the DevOps AI Agent **releases safely**, with a rollback plan, overseen by DevOps/SRE.
8. **Production.** The result is a shipped feature that is **traceable** (who/what did each step) and **governed** (passed every gate and the human approval).

**Runs are resumable.** Because progress is tracked at each step, a run can pause or fail and later **pick up exactly where it left off** — finished tasks are never redone. Teams can run the **whole chain at once** or invoke a **single phase** (e.g. just prototype a feature) on demand.

### Full lifecycle — AI agents ↔ human personas

Every stage pairs an **AI agent** (does the work) with the **humans in the loop** (steer, review, approve). The spine runs `idea → ideate → prototype (UI only) → PRD → spec → implement → test → sign‑off → deploy`; dotted lines are human interactions, red lines are feedback loops.

```mermaid
flowchart TB
    IDEA["💡 IDEA<br/>product concept"]
    ORCH["🎯 Orchestrator<br/>decompose · dispatch · track · resume"]

    IDEATE["🧭 IDEATE<br/>🤖 🎨 Product Designer AI<br/>UX flows · design tokens<br/>gate: design-review"]
    PROTO["🧭 PROTOTYPE <i>(UI only)</i><br/>🤖 🎨 Product Designer AI<br/>+ 🧪 ait-prototype-testing (Playwright MCP)<br/>clickable prototype · gate: prototype-review"]
    PRD["🧭 PRD<br/>🤖 📋 Product Owner AI<br/>requirements · acceptance criteria<br/>gate: spec-review"]
    SPEC["🧭 SPEC<br/>🤖 🏛️ Architect AI<br/>architecture · API · ADRs<br/>gate: spec-review"]
    IMPL["🔨 IMPLEMENT<br/>🤖 💻 Backend + 🖥️ Frontend Dev AI<br/>code + tests<br/>gate: build · lint · unit"]
    TEST["✅ TEST<br/>🤖 🧪 QA + 🎯 Design Reviewer + 🔎 Critic + 🛡️ Security/RAI AI<br/>acceptance · design parity · review · SAST/RAI<br/>gate: qa · design-parity · review · security"]
    SIGN["🔐 SIGN-OFF<br/>humans decide · governance gate"]
    DEPLOY["🚀 DEPLOY<br/>🤖 ⚙️ DevOps AI<br/>release · rollback plan<br/>gate: pre-deploy · smoke"]
    PROD["📦 PRODUCTION<br/>shipped · traceable · governed"]

    HPLAN(["👥 Product Owner · Tech Lead / Architect"])
    HBUILD(["👥 Software Engineers · Tech Lead"])
    HTEST(["👥 QA Lead · Tech Lead · Security Team"])
    HSIGN(["👥 Product Owner + Security Team + Tech Lead"])
    HDEPLOY(["👥 DevOps / SRE"])

    IDEA --> ORCH --> IDEATE
    IDEATE --> PROTO --> PRD
    ORCH -. "non-UI spec:<br/>skip ideate + prototype" .-> PRD
    PRD --> SPEC --> IMPL --> TEST --> SIGN --> DEPLOY --> PROD

    HPLAN -. steer / review .- IDEATE
    HPLAN -. steer / review .- PROTO
    HPLAN -. review .- PRD
    HPLAN -. review .- SPEC
    HBUILD -. pair / review .- IMPL
    HTEST -. validate .- TEST
    HSIGN == approve / request changes ==> SIGN
    HDEPLOY -. oversee .- DEPLOY

    TEST -- "gate fail" --> IMPL
    SIGN -- "changes requested" --> IMPL

    classDef idea   fill:#0ea5e9,stroke:#0369a1,color:#fff
    classDef orch   fill:#0f172a,stroke:#000,color:#fff
    classDef plan   fill:#6366f1,stroke:#4338ca,color:#fff
    classDef build  fill:#f59e0b,stroke:#b45309,color:#111
    classDef test   fill:#0d9488,stroke:#0f766e,color:#fff
    classDef sign   fill:#a855f7,stroke:#7e22ce,color:#fff
    classDef deploy fill:#ef4444,stroke:#b91c1c,color:#fff
    classDef prod   fill:#16a34a,stroke:#15803d,color:#fff
    classDef human  fill:#fde68a,stroke:#b45309,color:#111

    class IDEA idea
    class ORCH orch
    class IDEATE,PROTO,PRD,SPEC plan
    class IMPL build
    class TEST test
    class SIGN sign
    class DEPLOY deploy
    class PROD prod
    class HPLAN,HBUILD,HTEST,HSIGN,HDEPLOY human
    linkStyle 4,11,12,13,14,15,16,18 stroke:#94a3b8,stroke-dasharray:4 4
    linkStyle 19,20 stroke:#ef4444,stroke-width:2px,color:#ef4444
```

> **Interactive demo:** an animated, clickable walkthrough of this lifecycle (guided tour, per‑stage
> AI‑agent + human personas, gates, and feedback loops) lives at
> [`docs/demo/ai-sdlc-lifecycle.html`](demo/ai-sdlc-lifecycle.html) — a self‑contained, offline‑ready
> HTML file for executive presentation. Verified in‑browser via the Playwright MCP (`ait-prototype-testing`).

---

## Phase 1 — Research (read‑only)

Sources consulted: the *Governed AI‑SDLC Plan* (githubabcs/gh‑abcs‑admin), `github/awesome-copilot`, `bradygaster/squad`, `microsoft/hve-core`, `github/spec-kit`, and the `anthropics/microsoft/dotnet` skills repos. (`microsoft/apm` is SAML‑locked; its role — versioned agent distribution — is noted conceptually.)

### Patterns extracted → mapped to a component

| # | Pattern | Source | Maps to |
|---|---------|--------|---------|
| 1 | **RPI loop** — Research → Plan → Implement → Review, each in fresh context | microsoft/hve-core | Orchestrator loop |
| 2 | **Difficulty‑gated execution** — Simple = direct; Challenging = artifacts + subagents | hve-core `rpi-agent` | Orchestrator dispatch (no over‑engineering) |
| 3 | **Spec‑Driven flow** — constitution → specify → clarify → plan → tasks → analyze → implement | github/spec-kit | Task‑decomposition format |
| 4 | **Checkbox tracking `[ ]/[x]` + date‑namespaced artifacts** — filesystem *is* the state | hve-core `.copilot-tracking/` | Tracking / resumability |
| 5 | **Inbox + Scribe merge** — agents write isolated files; Scribe consolidates `decisions.md` | bradygaster/squad `.squad/` | Tracking + Scribe role |
| 6 | **Declared subagent graph + typed handoffs** (`agents:` / `handoffs:` frontmatter) | hve-core, squad | Orchestrator ↔ specialist wiring |
| 7 | **Thin harness / fat skills + resolver** — judgment in markdown skills, routed by `description` | Garry Tan (governed plan §5B.5) | Command → skill → agent model |
| 8 | **Quality gates = agent code passes the SAME gates as human code** | GitHub WellArchitected | Quality gates |
| 9 | **Progressive‑disclosure skills** (metadata → body → resources) | anthropics / microsoft / dotnet skills | Portable primitives |

### Primitive conventions (confirmed)

Locations as a host repository would hold them; this repository ships them as a plugin under
`plugins/ai-team-sdlc/` (`agents/`, `skills/`, `prompts/`, `plugin.json`) and uses no instructions file.

| Primitive | Location | Key frontmatter | Portable? |
|---|---|---|---|
| Agent | `.github/agents/<name>.agent.md` | `name`, `description`, `model`, `tools[]`, `agents:[]`, `handoffs:[]` | VS Code + CLI (via plugin) |
| Skill | `.github/skills/<name>/SKILL.md` | `name` (kebab), `description` (when / when‑not) | **VS Code + CLI** (via plugin) |
| Prompt (command) | `.github/prompts/<name>.prompt.md` | `mode`/`agent`, `description`, `tools[]` | VS Code slash‑command |
| Instructions | `.github/instructions/<name>.instructions.md` | `description`, `applyTo` glob | VS Code |
| Onboarding | `AGENTS.md` (root) | free‑form | **CLI** (read by CLI runtimes) |

**Key portability finding:** only **Skills** and **`AGENTS.md`** are read by *both* surfaces today. Therefore the real logic lives in Skills; commands/agents are thin, surface‑specific wrappers, and `AGENTS.md` documents CLI invocation.

---

## Phase 2 — System Design

### Design principle — command‑driven, thin router → fat skill → persona

Each phase is entered by a slash **command** (a thin router that knows *which* skill + agents to load). The **skill** carries the reusable procedure. The **agent** is the persona that runs it. The **orchestrator** can run a single phase or chain all of them with gates and resumable tracking.

```mermaid
flowchart TB
    U([User])

    subgraph CMD[Phase commands · thin routers]
        direction TB
        C1[/product-design/]
        C1b[/product-prototype/]
        C1c[/product-showcase/]
        C2[/product-specs/]
        C3[/product-implement/]
        C5[/product-review/]
        C6[/product-security/]
        C4[/product-qa/]
        C8[/product-parity/]
        C7[/product-deploy/]
        C0[/product-run · full chain/]
    end

    subgraph SK[Phase skills · the procedures]
        direction TB
        S1[ait-product-design]
        S1b[ait-product-prototype]
        S1c[ait-product-showcase]
        S2[ait-tech-specs]
        S3[ait-implementation]
        S5[ait-review-critic]
        S6[ait-security]
        S4[ait-qa-validation]
        S8[ait-design-parity]
        S7[ait-deploy]
    end

    subgraph AG[Specialist agents · personas]
        direction TB
        A1[Product Designer]
        A2[Product Owner + Architect]
        A3[Backend / Frontend Dev]
        A5[Code Reviewer / Critic]
        A6[Security / RAI]
        A4[QA / Test]
        A8[Design Reviewer]
        A7[DevOps / IaC]
    end

    U --> CMD
    C1 --> S1 --> A1
    C1b --> S1b --> A1
    C1c --> S1c --> A1
    C2 --> S2 --> A2
    C3 --> S3 --> A3
    C4 --> S4 --> A4
    C5 --> S5 --> A5
    C6 --> S6 --> A6
    C8 --> S8 --> A8
    C7 --> S7 --> A7
    C0 --> ORCH[SDLC Orchestrator + Scribe]
    ORCH --> S1 & S1b & S1c & S2 & S3 & S4 & S5 & S6 & S8 & S7

    classDef plan   fill:#6366f1,stroke:#4338ca,color:#fff
    classDef build  fill:#f59e0b,stroke:#b45309,color:#111
    classDef test   fill:#10b981,stroke:#047857,color:#fff
    classDef deploy fill:#ef4444,stroke:#b91c1c,color:#fff
    classDef orch   fill:#0f172a,stroke:#000,color:#fff

    class C1,C1b,C1c,C2,S1,S1b,S1c,S2,A1,A2 plan
    class C3,S3,A3 build
    class C4,C5,C6,C8,S4,S5,S6,S8,A4,A5,A6,A8 test
    class C7,S7,A7 deploy
    class C0,ORCH orch
```

Colors match the pipeline: 🟦 Plan · 🟧 Build · 🟩 Test · 🟥 Deploy · ⬛ Orchestrator.

### The AI‑SDLC team — Orchestrator on top, DevSecOps pipeline left → right

The **AI‑SDLC Orchestrator** sits on top and can start (or resume) any phase. Beneath it the phases run as a color‑coded **DevSecOps pipeline** flowing left → right: **Plan → Build → Test → Sign‑off (human approval) → Deploy**. The Sign‑off gate is a human‑in‑the‑loop Security + Product approval before anything ships.

```mermaid
flowchart TB
    ORCH[🎯 AI‑SDLC ORCHESTRATOR<br/>starts any phase · coordinates · enforces gates · tracks &amp; resumes · reports DONE]
    SCR[📝 Scribe · tracking &amp; decisions]
    ORCH <--> SCR

    subgraph FLOW[DevSecOps pipeline]
        direction LR
        PLAN[🧭 PLAN<br/>Ideate · Prototype · Specs] --> BUILD[🔨 BUILD<br/>Dev] --> TEST[✅ TEST<br/>QA · Design parity · Critic · Security] --> SIGN{{🔐 SIGN‑OFF<br/>Security + Product<br/>human approval}} --> DEPLOY[🚀 DEPLOY<br/>DevOps / IaC · Release]
    end

    ORCH -.->|start / resume| PLAN
    ORCH -.-> BUILD
    ORCH -.-> TEST
    ORCH -.-> SIGN
    ORCH -.-> DEPLOY

    DEPLOY --> DONE([✔ DONE])
    SIGN -.->|changes requested| BUILD
    ORCH -. read / write .-> TRACK[(.copilot-tracking/&lt;run&gt;/)]

    style FLOW   fill:#f8fafc,stroke:#cbd5e1,color:#0f172a
    classDef plan   fill:#6366f1,stroke:#4338ca,color:#fff
    classDef build  fill:#f59e0b,stroke:#b45309,color:#111
    classDef test   fill:#10b981,stroke:#047857,color:#fff
    classDef sign   fill:#a855f7,stroke:#7e22ce,color:#fff
    classDef deploy fill:#ef4444,stroke:#b91c1c,color:#fff
    classDef orch   fill:#0f172a,stroke:#000,color:#fff
    classDef done   fill:#16a34a,stroke:#15803d,color:#fff
    classDef store  fill:#64748b,stroke:#334155,color:#fff

    class PLAN plan
    class BUILD build
    class TEST test
    class SIGN sign
    class DEPLOY deploy
    class ORCH,SCR orch
    class DONE done
    class TRACK store
```

**Phase → command → agents:**

| Phase | Commands | Agents |
|---|---|---|
| 🧭 **Plan** | `/product-design`, `/product-prototype`, `/product-showcase`, `/product-specs` | Product Designer · Product Owner · Architect |
| 🔨 **Build** | `/product-implement` | Backend/Frontend Dev |
| ✅ **Test** | `/product-qa`, `/product-parity`, `/product-review`, `/product-security` | QA / Test · Design Reviewer (when an approved prototype is the UI spec) · Code Reviewer/Critic · Security/RAI |
| 🔐 **Sign‑off** | *(human approval gate)* | Product Owner + Security Team + Tech Lead approve/reject |
| 🚀 **Deploy** | `/product-deploy` | DevOps / IaC |
| ♾️ **All** | `/product-run` | Orchestrator + Scribe (runs every phase with gates) |

### Phase pipeline with quality gates

```mermaid
flowchart TB
    A0["/product-design → UX flows + design tokens<br/>gate: design-review"] --> A["/product-prototype → clickable prototype<br/>verify via ait-prototype-testing · gate: prototype-review"]
    A --> B["/product-specs → spec + ADRs + acceptance<br/>gate: spec-review"]
    B --> C["decompose-spec → tasks.md<br/>atomic tasks · deps · acceptance"]
    C --> D["/product-implement → execute task"]
    D --> G1{"ait-quality-gates<br/>build · lint · unit"}
    G1 -->|fail| D
    G1 -->|pass| E["/product-qa → tests + acceptance"]
    E --> G2{"qa gate"}
    G2 -->|fail| D
    G2 -->|pass| P["/product-parity → built UI vs approved prototype<br/>look and feel · behaviour (UI work with an approved prototype)"]
    P --> GP{"design-parity gate"}
    GP -->|fail| D
    GP -->|pass| F["/product-review + /product-security<br/>critic + SAST/RAI"]
    F --> G3{"review + security gate"}
    G3 -->|fail| D
    G3 -->|pass| H(["task ✓ → next task"])
    H --> SO{"🔐 human sign‑off<br/>PO + Security + Tech Lead"}
    SO -->|changes requested| D
    SO -->|approved| J["/product-deploy → IaC · release · rollback plan"]
    J --> DONE(["✔ DONE"])
```

### Reuse flow & resume‑on‑failure

```mermaid
flowchart TB
    subgraph REUSE[Reuse — first run]
        direction TB
        R1[Point at specs] --> R2[Decompose → tasks + plan checkboxes]
        R2 --> R3[Dispatch task → phase command → skill → agent]
        R3 --> R4{gates pass?}
        R4 -->|fail| R3
        R4 -->|pass| R5[mark task ✓]
        R5 --> R6{more tasks?}
        R6 -->|yes| R3
        R6 -->|no| R7([Report DONE])
    end

    subgraph RESUME[Resume — after a failed run]
        direction TB
        Z1[Re-run /product-run] --> Z2[Read .copilot-tracking state]
        Z2 --> Z3[Skip completed ✓ tasks]
        Z3 --> Z4[Continue from first unchecked task]
    end
```

### Components, file paths & types

| # | Component | Path | Type | Portable |
|---|-----------|------|------|:---:|
| 1 | Phase commands | `plugins/ai-team-sdlc/prompts/product-{idea,design,prototype,showcase,specs,implement,review,security,qa,parity,deploy,run}.prompt.md` | Prompt | VS Code |
| 2 | Phase skills | `plugins/ai-team-sdlc/skills/{ait-idea,ait-product-design,ait-product-prototype,ait-product-showcase,ait-tech-specs,ait-implementation,ait-review-critic,ait-security,ait-qa-validation,ait-design-parity,ait-deploy}/SKILL.md` (`ait-design-parity` bundles its engine, `scripts/parity.py`) | Skill | ✅ |
| 3 | Orchestrator skill (decompose + dispatch + track + resume) | `plugins/ai-team-sdlc/skills/ait-sdlc-orchestrate/SKILL.md` | Skill | ✅ |
| 4 | Shared gate library | `plugins/ai-team-sdlc/skills/ait-quality-gates/SKILL.md` | Skill | ✅ |
| 4b | Design toolkit (Plan phase) | `plugins/ai-team-sdlc/skills/{ait-wireframe-to-frontend,frontend-design,theme-factory,web-artifacts-builder,ait-prototype-testing}/SKILL.md` + `NOTICE.md` — `ait-wireframe-to-frontend` is first-party; the rest are vendored/adapted (Apache-2.0) | Skill | ✅ |
| 5 | Specialist personas | `plugins/ai-team-sdlc/agents/{ait-sdlc-orchestrator,ait-product-designer,ait-product-owner,ait-architect,ait-backend-dev,ait-frontend-dev,ait-devops,ait-qa-test,ait-design-reviewer,ait-code-reviewer,ait-security-rai,ait-scribe}.agent.md` | Agent | ✅ |
| 6 | Shared conventions (contract) | `plugins/ai-team-sdlc/skills/ait-conventions/SKILL.md` | Skill | ✅ |
| 6b | Repo setup (optional) | `plugins/ai-team-sdlc/skills/ait-init/SKILL.md` | Skill | ✅ |
| 6c | Contract mode (opt-in, via `.github/ai-sdlc.yml`) | `plugins/ai-team-sdlc/skills/ait-contract-mode/SKILL.md` + `references/` | Skill | ✅ |
| 6d | Artifact layout (where every work product goes) | `plugins/ai-team-sdlc/skills/ait-artifact-layout/SKILL.md` | Skill | ✅ |
| 7 | Portable onboarding / CLI entry | `AGENTS.md` | Doc | ✅ CLI |
| 8 | Usage doc | `docs/ai-sdlc-usage.md` | Doc | ✅ |
| 9 | Runtime tracking store | `.copilot-tracking/<run>/` (git‑ignored) | State | ✅ |

Behavior lives in **skills**, not in agent frontmatter: only skills and `AGENTS.md` are read on
every surface (VS Code Local harness, VS Code Copilot harness, Copilot CLI), so host repository
rules, authorship lineage, reviewer independence and contract mode are all defined in skills, and
agent frontmatter carries only fields that work, or are safely ignored, everywhere (no model pins;
`include-custom-instructions` as a CLI supplement).

The full 1.1.0 change (contract mode, reviewer independence, host repository rules and no model
pins) is specified in [`docs/changes/1.1.0-contract-mode.md`](changes/1.1.0-contract-mode.md).

### Tracking / resumability schema

Per run, `.copilot-tracking/<YYYY-MM-DD-slug>/`:

| File | Purpose |
|---|---|
| `state.json` | Machine‑readable run state — **canonical** source of truth (tasks, gates, sign‑off) |
| `plan.md` | Phases/tasks as `[ ]/[x]` checkboxes — human‑readable projection of `state.json` |
| `inbox/` | Isolated per‑agent handoffs that summarize and link committed artifacts (`inbox/processed/` once processed) |
| Path-check baselines | Contract mode's before/after hashes |

Agent state only, never an artifact: from 1.1.1 a run creates no `tasks.md`, `changes.md` or
`decisions.md` here (they exist only in runs started before 1.1.1); the plan, decisions, approvals
and results are committed where the `ait-artifact-layout` skill puts them.

**Resume =** read `state.json` (canonical), skip `done`, re‑run any `in_progress`, continue at the
first ready task — no finished work redone.

### File tree (as shipped)

```
plugins/ai-team-sdlc/
  plugin.json
  prompts/
    product-idea.prompt.md        product-design.prompt.md
    product-prototype.prompt.md   product-showcase.prompt.md
    product-specs.prompt.md       product-implement.prompt.md
    product-review.prompt.md      product-security.prompt.md
    product-qa.prompt.md          product-parity.prompt.md
    product-deploy.prompt.md      product-run.prompt.md
  skills/
    ait-product-design/SKILL.md       ait-product-prototype/SKILL.md
    ait-product-showcase/SKILL.md     ait-tech-specs/SKILL.md
    ait-implementation/SKILL.md       ait-review-critic/SKILL.md
    ait-security/SKILL.md             ait-qa-validation/SKILL.md
    ait-design-parity/SKILL.md        ait-design-parity/scripts/parity.py
    ait-deploy/SKILL.md               ait-sdlc-orchestrate/SKILL.md
    ait-quality-gates/SKILL.md        ait-idea/SKILL.md
    ait-conventions/SKILL.md          ait-init/SKILL.md
    ait-contract-mode/SKILL.md        ait-artifact-layout/SKILL.md
    # design toolkit (Plan phase — ait-wireframe-to-frontend is first-party)
    ait-wireframe-to-frontend/SKILL.md
    frontend-design/SKILL.md      theme-factory/SKILL.md
    web-artifacts-builder/SKILL.md ait-prototype-testing/SKILL.md
    NOTICE.md                     # attribution for vendored skills
  agents/
    ait-sdlc-orchestrator.agent.md    ait-scribe.agent.md
    ait-product-designer.agent.md     ait-product-owner.agent.md
    ait-architect.agent.md            ait-backend-dev.agent.md
    ait-frontend-dev.agent.md         ait-devops.agent.md
    ait-qa-test.agent.md              ait-design-reviewer.agent.md
    ait-code-reviewer.agent.md        ait-security-rai.agent.md
.github/plugin/marketplace.json   # marketplace registration
AGENTS.md
docs/
  ai-sdlc-usage.md  ai-sdlc-design.md  changes/
tests/
.copilot-tracking/                # runtime state in a host repo (git-ignored)
```

**Roster:** 12 commands · 22 skills (19 namespaced core + 3 unprefixed vendored) · 12 agents · `AGENTS.md` · usage doc, organized into 5 phases (Plan · Build · Test · Sign-off · Deploy) + Orchestrator.

---

*Phases 1–2 (research + design) are captured above. Phase 4 (scaffold) is **built** — the file
tree above is the repository as shipped: the plugin under `plugins/ai-team-sdlc/`, with the marketplace
registration, `AGENTS.md`, `docs/` and `tests/` beside it.*
