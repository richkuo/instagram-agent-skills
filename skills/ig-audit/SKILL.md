---
name: ig-audit
description: >-
  Post-mortem on what the user already posted on Instagram. Ranks every post
  against the account's own baseline instead of raw views, says per post whether it
  failed at the hook, the payoff or the profile, and finds which formulas,
  content types, formats and lengths separate the winners from the rest, with
  sample sizes and effect sizes attached. Use when the user pastes or uploads
  Insights, a CSV export or screenshots and asks "what's working", "why did
  this flop", "read my analytics", "audit my content", "what should I make more
  of", "my views dropped", or before planning a new month.
---

# ig-audit

Every rule in every Instagram guide, this pack included, is a prior. The
user's own last 20 to 60 posts are the evidence, and this skill reads them.

## Tools

Run from this skill's base directory. `ig` below means `python3 ../_igkit/ig.py`.

```bash
ig audit insights.csv                 # any Insights / Meta Business Suite / scheduler export
ig audit insights.csv --save          # also writes audit.json, which ig plan reads
ig audit --log                        # use the metrics recorded in log.jsonl instead
ig audit insights.csv --min-n 12 --json
ig log update <id> --metric views=8400 --metric sends=61 --metric hold_3s_pct=58
```

The CSV reader maps a wide range of header spellings (Plays, Views, Accounts
reached, Shares, Sends, Saved, Duration, Publish time, Description, Post type
and so on), and reads numbers like `1.2K`, `12.5%` and `0:42`. It ignores columns
it does not recognise and never guesses at them.

## Before you start

1. Read the workspace (see `../_igkit/RULES.md`): `voice.md` for what the user
   sells, `log.jsonl` for which hook formula and content type each post used.
   If the export lacks those columns, the log fills them in; without either,
   the audit classifies hooks from the caption's first line where it can.
2. Get the data. In order of usefulness:
   - **A CSV export** of the last 60 to 90 days, per post. Best.
   - **Screenshots of Insights**, which you transcribe into a CSV with the
     columns `id, date, hook, format, views, reach, sends, saves, follows,
     hold_3s_pct, length_s`. Tell the user which posts you transcribed.
   - **The retention graph** of their two best and two worst reels. Read the
     percentage still watching at 3 seconds off each; it becomes `hold_3s_pct`.
     For a hook question, this one number tells you more than every other
     column combined.
3. Ask how many followers the account has and whether anything unusual
   happened in the window (a collab, a paid boost, a viral repost by someone
   else). Exclude or label boosted posts, because they are paid reach and
   tell you nothing about organic reach.

## What the tool measures, and why

| measure | how | what it answers |
| --- | --- | --- |
| **multiple** | views / median of the previous 15 posts (rolling when dates exist) | did this travel beyond a normal day for this account, at the time it was posted |
| **sends per 1k reach** | shares / reach x 1000 | did viewers put their own name on it. The strongest signal a viewer gives, and a heavy factor in non-follower reach |
| **saves per 1k reach** | saves / reach x 1000 | was it useful enough to come back to |
| **follows per 1k reach** | follows / reach x 1000 | did the profile convert the attention |
| **hold at 3s** | from the retention graph | did the hook work |
| **non-follower share** | from Insights | did it leave the existing audience at all |

The rolling baseline is important: an account that grew from 2k to 20k followers in
the window would otherwise call every early post a flop and every recent post
a hit.

**The composite score** ranks posts by percentile within the account: 40%
multiple, 30% sends, 15% saves, 15% follows. Missing measures drop out and the
weights renormalise. Raw views are deliberately absent. A reel with 4k views and
80 sends did more for the account than a reel with 40k views and 6 sends.

## The diagnosis, per post

Every post gets exactly one label. Say it out loud before recommending
anything, because each label has a different fix.

| label | pattern | fix | hand to |
| --- | --- | --- | --- |
| **HOOK** | hold at 3s well under the account's median, or it never left the follower base | the first two seconds: spoken line, on-screen line, first frame | `ig-reel` |
| **PAYOFF** | watched (multiple 1x or more) but few sends and saves | the middle and the end: the promise was not delivered, or there is nothing worth sending | `ig-reel`, `ig-carousel` |
| **PROFILE** | travelled (1.5x or more) but follows per 1k reach half of normal or worse | the profile: it did not answer "is there more of this here". The content did its job | `ig-profile` |
| **WORKING** | top quarter on the composite | make the next one in this shape | `ig-plan` |
| **NORMAL** | none of the above | nothing to learn from it alone | |

The single most expensive mistake in Instagram advice is rewriting hooks on an
account whose real problem is PROFILE. When a fifth or more of posts are
PROFILE, the tool says so as a finding; lead with it.

## The group comparisons

For each of formula, content type (pillar), format, length bucket, hour of day
and weekday, the tool compares posts with a value against posts without it:

- **n** on both sides.
- **median multiple** on both sides.
- **Cliff's delta**, the probability a post in the group beats a post outside
  it minus the reverse. It ignores outliers and needs no assumptions about the
  distribution, which is what a small, spiky set of posts needs.
  0.15 is negligible, 0.33 small, 0.47 medium, above that large.
- **confidence**: "too few posts" whenever either side has fewer than three
  posts or the whole audit has fewer than `--min-n` (default 8).

Only medium or large effects with enough posts on both sides become findings.
Time of day and weekday are compared last on purpose. People often hope the
answer is there, and it almost never is.

## How to report it

1. Lead with the sample: how many posts, which dates, which baseline.
2. The top and bottom five, with the diagnosis column.
3. **What the data says**: each finding as a claim followed by its evidence, in
   the tool's words or tighter. Never drop the n or the effect size to make a
   finding sound stronger.
4. **MORE / STOP / TEST.** MORE and STOP come only from findings. TEST holds
   promising but unproven ideas: one or two posts that did well in a shape the
   user rarely uses. Those go to `ig-plan` as the week's trial reel.
5. One paragraph of judgement from you, clearly marked as yours: what you would
   do next week and why. This is where you may connect dots the tool cannot,
   such as every WORKING post containing a specific dollar figure.

If nothing separates cleanly, say exactly that. "No pattern here is worth
chasing yet; post 15 more and rerun" is a useful result.

## Example

Example data from an invented account:

```
AUDIT  ·  34 posts  ·  2026-08-03 to 2026-11-28  ·  median views 3,900
baseline: rolling median of the previous 15 posts

TOP
mult  score  diag     views   send/k  save/k  fol/k  hold3  formula    hook
6.1x     95  WORKING  24,800    21.4     9.8    3.9    71%  receipt    It cost me eleven grand to learn...
3.4x     88  WORKING  14,100    17.0    12.2    2.8    66%  cold-number 312 proposals. 9 replies...

BOTTOM
0.4x     11  HOOK      1,500     1.2     3.1    1.0    29%  ranked     My top 7 apps for...

DIAGNOSIS  WORKING:8  HOOK:9  PROFILE:7  PAYOFF:3  NORMAL:7

WHAT THE DATA SAYS
  1. the first three seconds separate your best from your worst
     hold at 3s: top third 67%, bottom third 34% (n=11 each)
  2. formula = receipt beats the rest
     median 3.8x vs 0.9x, n=6 vs 28, Cliff's d=+0.71 (large)
  3. reach is converting badly into follows
     7 of 34 posts travelled and did not convert. Fix the profile before the hooks.

MORE  formula=receipt
STOP  formula=ranked
TEST  format=carousel
```

## Rules

- **Never invent a metric.** If a column is missing, the measure is missing.
  Reach is estimated from views only when reach is absent, and the JSON marks it.
- **Separate the account's normal from a hit.** The multiple does this; do not
  undo it by quoting raw views as the headline.
- **Do not chase the clock.** Recommend a posting-time change only when the
  hour comparison is a large effect with enough posts, which is rare.
- **Boosts, collabs and reposts by bigger accounts** get named and set aside.
- **Small n is said plainly.** Six posts give a per-post diagnosis. They
  are too few for a strategy.

## The gate, and the hand-offs

This skill reads numbers the user gives it. It never logs in to Instagram, and
it never asks for a password.

When the user agrees with the conclusions, run with `--save` so `audit.json`
exists, then:

- `ig-plan` builds next week on MORE, avoids STOP, and turns TEST into a trial reel.
- `ig-profile` takes over if PROFILE dominated.
- `ig-reel` rewrites the hook pattern behind the HOOK posts.
- `ig-trends` can be filtered to the formulas that work for this account.
