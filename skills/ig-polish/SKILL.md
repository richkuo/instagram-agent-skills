---
name: ig-polish
description: >-
  Make any Instagram draft sound like the user: strip
  invisible characters and stray typography, swap stock phrases for plain words,
  flag template sentence shapes for a hand rewrite, and score the result against
  the user's own measured voice. Use before showing the user any caption,
  script, comment, reply, DM or slide copy, and whenever they say "humanize
  this", "de-slop", "does this sound like AI", "this sounds like ChatGPT",
  "make it sound like me", "remove the em dashes", or "learn my voice".
---

# ig-polish

The last step before any text reaches the user. Every other skill in the pack
calls it. Two jobs: make the draft plain, and make it theirs.

The tool does the plain part. The second part needs the user's real writing,
measured once and reused for every later draft.

## Tools

Run from this skill's base directory. `ig` below means
`python3 ../_igkit/ig.py`.

```bash
ig polish clean draft.txt --report -o clean.txt   # mechanical fixes, every change listed
ig polish tells clean.txt                          # shapes to rewrite by hand, with line numbers
ig polish score clean.txt --voice                  # six checks plus VOICE MATCH
ig polish score draft.txt --compare clean.txt      # before and after, with the delta
ig voice learn samples.txt --save --wpm 170        # measure the user's voice once
ig voice show                                      # what was measured
```

Every command takes a file, `-` for stdin, or `--text "..."`, and `--json` for
chaining. `ig polish score` exits 1 when the verdict is FLAGGED.

## Before you write

Read the workspace (`ig doctor` prints the path):

- `voice.md`: the never-say list and the phrases they use. `ig polish
  score --voice` reads both straight out of the file, so a filled-in voice.md
  makes the score stricter without any extra step.
- `voice.json`: the measured fingerprint. If it is missing and the user has
  given you any of their own writing in this conversation, offer to build it.

## Learning the voice (do this once)

Ask for three to five things the user wrote or said: captions they
were proud of, reel transcripts, a long voice-memo typed out. Leave out posts
a ghostwriter wrote. Put them in one file separated by a line with `---`, then:

```bash
ig voice learn samples.txt --save --wpm 170
```

It measures sentence length and spread, contraction rate, emoji habit, how
often sentences start lowercase, exclamation and question habits, first and
second person rates, em dash use, reading grade, distinctive words and pet
phrases. Under 150 words of samples it says the fingerprint is shaky. Believe
it and ask for more.

Two things this changes downstream:

1. **The score stops rewarding generic "good writing".** A user who writes in
   short lowercase bursts gets drafts held to short lowercase bursts. VOICE
   MATCH names the dimension that drifted furthest, so the fix is specific:
   "sentences average 19 words, yours average 7".
2. **Em dashes become theirs to keep.** If the samples use em dashes
   regularly, the typography check stops penalising them. Pass
   `--keep-dashes` to `clean` for that user.

## The method

### 1. Clean (the tool)

`ig polish clean` does only what never needs judgement:

- **Invisible characters.** Zero-width spaces, joiners outside emoji, BOMs,
  bidi marks, soft hyphens, odd-width spaces. They ride along on copy-paste and
  can break keyword automations that match text exactly.
- **Typography.** Curly quotes to straight, the ellipsis character to three
  dots, en dashes and bullets to hyphens. Em dashes are handled by position: a
  pair around an aside becomes a pair of commas, a dash before a new clause
  that starts with a pronoun becomes a full stop, anything else becomes a
  comma. Then it repairs the double punctuation that leaves.
- **Stock phrases.** About 200 entries in `data/lexicon.json`, grouped as
  register, filler, hype, creator-speak, bait and closers. Each has a plain
  replacement or is deleted. Capitalisation is kept. When a deletion empties
  the start of a sentence it also drops the orphaned "and" or "so" and
  recapitalises.

It never touches URLs, @handles, #hashtags, `code`, or `{{placeholders}}`.

Read the `--report`. If a replacement changed the meaning ("harness" in a post
about climbing gear, say), put the word back and tell the user they
can remove that entry from their copy of the lexicon (see Editing below).

### 2. Tells (you)

`ig polish tells` flags sentence shapes a regex must not rewrite:

| tell | what it looks like | direction |
| --- | --- | --- |
| negation pivot | "It's not about X, it's about Y" | say Y on its own |
| tricolon | three balanced items, every time | two, or four with one odd specific |
| one-word question | "The result?" then the reveal | state it in the sentence that needed it |
| here's the thing | announcing the point | delete the announcement |
| staged reveal colon | "The secret:" | fold into a sentence |
| emoji bullets | three or more lines opening on emoji | hyphens, numbers, or sentences |
| all-caps run | three shouted words in a row | one, at most |
| hashtag wall | six or more tags in a block | the cap, all specific |
| engagement bait | "tag someone who", "double tap if" | one ask that gives something back |
| hedge stack | "might possibly", "could perhaps" | commit, or name the exception |
| summary closer | "at the end of the day" | end on the last concrete thing |
| rhetorical stack | three questions in a row | keep the one the reader would ask |
| video preamble | "in this video I'm going to" | start at the sentence after it |
| imagine opener | "Imagine if..." | open on what really happened |

Rewrite each flagged line yourself, keeping the meaning and the user's voice.
One tell in a long caption is acceptable. Three tells in a 40-word comment
make it read as a template.

### 3. Score (the tool, then you)

| check | measures | low means |
| --- | --- | --- |
| RHYTHM | variation in sentence length | every sentence the same size |
| SPECIFICITY | numbers, names, dates, handles per 100 words | nothing a reader can picture or check |
| STOCK PHRASES | lexicon hits per 100 words | template vocabulary |
| TYPOGRAPHY | invisibles, em dashes, curly quotes | characters keyboards do not type |
| STRUCTURE | count of tells | template shapes |
| CONVERSATIONAL | contractions, I and you | reads like a report |
| VOICE MATCH | distance from voice.json, never-say words, pet phrases | does not sound like them |

Overall is 60% the mean and 40% the weakest check, because one bad signal is
enough to give a draft away. PASS needs 72+ overall and no check under 55.
Any `{{placeholder}}` left in the text forces FLAGGED, so an unfilled fact can
never be shown as finished.

Two rounds is normal. If a draft is still FLAGGED after three, the draft itself
is the problem. Write a new one from a real detail.

## Quality bar

- Show the cleaned text **and** the score. Never the score alone.
- Specificity is the check polish cannot fix. If it is low, ask the user for a
  number, a name or a moment. Do not invent one.
- Do not chase 100. Stop at PASS when the draft sounds like the user. More
  points past that do not make the post better.

## Say this honestly

These checks are local heuristics about plain writing and about matching one
person's measured habits. They run on the user's machine and call nothing.
They are not an AI detector, they do not predict any detector's verdict, and
nothing here makes text "undetectable". The goal is a post the user would have
written on a good day.

## Editing the lexicon

Copy `../_igkit/data/lexicon.json` to `<workspace>/overrides/lexicon.json` and
edit the copy. Delete an entry the user really says; add a phrase they are sick
of seeing. Every tool picks the override up automatically.

## Example receipt (example data)

```
POLISH  ·  caption for Thursday's carousel

  clean      9 changes: 2 em dashes, 4 curly quotes, "game-changer",
             "it's important to note that", "follow for more"
  rewrote    L2 negation pivot, L5 one-word question
  score      41.8 FLAGGED  ->  FLAGGED until the placeholder is filled
             (83.4 PASS with it filled, +41.6)
  voice      88 (furthest on avg sentence length: 11 vs your 8)
  left       {{monthly bookings before}} still needs your number

Reply with the number and I will drop it in, or tell me what to change.
```

## Hand-offs

Called by every writing skill: ig-reel, ig-caption, ig-carousel, ig-stories,
ig-comment, ig-replies, ig-dm, ig-profile, ig-repurpose. Nothing is posted by
this skill. It only edits text the user will post themselves.
