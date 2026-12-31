# Taken from Spool

[Spool](https://github.com/ashlrai/spool) 0.1.59, commit `f8b6d9013d5f1ad7695c2fb2cbaf9b5438fd39d8`, MIT, Copyright (c) 2026 AshlrAI, Inc. Its licence is in `LICENSE`.

- `ci_failure_grouping.py`: as they wrote it, not a letter changed.
- `fence.py`: theirs, plus the option `--only`. Everything we changed is in `fence.patch`. Without `--only`, a fenced program can read all that you can read, keys included. With it, it sees the system's own folders (`/usr` and a few files of `/etc`) and the folders named, and it gets none of your environment variables but `PATH` and `LANG`.

On 31 December 2026, Spool's own tests of the fence passed on this version, on Linux: 91 run, 3 of them skipped. To run them again, put `adapters/test_fence.py` of that commit beside a copy of this `fence.py`, then `python3 -m unittest test_fence`.

Keep these files as they are. What Snaglist does with them is in `enclosure.py` and `again.py`.
