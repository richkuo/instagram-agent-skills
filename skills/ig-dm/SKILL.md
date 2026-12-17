---
name: ig-dm
description: >-
  Write Instagram direct messages that get answered: the delivery after a
  keyword comment, the first message to someone warm, a collab or brand pitch,
  and the two follow-ups, each linted before it goes. Use when the user says
  "DM this person", "what should I send", "write the keyword reply", "pitch a
  collab", "reach out to this brand", "how do I follow up", "they left me on
  read", or wants a DM sequence or auto-reply copy.
---

# ig-dm

The inbox is where Instagram attention turns into clients, collabs and sales,
and where most accounts waste it. Whether a DM works depends mostly on who
moved first.

## Tools

Run from this skill's base directory. `ig` below means `python3 ../_igkit/ig.py`.

```bash
ig dm lint draft.txt --kind keyword                          # delivery after a keyword comment
ig dm lint draft.txt --kind warm --trigger "replied to my story poll on pricing"
ig dm lint thread.txt --kind collab                          # message one, then follow-ups split by ---
ig dm sequence --start 2026-12-17                            # dates for the two follow-ups, then stop
ig dm templates --kind collab                                # skeleton with {{slots}} to fill
ig dm policy                                                 # what automation Instagram allows
```

A file can hold a whole thread: message one, then each follow-up after a line
containing only `---`. Message one is linted as the kind you name; later
messages are linted as follow-ups, and a fourth message fails outright. The
linter exits 1 on any FAIL, so a draft cannot pass with a gate, a cold link,
an empty bump or an unfilled `{{slot}}`. Add `--json` to chain it.

## The automation line

`ig dm policy` prints it from the kit's platform facts. In short: Instagram
allows automated keyword replies and replies to people who messaged first,
through its own tools or Meta-approved partners. It does not allow bulk
unsolicited DMs, automated follows, likes or comments, or anyone logging in
with the user's password. This skill drafts; the user sends, by hand or
through an approved tool, and only to people who moved first. If the user asks
for a mass-DM tool or a scraper, say no and offer the honest version below.

## Before you write

1. Read `voice.md` in the workspace (`ig doctor` prints the path). A DM is the
   most personal thing on the platform; a sentence the user would never say
   gets noticed.
2. Get the trigger: what did this person do, and when? A keyword comment, a
   poll vote, a story reply, a thoughtful comment, a post of theirs the user
   has a real reaction to. Pass it as `--trigger` so the lint checks that the
   draft mentions it.
3. Get the goal, honestly, even if the message will not lead with it: a sale,
   a call, a collab, a referral, or just the relationship.
4. Check `log.jsonl` and any earlier messages the user pastes, so a follow-up
   never repeats message one.

No trigger, no message. Say that and offer what would create one (see "Cold").

## Four kinds, in order of how well they work

### 1. Keyword delivery (they asked)

They typed the word. They are waiting. Message one contains the thing:

- their name, then the link or attachment, straight away
- one line on the fastest way to use it
- optionally one question they can answer in a few words, about their
  situation. Do not turn it into a qualification quiz

Any gate in front of the delivery ("before I send it, what do you do?",
"follow me first and I'll send it") fails the lint. They already did what the post
asked. A second condition is the fastest way to turn a hand-raiser into an
unfollow. The question at the end is where the conversation starts, and it is
optional for them.

When these go out through an approved auto-reply tool, this same copy is the
auto-reply. Vary the public comment replies (see `ig-replies`); the DM itself
can be identical because each person only sees it once.

### 2. Warm first message (they engaged, you are reaching out)

They have commented on several posts, replied to stories, or are a regular
that `ig-replies` flagged. Message one:

- opens on the specific thing they did or said, in their words
- gives something before asking for anything: an answer, a number, a resource,
  a name, a second opinion
- ends on one small question
- two to four sentences, under about 450 characters
- no link, no calendar, no voice note to someone who has never heard the user

The lint fails a booking link in message one, "quick question" with no
question, and any phrase that implies a conversation that never happened ("as
we discussed"). It warns on "loved your latest post" with no detail, because a
compliment anyone could paste is evidence the user did not look.

### 3. Collab or brand pitch (you are proposing something)

Four short paragraphs, in this order:

1. **What you noticed.** A specific observation about their work: the post,
   the format, the number, the thing their audience responds to.
2. **The idea.** One sentence: format, topic, who does what. Collab posts
   appear on both grids, so say which audience it serves and why.
3. **What they get.** Concrete: reach into the user's audience, a finished
   asset, a fee, a feature.
4. **What you need.** The smallest possible ask, with the time it costs them,
   then one yes-or-no question.

A generic compliment and a pitch in the same breath ("Big fan! Want to
collab?") fails. For brand pitches, add the one number the brand cares
about (audience match, a past result) and nothing else; the media kit goes in
message two, after they reply.

### 4. Cold (nobody moved)

Cold DMs to strangers are the lowest-yield hour the user can spend on
Instagram. The recipient has no context, message requests sit in a separate
folder many people rarely open, and the same message is arriving from dozens
of other accounts. Say so plainly and offer the alternative: put that hour
into two weeks of real comments on the person's posts (hand the list to
`ig-comment`) or a story question box that invites the person to move first.
After that the message is warm. If the user still wants to send a
cold message, write one, held to the warm rules, and never as a batch.

## Follow-ups: two, then stop

`ig dm sequence` prints the dates. Default spacing is day 4 and day 10;
`--gaps 3,9` changes it.

- **Follow-up 1** exists only if there is something new: a result, an
  example, a resource, a reaction to something they posted since. "Just
  bumping this" and "any update?" fail the lint. No new thing, no follow-up.
- **Follow-up 2** closes the loop. Say it is the last message, restate the
  idea in one line, leave the door open, and mean it. Removing the pressure is
  often what gets the reply.

Then stop. A third chaser costs more goodwill than it could earn. If they
reply at any point, the sequence is over and a conversation has started:
answer like a person in a normal conversation.

## Quality bar

- The trigger is in message one, specifically.
- Exactly one ask per message; two is a warning, three fails.
- Keyword deliveries contain the deliverable in message one with no gate.
- No link or calendar in a warm or collab message one.
- No invented familiarity, mutuals, results or numbers. Missing facts become
  `{{slots}}`, and the lint fails until they are filled.
- Every message runs through `ig polish clean` and `ig polish score` before
  the user sees it.

## Output

The message, ready to paste, then the lint, then the schedule:

```
DM  ·  warm  ·  to @lena.frames      (example data)

Your comment about shooting at 9am in winter matched what we saw in Oslo:
the shadows stay soft until about 10:30. Here is the sun-angle chart we
plan with, by month. Are you mostly outdoors this season?

DM LINT  ·  warm  ·  READY
  PASS  LENGTH    3 sentences, 203 chars (limit 4 / 450)
  PASS  ASKS      1 ask
  PASS  TRIGGER   references it (9am, shooting, winter)

FOLLOW-UPS
  2026-12-21  follow-up 1, only with something new
  2026-12-27  follow-up 2, close the loop
  then stop
```

## Gate

Nothing is sent by this skill. The user sends every message themselves, or
loads keyword-delivery copy into Instagram's own tool or an approved partner.
On approval, offer to note the conversation in the log
(`ig log add --status idea --topic "DM @handle: collab idea"`) so `ig-plan`
can schedule the follow-up dates.

## Hand-offs

- Comment threads that produce leads and keyword requests: `ig-replies`.
- Building warmth before a pitch: `ig-comment` on their posts for two weeks.
- A story sequence that invites people to message first: `ig-stories`.
- Every message passes through `ig-polish` before it is shown.
