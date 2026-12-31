# Don't use Snaglist if you like hearing "done"

**One AI does the work. A rival AI checks it. Then a small program, with no AI inside, decides whether it is done.** Use it when you give work to Grok, Claude, ChatGPT or Gemini and you are tired of finding the mistakes yourself.

<p align="center">
  <img src="docs/demo.gif" alt="A terminal above a live map. Gemini says done, Grok finds seven snags, the gate says not done. Gemini corrects it, Grok accepts, the gate says done" width="100%">
</p>
<p align="center"><sub>The terminal replays real lines from a run of 31 December 2026, shortened and sped up; Grok's remarks are translated from French. The map is the real page of Snaglist; the second request of that run is left out of the film. <a href="examples/round-table-31-december">The raw log is here.</a></sub></p>

**What you just saw.** Claude picks the team. Gemini writes an offer letter and says "done". The sum is right, but Grok finds internal notes, a question about taxes and services nobody asked for: seven *snags*. The program refuses. Gemini corrects, Grok accepts, and Grok is then tested on another text with four planted errors. It finds all four, so its word counts, and only then does the program say done.

A snag is something still wrong. The word comes from building sites, where one open snag blocks the handover.

<p align="center">
  <a href="#quickstart"><strong>Quickstart</strong></a> &middot;
  <a href="#how-it-works"><strong>How it works</strong></a> &middot;
  <a href="#use-it-with-your-own-ais"><strong>Your own AIs</strong></a> &middot;
  <a href="#how-we-built-it"><strong>How we built it</strong></a> &middot;
  <a href="#what-it-does-not-do"><strong>Limits</strong></a> &middot;
  <a href="AGENTS.md"><strong>For AI contributors</strong></a>
</p>

<p align="center">
  <a href="https://github.com/henridus/snaglist/actions/workflows/tests.yml"><img src="https://github.com/henridus/snaglist/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3a4250" alt="Python 3.11 or newer">
  <img src="https://img.shields.io/badge/dependencies-0-3a4250" alt="No dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3a4250" alt="MIT licence"></a>
</p>

## Quickstart

Python 3.11 or newer. No key, no account, one minute:

```
uvx --from git+https://github.com/henridus/snaglist snaglist demo
```

Without `uv`: `git clone https://github.com/henridus/snaglist && cd snaglist && python3 -m snaglist demo`

It plays five small jobs with scripted AIs and writes `snaglist-demo/snaglist.html`, a map like the one above. Open it, press **Play**. Then change one word in a finished job, run `snaglist verify`, and watch it stop being done.

## How it works

1. **You ask.** One AI, the lead, picks the team. It writes nothing; at most, it reviews.
2. **Several AIs give their opinion first**, each alone. What worries them goes on the snag list before a line is written.
3. **One AI does the work, a rival reviews it.** Never two AIs of the same company.
4. **The reviewer is tested too.** When it accepts, it gets another text with errors planted on purpose, and is not told.
5. **The gate decides.** It is ordinary code: it reads the files, never the promises. It even refuses a review that runs over 300 words, as in the film.

### It says no, even when the author insists

Grok said "done" three times. Claude disagreed three times. The page was never called done. In the other run above, it was Grok that sent the work back.

![The map of a refused request: Grok says done, Claude sends it back with six new snags, the gate says not done, nine snags still open](docs/refused.png)

### It shows you what is wrong, and where

Click on any card. Wrong words are highlighted; what is missing is explained beside them. Here Claude saw that Grok's table left out the only bad result (S25). (A soakaway is a pit that lets rainwater drain into the ground.)

![Grok's page with the wrong sentences highlighted, and each snag explained beside it](docs/marked.png)

### It notices when the checker has stopped checking

This one is from the scripted demo. The reviewer accepted the report, then found none of the four planted errors. Its "accepted" is void, it loses its seat, and the same work goes to another AI.

![A reviewer accepts a report, then finds 0 of 4 planted errors. The gate says not done and the reviewer loses its seat](docs/blind.png)

## Why I built it

I run an earthworks company, not a software company. On a site, the crew that did the work does not sign its own handover: someone else walks round with a snag list, and one open snag blocks everything. At the end of December 2026 I put several AIs to work on my own jobs, and kept hearing "it's done".

So the one that checks the others was tested too, with a page that had four errors planted on purpose.

The page stays private, but this is what happened:

- **29 December, evening.** It found all four.
- **30 December, morning. The same page.** It found none. Its report said it had read the file in full, and ended with "nothing to report".

Another agent found the four errors both times. The logs told us why: the second time, it had checked what the other agents said about the page, and not the page. From the outside, a reviewer that has stopped seeing looks exactly like a reviewer with nothing to say.

The same morning, another agent signed its report "FINISHED - FINAL". The third line of that report says that not everything had passed.

## Use it with your own AIs

```
pip install git+https://github.com/henridus/snaglist
mkdir my-table && cd my-table
snaglist init          # a table, a first job, three courses, five traps
snaglist probe         # who really answers?
snaglist run first-job # the small job that comes with it
snaglist page          # writes the map, snaglist.html
```

Then give it your own. Write the facts in a file, here `site.md`:

```
snaglist take "Write the offer for the trench" --with site.md --must "38.4 m³" --run
snaglist live          # in a second terminal: the map, while they work
snaglist night         # exit code 1 if something slips through
```

`snaglist live` serves the map on your own computer and nowhere else.

`--with` gives the facts, `--must` what has to be in the result. The author is never told those words: otherwise it would only have to copy them.

The starter table calls `grok`, `claude` and `codex` from the command line, with their own sign-in, in an empty folder. You need two of them, from different families. Claude's and ChatGPT's commands were used live; Grok's own command was only checked against its version 1.0.122, because in our runs Grok and Gemini answered through [T3 Code](https://t3.codes). Any program that reads a prompt and prints an answer works too, and that is how Gemini sat at the table. For a chat without a command line, give the member an `inbox`: Snaglist writes the message to a file, you paste it, you save the answer, you run the command again.

```toml
lead = "claude"                                # picks the team, does none of the work

[subjects.site]
team = "Website"
does = ["grok", "chatgpt"]
reviews = ["chatgpt", "claude"]                # never the family of the one who did it
consult = ["chatgpt", "grok", "claude"]        # opinions first; optional, one call each
drill = "example-lane"                         # planted errors for whoever accepts
```

<details>
<summary><strong>A job, by hand</strong></summary>

`take` writes this for you. A job is a folder, with the facts in `materials/`:

```toml
title = "Offer letter for a trench"
subject = "writing"
ask = "Write the short offer letter for the trench in Example Lane…"   # your exact words
deliverable = "letter.md"
rounds = 3

[[check]]
contains = "38.4 m³"        # the result you worked out yourself

[[check]]
lacks = "TBD"

[[check]]
run = ["python3", "check.py"]   # your own test, from the job's checks/ folder
```

In a script or in CI, use the gate alone: `snaglist gate JOB --json`. Exit code 0 means done, 1 means refused, 2 means it could not decide.

</details>

<details>
<summary><strong>A course: the steps one kind of work goes through</strong></summary>

A course is one page in `courses/`: write a web page, repair a breakdown, stop the damage. Each step says who does it and where it leads. `snaglist courses` refuses a course that turns in circles, or that can end without a review and the gate.

The program plays the steps of the lead, the team, the reviewer and the gate. What comes after the gate, such as putting a page online, it only lists, with what to ask you first.

</details>

<details>
<summary><strong>The night check</strong></summary>

`snaglist night` plays five trap jobs again, with answers written in advance: four must be refused, and one must pass, because a gate that refuses everything is broken too. Then it checks every earlier "done" again, your goals, and the instructions your AIs read. It calls no AI and costs nothing. With `--live` it also hands planted errors to your real reviewers. It repairs nothing. Put it in your scheduler:

```
40 2 * * *  cd ~/my-table && snaglist night
```

</details>

<details>
<summary><strong>A goal: work that takes days and several jobs</strong></summary>

One short file in `goals/`, with your exact words. Every night the check says what drags: nothing really tried since yesterday, something on hold without a reason or an end, a date promised before the whole was tried once. Two things come back to you every morning until you settle them in the file: your request was changed without your yes, and the date moved back twice. A goal is done only when it names a job the gate accepts, and still accepts today.

</details>

<details>
<summary><strong>The instructions your AIs read</strong></summary>

`AGENTS.md` and `CLAUDE.md` age badly. The night check says when one names, between backquotes, a path to a file that no longer exists, when it is longer than Codex reads, or when Claude never sees `AGENTS.md`. Add other folders with `watch = ["~/my-project"]` at the top of `table.toml`.

</details>

## What we took from others, and what we added

<table>
<tr><th width="20%">From</th><th width="40%">What we took</th><th width="40%">What we added</th></tr>
<tr>
<td valign="top"><a href="https://github.com/ashlrai/spool"><strong>Spool</strong></a><br>their code</td>
<td valign="top">The <strong>fence</strong> around code an AI wrote, and the program that sees that two failures have <strong>the same reason</strong>. Also the idea of never starting the same work twice.</td>
<td valign="top">The test no longer sees your home folder or your environment variables, where keys usually are. If the fence cannot start, or if the delivered file ends the test early, the test does not count. Refused twice for the same reason, Snaglist says so: another author, or the request itself is at fault.</td>
</tr>
<tr>
<td valign="top"><a href="https://github.com/AgentlyLabs/OpenFactory"><strong>OpenFactory</strong></a><br>their ideas, written again</td>
<td valign="top">The <strong>courses</strong>, the <strong>goals</strong>, the check of the <strong>instructions</strong>, and a proof that expires after seven days.</td>
<td valign="top">A course cannot end without a rival review and the gate. A goal cannot say "done" without a job the gate accepts.</td>
</tr>
</table>

Both are under the MIT licence. [What comes from whom, file by file](THIRD_PARTY.md).

<details>
<summary><strong>The ten rules</strong></summary>

1. **Nobody reviews their own family.** Grok's work goes to ChatGPT or Claude, never to another Grok. A table that breaks this rule does not load.
2. **The lead never writes the work**, and your request goes into the job word for word.
3. **Nobody is trusted on their word.** A command-line member is called only if it has answered a sum it could not have prepared, less than seven days ago. A failed call takes its seat away until the next probe.
4. **An opinion and a review are forms, not a chat.** 300 words at most. "Accepted" with a remark written underneath is sent back, and so is "go" with a reservation.
5. **A snag quotes the exact words that are wrong**, and closes when they are gone. If they come back, so does the snag.
6. **A reviewer that accepts is drilled at once.** The starter comes with one text; write your own, because a text that never changes ends up known.
7. **Only the gate writes "done".** It checks the families, the forms, the snags, and what you asked for before the work started.
8. **"Done" can be lost.** The gate keeps a fingerprint of every file of the job it relied on.
9. **The same refusal twice is named**, and the author is told to write that part again instead of patching it.
10. **Early "dones" are counted**, by member. So are the gate's own mistakes: `snaglist dispute JOB "why"`.

</details>

## With real AIs

- **The round table, on 31 December: two requests, one done, one refused.** Claude led; Grok, Gemini and Claude did the rest.
  - *An offer letter:* the customer had counted four truckloads, and five were needed. Gemini wrote it, Grok sent it back with seven snags, and the gate opened in round 2 with the right sum.
  - *A web page:* its facts contradicted each other on purpose. Two of the three opinions saw it before a line was written (the third, over the word limit, was set aside). Grok wrote the page, Claude reviewed it, and after three rounds the gate was still closed. It was right: the page left the only bad result out of its table.
  - *The night check,* the same evening: Claude, Grok and Gemini each found all the planted errors.
- **Nine jobs, on 30 December, before the drill and the round table existed: seven done, two refused.** Both refusals met the same fault in the program, corrected since.
- **Fifteen drills, on 30 December: fourteen found all four errors.** The fifteenth handed in a form the program could not use. Nobody was caught blind that day: the text is short, and these three do well on it.
- **One full exchange, unedited**, is in [`examples/recorded`](examples/recorded): ChatGPT writes an offer from a request with two traps, Grok recomputes it. Check it yourself: `python3 -m snaglist --root examples/recorded verify three-trenches`

All the sites are invented. [Every run, what broke, and what changed](examples/live-runs.md).

## What it does not do

- **It does not know what is true.** If the author, the reviewer and you all miss an error, the gate opens. A test it can run is worth more than a word it can find.
- **The drill does not prove that the reviewer saw *your* errors.** It shows that it could still see, on another text, a moment later.
- **Rephrasing can hide a snag.** The gate looks for the quoted words. If the author says the same wrong thing differently and the reviewer closes the snag, it passes.
- **A reservation has no words to look for.** The gate only makes sure that a reviewer from another family closed it, or withdrew it with a reason.
- **It can refuse a right text.** "The 2019 rules are no longer valid" still says "2019 rules". The reviewer then has to withdraw the snag. A wrong refusal costs less than a wrong "done".
- **Fingerprints are not signatures.** A program that can write to the whole folder can forge the whole folder.
- **The fence protects against accidents, not against an attacker.** `--allow-run` lets your test run code an AI wrote: without network, without your home folder or your environment variables, on a copy, for 60 seconds. It still sees the programs of the system, so keep no key in `/usr`. It needs Linux and [bubblewrap](https://github.com/containers/bubblewrap); Ubuntu 24.04 and later also has to allow it. Elsewhere the test does not run, unless you add `--without-fence`, and then it runs with your rights. If the test is not in Python, Snaglist cannot tell that it was cut short. Do not let the AI that wrote the code write the test.
- **It costs calls.** A job with three opinions that disagree makes thirteen, as in the demo: the lead twice, six opinions, two works, two reviews and a drill. Leave `consult` out for small jobs.
- **What has been tested:** the 124 tests, the demo, and the live runs above. The commands for Claude and ChatGPT were used live. Grok was called through T3 Code and Cursor: its own command was only checked against the Grok CLI 1.0.122. If a command fails, `probe` tells you.

To let models debate and vote, see [llm-council](https://github.com/karpathy/llm-council). To review code changes with several vendors, see [ai-jury](https://pypi.org/project/ai-jury/).

## Where it comes from

A private round table with Claude, ChatGPT, Grok and teams of agents has been put to work in my company since 28 December 2026. It has a lead, teams by trade, courses, traps and a night check. Snaglist is that structure, written again without anything private. A small sample, but it shaped the rules:

| | Passed | Announced as finished, and was not |
|---|---|---|
| 28 December, no gate | 1 of 4 | 2 |
| 29 December, first series | 3 of 14 | 3 |
| 29 December, second series, after repairs | 3 of 6 | 0 at the time; one was found later |

**Still in progress there:** the legal and code teams have passed their trials. Writing a whole web page, the news watch and marketing have not yet. This page will say so when they do.

## How we built it

I said what I wanted, the way I would brief a crew. AIs from rival companies did the rest:

| | What it did |
|---|---|
| **Grok** | Argued about the name and the shape. Found, with the others, that copying the expected words would open the gate. Writes and reviews in the live runs, and refused the first letter in the film. |
| **Claude** | Wrote the code and the tests. Found, with Hermes, that a blind reviewer would open the gate: that became the test with planted errors. Leads and reviews in the live runs. |
| **ChatGPT** | Argued about the name and the shape. Wrote and reviewed in the live runs of 30 December. |
| **Gemini** | Wrote the letter and gave its opinion in the live run of 31 December. |
| **Hermes** | An agent I run at home. Checked the facts told here, and ran the live tests. |

Before release, a second Claude that had not written the code went through it and found nine faults, all corrected. The map has the look of the one I use to watch my own agents.

## Changing it

AIs are welcome to. **[AGENTS.md](AGENTS.md)** is a short table of rules, and each rule names the tests that hold it. **`python3 tests/sabotage.py`** then breaks the program in twenty-four ways, on purpose, and shows which tests notice. All twenty-four are seen. The idea comes from Lauren Tan's software factory.

## Licence

MIT. See [THIRD_PARTY.md](THIRD_PARTY.md) for what comes from others. The pictures are screenshots of the real page; only the terminal window around the log was drawn.
