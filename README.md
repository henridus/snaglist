![A concrete DONE at dusk behind a closed barrier. The E is still being cast, and a sign says "1 snag left"](docs/hero.jpg)

# Snaglist

**Don't use Snaglist if you like hearing "done".**

It lets one AI do the work and an AI from a rival company review it. Neither is allowed to say the job is finished. A small program with no AI inside says it, and it is not easily impressed.

## Your reviewer found nothing wrong. Be worried.

I run an earthworks company, not a software company. On a site, the crew that did the work does not sign its own handover: someone else walks round with a snag list, and one open snag blocks everything. At the end of December 2026 I put several AIs to work on my own jobs, and kept hearing "it's done". So the one that checks the others was tested too, with a page that had four errors planted on purpose.

- **29 December, evening.** It found all four.
- **30 December, morning. The same page.** It found none. Its report said it had read the file in full, and ended with "nothing to report".

Another agent found the four errors both times. They were there to be seen.

![The same letter twice: four errors circled in orange on the left, "Nothing to report" stamped on the right](docs/same-page.jpg)

Going through the logs, we found out why: the second time, it had checked what the other agents said about the page, and not the page. Its report did not show it. From the outside, a reviewer that has stopped seeing looks exactly like a reviewer with nothing to say.

The same morning, another agent signed its report "FINISHED - FINAL". The third line of that report says that not everything had passed.

## So the reviewer gets tested too

When a reviewer accepts a job on a subject that has a drill, Snaglist hands it another text straight away, with errors planted on purpose. It is not told.

- It finds them all: its "accepted" counts.
- It misses one: its "accepted" is void, the snags it closed are open again, it loses its seat, and the same work goes to another reviewer. If nobody else can review, the job stops and stays refused.

![In the demo, dogwood accepts a report titled FINISHED - FINAL, then finds 0 of 4 planted errors. The gate stays closed](docs/blind-reviewer.png)

## See it refuse, in one minute

Python 3.11 or newer. No key, no account.

```
uvx --from git+https://github.com/henridus/snaglist snaglist demo
```

Without `uv`: `git clone https://github.com/henridus/snaglist && cd snaglist && python3 -m snaglist demo`.

It replays the "FINISHED - FINAL" case and three other small jobs, then writes `snaglist-demo/snaglist.html`, the page in the pictures. The AI replies of the demo are scripted; the rules and the gate are the real ones.

![Round 2: the author said done, the reviewer accepted, and the gate stays closed because the outdated rule is still at the bottom of the letter](docs/gate-closed.png)

This is another job of the demo. The outdated rule was fixed at the top of the letter and left at the bottom. The author said "done". The reviewer said "accepted". A few lines of ordinary code read to the end.

## The rules

1. **Nobody reviews their own family.** Grok's work goes to ChatGPT or Claude, never to another Grok. `table.toml` says who does and who reviews, by subject. A table that breaks this rule does not load.
2. **Nobody is trusted on their word.** A command-line member is called only if it has answered a sum it could not have prepared, less than seven days ago. A failed call takes its seat away until the next probe.
3. **A review is a form, not a chat.** 300 words at most. "Accepted" with a remark written underneath is sent back.
4. **A snag quotes the exact words that are wrong.** It closes when the reviewer closes it *and* those words are gone from the whole text. If they come back, so does the snag.
5. **A reviewer that accepts is drilled at once.** Miss one planted error and the acceptance is void. You can also drill on demand: `snaglist drill example-lane grok claude`. The starter comes with one text, switched on for writing; write your own, because a text that never changes ends up known.
6. **Only the gate writes "done".** It is a program, with no model inside. It checks the families, the forms, the snags, and what you asked it to check before the work started.
7. **"Done" can be lost.** The gate keeps a fingerprint of every file it relied on. Change one word and `snaglist verify JOB` says so.
8. **Early "dones" are counted**, by member. So are the gate's own mistakes: `snaglist dispute JOB "why"`.

The author is never told which words the gate expects. Otherwise it would only have to copy them. When one of your own tests fails, it does get the test's message, as any developer would.

![The concrete DONE in the morning light: the E is cast, and the barrier is up](docs/done.jpg)

## With real AIs

On 30 December 2026 I ran it live with ChatGPT, Claude and Grok, on invented sites.

- **Nine jobs, before the drill existed: seven done, two refused.** They were started by a short script around the same modules. Both refusals showed the same fault in the program. The reviewer had quoted the right total among the wrong words, and a right total never disappears, so the snag could not close. The review form and the program were changed since. [What broke, and what changed](examples/live-runs.md).
- **Fifteen drills: fourteen found all four errors.** The fifteenth handed in a form the program could not use. Nobody was caught blind that day: the drill text is short, and these three do well on it.
- **One full exchange, unedited.** ChatGPT writes an offer from a request with two traps, Grok recomputes it (its note is in French, my language). The prompts, the replies and the decision are in [`examples/recorded`](examples/recorded). Check it yourself: `python3 -m snaglist --root examples/recorded verify three-trenches`

![ChatGPT's offer, accepted by Grok, on an invented site](docs/recorded-run.png)

## Use it with your own AIs

```
pip install .
mkdir my-table && cd my-table
snaglist init          # writes table.toml and a first job
snaglist probe         # who really answers?
snaglist run first-job
snaglist page          # writes snaglist.html
```

The starter table calls `grok`, `claude` and `codex` from the command line, with their own sign-in, in an empty folder. You need two of them, from different families. Any other program that reads a prompt and prints an answer works too. For a chat without a command line, give the member an `inbox`: Snaglist writes the message to a file, you paste it, you save the answer, you run the command again.

A job is a folder:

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

The facts go in `materials/`. In a script or in CI, use the gate alone: `snaglist gate JOB --json`. Exit code 0 means done, 1 means refused, 2 means it could not decide.

## What it does not do

- **It does not know what is true.** If the author, the reviewer and you all miss an error, the gate opens. A test it can run is worth more than a word it can find.
- **The drill does not prove that the reviewer saw *your* errors.** It shows that it could still see, on another text, a moment later. The program reads where the reviewer points, not whether its reason is right. It costs one more call each time a reviewer accepts.
- **Rephrasing can hide a snag.** The gate looks for the quoted words. If the author says the same wrong thing differently and the reviewer closes the snag, it passes.
- **A right text can contain the wrong words.** "The 2019 rules are no longer valid" still says "2019 rules". Then the reviewer has to withdraw the snag and give a reason, and the page shows it.
- **Fingerprints are not signatures.** They catch changes and careless forgeries. A program that can write to the whole folder can forge the whole folder.
- **`--allow-run` runs code an AI wrote**, on your computer, with your rights. It is off unless you ask. Use a container for work you do not trust. Such code can also cheat your test, for example by ending the program early.
- **It is not a council.** Models do not vote here. If you want them to debate, see [llm-council](https://github.com/karpathy/llm-council). To review code changes with several vendors, see [ai-jury](https://pypi.org/project/ai-jury/).
- **What has been tested:** the 71 tests, the demo, the recorded exchange, the nine live jobs and the fifteen live drills, [all listed here](examples/live-runs.md). The drill was run live on its own; inside a job it has only been tested with scripted replies. The starter commands for Claude and ChatGPT were used live. Grok was called through T3 Code, and through Cursor for the recorded exchange: its own command was only checked against the Grok CLI 1.0.122, because that CLI is not installed and signed in where my AIs run. If a command fails, `probe` tells you.
- **It can refuse a right text.** That happened twice in the nine live jobs, when a reviewer quoted words that were allowed to stay. The form and the program were corrected since; it can still happen, and a wrong refusal costs less than a wrong "done".

## How this repository lets AIs change it

**[AGENTS.md](AGENTS.md)** is a short table of rules, and each rule names the tests that hold it. **`python tests/sabotage.py`** then breaks the program in nine ways, on purpose, and shows which tests notice. Our first set of tests noticed four of the nine; this one notices all nine. The idea comes from Lauren Tan's software factory. We tried more of it and kept the part that found something.

## Planned: the round table

**Not built yet.** Today a job seats two: one AI does, one reviews. The next step is to let the whole table speak before the work starts.

1. Every member gets the same question and answers alone, on a short form: position, three reasons at most, the main risk, and what would change its mind.
2. Everyone then reads the other answers without the names, and may change position once, saying why.
3. A person decides. Disagreements are shown, not averaged, and no vote replaces the decision.
4. The decision becomes the request of a job. The objections that were not answered become its first snags, so the gate cannot open over them.

The private table already works a little like this, with the messages carried by an agent: that is how the name of this project was chosen. This section will move up when the program does it alone.

## Where the rules come from

Before this version, a private table with Claude, ChatGPT, Grok and a team of agents did real work for three days, from 28 to 30 December 2026. A small sample, but it shaped most of the rules.

| | Passed | Announced as finished, and was not |
|---|---|---|
| 28 December, no gate | 1 of 4 | 2 |
| 29 December, first series | 3 of 14 | 3 |
| 29 December, second series, after repairs | 3 of 6 | 0 |

Then the gate itself was wrong. A checking agent had found that a text cited a retired standard, the final text kept the citation, and the gate opened. Rule 4 exists because of that text. Rule 5 exists because of the morning of the 30th.

That private table is a separate program and stays private. This one was written from its lessons, and carries no real job, client or address.

The name and the shape of this version were discussed with Grok, ChatGPT and Hermes. All three found the same hole, that copying the expected words would open the gate, and that is why the author never sees them. For this version, four AIs were asked what would make them distrust the project. Claude and Hermes both answered: the day the reviewer goes blind, your gate opens. The drill is the reply. The code was written with Claude.

The pictures with the concrete letters and the two sheets of paper are illustrations made with [Blender](https://www.blender.org); the letter on them is the invented one of the drill. The screenshots are the real page.

## Licence

MIT. See [THIRD_PARTY.md](THIRD_PARTY.md) for what comes from others.
