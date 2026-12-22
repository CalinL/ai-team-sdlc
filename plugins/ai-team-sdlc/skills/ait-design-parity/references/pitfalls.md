# Pitfalls

Traps seen in real parity runs, and what to do instead.

| Trap | What happens | Do instead |
|---|---|---|
| Killing browsers by name after a run | Every other lane's browser dies; their results read as failures | Close only your own browser; never kill processes by name |
| Hard-coded run IDs | A restarted backend gets new IDs; every link 404s | Resolve IDs with `discover` on every run |
| A sandbox action counted as real | A "try it" check or a test write inflates a count shown on another page | Keep sandbox actions in their own kind; count only real ones; reset the run before a demo |
| Writes on the shared stack | One lane signs or deletes; every other lane's state changes under it | Run write flows on a private stack (own ports), stop it afterwards |
| Console encoding | A non-ASCII name crashes the runner on Windows; it reads as a page failure | `PYTHONIOENCODING=utf-8`; the engine reconfigures stdout |
| One page crashes the app | A render error unmounts everything; every later capture is blank | Note the first blank capture, find the stack trace (`pageerror`), fix the cause and contain it (an error boundary per route) |
| Transient network failure | `ERR_NETWORK_CHANGED` or a 503 leaves a dead-end message in the capture | Rerun that pair; the product should retry transient reads itself |
| "The data differs" | A lane accepts a wrong time or count as run data | Check the truth the prototype was drawn from; often the product is wrong |
| Reviewing only counts | Equal clickables, but dark cards with dark ink, boxes around icons, clipped labels | Look at every side-by-side in every theme, or compare computed styles and say so |
| Theme forced by storage on every load | A theme toggle in a click test is undone by the next load | Test the toggle within one document; set the theme per capture |
| Tests asserting the old behaviour | A parity fix breaks them; a lane "fixes" the test by deleting it | Update the assertion to the new behaviour and keep what it protected |
| Parallel lanes duplicate logic | Three pages format the same data three ways | Integration pass: one helper, used by all |
| Partial proofs | A proof bound to an old commit, or rerun on some cells only | The engine reports missing, stale and mixed-commit cells as open; rerun every expected cell on one clean commit |
| Matching a picture over the truth | A label claims more than the data supports ("clear on 1 April") | Word it honestly and record the departure |
| Demo path not walked | Every page matches, but the scripted path clicks something that moved | Walk the script at the presentation viewport and theme; update the script to the screen |
