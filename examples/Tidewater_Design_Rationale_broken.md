# Tidewater Physio Design Rationale

> **Broken on purpose.** Same as `Tidewater_Design_Rationale.md` with two faults added: the typography evidence is an opinion with no source, and the First visit section lost its Job and Why here. See `output/lint-rationale-broken.txt`.
>
> **Worked example.** Tidewater Physio, Port Allard, its staff and every site below are fictional. The `.example` URLs and the quoted phrases are placeholders that show the format `rationale_lint.py` expects. In a real run each one is a page you opened in that session.

## Brief
- **Brand:** Tidewater Physio, a two-physio clinic on the harbour in Port Allard, a small coastal town. Position: the specialist next door, not the cheapest.
- **Words they want:** straight-talking, local, capable. **Words they never want:** spa, corporate, gym-bro.
- **Audience:** adults in pain, often fishermen, sailors and rowers, searching on a phone, wanting to know two things fast: can you fix this, and how soon can I come in.
- **Feeling:** "these people know bodies like mine". **Action:** book a first assessment, or call.
- **Scope:** homepage first, static site. WCAG 2.2 AA. Must keep: phone number in the header.
- **Admired:** a boatyard site with real workshop photos. **Refuse to resemble:** the chain clinic's stock-photo site.

## Research
### Lane A: niche conventions
- [R1] https://clinic-one.example: rounded sans, stock gym photo hero, booking button top right, teal and white
- [R2] https://clinic-two.example: same layout as R1, bright teal and white, Inter throughout, three feature cards with icons
- [R3] https://clinic-three.example: phone number in the header, real staff photos, ranks first for "physio port allard"
- [R4] https://clinic-four.example: violet gradient hero, "Unlock your potential" headline
- [R5] https://clinic-five.example: no prices, long conditions list, booking by phone only
- [R6] https://chain-clinic.example: national chain, identical teal page in every town, set in Inter

Conventions to keep: phone number in the header (R3, R5), booking button above the fold (R1, R2, R3), real staff faces (R3), a plain list of conditions treated (R5).
Gap: three of six (R1, R2, R6) use teal and white; nobody uses a serif; nobody shows the actual room; nobody says whether a referral is needed or when the price is shown.

### Lane B: exemplars
- [R7] https://boatyard.example: full-width workshop photos with plain captions; the work is the hero; weathered navy, rope and buoy orange in the photos
- [R8] https://bakery.example: one-column story with large type and very few boxes
- [R14] https://harbour-authority.example/signage: the port's own signs, navy lettering on pale grey with orange only for safety equipment

### Lane C: typography
- [R9] https://fonts.google.com/specimen/Bitter: slab serif, sturdy at small sizes, unused by any Lane A clinic
- [R10] https://fonts.google.com/specimen/Atkinson+Hyperlegible: designed for legibility for low-vision readers
- [R15] https://fonts.google.com/specimen/Barlow: grotesk based on California road signs, plates and transit lettering

### Lane D: audience language
- [R11] https://reviews.example/port-allard-physio: "found the problem when two others didn't", "back on the boat", "explained it in plain English"
- [R12] https://forum.example/sailing-back-pain: "can't haul without pain", "just want to know how long", "do I need a referral"

### Lane E: motion norms
- [R13] https://boatyard.example: no scroll animation, hover states only

## Concept
The plain, sturdy signage of a working harbour: readable from a distance, one colour reserved for the thing that matters.

## Decisions
### Decision: Typography system
**Choice:** Bitter (800 and 700) for headings, Atkinson Hyperlegible for text, a 1.25 ratio on an 18px base, h1 up to 4.4rem.
**Evidence:** Serif generally feels trustworthy, I think.
**Brand:** a heavy slab reads like painted harbour signs, which is the concept, and matches straight-talking and capable.
**Niche:** a large, legible text face suits readers who are in pain, on a phone and often older.
**Vision:** headings that look like local signage make the clinic feel local at first glance.
**Rejected:** Barlow [R15], a grotesk drawn from road signs and number plates and the closest real contender for a signage concept; it reads as roads and transit, not the painted lettering of the harbour signs in [R14]. Inter, the face of [R2] and the chain [R6], was never in the running.

### Decision: Colour system
**Choice:** chalk ground #eef0ec, harbour navy ink #13253b for text and the footer, muted #4a5566, hairline rule #c8cdc6, signal orange #f0691d used only as the fill of booking buttons, with navy text on it and a lighter #f47f3a on hover, and slate #4e5d64 as the ground for photo placeholders until the shots exist.
**Evidence:** [R14] navy on pale grey with orange kept for safety kit; [R7] the same navy and buoy orange in the boatyard photos; [R1] [R2] [R6] show teal and white is the category default.
**Brand:** navy and signal orange are the harbour's own working colours, so the palette says local before a word is read.
**Niche:** navy on chalk is 13.5:1, so text stays readable in sunlight on a phone; orange never carries text on the light ground, where it would only reach 2.7:1.
**Vision:** one colour that appears only on booking makes the action impossible to miss.
**Rejected:** a muted harbour teal #1f6f6b on sea-glass grey, our first draft, which still sat inside the teal-and-white territory of [R1], [R2] and [R6] and failed the swap test.

### Decision: Layout personality
**Choice:** a text-led hero with a navy notice board of the three facts people ask first, then a full-width photo band with a one-line plain caption, then full-width bands divided by hairlines, no cards. Three signature moves: the notice board from the harbour signs in [R14], the photo band from [R7] and named staff portraits.
**Evidence:** [R7] lets the photo carry the page; [R8] uses few boxes; [R3] ranks first with real staff faces; [R2] chops everything into cards.
**Brand:** plain bands with the real room and real people feel like a working clinic, not a template.
**Niche:** the phone number and booking button stay where [R1] to [R3] trained people to look, and a fixed call bar on phones keeps them in reach.
**Vision:** fewer boxes means faster reading for someone who wants the answer and the phone number.
**Rejected:** a three-card features grid, the layout of [R2] and of the chain [R6], which reads as interchangeable.

### Decision: Messaging and voice
**Choice:** first-person plural, short sentences, audience words in headlines: "back on the water", "explain it in plain words"; state the referral and price facts nobody else states.
**Evidence:** [R11] [R12]
**Brand:** straight-talking means saying what happens, not promising transformations.
**Niche:** people in pain ask how soon, what happens, and whether they need a referral, which [R12] asks directly.
**Vision:** the headline names the outcome they want, so the booking button reads as the next step.
**Rejected:** "Unlock your potential" style headlines as on [R4], which our audience would never say about a sore back.

### Decision: Motion and interaction
**Choice:** no scroll animation; a 200ms colour change on the booking button; a visible navy focus outline (chalk on the dark footer and call bar); nothing under prefers-reduced-motion.
**Evidence:** [R13]
**Brand:** a calm page suits a practical clinic.
**Niche:** a person in pain on a phone gains nothing from waiting for sections to fade in.
**Vision:** nothing stands between the visitor and the booking button.
**Rejected:** fade-up reveals on each section, the generic default named in ai-tells.md, which slow the page and add nothing here.

### Decision: Imagery direction
**Choice:** real photographs of the harbour treatment room and the two physios at work, natural light, no stock; a shot list until they are taken.
**Evidence:** [R3] ranks first with real staff photos; [R7] shows the workshop itself.
**Brand:** the actual room and faces are the proof that this is a local, capable clinic.
**Niche:** patients choose a physio they feel they have already met.
**Vision:** recognising the people on the page lowers the barrier to calling.
**Rejected:** stock gym photos as on [R1] and [R6], which say nothing about this clinic.

## Direction B (not chosen)
**Type-led harbour journal.** Source Serif 4 at large sizes for a single-column story in the manner of [R8], warm grey paper with deep red ink, the clinic told as a short first-person account by the two physios, booking at the end of the story.
It differs from the chosen direction in typeface, colour strategy and layout. It lost because a phone-first visitor in pain would scroll past a story to find the phone number, against the conventions in [R1] to [R3], and its warm paper drifts toward the cream default listed in ai-tells.md.

## Page architecture
### Page: Home
1. **Hero**: Job: tell them we treat bodies like theirs and how fast they can be seen | Why here: it answers the two questions they arrive with | Content: headline, one line on who we treat, booking button, and a notice board: no GP referral needed, seen within three working days, open from 7am | Audience words: "back on the water" | Leads to: the room itself
2. **Photo band**: Job: show the actual treatment room | Why here: proof straight after the promise | Content: one full-width photo, one plain caption | Leads to: what happens inside it
3. **First visit**: three steps | Content: three short steps | Audience words: "explained it in plain English" | Leads to: whether we treat their problem
4. **Conditions**: Job: let them find their problem by name | Why here: once the visit feels safe they check fit | Content: plain list | Leads to: who will treat them
5. **Team**: Job: show the two faces and one real review | Why here: trust in people closes the decision | Content: two named portraits with specialisms, one review | Audience words: "found the problem when two others didn't" | Leads to: booking
6. **Booking**: Job: make the action effortless | Why here: last thing they need | Content: online booking, phone, hours, "price shown before you confirm" | Leads to: the appointment
7. **Call bar (phones only)**: Job: keep call and book one tap away | Why here: fixed to the bottom of the screen on phones, where the thumb is | Content: Call, Book | Leads to: the appointment

## Shot list
1. Treatment room, Harbour Road, early morning, window light onto the boats, landscape 16:9, room and window both in frame.
2. Mara at the treatment table mid-assessment, 4:5 portrait, natural light, no posed smile.
3. Tom outside on the slipway, 4:5 portrait, overcast light, working clothes.

Captions sit below the photographs, or on a scrim that keeps them at 4.5:1, never straight on the image.

## QA record
`slop_check.py tidewater-after.html --spec tidewater_design-spec.json`: 0 FAIL, 0 WARN, 0 INFO. The first teal draft also passed the checker, which is why the swap test below matters.
Contrast (from the spec's `text_pairs`): ink on chalk 13.5:1, muted on chalk 6.6:1, muted on surface 7.1:1, navy on signal orange 5.0:1, navy on the hover orange 5.9:1, chalk on the placeholder slate 6.0:1, chalk on navy 13.5:1. Orange is never used as text on the light ground (2.7:1).
Mobile at 375px: the header call link and the booking button are on the first screen; the fixed call bar keeps both one tap away; tap targets are 44px or taller; focus outlines are navy on the light ground (13.5:1) and chalk on navy, above the 3:1 that WCAG 2.2 SC 1.4.11 asks of focus indicators.
`rationale_lint.py Tidewater_Design_Rationale.md`: see `examples/output/` for the run.
Swap test: with a competitor's logo, the navy and orange signage palette, the named staff and the harbour copy no longer fit, so the direction belongs to this brand. The photographs that would carry it further are not shot yet; until they are, the copy and the palette carry the test.
