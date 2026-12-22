---
# Created by Calin Lupas with AI assistance. Credits: the repository's README.md (Authors and credits) and NOTICE.
description: 'Prove the built product matches the approved prototype''s look and feel and behaviour (real data wins over mock data) using the ait-design-parity skill.'
agent: ait-design-reviewer
---

# Product Parity

Apply the `ait-design-parity` skill and route the work to the `ait-design-reviewer` agent persona.

Use this command when the user wants to know whether the implementation matches the approved
prototype, wants a design QA or fidelity check before a demo or release, or wants the gaps fixed
("make the app match the prototype").

Input may come from the text after the command, `${selection}`, or the current `${file}`. Treat it as
the prototype location, the running implementation, the personas and themes, and the mode (`review`
by default, `fix` when the user asks for the gaps to be closed).

Keep this prompt as a thin router: load and follow the skill procedure rather than re-implementing
parity logic here.

Follow the `ait-conventions` skill, including the gate order and handoff contract.

Parity is look and feel and behaviour, not content: the product's real data wins over the prototype's
mock data.

Return the proof's verdict (PASS, PENDING VISUAL REVIEW or FAIL), the gate result, open differences and
the next recommended phase; in `fix` mode, the lane briefs for the orchestrator to dispatch.
