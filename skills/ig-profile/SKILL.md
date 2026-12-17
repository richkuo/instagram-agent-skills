---
name: ig-profile
description: >-
  Score an Instagram profile out of 100, then rewrite what loses the most
  points first: name field, bio, link, pinned posts, highlights, grid covers.
  Use when the user says "fix my bio", "optimize my profile", "audit my
  Instagram profile", "why do people visit but not follow", "what should my
  name field say", "rewrite my bio", "which posts should I pin", or pastes or
  screenshots their profile. Also use when ig-audit finds reels that reach
  non-followers but convert few follows.
---

# ig-profile

Most visitors arrive from one reel and decide in about three seconds whether
there is more of that here and whether it is for them. The profile is that
decision screen. This skill scores it and fixes it in order of points lost.

## Tools

Run from this skill's base directory. `ig` below means `python3 ../_igkit/ig.py`.

```bash
ig profile template > profile.json             # empty file to fill
ig profile score profile.json --keywords "cafe bookkeeping,cash flow for cafes"
ig profile score profile.json --review photo=4,coherence=6,offer_clarity=3
ig profile score new.json --before profile.json --review ...   # honest delta
```

The rubric lives in `../_igkit/data/profile_rubric.json`: twelve items, 100
points. Nine are scored mechanically. Three (photo, grid matches the promise,
offer is findable) need eyes, so the tool lists them as "needs review" with
what to look for; you score them and pass them back with `--review`. Hard
platform limits (name and bio length, link and pin counts) come from
`data/platform.json` and fail the run if broken.

## Before you write

Follow `../_igkit/RULES.md`. Then:

1. Get the profile. Ask for a screenshot of the top of the profile plus the
   first three grid rows, or for the text pasted. Fill `profile.json`: name
   field, handle, bio (keep the line breaks), links, highlight names, pinned
   post titles, and the cover text of the top nine tiles (`""` for a tile with
   none). Never log in to look yourself.
2. Ask for the two or three phrases they want to be found for, the way a
   buyer would type them into search. These go in `keywords`. Without them
   the name field can only be half-judged.
3. Read `voice.md`: who they serve, the offer, and the proof they are allowed
   to cite. The bio uses only proof from there or from the user directly.
4. If ig-audit ran, read its finding. "High non-follower reach, few follows"
   means this skill is the fix, and say so.

## Score honestly

Run the score and show the table. Score the three review items yourself from
the screenshot, strictly:

- **Photo**: can you tell who it is at comment-avatar size? Does it match the
  face in their reels?
- **Grid matches the promise**: of the top twelve tiles, how many are about
  what the bio says? Eight or more is full marks.
- **Offer is findable**: could a visitor say what they sell without opening
  the link?

Rerun with `--review` so the total is complete. Most profiles score 25 to 50
on a first pass. A kind score wastes the user's week; say the real number.

## Rewrite in fix-first order

The tool prints the fix order by points lost. Work down it and stop when the
user has enough to change today. Each item is a separate field they edit by
hand, so hand them one copy-ready block per field.

**Name field (up to 30 characters, searchable).** Write three options as
`Name | searched phrase`, each under the limit, each using a keyword phrase
verbatim. Show the character count next to each. Remind them the name can
only be changed twice in 14 days, so pick before saving.

```
1. Maya Chen | Cafe bookkeeping       (28)
2. Maya | Bookkeeper for cafes        (27)
3. Maya Chen | Cafe cash flow         (26)
```

**Bio line one.** Who it is for and what changes for them: "I help {who}
{get what}". Then cut words until it still says that. No identity lists, no
job titles alone, no quotes.

**Proof.** One checkable thing: a number, a named client, a result. Only from
`voice.md` or the user. If there is none, leave `{{one real result}}` and
tell them this is the line worth earning.

**Direction.** The last line tells a convinced visitor what to do and points
at the link or a DM keyword.

**Link.** One door to the thing the last bio line promised. A link hub with
ten buttons makes the visitor choose, and most choose to leave.

**Pinned posts.** Fill every slot, each with a different job: proof that it
works, what the offer is, who the person is. Pick by job. View counts do not
decide this. If
one job has no post yet, that post goes into ig-plan this week.

**Highlights.** Three to six, named for what a buyer checks: Start here,
Results, Pricing, How it works, FAQ. Archive "Random", years and moods.

**Grid covers.** A cover for every reel with two to six words, inside the
3:4 tile. The grid should read like a table of contents.

## Re-score and report the delta

Build the rewritten `profile.json`, run it with `--before` and the same
`--review` values (adjust review items only for changes the user will
make, such as new pins), and report the real delta. If it lands at
81, say 81 and name what the remaining points need: usually new content for
a pin, a grid that matches the promise, or a better photo. None of those is a
rewrite. Say so plainly, so the user knows what work is left.

## Output

```
PROFILE  ·  before 31/100  ->  after 79/100  (+48)

FIX 1  Name field (-11)
  1. Maya Chen | Cafe bookkeeping       (28)
  2. Maya | Bookkeeper for cafes        (27)
  3. Maya Chen | Cafe cash flow         (26)

FIX 2  Bio (-14 across three items), 128/150 characters
  I help cafe owners stop losing money between the till and the bank.
  {{number of cafes}} cafes on the books since {{year}}.
  Free cash-flow sheet below

FIX 3  Pins (-10)
  1. proof:   "{{the client result post}}"
  2. offer:   "What I do and who it is for"  (not posted yet: added to ig-plan)
  3. person:  "Why I left the agency"

STILL OPEN  grid matches the promise 5/8: four of the top twelve are travel
            posts. The next two weeks of the plan cover it. A rewrite cannot.
```

The person and numbers above are invented to show the format. A real rewrite
uses only what the user gave you.

## Rules

- Never change the handle unless it is genuinely hard to say or spell; old
  tags and links break.
- Never write a bio claim the user cannot back up. Placeholders fail the run.
- Polish every rewrite: `ig polish clean` then `ig polish score`. Bios are
  short, so one stock phrase is a large share of the text.
- Nothing is saved to Instagram by this skill. The user edits each field.

## Approval gate

Nothing is changed on the account. The user edits the fields in the app. On
"done", save the new `profile.json` in the workspace as `profile.json` so the
next run can show the delta from it.

## Hand-offs

- Missing pin content or grid drift: **ig-plan**.
- Reel covers and their text: **ig-reel**.
- Highlight content: **ig-stories**.
- Why visits do not turn into follows over time: **ig-audit**.
- Bio wording sounds generic: **ig-polish**.
