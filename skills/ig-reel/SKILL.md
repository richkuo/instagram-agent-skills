---
name: ig-reel
description: >-
  Turn one idea into a Reel the user can film today: three hooks from different
  formula families, scored; the spoken script in their voice; on-screen cards
  placed inside the safe zone; a timed beat sheet; burn-in captions as an .srt
  file; and a polished, copy-ready block. Use when the user says "make a reel",
  "write a reel about", "script this", "what do I say in this video", "give me
  a hook", "voiceover for", "talking head script", "is this hook good", or is
  about to record and has no first line.
---

# ig-reel

One idea in. One filmable Reel out: hook, script, cards, timings, captions.
Every hook is scored and every script is timed by the kit before the user sees it.

House rules: `../_igkit/RULES.md`. The short version: you draft, they post;
never invent a fact; polish last; log what ships.

## Tools

Run from this skill's base directory. `ig` below means
`python3 ../_igkit/ig.py`.

```bash
ig hooks list                          # the 34 formulas, grouped by family
ig hooks list --family proof           # one family
ig hooks score hooks.txt               # rank candidate hooks, one per line
ig hooks score --text "line one" --text "line two"
ig beats script.txt --target 30        # timed beat sheet + lint
ig beats script.txt --srt reel.srt     # also write burn-in captions
ig polish clean script.txt             # strip slop and typographic tells
ig polish score script.txt --voice     # check it still sounds like them
ig log add --format reel --formula receipt --hook "..." --pillar proof
```

Add `--json` to any of them to read the result as data.

## Before you write

1. Read `voice.md` in the workspace (`ig doctor` prints the path). If it is
   empty, ask for three things the user has said on camera before
   drafting. They have to say this script out loud; a line in someone else's
   voice is a retake.
2. Read `trends.json` if it exists. It is the user's own evidence about which
   formulas are over-performing in their niche this month. It outranks the
   library order.
3. Read the last two weeks of `ig log list`. Do not reuse a formula or angle
   they posted in the last 14 days unless they ask.
4. Get the one true specific. A Reel needs one thing that happened, to whom,
   and what it cost or returned. If the idea is thin, ask one batched
   question for exactly that. Do not write around the gap; put
   `{{the number}}` where it belongs and say so.

## The shape

```
0.0 - 3.0s   HOOK      Spoken line and on-screen card, written separately.
                       The first frame moves: a hand, a cut, a reveal. Not a
                       face waiting to talk.
3 - 8s       STAKE     Why the person watching should care. One line.
8s - end-6s  BODY      One idea per beat. A new frame every beat.
last 6s      PAYOFF    Deliver exactly what the hook promised.
last line    ASK       One: comment a keyword, save, send, or follow.
             LOOP      The last line echoes a word from the hook, so the
                       replay starts mid-thought.
```

Length follows the idea. Most teaching and story Reels land between 15 and 45
seconds (`reel.working_range_seconds` in the platform file). Longer is fine
when every beat earns its place; `ig beats` shows you which ones do not.

## The method

### 1. Three hooks from three families

Open `ig hooks list`. Pick three formulas from **different families** that fit
the idea honestly: for example a `confession`, a `contrarian` and a `proof`
hook. Three rewrites of the same shape give the user only one real option.

For each, write:

- the **spoken line**, as the user would say it, contractions and all
- the **on-screen card**, six words or fewer, readable at arm's length

Do not force a formula. If the idea has no number, `cold-number` is wrong for
it, however well it scores in trends.

### 2. Score them

Put the three spoken lines in a file and run `ig hooks score`. Show the user
the full panel with every hook on it.

The panel has six checks: **frontload** (are the first five words carrying
meaning), **specificity** (numbers, names, dates, things a viewer can
picture), **tension** (a cost, a contradiction, a negation or a question),
**brevity** (seconds to say it), **address** (talks to "you" or as "I"),
and **plainness** (reading grade and jargon). Greetings, preambles, "stop
scrolling" and similar openers cap the score whatever else is right.

How to read it, honestly:

- **Under 50:** do not film it. The problem is in the idea or the angle, and
  new wording will not fix it. Go back to step 4 of "Before you write".
- **50 to 75:** workable. Fix the weakest check the panel names and rescore.
- **75 and up:** worth filming.

The panel is good at catching weak hooks. It cannot tell you which of two
strong hooks will travel; delivery, the first frame and who Instagram shows it
to decide that. When two hooks are within 10 points, pick the one the user
can say most naturally, and say that is why.

### 3. Write the script

On the winning hook. One beat per line. Put the visual for each beat in
square brackets on the same line; the kit treats a bracket as a frame change
and does not count it as speech:

```
[hands slide the invoice across the desk] I charged $40 for a logo in 2022.
[cut to client email] The client asked for a refund the same day.
```

Plain spoken language. Short lines. Use numbers in place of adjectives. If a line would
need rehearsing, it is a written line; rewrite it.

### 4. Time it

```bash
ig beats script.txt --target 30 --srt reel.srt
```

Fix every FAIL and decide every WARN out loud:

| check | what it catches |
| --- | --- |
| hook length | the hook takes over 3s to say (fails past 4.5s) |
| static frames | one frame held past 4s, or 6s with a marked visual |
| abstract run | three beats in a row with nothing concrete in them |
| one ask | zero asks, or more than one |
| loop | the ending shares no word with the hook |
| length | over the target by 10% (warn) or 20% (fail), or over the platform cap |
| placeholders | a `{{...}}` still in the script |

Pace comes from `voice.json` if the user has measured it (`ig voice learn`),
otherwise 165 words per minute. If they speak fast, pass `--wpm`.

The `.srt` file is burn-in captions split into four-word cards, timed to the
script. Most viewers start muted. Most editing apps import `.srt` directly.

### 5. Place the on-screen text

Write the cards as their own list with timecodes from the beat sheet. Read
the reel safe zone from the platform file (`reel.safe_zone`): on a 1080x1920
frame the interface covers the top, the bottom caption strip and the right
action rail. Every card sits inside that box. The hook card is on screen from
frame one.

### 6. Polish

```bash
ig polish clean script.txt
ig polish score script.txt --voice
```

Rewrite anything `find_tells` flags by hand. Scripts are spoken, so one stock
phrase sounds worse here than in a caption.

### 7. Suggest a trial when it is an experiment

If the user is trying a formula or topic they have never posted, suggest
posting it as a **trial reel** (shown to non-followers first; see
`distribution.trial_reels` in the platform file). It tests the hook on
strangers without spending the follower audience on a guess.

## Quality bar

- One idea per Reel. Two ideas is two Reels; say so and offer the second.
- The hook names something concrete inside the first five words.
- Every beat changes what is on screen.
- The ask is one action, said out loud and shown on screen.
- Nothing in the script is a fact the user did not give you.
- The user could read it aloud once and sound like themselves.

## Output

The script in a fenced block, the card list with timecodes, then the receipt:

```
HOOKS (scored)
   75.0 STRONG  receipt     "A $40 logo cost me a $4,000 client."
                card: $40 LOGO. $4K CLIENT.
   66.2 OK      myth        "Everyone says start cheap. Here's what it cost."
   55.4 OK      retraction  "I used to tell students to charge per logo. I was wrong."

REEL READY
hook:       receipt, 75 STRONG, 3.8s at their 172 wpm
length:     27.6s across 9 beats (pace from voice.json)
cards:      6, all inside the reel safe zone
captions:   reel.srt, 31 cards
checks:     REVIEW. Hook runs 0.8s past 3s; kept because the number
            lands in the first four words. Loop echoes "logo".
polish:     2 phrases replaced, voice match 84
trial:      suggested. First time on this topic.

Say "log it" and I'll record it, or tell me what to change.
```

(Example data. Never present figures like these as the user's own.)

## The gate

This skill writes a script. It never posts, uploads or schedules. When the
user approves, log it so ig-audit and ig-plan can learn from it later:

```bash
ig log add --format reel --pillar proof --formula receipt \
  --hook "A $40 logo cost me a client worth four grand." --topic pricing
```

## Hand-offs

- **ig-caption** for the caption. A Reel carries its own hook, so the caption's
  job is the ask, context and search words.
- **ig-trends** when the user has no idea which formulas work in their niche.
- **ig-repurpose** when the idea came from a long video they already made;
  use their real footage in place of a re-record.
- **ig-polish** for anything you are unsure still sounds like them.
