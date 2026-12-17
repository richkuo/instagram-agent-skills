---
name: ig-repurpose
description: >-
  Turn one long source (a podcast, YouTube video, livestream, webinar, client
  call, newsletter, blog post or talk) into a week of Instagram reels,
  carousels and story frames that each stand on their own, with timestamps so
  the user can cut their own footage. Use when the user says "repurpose this",
  "turn this into reels", "cut this podcast up", "clip this video", "I have a
  transcript", "make content from my newsletter", pastes a long text, or
  shares an .srt or .vtt file.
---

# ig-repurpose

A good hour of talk holds four to eight posts. Most people pull one out and
throw the rest away; this skill mines the whole thing and keeps the clip times.

## Tools

Run from this skill's base directory. `ig` below means `python3 ../_igkit/ig.py`.

```bash
ig repurpose extract episode.srt              # timed: every candidate gets a clip range
ig repurpose extract episode.vtt --top 15
ig repurpose extract newsletter.md --min-words 5
pbpaste | ig repurpose extract - --json
```

The extractor reads `.srt`, `.vtt` (auto-captions included: rolling repeats are
merged and caption tags are stripped) and plain text. It removes speech filler
(um, uh, you know, repeated words) from the text it shows, but timestamps
always refer to the original recording.

## Before you start

1. Read the workspace (see `../_igkit/RULES.md`), especially `voice.md` for off
   limits topics and names, and `log.jsonl` so you do not re-cut an angle
   posted last month.
2. **Get the full transcript.** A summary is too thin to cut from. If the user gives a YouTube link and
   this session has a transcript tool, use it. Otherwise ask for the caption
   file (YouTube Studio, Riverside, Descript, Zoom and most editors export
   `.srt` or `.vtt`) or a paste.
3. **Ask whose footage it is.** If the user owns the recording, the strongest
   reel is usually the real clip, with the real reaction in it. A re-record
   is usually weaker.
   If it is someone else's show, the user may only quote and respond in their
   own video, and you say so.

## Extract whole sentences

A summary of a video does not work as a post. The extractor looks for
sentences that could open a post with no context at all:

| kind | what it is | usually becomes |
| --- | --- | --- |
| **claim** | a sentence someone could argue with: absolutes, "most X", "the truth is", "is dead" | reel |
| **number** | a sentence with figures, money, durations or percentages | reel, or a carousel when it carries three or more figures |
| **story** | first person, past tense, with a time or a person in it | reel |
| **mechanism** | "the way it works", "because", "here's why", steps | carousel |
| **mistake** | wrong, failed, lost, cost me, should have | reel |
| **line** | short and quotable, often two short sentences glued together | story frame, or a reel's on-screen card |

Each candidate is scored 0 to 100 for how well it stands alone: concrete
markers raise it; opening on "and", "so", "this", "that", "it" or "they" drops
it, because it leans on the sentence before; "as I said", "in this episode" and
similar back-references drop it further. Near-duplicates are merged, keeping
the stronger wording. Stories and mechanisms carry the next one or two
sentences as context, and their clip range covers both.

**Read the counts first.** Report them to the user before writing anything:
how many of each kind, and how many scored 55 or more. When fewer than four
stand on their own, the tool warns that the source is thin. Believe it. Posts
squeezed from a thin source come out thin. Ask for the story or the number
behind it.

## Then build the set

1. **Pick four to six candidates**, at most one per idea. Prefer a spread of
   kinds: a mistake, a claim, a number, a mechanism. Five claims in a row read
   like a content mill.
2. **Choose the format per candidate.** The tool suggests one. Override it when
   the idea disagrees: a mechanism with motion (a screen recording, a physical
   process) can be a reel.
3. **Rewrite every opener to stand alone.** The viewer has not seen the source
   and never will. Never "as I said on the podcast", never "part 2". A
   candidate the tool flagged as leaning on context gets its missing noun
   restored. Do not add a reference to the episode.
4. **Assign a different hook formula to each.** When the hooks module is
   present, the extractor shows each candidate's classified formula and hook
   score; treat it as a starting point for `ig-reel`, which writes the
   final hook.
5. **Order the week**: the strongest claim or mistake first, the story
   midweek, the mechanism carousel last, when people who liked the earlier
   posts are primed for the how.

## Using the user's own footage

For every reel candidate with a timestamp, give the clip range and say where to
cut:

- **Start on the sentence.** Cut the breath before it. If the best line is
  mid-answer, cut into the answer and let on-screen text carry the missing
  question.
- **End on the payoff**, then one beat of the real reaction if there is one: a
  laugh, a pause, a "yeah".
- **Reframe to 9:16** around the speaker's face; add burned-in captions,
  because most people start reels muted.
- **One clip per reel.** Splicing three moments into one reel is a summary
  again.

## Output

Example data:

```
SOURCE  8,940 words  ·  612 sentences  ·  timed
FOUND   9 claims, 14 numbers, 4 stories, 6 mechanisms, 3 mistakes, 11 lines
STRONG  11 stand on their own (score 55+)

 1.  91  MISTAKE   -> reel      [14:02-14:31]  hook 74 receipt
      "We spent $22,000 on ads before anyone had bought the thing once."
 2.  86  NUMBER    -> carousel  [31:40-32:15]  hook 61
      "Out of 400 cold emails, 11 replied, 3 booked, 1 signed."
 3.  78  CLAIM     -> reel      [06:12-06:20]  hook 69 minority
      "Most agencies should fire their smallest client this week."

THE SET
TUE  REEL      mistake  clip 14:02-14:31, end on the laugh at 14:33
WED  CAROUSEL  number   400 > 11 > 3 > 1, one figure per slide
FRI  REEL      claim    re-record: the clip has crosstalk
SUN  STORY     line     "Cheap clients cost the most." as a single frame

Say "write Tuesday" and I will draft it.
```

## Rules

- **Never invent what the source did not say.** A post built from the source
  carries only facts in the source or from the user. Missing a number? Write
  `{{number}}` and ask.
- **Attribute other people.** A guest's line, quoted in a reel, is credited to
  the guest on screen or in the caption. Never present their story as the
  user's own.
- **Draft one at a time.** Do not dump five finished scripts. They come out
  sounding the same and the user shoots none of them. List the set, then write
  each on request.

## The gate and the hand-offs

Nothing is posted or uploaded. Show the counts and the set, take edits, then:

- each reel to `ig-reel` with the candidate, its clip range and a formula,
- each carousel to `ig-carousel`,
- line candidates to `ig-stories`,
- the agreed set to `ig-plan` as this week's angles (`--angles`),
- every caption to `ig-caption`.

When the user approves a piece, log it with `ig log add` and put the source in
`--topic`, so the next repurpose of the same source can skip what was used.
