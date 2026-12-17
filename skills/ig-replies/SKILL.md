---
name: ig-replies
description: >-
  Work the comment section under the user's own Instagram post or reel: sort
  every comment by what it is worth, spot buyers and repeated questions, decide
  which deserve a video reply, then draft and lint the replies. Use when the
  user pastes comments, says "reply to my comments", "help with my comment
  section", "someone left a nasty comment", "how do I answer this", "people keep
  asking the same thing", or a post with a comment-to-DM keyword just went up.
---

# ig-replies

A comment section is a queue with very uneven value: one buyer, three real
questions and forty fire emoji. This skill sorts the queue first, then writes
only the replies that are worth writing.

## Tools

Run from this skill's base directory. `ig` below means `python3 ../_igkit/ig.py`.

```bash
ig replies triage comments.txt --keyword GUIDE --offer "brand photography"   # sort and plan
ig replies triage comments.txt --post caption.txt                            # also spot questions the post already answers
ig replies lint drafts.txt                                                   # check replies before posting
ig dm lint delivery.txt --kind keyword                                       # the DM a keyword comment triggers
```

`triage` takes comments in nearly any shape: `@handle: text`, Instagram's own
copy-paste (handle, timestamp, text, "Reply", "12 likes" on separate lines), or
a CSV with `handle,text,likes,time`. Every comment comes back with a bucket and
the reason it landed there, so a wrong call is easy to see and overrule. Add
`--json` to chain it.

`lint` takes pairs: a line starting with `>` holding their comment, then your
reply under it, a blank line between pairs. It exits 1 if anything FAILs.

The rules live in `../_igkit/data/reply_rules.json`. If the user's niche has
its own buying phrases ("do you ship to", "is this available in"), add them to
the LEAD list in a workspace override.

## Before you write

1. Read `voice.md` in the workspace (`ig doctor` prints the path). Replies are
   the most conversational thing the user writes; they must sound like the user on
   a good day.
2. Ask for three things if they were not given: the keyword the post asked for
   (if any), what the user sells, and the post's caption or script. The first
   two sharpen the triage; the third lets the tool flag questions the post
   already answered, which still get an answer but a shorter one.
3. Ask how old the post is. The first hour is when replies do the most work.

## The buckets, in the order you work them

| bucket | what it is | what it gets |
| --- | --- | --- |
| KEYWORD | they typed the word the post asked for | the promised thing by DM, plus a few words in public so the thread shows it works |
| LEAD | describes the problem the user solves, or asks price, availability, how to work together | a real public answer, then one soft door |
| QUESTION | a genuine question | the answer, in the reply; repeated or heavily liked ones also get a video reply |
| PUSHBACK | disagrees, adds an exception | concede the true part, hold the line once |
| ADDS_VALUE | a datum, an experience, an extension | a reply that builds on it; these make the thread worth reading |
| TAG_A_FRIEND | tags someone | a like; a reply, if any, speaks to the tagged person |
| PRAISE | emoji, "so good", "saved" | a like; at most a few specific words |
| HOSTILE | insults, bad faith | nothing; hide or restrict if abusive |
| SPAM | promo bots, links, "DM @x to promote" | delete or hide |

Work down the table and stop when the value runs out. Nobody needs forty
"thank you so much" replies, and a wall of them makes the user look like a bot.

## How to answer each kind

**Keyword comments.** These people raised a hand. Send what was promised,
first, in message one, with no questions in front of it (`ig dm lint --kind
keyword` fails any gate). Then a short public reply, varied each time, so later
readers can see the keyword works. If the user runs keyword auto-replies
through Instagram's own tools or a Meta-approved partner, say so and let it
run. Never DM people who did not comment.

**Leads.** Answer the question in public, completely. A public answer to
"how much?" ("Most brand sessions land between {{range}}, depending on
locations") does more selling than a DM, because every other reader with the
same question gets it too. End with one door: "Happy to send the full list if
useful." Never a discount code, a course plug or "link in bio" in a public
reply; `lint` fails those.

**Questions.** Answer in the reply. "DM me" instead of an answer fails the
lint: the next fifty readers have the same question and are left with nothing.
When `triage` marks a question VIDEO REPLY (two or more people asked it, or it
has collected likes), it also deserves a Reel reply. Instagram shows the
original comment on the new video as a sticker, so the context travels with
it, and the hook is written already: it is their question. Hand it to `ig-reel` with the
question as the first line.

**Pushback.** Separate critics from trolls before writing. A critic disagrees
with the idea and can be wrong in a useful way. Reply once: name the part they
are right about in their own words, then state where you still land and why,
with a reason or a number. Never "actually", never "did you even watch it",
never a second reply in the same thread. `lint` fails defensive phrasing on a
pushback comment.

**Hostile.** Silence. A reply is engagement and engagement is distribution, so
answering an insult hands it reach. Use the tools Instagram provides: hide the
comment, restrict the account (their comments become visible only to them),
add words to the hidden-words filter, or block. Using them is normal moderation. If a hostile comment contains a real criticism under the insult, the
user may answer the criticism in a separate video without naming the person.

**Adds value.** Treat these as co-authors. Build on what they said with one new
detail.

**Praise and tags.** A like is a complete answer. If the user wants to reply,
use a detail from the comment ("saving it for your spring shoots is the right
call") and make every one different; `lint` flags copy-paste replies.

## Reply length

`triage` prints a word range per bucket. The rule underneath it: match their
effort. A four-word comment gets a short reply. Give a thoughtful paragraph a
full reply. A 60-word answer to "so good" reads as a pitch whether or not it is.

## The first hour

If the post is fresh, clear KEYWORD, LEAD and QUESTION before anything else.
Early replies keep the conversation moving while Instagram is still deciding
how far to push the post. When the comments carry timestamps, `triage` counts
how many worth answering are under an hour old.

## Quality bar

- Every reply answers what was asked, in public, before any mention of DMs.
- No pitch, no link, no code in a public reply.
- One exclamation mark at most per reply.
- No two replies identical.
- Nothing invented: if the honest answer needs a fact the user has not given,
  write `{{price range}}` and say so. `lint` fails placeholders.
- Every reply runs through `ig polish clean` and `ig polish score` before the
  user sees it.

## Output

```
REPLY TRIAGE  ·  13 comments      (example data)
2 KEYWORD  2 LEAD  2 QUESTION  1 PUSHBACK  1 ADDS_VALUE  1 TAG_A_FRIEND  2 PRAISE  1 HOSTILE  1 SPAM

1. KEYWORD (2)  reply: 3-10 words
   @maya.lens  GUIDE                     why: contains the keyword "GUIDE"
2. LEAD (2)  reply: 20-60 words
   @jordan.k   How much do you charge for a brand shoot?  [14 likes, VIDEO REPLY]
...
ANSWER WITH A VIDEO REPLY
  "what camera do you use for this?"  (2 people asked)
FIRST HOUR  3 worth answering are under an hour old. Answer those first.
SKIP  2 spam or hostile. No reply.
```

Then the drafted replies, grouped by bucket, each under the comment it answers,
followed by the lint verdict:

```
REPLIES  (lint: READY)

LEAD  @jordan.k  "How much do you charge for a brand shoot?"
  Most of my brand sessions land between {{range}}, depending on locations and
  how many looks. Happy to send the full breakdown if it helps.

QUESTION  @tess_r + @ollie.p  "what camera..."   -> also a video reply, see ig-reel
  ...
```

## Gate

Nothing is posted, liked, hidden or sent by this skill. The user pastes each
reply themselves. When they approve, offer to log the video-reply ideas with
`ig log add --status idea --format reel --hook "<their question>"`.

## Hand-offs

- Video-reply questions go to `ig-reel`.
- Keyword deliveries and follow-ups with leads go to `ig-dm`.
- Regulars (three or more comments, flagged by `triage`) are warm DM
  candidates for `ig-dm`.
- A pattern of the same objection across posts goes to `ig-plan` as an
  opinion slot.
- Every reply passes through `ig-polish` before it is shown.
