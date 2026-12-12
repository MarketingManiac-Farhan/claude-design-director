# claude-design-director

![The same brief built the generic way and from a sourced direction, with slop_check.py results](assets/hero.png)

**A Claude skill that decides what a website should look like, with evidence, before anyone
builds it.** Every design decision has to name its source, say what it beat, and answer three
questions: does it serve the brand, fit the niche, and move the visitor toward the one action?
Other tools scan a finished page. This one makes the reasoning checkable before there is a page.

The skill researches the niche, the competitors, the type and the audience's own words, then
writes a Design Rationale, a machine-readable spec and a homepage comp. Two offline checkers keep
it honest:
- **`rationale_lint.py`** fails any decision with no source, one that leans on "I think" or
  "best practice", one that never says what it beat, and any page section that cannot say why it
  sits where it sits.
- **`slop_check.py`** reads a page or the spec and flags the look of AI-made sites (Inter
  everywhere, violet gradients, gradient text, glow, stripes down one side of a box, eyebrow
  labels, nested cards, fade-up on every section, filler copy) and fails any text colour pair
  listed in the spec below WCAG AA.

It works in claude.ai with no terminal, and in Claude Code. Free and MIT licensed. Built from the
process Marketing Maniacs uses to set design direction for client sites.

---

## What's inside

| Path | What it is |
|---|---|
| [`skills/website-design-director/SKILL.md`](skills/website-design-director/SKILL.md) | The skill: intake, five research lanes, a concept, decisions in a fixed shape, two directions, deliverables, QA gate |
| `scripts/rationale_lint.py` | Checks the Design Rationale for sources, the three questions, Direction B and justified sections |
| `scripts/slop_check.py` | Checks HTML (inline styles, linked and imported local CSS) and the design spec JSON |
| `references/ai-tells.md` | Every tell, its rule, its level, its source and when it is fine |
| `references/research-playbook.md` | Queries and vetting rules for the five research lanes |
| `references/rationale-template.md` | The exact shape the linter reads |
| `references/spec-format.md` | The spec JSON: fonts, palette, text pairs for contrast, motion, and exceptions for when the brief really wants one of these looks |

Standard library Python only, 3.8 or newer.

## The worked example

A fictional physio clinic in a harbour town. [`tidewater-before.html`](examples/tidewater-before.html)
is the page a generic builder tends to make. [`tidewater-after.html`](examples/tidewater-after.html)
is built from [`Tidewater_Design_Rationale.md`](examples/Tidewater_Design_Rationale.md) and
[`tidewater_design-spec.json`](examples/tidewater_design-spec.json).

| Before | After, desktop | After, phone |
|---|---|---|
| ![Before](assets/tidewater-before-1280.png) | ![After](assets/tidewater-after-1280.png) | ![After on a phone](assets/tidewater-after-375.png) |

One lesson from building it: the first "after" was a muted harbour teal. It passed `slop_check.py`
cleanly, but three of the six clinics in the example's research were already teal and white, so
it failed the swap test. The rationale records that draft under Rejected and moves to navy and
signal orange taken from the harbour's own signage. A clean scan is necessary, not sufficient.

## What the checkers catch

`slop_check.py` on the before page, excerpt:
```
FAIL eyebrow-label            tidewater-before.html line 38: tracked caps label "Physiotherapy, reimagined" above <h1>
     fix: Delete the tracked caps label above the heading, or work its words into the heading.
FAIL gradient-text            tidewater-before.html line 23 .hero h1: gradient clipped to text
FAIL side-stripe              tidewater-before.html line 67: 4px coloured stripe on the left side of <blockquote class="quote"> (a box)
     fix: Replace the one-side stripe with a full hairline border, a background tint or a label.
WARN fade-up-everywhere       tidewater-before.html: fade-and-slide-up on 3 elements

11 FAIL, 13 WARN, 0 INFO
```
The after page with its spec: `0 FAIL, 0 WARN, 0 INFO`. Full runs are in
[`examples/output/`](examples/output/).

`rationale_lint.py` on a copy of the rationale with two faults planted
([`Tidewater_Design_Rationale_broken.md`](examples/Tidewater_Design_Rationale_broken.md)):
```
FAIL assumption           line 48 Decision: Typography system: Evidence leans on 'generally'
FAIL no-source            line 48 Decision: Typography system: Evidence names no URL and no [R#] source
FAIL section-unjustified  Page architecture, First visit: no Job:
FAIL section-unjustified  Page architecture, First visit: no Why here:

4 FAIL, 0 WARN
```

## Where the tells come from

Not from taste. [`ai-tells.md`](skills/website-design-director/references/ai-tells.md) cites each one:

- **Anthropic's own `frontend-design` skill** (Apache-2.0). Its September 2026 version lists five
  looks AI-generated design clusters around, among them a cream ground with a clay accent,
  near-black with one acid accent, and rounded cards that all share one grey shadow, plus
  template habits like all-caps labels over headings and arrows on links. Its motion paragraph
  adds sections that all fade and slide up as they appear. Its December 2025 version named Inter, Roboto,
  Arial, system fonts and purple gradients.
- **impeccable** by Paul Bakaus (Apache-2.0), a 62-rule detector whose catalog covers many AI UI
  tells. If you have Node, run `npx impeccable detect page.html` as well. It goes deeper on
  spacing and layout than this repo tries to.
- **WCAG 2.2** for the contrast rule.
- **Agency practice**, marked as such, for a few rules: stripes on boxes are banned in all
  Marketing Maniacs work, and filler copy, frosted glass, pill badges and the solid-plus-ghost
  button pair are flagged as defaults to justify.

The descriptions are in our own words, with short shared phrases credited, and no code is copied
from either source. Every tell has a "fine when" column, because the brief's own words always
win. Record those cases as exceptions in the spec, with a reason, and they drop to INFO.

## Install

### claude.ai (no terminal)
1. Turn on code execution: **Create and edit files** in Settings > Capabilities.
2. Download `website-design-director.zip` from [`dist/`](dist/) or the
   [latest release](../../releases/latest).
3. In Claude, go to **Customize > Skills**, click **+**, then **+ Create skill** > **Upload a
   skill**, and upload the zip.
4. On a Team or Enterprise plan, an organisation owner may need to turn on skills and code
   execution in the organisation settings first.
5. Start a chat, for example:
   - *"Set the design direction for a physio clinic's homepage in a small harbour town."*
   - *"Here's our homepage HTML. Does it look AI-made?"*

### Claude Code
```bash
git clone https://github.com/MarketingManiac-Farhan/claude-design-director.git
mkdir -p ~/.claude/skills
cp -r claude-design-director/skills/* ~/.claude/skills/
```

### Just the scripts
```bash
S=skills/website-design-director/scripts
python3 $S/slop_check.py examples/tidewater-before.html
python3 $S/slop_check.py examples/tidewater-after.html --spec examples/tidewater_design-spec.json
python3 $S/rationale_lint.py examples/Tidewater_Design_Rationale.md
python3 $S/slop_check.py page.html --json      # for CI
python3 $S/slop_check.py page.html --strict    # WARN fails too
```
Exit codes: 0 clean, 2 findings, 1 could not read the input. Tests: `python3 -m unittest discover tests`

## Limits

- `slop_check.py` reads CSS the simple way. It handles `@media`, `@import` of local files, custom
  properties and native nesting, but it does not run JavaScript, apply media queries, compute
  specificity or look inside `::before` and `::after`. Pages built by JavaScript show only what
  is in the HTML source. Stylesheets it cannot reach are listed as `stylesheet-not-read`.
- During development it was run on real template pages (HTML5 Boilerplate and two Start
  Bootstrap themes) to remove false alarms, but expect the odd one; each finding names its line.
- Colour rules use hue ranges, so a teal can sit near the cyan line. The "fine when" column and
  spec exceptions exist for that.
- `rationale_lint.py` proves the rationale is complete and sourced. It cannot prove a source says
  what the rationale claims. Open two or three at random.
- The word lists are English.

## More from the same set

- [claude-ux-laws-audit](https://github.com/MarketingManiac-Farhan/claude-ux-laws-audit):
  a screen-by-screen UX audit against nine UX laws as the research states them, with a code
  pre-scan
- [claude-shopify-geo-skills](https://github.com/MarketingManiac-Farhan/claude-shopify-geo-skills):
  Shopify blog articles AI answer engines can quote
- [claude-seo-content-skills](https://github.com/MarketingManiac-Farhan/claude-seo-content-skills):
  monthly SEO content strategy, writing and client reports from Search Console data
- [claude-authority-stack](https://github.com/MarketingManiac-Farhan/claude-authority-stack):
  off-page SEO trackers and schema templates
- [claude-job-kit](https://github.com/MarketingManiac-Farhan/claude-job-kit): job posting triage
  and an ATS-safe CV checker

## Credits

See [NOTICE.md](NOTICE.md). The example clinic, town and staff are fictional. Not affiliated with
Anthropic or with impeccable.

## Licence

MIT. See [LICENSE](LICENSE).
