"""Mark the reader against notices labelled by hand.

Each labelled file has one row per notice: a fingerprint of the text, the period, and the
answer. The surnames in the answers are sealed, because one row is one real person. The seal
lets the reader's answer be checked without the file saying who changed their name to what.
To mark the reader you need the notices themselves, which `python -m formerly build` collects.
"""

import csv
import hashlib
import json
import random
from collections import Counter
from math import sqrt
from pathlib import Path

from .read import letters, read

FIELDS = ("id", "period", "kind", "old", "new", "who", "naturalised")
PERIODS = (("1910-20", 1910, 1920), ("1921-38", 1921, 1938), ("1939-45", 1939, 1945), ("1946-60", 1946, 1960))


def period(date):
    return next(name for name, first, last in PERIODS if first <= int(date[:4]) <= last)


def interval(hits, n, z=1.96):
    """Wilson 95% interval for a proportion, as percentages."""
    p, d = hits / n, 1 + z * z / n
    middle, half = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * (middle - half), 1), round(100 * (middle + half), 1)


def seal(notice, surname):
    """A one-way stamp of a surname, different for every notice. It hides names from readers and
    search engines. It isn't encryption: somebody patient with a list of surnames could undo it."""
    return hashlib.sha256(f"{notice} {letters(surname)}".encode()).hexdigest()[:16]


def draw(notices, out, labelled, seed, per_period=60):
    """Pick notices nobody has labelled yet, the same number from each period, with the answers left blank."""
    used = {row["id"] for path in Path(labelled).glob("*.csv") for row in csv.DictReader(open(path, encoding="utf8", newline=""))}
    with open(notices, encoding="utf8") as f:
        fresh = {row["id"]: row for row in map(json.loads, f) if row["id"] not in used}
    rng, rows = random.Random(seed), []
    for name, first, last in PERIODS:
        rows += rng.sample([r for r in fresh.values() if first <= int(r["date"][:4]) <= last], per_period)
    rng.shuffle(rows)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf8", newline="") as g:
        sheet = csv.writer(g, lineterminator="\n")
        sheet.writerow(FIELDS + ("text",))
        sheet.writerows((r["id"], period(r["date"]), "", "", "", "", "", r["text"]) for r in rows)
    return f"{len(rows)} notices to label in {out}. Read them before you run the reader on them."


def seal_labels(plain, sealed):
    """Turn a private file of labels into one that can be public."""
    with open(plain, encoding="utf8", newline="") as f, open(sealed, "w", encoding="utf8", newline="") as g:
        rows = csv.DictReader(f)
        out = csv.DictWriter(g, FIELDS, extrasaction="ignore", lineterminator="\n")
        out.writeheader()
        for row in rows:
            for side in ("old", "new"):
                row[side] = "/".join(seal(row["id"], option) for option in row[side].split("/") if option)
            out.writerow(row)


def agrees(got, row, side):
    """A label may allow more than one answer, split by slashes."""
    return seal(row["id"], got) in row[side].split("/")


def mark(labels, notices):
    """Compare the reader with the labels. Returns the counts and a list of every disagreement."""
    text = {}
    with open(notices, encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            text.setdefault(row["id"], row["text"])
    with open(labels, encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    counts, wrong = Counter(), []
    for row in rows:
        if row["id"] not in text:
            counts["not found in the notices"] += 1
            continue
        got = read(text[row["id"]])
        gave_a_pair = got.kind == "surname"
        counts["labelled"] += 1
        if row["kind"] == "surname":
            counts["changes"] += 1
            if not gave_a_pair:
                outcome = "missed"
            elif agrees(got.old, row, "old") and agrees(got.new, row, "new"):
                outcome = "right"
                counts["description right"] += got.who == row["who"]
            else:
                outcome = "wrong"
        else:
            outcome = "false alarm" if gave_a_pair else "rightly left alone"
        counts[outcome] += 1
        if outcome in ("missed", "wrong", "false alarm"):
            wrong.append((outcome, row, got))
    return counts, wrong


def report(labels, notices):
    c, wrong = mark(labels, notices)
    given = c["right"] + c["wrong"] + c["false alarm"]
    lines = [
        f"{c['labelled']} paragraphs labelled by hand, {c['changes']} of them real changes of surname",
        f"both surnames right   {c['right']} of the {given} pairs it gave   "
        f"{100 * c['right'] / given:.1f}%  (95% interval {'-'.join(map(str, interval(c['right'], given)))})",
        f"changes it found      {c['right']} of the {c['changes']} there      "
        f"{100 * c['right'] / c['changes']:.1f}%  (95% interval {'-'.join(map(str, interval(c['right'], c['changes'])))})",
        f"description right     {c['description right']} of {c['right']}",
    ]
    if c["not found in the notices"]:
        lines.append(f"WARNING: {c['not found in the notices']} labelled paragraphs were not in the notices file")
    for outcome, row, got in wrong:
        lines.append(f"  {outcome}: {row['id']} {row['period']}  read as {got.old or '?'} > {got.new or '?'} ({got.kind})")
    return "\n".join(lines)
