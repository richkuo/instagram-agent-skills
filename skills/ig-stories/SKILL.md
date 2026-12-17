---
name: ig-stories
description: >-
  Plan and write a day of Instagram Stories: frame by frame what is on screen,
  what is said, which sticker goes where and why, and how answers turn into
  real conversations in the DMs. Use when the user says "stories", "what should
  I post on my story", "story ideas", "story sequence", "poll ideas", "I want to
  sell without a post", "launch week stories", "my stories get no views", or
  wants to warm up followers before an offer.
---

# ig-stories

Feed posts reach new people. Stories work on the people who already follow.
They get them to reply, and a reply is where a follower can become a client.

## Tools

Run from this skill's base directory. `ig` below means `python3 ../_igkit/ig.py`.

```bash
ig stories lint day.md                 # check a sequence (Markdown or JSON)
ig stories lint day.md --goal sales    # adds the DM handoff and offer checks
ig stories stickers                    # every sticker, its job, and what to do after
ig polish clean day.md && ig polish score day.md
```

## Before you write

Follow `../_igkit/RULES.md`. Then:

1. Read `voice.md`: the offer, the DM keyword, what is off limits.
2. Read `plan.json` if it exists. Stories should point at, or set up, what
   the feed is doing this week. A launch Thursday means Monday's stories
   start the problem.
3. Ask what happened today, or this week. Stories run on real
   moments: a client call, a mistake, a delivery, the desk at 7am. If nothing
   happened, use the question box to ask the audience and post their answers
   tomorrow.

## What Stories are for

| goal | what the sequence does | what success looks like |
| --- | --- | --- |
| community | shows the person behind the account | replies, reactions |
| engagement | gives followers an easy way to answer | sticker taps, answers |
| sales | names a problem, shows proof, lets people raise a hand | DMs started by them |
| launch | builds to a date, then opens the door | countdown follows, link taps |
| awareness | shares a post with a reason to go back | taps through to the post |

Pick one goal per day. Do not mix goals in one day.

## The shape of a day

Three to seven frames. Past seven, taps forward climb and the last frames play
to almost nobody, which is exactly where people tend to put the offer.

```
1     OPEN     Something happening now, with a face, a hand or movement in it.
              Text on a flat colour is the frame people tap past.
2-3   SUBSTANCE The moment itself: the process, the result, the mistake, the
              number. One idea per frame. Burn in captions if talking.
4     ASK      One interactive sticker, placed by frame 4, while people are
              still watching.
5     CLOSE    The answer, the outcome, or the setup for tomorrow.
```

Rules the lint enforces:

- First frame has a person, a hand or motion.
- The first interactive sticker lands by frame 4.
- About one ask per five frames. Two polls in four frames make both
  worthless.
- No more than ~20 words of text on a frame; over 35 fails.
- A link sticker has a destination and a reason to tap on the same frame.
- Text stays inside the safe zone (top and bottom margins in
  `data/platform.json`) when you give positions.
- Sales and launch days give people a way to raise a hand.
- A reshared feed post comes with a line on why it is worth going back for.

## Stickers by job

Run `ig stories stickers` for the full table. The short version:

- **Poll**: cheapest tap there is. Use it to sort people into "that is me"
  and "not me", then reply to the first group.
- **Question box**: the best research tool on the platform. Every answer is a
  hook in the buyer's own words. Feed the best one to ig-reel.
- **Quiz**: teaches by letting people be wrong. Reveal on the next frame.
- **Countdown**: a deadline people can subscribe to. Only for real dates.
- **Link**: the one tappable link outside the bio. Say why to tap.
- **Add yours**: occasionally spreads beyond followers when the prompt is one
  anyone in the niche can answer in a photo.

## Selling on Stories without being that account

A sequence that sells, five frames:

1. The problem, shown in a real moment from this week.
2. What it cost, with a number from the user.
3. What changed, or what they do differently.
4. A poll or question: "Is this happening to you?"
5. "Vote yes and I will send you {{the thing}}."

Then the user replies by hand to everyone who voted yes. The conversation
starts because the follower moved first.

What is never fine: messaging everyone who viewed the story, bulk DMs to
people who did not answer, or any tool that does either. Instagram allows
keyword auto-replies and replies to people who messaged first, through its
own tools or approved partners. Anything that sends to people who did not act
breaks the Terms and gets accounts restricted. If the user asks for it, say
so and offer the poll-then-reply version.

## Sequence file

```markdown
goal: sales

## 1
visual: selfie walking into the studio, coffee in hand
text: Third reschedule this month. Same reason every time.

## 2
visual: screen recording of the booking form
text: The form had no deposit field.

## 3
visual: talking to camera
say: A deposit means the date is real.

## 4
visual: photo of the calendar
text: Has a no-show cost you money this year?
sticker: poll

## 5
visual: same calendar photo, text over it
text: Vote yes and I will send the deposit wording I use.
```

Optional per frame: `link:` for link stickers, `text_y:` and `text_h:` in
pixels on the 1080x1920 frame to check the safe zone.

## The loop

1. Choose the day's goal with the user.
2. Draft the frames from a real moment. Placeholders for anything you do not
   know.
3. `ig polish clean` and `ig polish score` on the text and spoken lines.
4. `ig stories lint day.md`. Fix FAILs; decide WARNs out loud.
5. Print the sequence as a numbered list the user can shoot from, with the
   sticker and its wording on its own line, then the plan for the answers.

## Output

```
STORIES  ·  Tuesday  ·  goal: sales  ·  5 frames  ·  lint READY

1  [selfie, walking in]       "Third reschedule this month. Same reason every time."
2  [screen recording]         booking form, no deposit field circled
3  [to camera]                "A deposit means the date is real."
4  [calendar photo]  POLL     "Has a no-show cost you money this year?"  Yes / Not yet
5  [calendar photo]           "Vote yes and I will send the deposit wording I use."

AFTER
- Reply by hand to every Yes voter today, starting with the earliest.
- First message: the wording itself, no gate. ig-dm writes it.
- Tomorrow, frame 1: "38 of you said yes." (use the real count)
```

The scene and figures above are an illustration. Real drafts use the user's
own moments and numbers only.

## Approval gate

Nothing is posted. The user films and posts each frame. Stories are not
logged as posts unless the user asks; log the day's ask if it was a sales or
launch day:

```bash
ig log add --format story --pillar offer --hook "<frame 1 text>" --topic "<offer>"
```

## Hand-offs

- Answers from the question box: **ig-reel** (reply-to-a-question reel) and
  **ig-replies**.
- The DM to everyone who raised a hand: **ig-dm**.
- How Stories fit the week: **ig-plan**.
- Text sounds stiff: **ig-polish**.
