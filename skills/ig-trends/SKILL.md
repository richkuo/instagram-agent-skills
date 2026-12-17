---
name: ig-trends
description: >-
  Research what is working in the user's niche right now: collect a small,
  hand-picked sample of reels, rank them by how far each beat its own
  account's normal view count, name the hook formula each used, compare
  the top third with the bottom third, and turn the winners into hooks the user
  can film. Use when the user says "what's working in my niche", "find viral
  reels", "what should I post next", "reverse engineer this account", "build a
  swipe file", "why is this reel blowing up", "competitor research", or asks
  for ideas with no evidence behind them.
---

# ig-trends

The research skill. The other skills write. This skill collects evidence first.
It ranks reels by outlier multiple, names their formulas, and says how much the
sample can and cannot prove.

House rules: `../_igkit/RULES.md`. Here the most important rules are: read,
do not scrape; never log in as the user; copy the formula, never the video.

## Tools

Run from this skill's base directory. `ig` means `python3 ../_igkit/ig.py`.

```bash
ig trends template > captured.csv           # empty capture sheet
ig trends rank captured.csv                 # rank and compare
ig trends rank captured.csv --my-followers 6200 --save
ig trends show                              # the last saved research
ig hooks classify --text "first line"       # name one hook's formula
```

`--save` writes `trends.json` and `trends.md` to the workspace. ig-reel and
ig-plan read `trends.json` automatically.

## The idea that makes this worth doing

Views mostly measure follower count. When an account with 900k followers gets
300k views, that is an ordinary week for it. When an account with 7k followers
gets 300k views, it did something different. Learn from that difference.

So everything is ranked by the **outlier multiple**: views divided by that
account's own typical views. At 3x and above a reel is an **outlier** and
worth studying. From 1.5x to 3x it is **above** normal. Under 1.5x it is that
account's ordinary day and teaches you nothing, however big the number.

## Step 1: choose the accounts

Agree a list of 6 to 12 accounts with the user:

- **Peers (4 to 6).** Same niche, within about 10x of the user's size. Their
  wins are the most copyable.
- **Neighbours (2 to 4).** Different niche, same audience. Formats often show
  up here a season before they reach the user's niche.
- **Giants (1 to 2).** Much bigger. Pass `--my-followers` and the kit marks
  them "format only". Borrow the structure only. Do not copy the cadence or
  the tone, because part of what works for them is who they are.

Ask the user to open their own **Saved** collection too. It is already
filtered by their taste and it is the fastest relevant corpus they have.

## Step 2: collect, by reading

There is no API for this and none is needed. The sample is small enough to
read.

- **The user drives their own browser.** Use whatever browsing tool this
  session has (a browser extension in their Chrome, an in-app browser, or
  computer use), with the user present. If a page needs a login, the user is
  the one already logged in.
- **Never ask for a password or log in on their behalf.**
- **Read at human speed. Do not scrape.** About a dozen reels per account,
  opened one at a time. No crawlers, no scraping services, no background
  loops. Automated collection breaks Instagram's terms and gets accounts
  restricted.
- **If the user would rather paste,** that works just as well: a screenshot
  of the grid gives views per reel, and the hook is the first thing said.

Fill one row per reel:

| column | how to get it |
| --- | --- |
| account | the handle |
| followers | from the profile |
| median | the middle view count of their last 12 reels. Leave blank if you capture 3+ reels for that account; the kit computes it |
| views | this reel |
| hook | the first line, spoken or on screen, **exactly** as said, filler included |
| length_s | seconds |
| format | reel, carousel |
| url | for the user's reference |

The median is the most important column. Without it you are back to
ranking by size.

**A second, public corpus.** The same hook grammar runs on YouTube Shorts,
where view counts and auto-captions are public and need no login. If
Instagram shows too little, collect from the same creators' Shorts and treat
it as a separate sample. Label which platform each row came from in `format`.

## Step 3: rank

```bash
ig trends rank captured.csv --my-followers 6200 --save
```

For every row the kit computes the multiple, classifies the hook against the
34 formulas ig-reel writes from, and runs the hook panel. Then it compares the
top third with the bottom third:

- which formulas **over-index** at the top (2+ appearances and more than at
  the bottom) and which **under-index**
- median hook length in spoken words
- median reel length
- median hook specificity and panel score
- format mix, if you captured it

It ends with a **confidence statement** based on how many reels and accounts
you captured. Repeat it to the user word for word.

## Step 4: say what it means, and no more

Report four things:

1. **Over-indexing formulas,** with counts. "`receipt`: 5 at the top, 0 at
   the bottom, across 4 accounts" is a finding. "2 at the top" is a hint.
2. **Structural differences** between top and bottom: hook length, reel
   length, how concrete the hook is, whether the payoff is shown or told,
   whether the first frame moves. Check the last two by eye.
3. **The unclassified hooks.** Read every one by hand. Two or three with the
   same shape is a formula the library does not have yet. Say so, and offer
   to add it to `overrides/hooks.json` in the workspace.
4. **Confidence.** Under 20 reels or 4 accounts is a sketch. Say it plainly,
   and do not present a sketch as a finding.

Do not claim a formula "works" from the ranking alone. A formula that leads by
one is noise. The honest output is "worth a test week".

## Step 5: make it theirs

For the top two or three formulas, write the **user's own** hook: their story,
their number, in the shape that is working. Score each with
`ig hooks score`. Hand the best to ig-reel with the formula id already chosen.

Never hand back "make one like this". Never reuse another creator's script,
footage, audio or on-screen text. Take only the formula. All content must
come from the user.

## Output

```
TRENDS  ·  41 reels  ·  7 accounts  ·  9 outliers (>= 3x)
    22.4x  hook  83  receipt      @kiln_and_co        146,000
           "It cost me 600 dollars to learn glaze shrinks."
    11.0x  hook  77  minority     @mudroom.studio      38,500
           "Unpopular take: wheel throwing is the wrong first class."
    ...
TOP THIRD vs BOTTOM THIRD  (13 reels each)
  + receipt        5 in the top third, 0 in the bottom
  + versus         3 in the top third, 1 in the bottom
  - signs          4 in the bottom third, 1 at the top
  hook length, words   top 9.0   bottom 16.0
UNCLASSIFIED (6)
  three open on a customer's message read aloud. Not in the library yet.
CONFIDENCE: MEDIUM. 41 reels from 7 accounts supports a working hypothesis...

YOUR VERSIONS
  receipt  "It cost me $1,200 to learn kiln shelves crack."   scored 84
  versus   "Electric vs gas kiln. I fired both for a month."   scored 78
```

(Example data. The accounts above are made up.)

## The gate

This skill reads and writes files. It never follows, likes, comments or
messages anyone. Saving the research (`--save`) is the only write, and it
stays in the user's workspace.

## Hand-offs

- **ig-reel** with the chosen formula and the user's version of the hook.
- **ig-plan** reads `trends.json` to weight next week's formulas.
- **ig-audit** checks whether a formula that wins in the niche also wins for
  this account. Rerun ig-trends monthly; formulas last a season.
