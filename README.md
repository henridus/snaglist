# Snaglist

**AIs from rival families do the work and review it. A plain program is the only one allowed to say "done".**

On a building site, the crew that did the work does not sign its own handover. Someone else walks the site and writes the snag list, and an open snag blocks the handover. I run an earthworks company, and I got tired of AIs telling me "it's done" when it was not. So I gave my AIs the same rule.

![Round 2 of the demo: the author said done, the reviewer accepted, and the gate stays closed because the refuted words are still in the letter](docs/gate-closed.png)

Look at the picture. The author said "done". The reviewer said "accepted". Both were wrong: the outdated rule was fixed at the top of the letter and left at the bottom. No model caught it. A few lines of ordinary code did.

## Try it in one minute

Python 3.11 or newer. No key, no account, nothing else to install.

```
git clone https://github.com/henridus/snaglist
cd snaglist
python3 -m snaglist demo
```

It plays three small jobs and writes `snaglist-demo/snaglist.html`, the page in the pictures. In the demo the AI replies are scripted; the rules and the gate are the real ones. Then change one word in the accepted letter and ask again:

```
python3 -m snaglist --root snaglist-demo verify trench-letter
```

The "done" falls.

## The rules

1. **Nobody reviews their own family.** Grok's work goes to ChatGPT or Claude, never to another Grok. `table.toml` says who does and who reviews, by subject. A table that breaks this rule does not load.
2. **Nobody is trusted on their word.** A command-line member is called only if it has answered a sum it could not have prepared, less than seven days ago. A failed call takes its seat away until the next probe.
3. **A review is a form, not a chat.** 300 words at most. "Accepted" with a remark written underneath is sent back.
4. **A snag quotes the exact words that are wrong.** It closes when the reviewer closes it *and* those words are gone from the whole text. If they come back, so does the snag.
5. **Only the gate writes "done".** It is a program, with no model inside. It checks the families, the forms, the snags, and what you asked it to check before the work started.
6. **"Done" can be lost.** The gate keeps a fingerprint of every file it relied on. Change one and `verify` says so.
7. **Early "dones" are counted**, by member. So are the gate's own mistakes: `snaglist dispute JOB "why"`.

The author is never told which words the gate expects. Otherwise it would only have to copy them. When one of your own tests fails, it does get the test's message, as any developer would.

![The gate is open: no snag is left](docs/gate-open.png)

## A real run, with ChatGPT and Grok

![ChatGPT's offer, accepted by Grok, on an invented site](docs/recorded-run.png)

The demo shows what goes wrong. This one shows a clean pass. On 30 December 2026, ChatGPT (`gpt-6-luna`) wrote an offer for three trenches on an invented site, and Grok (`grok-4.7`) recomputed and reviewed it.

The request had two traps. It asked for rules that are out of date, and one price was missing. ChatGPT saw both, invented nothing, and got every figure right. Grok accepted in one round. The gate found the total worked out beforehand and opened.

Hermes, a third agent of mine, carried the messages between their chats; it has no seat in this version. Grok wrote one line of its review in French, my language: it says it recomputed every volume, trip, cost, tax and rounding. The prompts and the unedited replies are in [`examples/recorded`](examples/recorded). Check the decision yourself:

```
python3 -m snaglist --root examples/recorded verify three-trenches
```

Then the program called the AIs itself: ChatGPT, Claude and Grok, nine jobs in three passes, seven done and two refused. The refusals showed a fault in the program, not only in the texts. [What happened and what changed](examples/live-runs.md).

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
- **Rephrasing can hide a snag.** The gate looks for the quoted words. If the author says the same wrong thing differently and the reviewer closes the snag, it passes.
- **A right text can contain the wrong words.** "The 2019 rules are no longer valid" still says "2019 rules". Then the reviewer has to withdraw the snag and give a reason, and the page shows it.
- **Fingerprints are not signatures.** They catch changes and careless forgeries. A program that can write to the whole folder can forge the whole folder.
- **`--allow-run` runs code an AI wrote**, on your computer, with your rights. It is off unless you ask. Use a container for work you do not trust. Such code can also cheat your test, for example by ending the program early.
- **It is not a council.** Models do not vote here. If you want them to debate, see [llm-council](https://github.com/karpathy/llm-council). To review code changes with several vendors, see [ai-jury](https://pypi.org/project/ai-jury/).
- **What has been tested:** the 39 tests, the demo, the recorded run above, and nine live jobs launched by the program: seven done, two refused, [all listed here](examples/live-runs.md). The starter commands for Claude and ChatGPT were used live. Grok was called through T3 Code: its own command was only checked against the Grok CLI 1.0.122, because that CLI is not installed and signed in where my AIs run. If a command fails, `probe` tells you.
- **It can refuse a right text.** That happened twice in the nine live jobs, when a reviewer quoted words that were allowed to stay. The form and the program were corrected since; it can still happen, and a wrong refusal costs less than a wrong "done".

## Planned: the round table

**Not built yet.** Today a job seats two: one AI does, one reviews. The next step is to let the whole table speak before the work starts.

1. Every member gets the same question and answers alone, on a short form: position, three reasons at most, the main risk, and what would change its mind.
2. Everyone then reads the other answers without the names, and may change position once, saying why.
3. A person decides. Disagreements are shown, not averaged, and no vote replaces the decision.
4. The decision becomes the request of a job. The objections that were not answered become its first snags, so the gate cannot open over them.

The private table already works a little like this, with the messages carried by an agent: that is how the name of this project was chosen. This section will move up when the program does it alone.

## Where the rules come from

Before this version, a private table with Claude, ChatGPT, Grok and a team of agents did real work for two days, 28 and 29 December 2026. A small sample, but it shaped every rule:

- The first 4 runs, without a gate: 2 were announced as finished and were not.
- The next 6 tasks, with a gate: 3 accepted, 3 refused, no false "done".
- Then the gate itself was wrong once. A checking agent had found that a text cited a retired standard, the final text kept the citation, and the gate let it through. Rule 4 exists because of that text.

The name and the shape of this version were discussed with Grok, ChatGPT and Hermes. All three found the same hole, that copying the expected words would open the gate, and that is why the author never sees them. The code was written with Claude.

## Licence

MIT. See [THIRD_PARTY.md](THIRD_PARTY.md) for what comes from others.
