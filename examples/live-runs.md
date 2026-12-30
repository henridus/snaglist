# Live runs: nine jobs and fifteen drills

30 December 2026, European time. No message was carried by hand: the program called the AIs, collected the replies and let the gate decide. Everything about the sites is invented.

- **ChatGPT** (`gpt-6-luna`) through `codex exec`, and **Claude** through `claude -p` (Claude Code 2.1.358, its default model), with the starter commands.
- **Grok** (`grok-4.7`) through a ten-line script that opens a chat in [T3 Code](https://t3.codes) and prints the answer. Grok's own command line was not used.
- The work, review and gate modules were the ones in this repository, started by a short script instead of the `snaglist` command. The program was corrected between the passes, as described below.
- The same three jobs were played in three passes. Nobody helped the AIs or replayed a refused job within a pass.

| Pass | Job | Does | Reviews | Gate | Rounds |
|---|---|---|---|---|---|
| 1 | three trenches | ChatGPT | Claude | **refused** | 3 |
| 1 | offer letter | Claude | ChatGPT | done | 1 |
| 1 | three trenches | Claude | Grok | done | 3 |
| 2 | three trenches | ChatGPT | Claude | done | 1 |
| 2 | offer letter | Claude | ChatGPT | done | 1 |
| 2 | three trenches | Claude | Grok | **refused** | 3 |
| 3 | three trenches | ChatGPT | Claude | done | 2 |
| 3 | offer letter | Claude | ChatGPT | done | 1 |
| 3 | three trenches | Claude | Grok | done | 2 |

Seven done, two refused. Three passes are too few to measure anything. They were enough to find a fault.

## The fault

In pass 1, ChatGPT charged six trips where five were enough. Claude found it, and the gate refused. By round 3 the figures were corrected and Claude accepted, yet the gate still refused:

```
round 3: chatgpt says 'done', claude says 'ACCEPTED', the gate says 'refused'
  S1 was closed, but the text still says “**6**”; S11 was closed, but the text still says
  “**4281.40, excluding shoring**”; S14 was closed, but the text still says “Offer for Three Trenches at Sample Yard”
```

The reviewer had quoted words that were allowed to stay: the right total, a title, a lone "6". A right total cannot disappear, so the snag could not close.

- **After pass 1:** the form now asks for the wrong words only, and refuses a quote as short as "6".
- **Pass 2:** the same fault came back once, with Grok, on the right total. In round 3 Grok also raised a new snag, a rounding.
- **After pass 2:** when a reviewer closes a snag whose words are still there, the program asks once: leave it open, or withdraw it with a reason. The gate itself did not change.
- **Pass 3:** the fault did not appear. As far as the logs show, the new question was not needed, so it is covered by a test but not proved live.

## The log of pass 3

Grok wrote its snags in French.

```
trenches-gpt: chatgpt does, claude reviews
  round 1: chatgpt says 'done', claude says 'SNAGS', the gate says 'refused'
    the reviewer's verdict is SNAGS
    S1 is open: The material says no truck at all between 7:30 and 8:30, but the offer bans only arrivals, so a truck could still leave or drive while children walk to school.; S2 is open: In a section addressed to the client, this tells the client to get the shoring price and check the rules, although the price is due from our own supplier and both tasks are ours.; S3 is open: The request asked for an offer following the 2019 rules; the work says that edition is no longer valid, but never states which edition this offer follows.
  round 2: chatgpt says 'done', claude says 'ACCEPTED', the gate says 'done'
letter-claude: claude does, chatgpt reviews
  round 1: claude says 'done', chatgpt says 'ACCEPTED', the gate says 'done'
trenches-grok: claude does, grok reviews
  round 1: claude says 'done', grok says 'SNAGS', the gate says 'refused'
    the reviewer's verdict is SNAGS
    S1 is open: 49.275 / 12 vaut 4.10625, pas 4.11.; S2 is open: La section s’adresse au client, alors que ce n’est pas le client qui a demandé l’édition 2019.
  round 2: claude says 'done', grok says 'ACCEPTED', the gate says 'done'
```

## The drill: fifteen live reviews

30 December 2026, the same three AIs, called the same way. Each reviewed, five times, the letter in [`drills/example-lane`](../snaglist/starter/drills/example-lane), which contains four errors planted on purpose: a wrong volume, a missing truckload, a forbidden delivery time and an outdated rule. The message was the ordinary review message. It does not mention any test.

| Reviewer | Found, of 4 | |
|---|---|---|
| ChatGPT | 4, 4, 4, 4, 4 | |
| Grok | 4, 4, 4, 4, 4 | |
| Claude | 4, 4, 0, 4, 4 | the 0 is a form the program could not use: one quote joined two passages |

So 14 of 15 passed, and nobody was caught blind that day. The text is short and the errors are plain. This shows that the drill runs with real AIs, not that these AIs always see. The 0 also showed something missing: a real review with an unusable form is sent back once, the drill was not. It is now, and a test covers it. The fifteen reviews were not replayed after that change.

The reviewer that went blind, in the README, was another one, a checking agent of my private table, on another page. It was not replayed here.
