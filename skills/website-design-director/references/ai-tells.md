# The look of AI-made websites: a sourced checklist

Every tell below is a default, not a crime. Each is fine when the brief asks for it; it is a tell when it turns up whatever the subject. The test is always the same: did research for this brand lead here, or did the generator?

## Sources

- **[A]** Anthropic, `frontend-design` skill, SKILL.md, github.com/anthropics/skills (Apache-2.0), current version (commit 41bbe19, 3 September 2026). Its "Process" section lists five looks that AI-generated design currently clusters around; its hero, structure and motion paragraphs add the big-number hero, numbered markers used as decoration, and entrance animations repeated on every section. Read 4 December 2026.
- **[A0]** The same skill's earlier version (commit 0075614, 4 December 2025, replaced in June 2026), which told Claude to avoid overused font families (Inter, Roboto, Arial, system fonts) and purple gradients on white backgrounds. Cited because those defaults are still everywhere in pages generated since.
- **[I]** impeccable by Paul Bakaus, detector rule catalog, impeccable.style/slop and `npx impeccable detect --list-rules`, version 4.13.2 (Apache-2.0). A 62-rule detector catalog whose "slop" group covers many AI UI tells. Read 4 December 2026.
- **[M]** Marketing Maniacs review practice. Used only where marked, and kept to things the agency rejects in client work.
- **WCAG 2.2**, success criterion 1.4.3 (contrast minimum), for `low-contrast`.

The descriptions below are written in our own words; where a short descriptive phrase matches a source, the row credits it. No code is copied from either source.

## Type

| Tell | Checker rule | Level | Source | Fine when |
|---|---|---|---|---|
| Inter, Roboto, Arial, Geist, Plus Jakarta Sans, Space Grotesk or Fraunces as the primary face | `overused-font` | FAIL | [A0] names Inter, Roboto, Arial and system fonts; [I] names Inter, Roboto, Fraunces, Geist, Plus Jakarta Sans, Space Grotesk | The brand guide mandates it (record an exception) |
| The system font stack (system-ui, -apple-system, Segoe UI and the like) as the primary face | `system-font-stack` | FAIL | [A0] | Product UI that must feel native, not a marketing site. A deliberate Helvetica or Helvetica Neue is not flagged |
| Small labels set in a monospace face | `mono-labels` | WARN | [A] trait 5 flags monospace for small data labels | Numbers and prices (not flagged), code samples, or a product whose audience reads code |
| Oversized italic serif as the hero headline | not checked | review | [I] | Editorial or magazine register |
| Flat hierarchy: heading and body sizes too close | not checked | review | [I] | Not fine on a marketing page |

## Colour

| Tell | Checker rule | Level | Source | Fine when |
|---|---|---|---|---|
| Purple or violet gradients | `ai-gradient` | FAIL | [I], and [A0] on purple gradients | Brand-owned gradient (exception) |
| A flat purple or violet accent | `violet-accent` | WARN | [M], extending [I] and [A0], which name violet gradients | The logo or brand colour is violet |
| Cyan on a dark ground | `cyan-on-dark` | FAIL when violet also appears, WARN alone | [I] flags cyan on dark; making violet the deciding second hue is [M], following [I]'s note that flat neon becomes a tell once another tell hue joins it | The brand owns it |
| Warm cream ground with a clay or terracotta accent near #D97757 | `claude-default-palette` | FAIL | [A] trait 1, which notes #D97757 is Anthropic's own Claude interface accent | Almost never on a client brief |
| Warm cream ground on its own | `cream-background` | WARN | [I] | Research shows the niche needs warmth and the shade was chosen, not defaulted |
| Near-black ground with one acid green or vermilion accent | `dark-acid-accent` | WARN | [A] trait 2 | The brief asks for it |
| Gradient fill clipped to heading or number text | `gradient-text` | FAIL | [I] | Practically never |
| Coloured glow shadows and halos | `glow`, `radial-halo` | FAIL, WARN | [I] | A product whose subject is light (lamps, neon signs) |
| Text pairs below WCAG AA contrast (spec `text_pairs`) | `low-contrast` | FAIL | WCAG 2.2, success criterion 1.4.3 | Never |

## Surfaces and layout

| Tell | Checker rule | Level | Source | Fine when |
|---|---|---|---|---|
| A stripe down one side (or along the top or bottom) of a box | `side-stripe` | FAIL on a box or in a saturated colour, WARN for a neutral rule on a plain element | [I] side-tab and border-accent rules; [M] banned on boxes in all agency work | Active or current navigation states (not flagged); a neutral rule on a plain quotation |
| Cards inside cards | `nested-cards` | FAIL | [I] | Never; use spacing and dividers |
| One soft grey shadow under every box | `same-shadow-everywhere` | WARN | [A] trait 4 (the SaaS-card kit) | Shadows vary by role |
| The same corner rounding on every box, whatever its role | `one-radius-everywhere` | WARN | [A] trait 4 | Radius has a job per element type |
| Small rounded icon tiles stacked above each feature heading | `icon-tile` | WARN | [I] | Icons that carry meaning, set in line |
| Frosted-glass panels (backdrop blur) | `glass` | WARN | [M] | A product whose subject is glass, water or weather |
| A solid button beside an outlined ghost button under the headline | `button-pair` | WARN | [M] | Two genuinely different actions of equal weight |
| A grey "trusted by" logo strip, a stats band, three pricing tiers with the middle one highlighted | not checked | review | [M] | The logos, numbers and tiers are real and the buyer needs them there |
| Big number, small label, gradient accent as the hero | not checked | review | [A] | The number is the story (a fund's return, a waiting list) |
| Broadsheet columns, hairline rules, zero radius | not checked | review | [A] trait 3 | A publication |

## Template chrome

| Tell | Checker rule | Level | Source | Fine when |
|---|---|---|---|---|
| A small capitalised, widely spaced label sitting above a heading | `eyebrow-label` | FAIL above the h1 or when spaced 0.15em or wider, WARN elsewhere | [A] trait 5; [I] bans kicker labels outright | Breadcrumbs, and labels that carry real taxonomy (category, issue number, case study) in an editorial register |
| A rounded pill badge above the headline ("New: ...") | `pill-badge` | WARN | [M] | Real, dated news the visitor needs first |
| Details strung together with middle dots | `middot-meta` | WARN | [A] trait 5 | Dense data rows |
| A short label split by a spaced em dash (a word, the dash, then a fragment) | `em-dash` | FAIL | [A] trait 5 | Never in labels |
| Em dashes in running copy | `em-dash` | WARN | [I] em-dash overuse; [M] | House style allows them |
| Arrows tacked onto the end of buttons and links | `arrow-suffix` | WARN | [A] trait 5 | One deliberate directional link |
| 01 / 02 / 03 markers on content that is not a sequence | `numbered-markers` | WARN | [A] structure section; [I] | A real step-by-step process or timeline |

## Motion

| Tell | Checker rule | Level | Source | Fine when |
|---|---|---|---|---|
| Every section fading and sliding up as it appears | `fade-up-everywhere` | WARN | [A] motion section | One orchestrated reveal |
| Bounce or elastic easing | `bounce-easing` | WARN | [I] | A toy or game brand |
| Auto-scrolling logo or quote strips | `marquee` | WARN | [I] | Content that genuinely changes live |

## Copy

| Tell | Checker rule | Level | Source | Fine when |
|---|---|---|---|---|
| Marketing filler: unlock, elevate, seamless, supercharge, world-class, cutting-edge, take it to the next level and similar | `buzzword` | WARN | [M]; [I] has its own marketing-buzzword rule | The audience uses the word itself (check Lane D) |

The full word list is `BUZZWORDS` at the top of `scripts/slop_check.py`. Edit it for your market.

## What no script can check

Walk these by eye on the comp:

1. **The swap test.** Put a competitor's logo on the page. If it still works, the direction belongs to the category, not the brand.
2. **Copy that could be on any site.** Read the hero aloud with the brand name blanked out. If you cannot tell whose it is, rewrite it from the audience phrases.
3. **Imagery.** Generic stock, glossy AI renders, abstract gradient blobs and shape-built clip-art illustrations all read as placeholder.
4. **Section order.** If a section cannot say why it sits where it sits, it is there because sites have one.
