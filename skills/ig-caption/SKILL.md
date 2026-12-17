---
name: ig-caption
description: >-
  Write an Instagram caption that survives the "... more" cut, carries one ask,
  and contains the phrases people search for, then lint it against the feed
  preview before it ships. Also writes and checks alt text. Use when the user
  says "write the caption", "caption this", "what do I put under this reel",
  "description for this post", "hashtags for this", "alt text", or has a reel,
  carousel or photo ready and needs the words that go with it.
---

# ig-caption

A caption is read in two places: the feed, where a stranger sees about two
lines, and search, where Instagram reads every word. This skill writes for both
and then shows the user exactly what the feed will show.

## Tools

Run from this skill's base directory. `ig` below means
`python3 ../_igkit/ig.py`.

```bash
ig caption lint caption.txt --format reel --keywords "wedding photography pricing,photography packages"
ig caption lint caption.txt --format carousel --job hook
ig caption alt --has-text --text "Slide one: headline reads \"Stop pricing by the hour\" over a bride on a cliff"
ig polish clean caption.txt --report -o caption.txt
```

`lint` prints the feed preview in a box first, then every check as PASS, WARN
or FAIL, then a verdict. It exits 1 on any FAIL. `--json` for chaining.

The platform numbers it enforces (visible characters, hashtag cap, caption
limit, mention cap) live in `../_igkit/data/platform.json` with the date they
were last checked. If Instagram changes one, edit that file. This skill reads the new value
from it.

## Before you write

Per `../_igkit/RULES.md`, read the workspace:

- `voice.md`: their keyword CTA, what it sends, their link, emoji habit,
  casing. A caption in Title Case from someone who writes in lowercase is a
  rewrite.
- `plan.json`: if this caption is for a planned slot, the pillar and the
  angle are already chosen.
- `log.jsonl`: the hook and formula of the post this caption sits under.
- `trends.json`: search phrases and formats working in their niche.

Then get three things, in one batched question if any are missing:

1. **The post itself.** The reel script or transcript, the carousel copy, or a
   description of the photo. A caption written blind repeats the video.
2. **The one action they want.** Comment a keyword, save, send to someone,
   follow, tap the link in bio. One.
3. **Two or three search phrases.** What would a person type into Instagram
   search to find this? Use plain phrases with no # sign: "toddler sleep schedule",
   "small kitchen storage".

## Decide the window's job first

The visible window is the most valuable text the user owns. Decide what it is
for before writing a word, and say which you chose:

**Support** (default for reels). The video already did the hooking in its first
two seconds. A caption that tries to hook again competes with the video and
usually loses. The window carries the context that makes the ask make sense,
or the ask itself.

**Hook** (default for carousels and photos). The image cannot talk, so line one
is the hook. It is concrete and short, and it ends at a cliff the reader
wants to cross. It never stops mid-word. Run it through `ig hooks score` too.

Pass the choice as `--job support` or `--job hook`; `auto` picks by format.

## Shape

```
WINDOW    the first two lines, about 125 characters. Job decides what goes here.
          No greeting, no hashtag, no emoji as the first character.

BODY      short paragraphs, a blank line between each. This is where the
          search phrases go, inside ordinary sentences. Deliver what the
          window promised. Most strong captions finish under 1,000 characters.

ASK       one action, said plainly, with a reason to do it.

TAGS      up to the cap in platform.json, at the very end, specific to the
          topic. Zero is a fine number.
```

### The ask

One. Two asks split the reader and they do neither. The linter counts asks
across the whole caption and fails three or more.

If the ask is a keyword comment (for a DM automation or a manual send), the
keyword is one short word, no spaces, no emoji, said out loud in the video as
well. Automations match text exactly; "price guide" with a space gets typed
four different ways and half of them miss.

Asks ranked by what they tell Instagram, highest first: a **send** (someone
put their name on it by sharing it to a friend), a **save**, a substantive
**comment**, a **follow**. Pick the one that fits the post, even when another
sounds bigger. A how-to earns saves. An opinion earns comments. A thing that
describes someone's partner perfectly earns sends.

### Hashtags and search

Hashtags now work as labels and do little for reach. The per-post cap is in
`platform.json` (5 as of the last review). Use a few specific ones or none.
Generic tags (`#fyp`, `#viral`, `#explorepage`, `#instagood`) describe nothing
and the linter warns on them.

Search reads the caption text. The phrase they want to be found for belongs in
a sentence a person would say. Write "I teach toddler sleep schedules to
parents who are done googling at 3am" in place of `#toddlersleepschedule`. The linter checks each
`--keywords` phrase appears as words, and tells you when one only appears as a
hashtag.

### Links

Captions are not clickable. A URL in a caption is dead text. Put it in the bio,
a story link sticker, or the DM the keyword triggers, and say where in the
caption.

### Alt text

For carousels and photos, write alt text for at least the cover. It is read by
screen readers and helps Instagram understand the image. Say who, doing what,
where, and quote any words on the image. Do not start with "image of"; the
screen reader already says that. `ig caption alt` checks it.

## The loop

1. Say which job the window has and why.
2. Draft the caption in the user's voice.
3. `ig polish clean caption.txt --report -o caption.txt`, then rewrite any
   tells by hand. Captions are short; one stock phrase is loud.
4. `ig caption lint caption.txt --format ... --keywords "..."`. Fix every FAIL.
   For each WARN, fix it or say out loud why it stays.
5. Show the preview box, the caption in a copy-ready block, the alt text, and
   the receipt.

## Quality bar

- The window makes sense with nothing after it.
- A number, a name or a moment appears in the first two lines of a hook
  caption. If the user has not given one, leave `{{the number}}` and ask. The
  linter fails any placeholder, so it cannot ship by mistake.
- Every search phrase appears once, naturally. Stuffing reads as spam to
  people and to search.
- Nothing in the caption repeats the video word for word.

## Example receipt (example data)

```
  WHAT THE FEED SHOWS  (312 characters behind the tap)
  +--------------------------------------------------------+
  | Wedding photographers: I dropped hourly pricing in     |
  | June and booked 4 weddings that month.                 |
  +----------------------------------------------- ... more+

CAPTION READY
job:        hook (carousel cover is a photo, so line one hooks)
window:     finishes inside the cut, 2 concrete markers
ask:        one, comment PACKAGE (keyword also said on slide 9)
search:     "wedding photography pricing" L3, "photography packages" L5
tags:       2, both specific
alt text:   cover, 118 characters, quotes the headline
polish:     84 PASS
lint:       READY

Reply "yes" to log it, or tell me what to change.
```

## Approval gate

Nothing is posted by this skill. The user pastes the caption. On "yes", record
it so the audit can connect the caption to its numbers later:

```bash
ig log add --format carousel --pillar teach --hook "Wedding photographers: I dropped hourly pricing in June" --topic "pricing"
```

If the post was already logged by ig-reel or ig-carousel, skip this; do not log
it twice.

## Hand-offs

- The post has no hook yet: ig-reel or ig-carousel first.
- The keyword ask needs the DM it promises: ig-dm writes the delivery message.
- Before showing anything: ig-polish.
