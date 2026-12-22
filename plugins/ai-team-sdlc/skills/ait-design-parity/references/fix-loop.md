# The fix loop (mode `fix`)

How to close a large parity gap quickly without lanes stepping on each other. The reviewer plans the
lanes and writes their briefs; the orchestrator (or the session that called the reviewer) dispatches
them and commits; specialists fix; the engine judges.

## Contents
1. Lanes
2. The shared brief
3. Rounds
4. Data the prototype shows and the product doesn't serve
5. Integration and the gate
6. Review to agreement

## 1. Lanes
| Lane | Owner | Owns |
|---|---|---|
| Frame | `ait-frontend-dev` | The shell: header, navigation, footer, overlays, entry and sign-in screens, shared components, tokens |
| One per page group | `ait-frontend-dev` | Its feature folders; 3–8 groups for a typical product (home; detail/inbox; lists; analytics; admin) |
| Data | `ait-backend-dev` | Reads, projections, fixtures and seed data the pages need |
| Integration | `ait-frontend-dev` | Cross-lane tests, duplicated code, the full gate run, docs sync |

Group pages by the code they share, not by menu order, so two lanes rarely touch one file. Shared
files belong to the frame lane; other lanes make the smallest additive edit there and say so.

## 2. The shared brief
Write it once (a short file every lane reads) instead of repeating it in each prompt:
- the goal in one sentence and where the prototype and its source live;
- the running stack, who may restart it, and how lanes run the engine (`PARITY_OUT`-style separate
  output folders per lane, so evidence never collides);
- the accepted departures (the register) and the rule that anything else that differs is a defect;
- the rules: data from the product only; tests updated in the same change, never weakened; no
  state-changing git commands in lanes; write flows on a private stack;
- what to report: per page ✅ or what still differs and why, the click table, files changed, tests.

## 3. Rounds
1. **Round 1, in parallel:** every lane studies its pages' prototype source, fixes, reruns the engine
   for its pages, all personas, both themes, and reports.
2. **Review between rounds:** read the reports, rerun the engine, look at the side-by-sides, bring the
   owner calls to the owner (record them), route cross-lane items, and ask the orchestrator to commit
   a checkpoint.
3. **Round 2..n:** lanes consume the new data, close what it makes possible, report only what changed.
Stop a lane when its pages pass; keep lanes alive between rounds so they keep their context.

## 4. Data the prototype shows and the product doesn't serve
Lanes append precise requests to one requests file: page, prototype element, the data needed, a
suggested read. The data lane audits the prototype's data against the product's reads, serves what
is stored (additive optional fields first), and answers every request with done or the reason.
Decisions that change a contract, a reader or a boundary go to the owner as a recorded decision
before they are built; under a standing delegation, write the record and cite it.

## 5. Integration and the gate
After each wave: the integration lane runs the whole test suite and the repo's gates, fixes
cross-lane failures honestly (update an assertion only when the behaviour it encoded was replaced on
purpose; keep its protective intent), removes duplicated logic the lanes wrote in parallel, and
syncs docs. Then a full sweep on one commit and the proof.

## 6. Review to agreement
Independent critics review the proof and the side-by-sides; QA re-runs the click-through on the
frozen commit. Route every finding to its lane, fix, and send the critics a confirmation round with
what changed and the owner calls that are not defects. Repeat until they agree. The last mile is
usually small visual faults (a token missing its dark value, an icon rendering as a block, a clipped
label) and wording that overstates: they are the ones a demo audience sees.
