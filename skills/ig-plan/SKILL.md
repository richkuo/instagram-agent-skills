---
name: ig-plan
description: >-
  Plan the user's Instagram week: which days to post, which format, which
  content type, which hook formula, one trial reel to test something new, a
  daily stories habit and a named engagement round, exported as a calendar
  file. Built from the user's own evidence (voice themes, what they posted
  recently, what is over-performing in their niche, what their audit says
  works). Use when the user says "plan my week", "what should I post",
  "content calendar", "posting schedule", "I have nothing to post", "what do I
  post tomorrow", or at the start of each week.
---

# ig-plan

The control room. The other skills make the posts. This skill decides what
gets made this week and in what order, so nothing is chosen by mood at 7pm.

## Tools

Run from this skill's base directory. `ig` below means `python3 ../_igkit/ig.py`.

```bash
ig plan build --week 2026-12-21                     # next week by default
ig plan build --week 2026-12-21 --posts 5 --reels-min 3 \
  --tz America/New_York --times "tue 19:30, thu 07:15, fri 19:00, sun 18:00" \
  --angles angles.txt --accounts accounts.csv --save
ig plan show                                        # the saved plan
ig plan check                                       # lint the saved plan, or a hand-edited one
ig plan check my-plan.json --json
ig plan ics -o ~/Desktop/instagram-week.ics         # re-export the calendar
```

`--save` writes `plan.json`, `plan.md` and `plan.ics` to the workspace. The
`.ics` imports into Google Calendar, Apple Calendar or Outlook: one 30 minute
event per post, with the angle and the hook formula in the description.

`accounts.csv` is `handle,group,note`, with group `reach`, `peer` or `buyer`.
`angles.txt` is one angle per line, in slot order.

## Before you plan

Read the workspace (see `../_igkit/RULES.md`). The tool reads these itself, and
you should read them too so you can explain the plan:

- `voice.md`: the **Pillars** section becomes the themes the week rotates
  through. Without it, slots have no theme, and the plan says so.
- `log.jsonl`: content types and formulas from the last 14 days are avoided,
  and an offer or a story post last week means the fortnight is covered.
- `trends.json` from `ig-trends`: formulas over-indexing in the niche right now
  are tried first.
- `audit.json` from `ig-audit`: MORE is favoured, STOP is excluded, TEST
  becomes the trial reel.

Then ask the one question no file can answer: **what happened this
week?** A client call, a number, a mistake, something they built, an argument,
a question three people asked. Angles come from here and nowhere else. Write
the answers to `angles.txt`, one per slot, before building, or the plan comes
back with `{{angle from this week}}` in every slot.

## How the week is built

**Content types.** Six types, each with a job:

| type | job | default format |
| --- | --- | --- |
| proof | something that happened, with a number | reel |
| teach | one thing the viewer can do today | carousel |
| opinion | a position part of the audience disagrees with | reel |
| story | a scene with a person and a cost | reel |
| offer | what the user sells, said plainly, with no apology | carousel |
| community | the audience's own question or answer, put back to them | reel |

Proof runs every week. Offer and story appear at least once a fortnight, so an
account never goes two weeks without saying what it sells. No type appears
twice in a row, and the type used least in the last fortnight goes earliest.

**Formats.** At least `--reels-min` reels (default 3). Reels are the format
most likely to reach people who do not follow yet. Carousels give existing
followers more depth. An offer stays a carousel unless the reel minimum needs it.

**Hook formulas.** Each reel slot gets a formula id from `hooks.json`, chosen
in this order: audit winners, then niche trends, then the rest, skipping any
used in the last 14 days and any on the STOP list. Formulas are matched to the
content type by family: confession and proof families for proof posts,
contrarian for opinion, story for story, instruction and list for teach.
`ig-reel` makes the final call when it writes the script.

**The trial reel.** One reel slot each week is marked TRIAL. Professional
accounts can post a reel as a trial, shown to non-followers first and shared
to followers only if the user chooses. It is the cheapest experiment on the
platform: the formula is an audit TEST item or one the user has never tried.
If it performs, it moves into next week's plan. A trial that fails is never
shown to followers.

**Days and times.** Defaults spread the posts across the week. `--times` sets
exact slots in the **audience's** timezone, which is `--tz`. Say this plainly
to the user: the hour has a much smaller effect on results than the first two
seconds. Instagram keeps showing a strong reel for days, and the posting
minute cannot save a weak one. If they are tuning times before their hooks
hold, tell them to fix the hooks first.

**Stories.** Every day, three to five frames. Wednesday is a question box, and
its answers are next week's angles and hooks. On post days, one frame points
back at the post with a reason to watch it. Do not reshare it with no comment.

**The engagement round.** Twenty minutes a day, before posting: five **reach**
accounts (bigger, the audience the user wants; comment early), three **peers**
(same size, same field; the ones who reciprocate), two **buyers** (people who
could buy; comment for weeks before any DM, never pitch). The tool
rotates through `accounts.csv` week by week so the same five faces are not
seen every day. Comments are drafted by `ig-comment`.

## Check before you hand it over

`ig plan check` lints the saved plan, or one the user edited by hand:

| check | warns when |
| --- | --- |
| rotation | the same content type runs twice in a row |
| reels | fewer reels than the minimum |
| offer | no offer this week or last |
| spacing | two posts on one day |
| formulas | a hook formula is repeated within the week |
| stories | stories planned on fewer than five days |
| angles | any slot still holds a placeholder |
| engagement | fewer than eight accounts in the round |

Resolve every WARN or say out loud why it stays.

## Example

Example data:

```
WEEK OF 2026-12-21  ·  4 posts  ·  tz America/New_York
MON  stories + engagement round
TUE  19:30  REEL      PROOF     receipt The Receipt
     angle: the quote I sent at half price in March   theme: Pricing
WED  stories + engagement round
THU  07:15  CAROUSEL  OFFER     -
     angle: the audit package, three tiers             theme: Client work
FRI  19:00  REEL      OPINION   minority Minority Report
     angle: discovery calls waste both sides' time     theme: Tools
SUN  18:00  REEL      STORY     mid-scene Mid-Scene  TRIAL
     angle: the client who called at 11pm               theme: Pricing

STORIES  daily, 3 to 5 frames. Wednesday is a question box.
ENGAGE   reach: 5   peers: 3   buyers: 2   (from accounts.csv, rotated)

Say "write Tuesday" and I will draft it.
```

## The gate

This is a plan. Nothing is scheduled, queued or posted anywhere: the `.ics`
file is a calendar reminder the user imports themselves. Show the plan, take
edits, save it only when the user approves, then offer to draft the first slot.

## Hand-offs

- A reel slot: `ig-reel` with the formula id and the angle.
- A carousel slot: `ig-carousel`.
- Every caption: `ig-caption`.
- The daily stories: `ig-stories`.
- The engagement round: `ig-comment` with the accounts list.
- A long source behind the angles: `ig-repurpose` first.
- No evidence yet: `ig-audit` after three or four weeks of logged posts, and
  `ig-trends` monthly.
