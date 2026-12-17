---
name: ig-comment
description: >-
  Write comments on other people's Instagram posts and reels that make
  strangers tap through to the user's profile: one of ten comment types chosen
  by what the post is, linted for generic openers, pitching, length
  and specificity, plus a daily engagement round that rotates accounts so it
  never looks like a pod. Use when the user pastes someone's post and says
  "comment on this", "what should I say here", "engage with this", "write my
  comments for today", or wants to show up on bigger accounts in their niche.
---

# ig-comment

A good comment near the top of a reel that travels is seen by more people than
most of the user's own posts, and every one of them is one tap from the
profile. Readers skip a generic comment. The creator files it as noise, and the
creator is the one person the user most wants to reach.

This skill writes the comment. The user posts it, by hand, every time.

## Tools

Run from this skill's base directory. `ig` below means
`python3 ../_igkit/ig.py`.

```bash
ig comment types                                  # the ten types, when to use each
ig comment lint comments.txt --post post.txt      # check drafts against the post (blank line between comments)
ig comment track @handle1 @handle2                # after the user posts, record who they commented on
ig comment recent --days 7                        # who they have hit lately, and who too often
```

`lint` exits 1 on any FAIL and takes `--json`.

## Before you write

- `voice.md`: how they talk. A comment is the shortest thing they will
  publish, so the voice shows most here.
- `plan.json`: this week's engagement list, if ig-plan built one.
- `ig comment recent`: who they have already commented on this week.

**Input.** Ask the user to paste the post's caption or transcript, or a
screenshot, plus the account name. If they give a link you cannot open, ask
them to paste. Do not browse the feed for them and do not post anything. Save
the post text to a file so the lint can check the comment against it.

## The method

### 1. Read the post for what it says

Before choosing a type, answer three questions about the post:

- **What is the one claim?** Name the claim itself. The topic is too broad.
- **Where is it weakest?** The step it skipped, the case where it breaks, the
  number it implied but never gave.
- **What does the user know that this post does not?** Their experience,
  figure, field or disagreement. If the honest answer is "nothing", the right
  comment is a short one-liner or no comment.

### 2. Pick the type that fits

`ig comment types` prints all ten with a shape and an example. In short:

| type | use when |
| --- | --- |
| field-report | the user has done the thing; say what happened |
| edge-case | right most of the time; name where it breaks |
| number | a figure the user can stand behind |
| hard-question | the post skipped the step everyone gets stuck on |
| best-line | one line deserves to be louder; quote it and add one thing |
| mechanism | the post says what works and skips why |
| steelman | the user disagrees and can say why without heat |
| translation | the idea applies to the user's field in a non-obvious way |
| build | the step after the post ends |
| one-liner | nothing to add, want to be seen; funny or true, under ten words |

Field reports and numbers are the strongest, because only this person could
have written them. Use them whenever the user has the material. Never invent
the material.

### 3. Write it to the column

- **One to three sentences.** The comment column is narrow; longer comments
  collapse behind "more" and nobody taps it.
- **Start on the substance.** The linter fails comments that are only "great
  post", "love this", "so true", "needed this", an emoji, or the creator's name
  with an exclamation mark, and warns when they open with one.
- **One idea.** Two points or two questions reads as taking over the thread.
- **Do not restate the post.** Everyone reading it just watched it. The lint
  measures word overlap with `--post` and warns at 70%.
- **Never pitch.** No link, no "check out my page", no offer, no "DM me". It is
  the fastest way to be blocked by exactly the person you wanted to reach.
- **Timing.** On a reel that is going to travel, comments from the first hour
  ride along with it. If the user is choosing which posts to comment on, newer
  posts from accounts that post consistently do better than week-old posts.

### 4. Polish and lint

```bash
ig polish clean comments.txt --report -o comments.txt
ig comment lint comments.txt --post post.txt
```

Short text makes one stock phrase or em dash loud. Fix every FAIL and decide
every WARN out loud.

## Output

Give **two options of different types**, labelled, and say which you would post
and why.

```
COMMENTS  ·  on @example.studio's reel about raising prices  (example data)

[field-report]
Raised ours 30% in January and lost two clients out of 40. Both were the ones
who rescheduled every shoot.

[hard-question]
How do you tell existing clients? Same email as new ones, or do they get a
grace period?

lint: both READY.  Post the first. It has a number only you could know, and it
agrees with the post without saying "agree".
```

## Batch mode: the daily round

For a daily engagement round, ask for 5 to 10 posts pasted in one message, each
with its account name. Return one comment per post in a single block, each
labelled with the account and its type, then lint them together.

**Rotation.** Commenting on the same accounts every single day reads as a pod,
to the creators and to anyone who scrolls the comments. A healthy week mixes:

- a few **reach** accounts (bigger, the audience the user wants), where an
  early, specific comment gets seen;
- a few **peers** (similar size and field), the group most likely to engage
  back over time;
- one or two **potential buyers or partners**, commented on for weeks before
  any DM, and never pitched in the comments.

After the user posts the round, record it:

```bash
ig comment track @example.studio @another.account @third.account
```

`track` warns when an account has been hit on more than half the days of the
last week, and `ig comment recent` shows the spread. Swap those accounts out of
tomorrow's list.

## Never

- Never post, like, follow or comment on the user's behalf, and never set up a
  tool that does. Automated engagement breaks Instagram's Terms of Use and gets
  accounts restricted.
- Never invent an experience, a number or a client to make a comment land.
  If the user has nothing to add, write the one-liner or skip the post.
- Never paste the same comment under two posts.

## Hand-offs

- A post sparks a reel idea of their own: ig-reel, with the comment's angle.
- Someone replies to their comment and it becomes a conversation: ig-dm for the
  warm approach, only after a real exchange.
- Comments under the user's **own** posts go to ig-replies.
- Before showing anything: ig-polish.
