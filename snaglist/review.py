"""The review form, and the ledger of snags it feeds. A review that hides a snag is not a review."""
import re

MAX_WORDS = 300
FORM = """Verdict: ACCEPTED or SNAGS
Closed: the numbers of earlier snags that are really fixed, such as S1, S3. Or: none
Withdrawn: a number and the reason, only if an earlier snag was your mistake. Or: none
Checked: one sentence on what you compared with what
Snags:
- quote: "exact wrong words copied from the work, all of which must disappear" | problem: what is wrong, in one sentence
- quote: none | problem: what the work leaves out or must explain, or a fault in words that may stay, such as capitals"""


def norm(text):
    """Same words, whatever the spacing, line breaks, case, quote marks or Markdown emphasis."""
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "\u00a0": " ", "\u202f": " "}))
    text = re.sub(r"[*`]|(?<!\w)_|_(?!\w)", "", text)
    return re.sub(r"\s+", " ", text).strip().casefold()


def says(text, quote):
    """True if the text contains the quoted words, not merely a longer word or number: 48 is not in 48.5."""
    q = norm(quote)
    if not q:
        return False
    before = r"(?<!\w)(?<!\d[.,'])" if q[0].isdigit() else r"(?<!\w)" if q[0].isalnum() else ""
    after = r"(?!\w)(?![.,']\d)" if q[-1].isdigit() else r"(?!\w)" if q[-1].isalnum() else ""
    return bool(re.search(before + re.escape(q) + after, norm(text)))


def closures(value):
    """S1, S3 or none. Anything else, such as "S1 is still missing", closes nothing. Returns (numbers, ok)."""
    value = norm(value).strip(" .")
    if value == "none":
        return [], True
    if not re.fullmatch(r"s\d+((\s*,\s*|\s+and\s+|\s+)s\d+)*", value):
        return [], False
    return ["S" + n for n in re.findall(r"\d+", value)], True


def withdrawals(value):
    """S2, the reason; S3, the reason. Or none. Returns ({number: reason}, ok)."""
    if norm(value).strip(" .") == "none":
        return {}, True
    found = {}
    for part in re.split(r";\s*", value.strip()):
        m = re.fullmatch(r"S(\d+)\b[\s,:(-]*(.*)", part, re.I)
        if not m:
            return {}, False
        found["S" + m.group(1)] = m.group(2).strip()
    return found, True


def parse(text):
    """Returns (review, errors)."""
    r = {"verdict": "", "closed": [], "withdrawn": {}, "checked": "", "snags": []}
    errors, seen = [], set()
    for line in text.splitlines():
        line = re.sub(r"^[\s>#*]*(?=(?:Verdict|Closed|Withdrawn|Checked|Snags)\b)", "", line).strip()
        m = re.match(r"(Verdict|Closed|Withdrawn|Checked|Snags)\**\s*:\s*\**\s*(.*)", line)
        if m:
            key, value = m.group(1).lower(), m.group(2).strip()
            if key in seen:
                errors.append(f"{m.group(1)} appears twice")
            seen.add(key)
            if key == "verdict":
                r["verdict"] = value.strip("*. ").upper()
            elif key in ("closed", "withdrawn"):
                r[key], ok = (closures if key == "closed" else withdrawals)(value)
                if not ok:
                    errors.append(f"unreadable {m.group(1)} line: {value[:80]!r}")
            elif key == "snags" and norm(value).strip(" .") not in ("", "none"):
                errors.append(f"unreadable snag: {value[:80]}")
            elif key == "checked":
                r["checked"] = value
            continue
        if not line or line.startswith("```") or ("snags" in seen and norm(line).strip("- .") == "none"):
            continue
        if "snags" not in seen:
            errors.append(f"outside the form: {line[:80]}")
        else:
            m = re.match(r"[-*]\s+quote:\s*(.+?)\s*\|\s*problem:\s*(.+)", line, re.I)
            if not m:
                errors.append(f"unreadable snag: {line[:80]}")
                continue
            quote = m.group(1).strip()
            quote = "" if norm(quote).strip('" .') == "none" else re.sub(r'^["“«]\s*|\s*["”»]$', "", quote)
            r["snags"].append({"quote": quote, "problem": m.group(2).strip()})
    errors += [f"{k.capitalize()} is missing" for k in ("verdict", "closed", "checked", "snags") if k not in seen]
    if "verdict" in seen and r["verdict"] not in ("ACCEPTED", "SNAGS"):
        errors.append(f"unknown verdict {r['verdict']!r}")
    if r["verdict"] == "ACCEPTED" and r["snags"]:
        errors.append("ACCEPTED with a snag written underneath")
    if r["verdict"] == "SNAGS" and "snags" in seen and not r["snags"]:
        errors.append("SNAGS without a new snag: repeat what is still wrong")
    if not r["checked"] and "checked" in seen:
        errors.append("Checked is empty")
    errors += [f"{n} withdrawn without a reason" for n, why in r["withdrawn"].items() if len(why) < 5]
    if len(text.split()) > MAX_WORDS:
        errors.append(f"{len(text.split())} words, {MAX_WORDS} at most")
    return r, errors


def fits(review, work, known):
    """Errors that show the reviewer did not read this text, or answers about snags nobody raised."""
    errors = [f"the quote {s['quote'][:60]!r} is not in the work" for s in review["snags"]
              if s["quote"] and not says(work, s["quote"])]
    errors += [f"the quote {s['quote']!r} is too short" for s in review["snags"] if s["quote"] and len(norm(s["quote"])) < 3]
    return errors + [f"{n} was never raised" for n in [*review["closed"], *review["withdrawn"]] if n not in known]


def ledger(rounds, first=()):
    """Replays every round. `rounds` is a list of (work, review). Nothing is taken from a saved status.
    `first` holds the snags raised before the work, by the opinions.

    A snag with a quote closes only when the reviewer closes it AND the quoted words are gone.
    """
    snags = {s["id"]: dict(s) for s in first}
    for i, (work, r) in enumerate(rounds, 1):
        for n in r["closed"]:
            if n in snags and snags[n]["state"] != "withdrawn":
                snags[n].update(state="closed", closed_in=i)
        for n, why in r["withdrawn"].items():
            if n in snags:
                snags[n].update(state="withdrawn", closed_in=i, why=why)
        for s in r["snags"]:
            n = f"S{len(snags) + 1}"
            snags[n] = {"id": n, "raised_in": i, "state": "open", **s}
        for s in snags.values():
            if s["state"] == "closed" and s["quote"] and says(work, s["quote"]):
                s["state"] = "still there"
    return list(snags.values())
