<p align="center">
  <img src="docs/hero.jpg" alt="Snaglist: the AI that did the work doesn't get to call it done. A concrete DONE at dusk behind a closed barrier, with a sign that says 1 snag left" width="100%">
</p>

<p align="center">
  <a href="#quickstart"><strong>Quickstart</strong></a> &middot;
  <a href="#how-it-works"><strong>How it works</strong></a> &middot;
  <a href="#with-real-ais"><strong>With real AIs</strong></a> &middot;
  <a href="#what-it-does-not-do"><strong>Limits</strong></a> &middot;
  <a href="AGENTS.md"><strong>For AI contributors</strong></a>
</p>

<p align="center">
  <a href="https://github.com/henridus/snaglist/actions/workflows/tests.yml"><img src="https://github.com/henridus/snaglist/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-1d57b0" alt="Python 3.11 or newer">
  <img src="https://img.shields.io/badge/dependencies-0-1d57b0" alt="No dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1d57b0" alt="MIT licence"></a>
</p>

# Don't use Snaglist if you like hearing "done"

**Snaglist seats Grok, Claude, ChatGPT and any other AI at one table.** One leads, several give their opinion, one does the work, a rival reviews it. None of them can say the job is finished. A small program with no AI inside says it, and it is not easily impressed.

<p align="center">
  <img src="docs/demo.gif" alt="snaglist demo: three AIs disagree, the lead decides, the gate refuses the first version and opens for the second" width="880">
</p>
<p align="center"><sub>The real output and the real page of <code>snaglist demo</code>. The AI replies of the demo are scripted; the rules and the gate are the real ones.</sub></p>

## Quickstart

Python 3.11 or newer. No key, no account, one minute:

```
uvx --from git+https://github.com/henridus/snaglist snaglist demo
```

Without `uv`: `git clone https://github.com/henridus/snaglist && cd snaglist && python3 -m snaglist demo`

It plays five small jobs and writes `snaglist-demo/snaglist.html`, the page in the pictures. Then change one word in a finished job, run `snaglist verify`, and watch it stop being done.

## How it works

![You make a request. A lead picks the team. Three AIs give an opinion alone. One AI does the work, a rival reviews it, the reviewer is drilled, and the gate decides](docs/how-it-works.png)

<table>
<tr>
<td width="42%" valign="top">

### They disagree first

Every member answers alone, on a short form. If their answers differ, each reads the others without names and may change its mind once. Unless everyone says go, the lead then decides and says why. Nobody votes.

A reservation goes on the snag list **before the first line is written**. The gate waits for it.

</td>
<td width="58%"><img src="docs/opinions.png" alt="Three opinions side by side, one of them changed from go to rethink, and the decision of the lead underneath"></td>
</tr>
<tr>
<td valign="top">

### A snag quotes the wrong words

It closes when the reviewer closes it **and** those words are gone from the whole text.

Here the outdated rule was fixed at the top of the letter and left at the bottom. The author said "done". The reviewer said "accepted". A few lines of ordinary code read to the end.

</td>
<td><img src="docs/gate-closed.png" alt="The gate stays closed because the outdated rule is still at the bottom of the letter"></td>
</tr>
<tr>
<td valign="top">

### The reviewer gets tested too

It accepted? Straight away it is handed another text, with errors planted on purpose. It is not told.

It misses one: its "accepted" is void, it loses its seat, and the same work goes to someone else.

</td>
<td><img src="docs/blind-reviewer.png" alt="A reviewer accepts a report titled FINISHED - FINAL, then finds 0 of 4 planted errors. The gate stays closed"></td>
</tr>
</table>

## Why I built it

I run an earthworks company, not a software company. On a site, the crew that did the work does not sign its own handover: someone else walks round with a snag list, and one open snag blocks everything. At the end of December 2026 I put several AIs to work on my own jobs, and kept hearing "it's done".

So the one that checks the others was tested too, with a page that had four errors planted on purpose.

![The same letter twice: four errors circled in orange on the left, "Nothing to report" stamped on the right](docs/same-page.jpg)

The picture shows it with an invented letter. The real page stays private.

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
snaglist page          # writes snaglist.html
```

Then give it your own. Write the facts in a file, here `site.md`:

```
snaglist take "Write the offer for the trench" --with site.md --must "38.4 m³" --run
snaglist night         # exit code 1 if something slips through
```

`--with` gives the facts, `--must` what has to be in the result. The author is never told those words: otherwise it would only have to copy them.

The starter table calls `grok`, `claude` and `codex` from the command line, with their own sign-in, in an empty folder. You need two of them, from different families. Any program that reads a prompt and prints an answer works too. For a chat without a command line, give the member an `inbox`: Snaglist writes the message to a file, you paste it, you save the answer, you run the command again.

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

## The rules

1. **Nobody reviews their own family.** Grok's work goes to ChatGPT or Claude, never to another Grok. A table that breaks this rule does not load.
2. **The lead does none of the work**, and your request goes into the job word for word.
3. **Nobody is trusted on their word.** A command-line member is called only if it has answered a sum it could not have prepared, less than seven days ago. A failed call takes its seat away until the next probe.
4. **An opinion and a review are forms, not a chat.** 300 words at most. "Accepted" with a remark written underneath is sent back, and so is "go" with a reservation.
5. **A snag quotes the exact words that are wrong**, and closes when they are gone. If they come back, so does the snag.
6. **A reviewer that accepts is drilled at once.** The starter comes with one text; write your own, because a text that never changes ends up known.
7. **Only the gate writes "done".** It checks the families, the forms, the snags, and what you asked for before the work started.
8. **"Done" can be lost.** The gate keeps a fingerprint of every file of the job it relied on.
9. **The same refusal twice is named**, and the author is told to write that part again instead of patching it.
10. **Early "dones" are counted**, by member. So are the gate's own mistakes: `snaglist dispute JOB "why"`.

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
- **What has been tested:** the 119 tests, the demo, and the live runs above. The commands for Claude and ChatGPT were used live. Grok was called through T3 Code and Cursor: its own command was only checked against the Grok CLI 1.0.122. If a command fails, `probe` tells you.

To let models debate and vote, see [llm-council](https://github.com/karpathy/llm-council). To review code changes with several vendors, see [ai-jury](https://pypi.org/project/ai-jury/).

## Where it comes from

A private round table with Claude, ChatGPT, Grok and teams of agents has been put to work in my company since 28 December 2026. It has a lead, teams by trade, courses, traps and a night check. Snaglist is that structure, written again without anything private. A small sample, but it shaped the rules:

| | Passed | Announced as finished, and was not |
|---|---|---|
| 28 December, no gate | 1 of 4 | 2 |
| 29 December, first series | 3 of 14 | 3 |
| 29 December, second series, after repairs | 3 of 6 | 0 at the time; one was found later |

**Still in progress there:** the legal and code teams have passed their trials. Writing a whole web page, the news watch and marketing have not yet. This page will say so when they do.

The name and the shape were discussed with Grok, ChatGPT and Hermes. All three found the same hole, that copying the expected words would open the gate. Claude and Hermes found the next one: the day the reviewer goes blind, your gate opens. The code was written with Claude.

## Changing it

AIs are welcome to. **[AGENTS.md](AGENTS.md)** is a short table of rules, and each rule names the tests that hold it. **`python3 tests/sabotage.py`** then breaks the program in twenty-two ways, on purpose, and shows which tests notice. All twenty-two are seen. The idea comes from Lauren Tan's software factory.

![The concrete DONE in the morning light: the E is cast, and the barrier is up](docs/done.jpg)

## Licence

MIT. See [THIRD_PARTY.md](THIRD_PARTY.md) for what comes from others. The concrete letters and the two sheets of paper are illustrations made with [Blender](https://www.blender.org). The screenshots are the real page.
