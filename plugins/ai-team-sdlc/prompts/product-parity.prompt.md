---
# Created by Calin Lupas with AI assistance. Credits: the repository's README.md (Authors and credits) and NOTICE.
description: 'Prove the built product matches the approved prototype using the ait-design-parity skill.'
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

Return the proof's bottom line, the gate result, open differences and the next recommended phase.
