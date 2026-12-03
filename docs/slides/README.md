# From “Imagine If” to “Ship It”
### GitHub Copilot + AI-SDLC

> What if your next big idea was a working experience before the meeting ended?

A short, demo-first talk about turning a business idea into a clickable prototype with GitHub Copilot, then into engineered software with **AI-SDLC**, an agentic software delivery system packaged as a GitHub Copilot plugin.

**One idea, three moments:**

| | Moment | What happens |
|---|---|---|
| 01 | **Imagine if** | Start from a real business problem, not from the technology. |
| 02 | **Click here** | GitHub Copilot skills research the idea and build a branded, clickable showcase in about 20 minutes, clearly labelling what is simulated. |
| 03 | **Ship it** | An orchestrator and specialist AI agents take the approved idea through spec, build, test and deploy. People sign off before anything ships. |

---

## The deck

**[`imagine-if-to-ship-it.html`](imagine-if-to-ship-it.html)**: eleven 16:9 slides, with both posters built in, a live-build prompt and clock, an animated demo slide, an animated two-loop recap and speaker notes. Open it in any browser: one file, no install, works offline.

| # | Slide | Purpose |
|---|---|---|
| 1 | **Poster** | Open with the story: *imagine if → click here → ship it*. |
| 2 | **About me** | A one-minute introduction, with a LinkedIn link. |
| 3 | **Why** | Most ideas get lost between the slide and the software. |
| 4 | **What** | Two moves: *The Art of the Possible* (discover) and *AI-SDLC* (deliver). |
| 5 | **Live** | One prompt, one use case, a 20-minute target. Launch the build and start the clock. |
| 6 | **Demos** | From “imagine if” to “click here”: the sketch turns into the prototype, then a few showcases. |
| 7 | **The reveal** | What GitHub Copilot built: checklist and verdict. |
| 8 | **The AI team** | Poster: the delivery half, with the lifecycle, agents, skills and the human sign-off gate. |
| 9 | **Recap: two loops** | Animated. The discover loop (prototype, conversations, meetings, feedback, adjust) repeats until everyone agrees, then the delivery loop (spec, build, test, people approve, ship) runs release after release. |
| 10 | **Your turn** | Install, run one prompt, show then ship. The repository, with the plugin and both guides. |
| 11 | **Q&A · Thank you** | Questions, the three moments, a LinkedIn card and a QR code to the repository. |

### Presenter controls

| Key | Action |
|---|---|
| `←` `→` · `PageUp` `PageDown` · swipe | Previous / next slide |
| `Home` / `End` | First / last slide |
| `T` | Start the 20-minute build clock (also the **Start** button on slide 5) |
| `N` or `P` | Open the speaker notes in a separate window: notes, next slide, a talk timer and the build clock. Put it on your own screen and share only the slides. Arrow keys and `T` work from either window. If the browser blocks pop-ups, the notes show at the bottom of the slides instead. |
| `F` | Full screen |
| `#5` at the end of the URL | Jump straight to a slide |

The slide position, the build clock and the company fields on slide 5 are remembered in the browser between reloads. Use **Reset** on slide 5 to clear the clock.

---

## The live demo

On slide 5, type a company name and its website. The prompt updates, and **Copy prompt** puts it on your clipboard. Paste it into GitHub Copilot in **Autopilot** mode, in a local repository where the plugin is installed:

```text
Run on autopilot: use the ait-idea skill to find 1 business use case for <Company> from <website>.
Once ideation is READY, use the ait-product-showcase skill to build an executive showcase from that
use case in showcase/<company>/. Use its brief as the product requirements, and its one-pager and
research as narrative, brand and evidence context, not a UI to reproduce. Target: finish in 20 minutes.
```

- **No website:** leave the field empty and the prompt treats the company as fictional: `ait-idea` invents the brand and uses fictional data only. This is also the safest option when the network is slow.

**Tips**
- Rehearse once with the same company. Keep that showcase as a backup in case the live build is still running at the reveal.
- Use a public company website and fictional data only.
- Showcases are for conversation: they demonstrate a possible experience, not a production integration. Label anything simulated.

---

## Try it yourself

Install the plugin:

```bash
copilot plugin marketplace add CalinL/ai-team-sdlc
copilot plugin install ai-team-sdlc@ai-team-sdlc
```

**Works with:** GitHub Copilot app · GitHub Copilot CLI · VS Code + your AI tool

Everything lives in one repository: the plugin and both guides.

| Resource | Link |
|---|---|
| AI-SDLC plugin (repository) | https://github.com/CalinL/ai-team-sdlc |
| Guide: The Art of the Possible Accelerator | https://calinl.github.io/ai-team-sdlc/accelerator/index.html |
| Guide: AI-SDLC lifecycle walkthrough | https://calinl.github.io/ai-team-sdlc/demo/ai-sdlc-lifecycle.html |

---

## Notes

- **Self-contained:** the deck is a single HTML file with inline CSS, JavaScript and SVG. There are no external fonts, scripts or images, and animations respect *reduce motion* settings.
- **Example data:** dashboard figures in the visuals (customers, growth, revenue) and the default company *Contoso* are fictional.
- **Trademarks:** Microsoft, GitHub and GitHub Copilot are trademarks of their respective owners. No product logos are used; the GitHub and LinkedIn icons in the deck only link to the repository and to the author's profile. AI-SDLC is an open-source community project, not a Microsoft or GitHub product.
- **Credits:** created by **Calin Lupas**, Sr Cloud Solution Architect, with AI assistance: the human guides and decides; AI drafts, critiques and executes.
