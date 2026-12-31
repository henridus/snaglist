# What comes from others

| What | Where it is used | Source and licence |
|---|---|---|
| The idea that a proof expires | `PROOF_DAYS` in `snaglist/table.py` | [OpenFactory](https://github.com/AgentlyLabs/OpenFactory) 1.24.0, MIT, Copyright (c) 2026 Agently. The idea was rewritten; no code was copied. |
| The format of a course, and refusing one that can end unchecked | `snaglist/course.py`, `snaglist/*/courses/` | [OpenFactory](https://github.com/AgentlyLabs/OpenFactory) 1.24.0, MIT, Copyright (c) 2026 Agently. Written again after its workflows; its licence is in `licenses/OpenFactory.txt`. |
| The checks on a goal, and on the instructions the AIs read | `snaglist/goals.py`, `snaglist/instructions.py` | [OpenFactory](https://github.com/AgentlyLabs/OpenFactory) 1.24.0, MIT, Copyright (c) 2026 Agently. Written again after its goals and its audit, with one rule added: a goal is done only with a job the gate accepts. |
| The fence around a test, `fence.py` | `snaglist/spool/`, used by `snaglist/enclosure.py` | [Spool](https://github.com/ashlrai/spool) 0.1.59, MIT, Copyright (c) 2026 AshlrAI, Inc. **Their code**, with the option `--only` added; the change is in `fence.patch`. |
| Grouping refusals that have the same reason, `ci_failure_grouping.py` | `snaglist/spool/`, used by `snaglist/again.py` | Spool, same version and licence. **Their code, unchanged.** |
| Never starting the same work twice | `alone` in `snaglist/again.py` | The idea is Spool's. Written here with a lock of the system; no code was copied. |
| What a reviewer is told about a snag and a test | `review_prompt` in `snaglist/runner.py` | The idea is OpenFactory's: an exact place, a case that fails, and "would this test pass without the work?" |
| Barlow Semi Condensed typeface | embedded in the page, `snaglist/fonts/` | [The Barlow Project Authors](https://github.com/jpt/barlow), SIL Open Font License 1.1, full text in `snaglist/fonts/OFL.txt` |

The pictures `docs/hero.jpg`, `docs/done.jpg`, `docs/same-page.jpg` and `docs/social.jpg` were modelled for this project and rendered with [Blender](https://www.blender.org), with no stock image.

Not included, only mentioned or used beside it: Grok Build, Claude Code and Codex are the products of xAI, Anthropic and OpenAI. This project is not affiliated with them. The private version of this table runs inside [T3 Code](https://t3.codes); none of its code is here.
