# Instagram agent skills

Thirteen Claude skills that run the writing side of an Instagram account, and
one offline toolkit that checks every draft before you see it.

The skills plan the week, write the reel, time it, caption it, build the
carousel files, sequence the stories, sort the comments, draft the DMs and
read the numbers afterwards. The toolkit (`ig`) does the parts a model should
not guess at: it scores hooks, times scripts to the tenth of a second, shows
the caption the way the feed cuts it, renders slides to upload-ready PNGs,
writes a calendar file for the week and ranks past posts against the account's
own baseline.

Nothing is posted for you. Every skill ends with a copy-ready block and a
receipt. You post.

- 13 skills, each with a runnable command behind it
- Python 3.9+, standard library only, no network calls, no API keys
- Every command prints a readable report or `--json` for chaining
- Every platform limit lives in one dated file, and `ig doctor` warns when it
  goes stale
- A workspace keeps your voice, your post log, your research and your plan
  between sessions, so each run builds on the last

## Install

In Claude Code, as a plugin:

```
/plugin marketplace add richkuo/instagram-agent-skills
/plugin install instagram-agent-skills
```

Or copy the skills into your Claude folder:

```bash
git clone https://github.com/richkuo/instagram-agent-skills.git
cd instagram-agent-skills
./install.sh              # all projects: ~/.claude/skills
./install.sh --project    # this project only: ./.claude/skills
```

`install.sh` copies the thirteen skills and the shared `_igkit` folder, creates
the workspace at `~/.claude/instagram` and runs `ig doctor`. Keep `_igkit`
next to the skills. Every skill calls it as `../_igkit/ig.py`.

Optional shortcut:

```bash
alias ig="python3 ~/.claude/skills/_igkit/ig.py"
```

## First ten minutes

1. Run `ig init`. It creates `~/.claude/instagram/voice.md`.
2. Give Claude three to five things you said or wrote: reel transcripts,
   captions you liked, a voice memo typed out. Say "build my voice file from
   these". Claude fills in `voice.md` and runs `ig voice learn` on the same
   samples. That measures your sentence length, contraction rate, emoji habit
   and pet phrases into `voice.json`.
3. From then on, `ig polish score --voice` flags drafts that drift from how
   you sound.

Every skill reads the voice file first. A script in the wrong voice gets
reshot, and that costs more than ten minutes.

## The thirteen skills

| skill | what it does | tool behind it |
| --- | --- | --- |
| `ig-reel` | One idea into a reel: three hooks from different families, scored; the script; on-screen cards inside the safe zone; a timed beat sheet; burn-in captions as SRT. | `ig hooks`, `ig beats` |
| `ig-trends` | Finds what is over-performing in your niche and ranks it by multiple over each account's own median. Names the formula and writes your version of each winner. | `ig trends` |
| `ig-caption` | Decides the caption's job, then writes and lints it. Shows the feed's cut-off window, the hashtag cap, search phrases and the single ask. | `ig caption` |
| `ig-carousel` | Slide copy with one job per slide, then 1080x1350 or 1080x1440 PNGs ready to upload, plus alt text. | `ig carousel` |
| `ig-stories` | The day's story sequence, the sticker for each job, and a DM handoff that starts only after the viewer acts. | `ig stories` |
| `ig-profile` | Scores the profile out of 100. The tool scores the mechanical items and Claude judges the rest. Rewrites in order of points lost. | `ig profile` |
| `ig-plan` | The week: slots by pillar, format and formula; one trial reel; daily stories; an engagement list; a `.ics` calendar file. | `ig plan` |
| `ig-polish` | Removes invisible characters, typographic tells and stock phrases. Flags template sentence shapes and scores the draft against your measured voice. | `ig polish`, `ig voice` |
| `ig-comment` | Comments on other people's posts, picked from ten comment types. Linted for generic openers, pitching and restating the post. Tracks rotation so you do not hit the same accounts daily. | `ig comment` |
| `ig-replies` | Sorts the comments under your own post into buckets, answers in priority order and picks the questions worth a video reply. | `ig replies` |
| `ig-dm` | Keyword deliveries with no gate, warm first messages, collab pitches and exactly two follow-ups. Linted per message type. | `ig dm` |
| `ig-repurpose` | Pulls stand-alone claims, numbers, stories, mechanisms and mistakes out of a transcript, with clip timestamps from SRT or VTT. | `ig repurpose` |
| `ig-audit` | Post-mortem on your own Insights export. Diagnoses each post as a hook, payoff or profile problem, compares groups with sample sizes shown and feeds the result to the planner. | `ig audit` |

## What the toolkit looks like

Ranking hook options before you film:

```
$ ig hooks score hooks.txt
HOOK PANEL  ·  4 hooks
==============================================================================
->  75.3 STRONG  Nobody warns you that your first 50 clients will be you...
        formula: unwarned  ·  4.4s  ·  weakest: TENSION (55) open loop via negation
    60.2 OK      I spent $4,000 on a camera and my first paid shoot was...
        formula: unclassified  ·  6.2s  ·  weakest: TENSION (30) no conflict, cost, contrast or question
    45.0 WEAK    Stop scrolling if you want better photos
        dealbreaker: Asks for attention instead of earning it.
    25.0 WEAK    Hey guys, today I want to talk about my morning routine
        dealbreaker: Opens on a greeting.
```

Timing the script against a target length:

```
$ ig beats script.txt --target 30 --srt reel.srt
BEAT SHEET  ·  73 spoken words  ·  25.8s at 170 wpm  ·  target 30s
  0:00.0   4.2s  HOOK    Nobody warns you that your first 50 clients will...
  0:04.2   2.5s  BODY    I took every job for a year.
  ...
  0:21.5   4.2s  PAYOFF  Your first 50 clients teach you who your next 50...
  WARN  hook length     4.2s. Past 3s the swipe decision is already made.
  PASS  loop            ending echoes the hook (client, first)
```

Seeing the caption the way a stranger sees it:

```
$ ig caption lint caption.txt --keywords "booking form,late payments"
  WHAT THE FEED SHOWS  (281 characters behind the tap)
  +--------------------------------------------------------+
  | Three clients never paid me. One line on my booking    |
  | form fixed it.                                         |
  +----------------------------------------------- ... more+
  PASS  hashtags         2 tags
  PASS  search phrases   2/2 as phrases
  PASS  the ask          one ask: comment keyword
  VERDICT  READY
```

Run `ig --help` for every command, and `ig <command> --help` for its flags.

## The workspace

State lives in `~/.claude/instagram`. Set `IG_HOME` to move it.

| file | written by | read by |
| --- | --- | --- |
| `voice.md` | you, or Claude from your samples | every skill |
| `voice.json` | `ig voice learn` | `ig polish score --voice`, `ig beats` (speaking pace) |
| `log.jsonl` | `ig log add`, `ig log update` | `ig audit --log`, `ig plan` |
| `trends.json`, `trends.md` | `ig trends rank --save` | `ig-reel`, `ig plan` |
| `audit.json` | `ig audit --save` | `ig plan` |
| `plan.json`, `plan.md`, `plan.ics` | `ig plan build --save` | every drafting skill |
| `engage.jsonl` | `ig comment track` | `ig comment recent` |
| `overrides/*.json` | you | replaces any file in `_igkit/data` |

Overrides are how you tune the kit. To keep a word the polish pass removes,
copy `_igkit/data/lexicon.json` to `overrides/lexicon.json` and delete the
entry. The same works for hook formulas, the profile rubric, reply rules and
platform facts.

## Ground rules

These are in `skills/_igkit/RULES.md`, and every skill follows them.

- **You post.** Nothing here publishes, comments, likes, follows, DMs or
  schedules on Instagram. The only automation the pack helps with is the kind
  Instagram allows: keyword auto-replies and replies to people who messaged
  first, through Instagram's own tools or a Meta-approved partner.
- **No passwords.** No skill asks for your Instagram login or signs in as you.
  Research runs at human pace in a browser you drive, or from what you paste.
- **No invented facts.** A draft that needs a number you have not given gets
  `{{your number}}`, and every lint fails while one is left in.
- **Scores are heuristics.** The hook panel is built to catch weak hooks. It
  cannot tell you which of two strong hooks will travel. Your face, your edit
  and who sees it first decide that. Your own audit is the evidence.
- **Platform numbers move.** Every limit the kit enforces lives in
  `_igkit/data/platform.json` with its source and a review date. If the app
  disagrees with the file, the app is right: edit the value and every tool
  picks it up.

## Layout

```
skills/
  ig-*/SKILL.md          the thirteen skills
  _igkit/
    ig.py                the CLI entry point
    igkit/               one module per tool
    data/                hooks, lexicon, rubric, reply rules, stickers, platform facts
    templates/voice.md   the voice file template
    RULES.md             rules every skill follows
.claude-plugin/          plugin and marketplace manifests
install.sh               copy install for Claude Code
```

## License

MIT.
