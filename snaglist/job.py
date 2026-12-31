"""Reading a job folder. Everything the gate knows comes from these files."""
import hashlib
import json
import re
import tomllib
from pathlib import Path

from . import council, review


TAKEN = ("round.json", "review.md", "gate.json")


class JobError(ValueError):
    pass


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Job:
    def __init__(self, root, ident, folder="jobs"):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", ident):
            raise JobError(f"job name {ident!r}: use small letters, digits and dashes")
        self.root, self.id, self.dir = Path(root), ident, Path(root) / folder / ident
        try:
            self.spec = tomllib.loads((self.dir / "job.toml").read_text("utf-8"))
        except FileNotFoundError:
            raise JobError(f"no job.toml in {self.dir}") from None
        except tomllib.TOMLDecodeError as e:
            raise JobError(f"{ident}/job.toml: {e}") from None
        missing = [k for k in ("title", "subject", "ask", "deliverable") if not self.spec.get(k)]
        if missing:
            raise JobError(f"{ident}/job.toml: missing {', '.join(missing)}")
        if not re.fullmatch(r"[\w][\w.-]*", self.spec["deliverable"]):
            raise JobError(f"{ident}/job.toml: deliverable must be a plain file name")
        if self.spec["deliverable"].casefold() in TAKEN:
            raise JobError(f"{ident}/job.toml: {self.spec['deliverable']} is a name the program uses itself")
        for c in self.spec.get("check", []):
            if len(c) != 1 or next(iter(c)) not in ("contains", "lacks", "run"):
                raise JobError(f"{ident}/job.toml: a check is one of contains, lacks, run")

    def needs_run(self):
        return any("run" in c for c in self.spec.get("check", []))

    @property
    def max_rounds(self):
        return int(self.spec.get("rounds", 3))

    def round(self, n):
        return self.dir / "rounds" / str(n)

    def work_path(self, n):
        return self.round(n) / self.spec["deliverable"]

    def record(self, n):
        p = self.round(n) / "round.json"
        return json.loads(p.read_text("utf-8")) if p.is_file() else {}

    def save(self, n, **changes):
        self.round(n).mkdir(parents=True, exist_ok=True)
        (self.round(n) / "round.json").write_text(
            json.dumps({**self.record(n), **changes}, indent=1, ensure_ascii=False) + "\n", "utf-8")

    def materials(self):
        d = self.dir / "materials"
        return sorted(p for p in d.rglob("*") if p.is_file() and not p.is_symlink()) if d.is_dir() else []

    def material_texts(self):
        for p in self.materials():
            try:
                yield p.relative_to(self.dir).as_posix(), p.read_text("utf-8")
            except UnicodeDecodeError:
                raise JobError(f"{p} is not a text file; materials must be text") from None

    def reviewed(self):
        """Rounds that have both a work and a review, in order, as (n, work, review, errors)."""
        out, known, n = [], len(council.reservations(self)), 1
        while self.work_path(n).is_file() and (self.round(n) / "review.md").is_file():
            work = self.work_path(n).read_text("utf-8")
            r, errors = review.parse((self.round(n) / "review.md").read_text("utf-8"))
            errors = errors + review.fits(r, work, {f"S{i + 1}" for i in range(known)})
            known += len(r["snags"])
            if self.record(n).get("drill", {}).get("missed"):
                r = {**r, "closed": [], "withdrawn": {}}  # a reviewer that has stopped seeing closes nothing
            out.append((n, work, r, errors))
            n += 1
        return out

    def ledger(self, before=None, extra=()):
        """The snags, from the opinions on. `before`: only the rounds before that one. `extra`: a (work, review) not saved yet."""
        rounds = [(work, r) for n, work, r, _ in self.reviewed() if before is None or n < before]
        return review.ledger([*rounds, *extra], council.reservations(self))

    def gate(self):
        p = self.dir / "gate.json"
        return json.loads(p.read_text("utf-8")) if p.is_file() else None

    def dispute(self):
        p = self.dir / "dispute.json"
        return json.loads(p.read_text("utf-8")) if p.is_file() else None

    def seal(self):
        """Fingerprints of everything the decision rests on. Changing one breaks the 'done'."""
        files = [self.dir / "job.toml", *self.materials(), *self.dir.glob("council.json")]
        files += [p for p in (self.dir / "checks").rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        for n, *_ in self.reviewed():
            files += [self.work_path(n), self.round(n) / "review.md", self.round(n) / "round.json"]
        return {p.relative_to(self.dir).as_posix(): sha(p) for p in sorted(files)}


def every(root):
    d = Path(root) / "jobs"
    return [Job(root, p.name) for p in sorted(d.iterdir()) if (p / "job.toml").is_file()] if d.is_dir() else []
