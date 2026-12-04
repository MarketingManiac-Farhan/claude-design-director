# Design Rationale template

`scripts/rationale_lint.py` reads this exact shape. Keep the headings and the bold field names; write everything else in your own words.

```markdown
# <Brand> Design Rationale

## Brief
Brand, what they do, positioning, three words they want and three they never want,
audience and their state of mind, the one feeling and the one action, scope, constraints,
sites they admire and sites they refuse to resemble.

## Research
### Lane A: niche conventions
- [R1] https://competitor-one.example: serif headlines, photo hero, booking button top right, warm greys
- [R2] https://competitor-two.example: ...
Convention set (keep): ...
Gap (nobody stands here): ...

### Lane B: exemplars
- [R7] https://exemplar.example: the move worth borrowing and why it works

### Lane C: typography
- [R9] https://fontsinuse.com/...: what the category uses and what is overused

### Lane D: audience language
- [R11] https://forum.example/thread: "verbatim phrase", "verbatim phrase"

### Lane E: motion norms
- [R13] https://...: what the exemplars actually animate

## Concept
One sentence: the organising idea every decision below traces back to.

## Decisions
### Decision: Typography system
**Choice:** display face, text face, scale ratio and why
**Evidence:** [R9] [R2], or a URL
**Brand:** how it serves the brand's personality and position
**Niche:** how it fits what this audience trusts
**Vision:** how it moves the visitor toward the one feeling and the one action
**Rejected:** the strongest alternative you weighed, and the specific reason it lost

### Decision: Colour system
(same six fields)

### Decision: Layout personality
### Decision: Messaging and voice
### Decision: Motion and interaction
### Decision: Imagery direction

## Direction B (not chosen)
The second direction you developed. It must differ from the chosen one on at least two of:
typeface, colour strategy, layout. Summarise it in a few lines with its sources, and say why it lost.

## Page architecture
### Page: Home
1. **Hero**: Job: what this section does for the visitor | Why here: why it sits first | Content: ... | Audience words: ... | Leads to: ...
2. **Proof**: Job: ... | Why here: ... | Content: ... | Leads to: ...

## QA record
Paste the final `slop_check.py` output (0 FAIL), the `rationale_lint.py` output, the contrast
ratio of every text and background pair, the mobile check at 375px, the tells checklist
walk-through and the swap test result, stating honestly what carries it.
```

## What the linter enforces

| Rule | Level | What it means |
|---|---|---|
| missing-section | FAIL | One of Brief, Research, Decisions, Page architecture, QA record is absent |
| missing-field | FAIL | A decision lacks Choice, Evidence, Brand, Niche, Vision or Rejected |
| no-source | FAIL | Evidence has neither a URL nor an `[R#]` reference |
| unknown-source | FAIL | Evidence cites an `[R#]` that has no URL under Research |
| assumption | FAIL | Evidence leans on "assumed", "I think", "generally", "best practice" and similar |
| section-unjustified | FAIL | A page section has no `Job:` or no `Why here:` |
| qa-not-clean | FAIL | The pasted scan still shows FAIL findings |
| thin-research | WARN | Fewer than 6 source URLs under Research |
| vague-word | WARN | "modern", "clean", "premium" and similar on a line with no source |
| thin-rejection | WARN | Rejected is under six words |
| missing-topic | WARN | No decision covers one of typography, colour, layout, messaging, motion, imagery |
| qa-missing-scan | WARN | No slop_check output in the QA record |
| no-concept | WARN | No `## Concept` section |
| one-direction | WARN | No `Direction B` section |
| no-contrast-check | WARN | No contrast ratios in the QA record or decisions |

The linter proves the document is complete and sourced. It cannot prove the sources say what you claim, so a reviewer still opens two or three of them at random.
