---
name: ig-carousel
description: >-
  Plan, write, check and render an Instagram carousel: the cover that earns the
  first swipe, one idea per slide, a recap people screenshot, a single ask, alt
  text, and real 1080px PNG slides ready to upload. Use when the user says
  "carousel", "slides", "swipe post", "make this a carousel", "turn this list
  into a post", "design the slides", or has a step-by-step, list, framework or
  before/after idea that would be cramped in one image or rushed in a reel.
---

# ig-carousel

A carousel is a short book that has to sell its own first page. This skill
writes the copy, checks it, and builds the slide files.

## Tools

Run from this skill's base directory. `ig` below means `python3 ../_igkit/ig.py`.

```bash
ig carousel lint deck.md                       # check the copy before any design
ig carousel render deck.md --out ./slides      # HTML per slide + PNGs if Chrome exists
ig carousel render deck.json --out ./slides --ratio 3:4
ig polish clean deck.md && ig polish score deck.md
ig caption lint caption.txt                    # the caption, via ig-caption
```

`render` writes `slide-01.html ... slide-NN.html`, `index.html` (a contact
sheet to eyeball the whole deck), `alt-text.txt`, and `slide-NN.png` at the
exact upload size when it can find Chrome, Chromium or Playwright (set
`IG_CHROME` to point at a binary). With no browser it leaves the HTML and says
how to export.

## Before you write

Follow `../_igkit/RULES.md`. In particular:

1. Read `voice.md` in the workspace (`ig doctor` prints where). The handle,
   the proof the user is allowed to cite, and their brand colours if they
   listed any.
2. Read `log.jsonl`. If the same topic went out as a carousel in the last
   fortnight, propose a different angle or a reel.
3. If `trends.json` exists, check whether a carousel shape is over-performing
   in their niche (from ig-trends). Borrow the shape only. Never borrow the
   content.

## Does this want to be a carousel?

Decide before writing. Say the decision and the reason in one line.

| the idea is... | format |
| --- | --- |
| steps someone will follow later | carousel |
| a list or framework people will screenshot | carousel |
| a before and after with numbers | carousel, or a reel if the change is visual |
| a single sharp claim or opinion | reel (ig-reel) |
| a story with a turn in it | reel, told on camera |
| a moment, a vibe, a result you can see | reel or a single photo |

If the idea only has one claim, a carousel stretches it across eight slides
and everyone feels it. Hand it to ig-reel.

## The deck

Six to ten slides is the target. The platform allows up to the number in
`data/platform.json` (currently 20) and almost nobody should go near it.

```
1     COVER   The promise. 7 words or fewer, a number or a name if you have
              one, readable as a grid tile. A short subline is fine.
2     STAKE   Why this is important, as its own claim. Instagram can show slide 2
              as a second chance to someone who skipped the cover, so it
              cannot be "let's dive in" or "swipe to see".
3..N  POINTS  One idea each. A 3 to 7 word headline, then at most ~30 words.
              If a slide needs a paragraph it is two slides.
N+1   RECAP   The whole deck as a list. This is the slide people screenshot
              and send to a friend, which is the share you most want.
LAST  ASK     One action. Save, send to someone, comment a keyword, or follow.
```

### Writing rules

- **The cover does most of the work.** Draft five covers before writing any
  other slide. Pick the one with a concrete number, a named thing, or a
  sharp before/after. "How to price your work" loses to "We raised prices 30%
  and kept 19 of 20 clients" (when that is the user's real result).
- **Headlines carry the deck alone.** Someone who reads only the headlines
  should get the whole idea. Body copy supports the headlines.
- **Parallel structure.** If slide 3 is "Send it the day work ships", slide 4
  is an instruction too.
- **Numbers in place of adjectives.** Every slide that can have a number gets one,
  from the user. Missing numbers become `{{number}}` and the lint fails until
  they are filled.
- **One ask.** The lint counts asks aimed at the reader across the deck and
  fails at two. Advice verbs inside a step ("send the invoice") do not count.
- **Alt text.** Write it for the cover at minimum, describing what is on the
  slide in a sentence. It goes into `alt-text.txt` for pasting into Advanced
  settings.

### Deck file

Markdown is fastest to edit together:

```markdown
handle: @studio.example
ratio: 4:5

## cover
{{n}} invoice rules that got us paid in 7 days
alt: Bold text: invoice rules that got us paid in 7 days

## stake
Waiting 30 days to get paid was costing us a month of runway every quarter.

## point
Send it the day work ships
Month end is too late. The longer it waits, the longer they wait.
...
## recap
The rules
- Invoice on ship day
- Due in 7 days
...
## cta
Save this for your next invoice
```

JSON works too, and is where a theme goes:

```json
{"handle": "@studio.example", "ratio": "4:5",
 "theme": {"bg": "#101820", "fg": "#F2F2F2", "accent": "#F2AA4C",
           "cta_bg": "#F2AA4C", "cta_fg": "#101820"},
 "slides": [{"role": "cover", "title": "...", "body": "...", "alt": "..."}]}
```

## Design rules the renderer already follows

You only need these when the user designs elsewhere (Canva, Figma):

- **Size.** 1080x1350 (4:5) by default. 1080x1440 (3:4) matches the profile
  grid tile exactly, so nothing gets cropped on the grid; use it when the
  cover must read on the profile. 1080x1080 only for a reason.
- **Margins.** About 9% of the width on every side. The grid crops a 4:5
  slide to 3:4 by trimming the sides, so text near the edges gets cut.
- **Type.** Titles shrink to fit so they never wrap into a wall. Body never
  under 28px at 1080 wide; it is read at a third of that size on a phone.
- **One accent colour**, used for the mark, the bullets and the swipe cue.
  If the user has a brand palette or design system, use it.
- **Counter "3/8"** on every slide. People finish what they can see the end
  of.
- **Handle** small, bottom left, every slide. Screenshots travel without the
  post.

## The loop

1. Decide carousel or not, and say why.
2. Draft five covers, pick one with the user, then write the deck as
   Markdown.
3. `ig polish clean` and `ig polish score` on the deck. Fix what it flags.
4. `ig carousel lint deck.md`. Fix every FAIL. Decide each WARN out loud.
5. Show the user the slide-by-slide copy as a numbered list. Get approval on
   words before rendering anything; changing copy after design is where
   decks lose a day.
6. `ig carousel render deck.md --out ./slides`. Open `index.html` or the
   PNGs and look at them. Check that no title is crushed and nothing sits at
   the edge. If you have an image viewer, view slide 1 and the recap.
7. Write the caption with ig-caption. For a carousel the caption does real
   work: the cover spent its seven words, so line one of the caption is a
   second hook, and the search phrase lives in the body.
8. Print the receipt.

## Receipt

```
CAROUSEL READY
slides:     8 at 1080x1350 (4:5), PNGs in ./slides
cover:      "Invoice rules that got us paid in 7 days" (8 words, WARN kept: user's call)
recap:      slide 7
ask:        slide 8, save
alt text:   8 of 8 slides, in ./slides/alt-text.txt
lint:       REVIEW (1 warning, decided)
polish:     82 PASS
caption:    ig-caption next

Reply "yes" to log it, or tell me what to change.
```

Everything in that example is illustrative; never put a figure in a real
deck that the user did not give you.

## Approval gate

Nothing is uploaded or posted. The user uploads the PNGs and pastes the
caption. On "yes":

```bash
ig log add --format carousel --pillar teach --hook "<cover title>" --topic "<topic>"
```

## Hand-offs

- A single claim with no sequence: **ig-reel**.
- The caption: **ig-caption** (job: the caption carries a second hook).
- A long source to mine for several decks: **ig-repurpose**.
- Slide 2 or the cover reads stiff: **ig-polish**.
- Where it sits in the week: **ig-plan**.
