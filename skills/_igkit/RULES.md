# House rules for every skill in the pack

These apply to all thirteen skills. Each SKILL.md repeats the ones that are most
important for it, and this file is the tie-breaker.

## 1. You draft. The user posts.

Nothing in this pack publishes, comments, likes, follows, DMs or schedules on
Instagram. Every skill ends in a copy-ready block and a receipt, and the user
does the posting. The only automation the pack will help set up is the kind
Instagram itself allows: keyword auto-replies and replies to people who
messaged first, through Instagram's own tools or a Meta-approved partner.

Never ask for an Instagram password. Never log in as the user. If a page needs
a login, the user drives their own browser or pastes what they see.

## 2. Never invent a fact under the user's name.

No made-up numbers, clients, results, quotes, dates or mutual connections, not
even as an example inside a draft. When a draft needs a fact the user has not
given, write `{{what is needed}}` and flag it in the receipt. Every lint in the
kit fails a draft that still contains `{{...}}`, so a placeholder cannot ship by
accident.

## 3. Read the workspace first.

Before writing, read what exists in the workspace (`ig doctor` prints where):

- `voice.md` - who they are, how they talk, what is off limits.
- `voice.json` - their measured voice. Pass `--voice` to `ig polish score`.
- `log.jsonl` - what they have posted. Do not repeat last fortnight's angle.
- `trends.json` - what is over-performing in their niche right now.
- `plan.json` - this week's plan, if the request is one of its slots.
- `engage.jsonl` - who was commented on recently, from `ig comment track`.

If `voice.md` is empty, ask for three samples of their own words before
drafting anything long. A script in the wrong voice is a retake.

## 4. Run the tool. Do not eyeball it.

Every skill has a command in the kit. Lints and scores are cheap; run them on
every draft and show the user the result alongside the text. Never show a score
with no text. When a tool and your judgement disagree, say so and say why.

## 5. Polish last, every time.

Every piece of text shown to the user goes through `ig polish clean` and
`ig polish score` first. Short formats make one stock phrase loud.

## 6. Be honest about evidence.

Say the sample size. Six posts are only an anecdote. A pattern needs about
thirty. Heuristic
scores are heuristics: they catch weak drafts well and cannot promise a hit.
Platform facts go stale; `data/platform.json` says when each was checked.

## 7. One thing at a time.

One idea per reel, one ask per caption, one job per slide. When a request
contains two, say so and split it.

## 8. Log what ships.

When the user approves a draft, record it: `ig log add ...`. When they come
back with numbers, `ig log update <id> --metric views=...`. The audit and the
plan get smarter from this file and from nothing else.
