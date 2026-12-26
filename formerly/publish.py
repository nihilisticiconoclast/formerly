"""Write the public files: counts and surnames, never a person.

Some of the people in these notices may still be alive, so nothing here has a first name, an
address, a date finer than a year or a notice number, and no surname appears unless at least
three people share it. Where fewer than three left or took a name, the files say "one or two" and
no more. `check_public` stops the run if any of that slips.
"""

import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import people
from .read import letters
from .score import interval
from .sound import check

ENOUGH = 3               # fewest people behind any published surname or swap
ONE_OR_TWO = -1          # what page.json says instead of a smaller count
WARTIME = range(1939, 1946)
ALPHABET = "abcdefghijklmnopqrstuvwxyz"
OFF_THE_STAIRCASE = (("k", "c"), ("s", "t"))     # the two squares the picture points at


def common_spelling(names):
    """letters-only key -> the way it is usually written."""
    ways = defaultdict(Counter)
    for name, n in names.items():
        ways[letters(name)][name] += n
    return {key: max(sorted(way), key=way.get) for key, way in ways.items()}


def grid(group):
    counts = Counter((c["old_key"][0], c["new_key"][0]) for c in group)
    return [[counts[(old, new)] for new in ALPHABET] for old in ALPHABET]


def square(group, old, new, write):
    """How many went from one letter to another, how many luck would send, and their commonest swap."""
    there = [c for c in group if (c["old_key"][0], c["new_key"][0]) == (old, new)]
    share = [sum(c[key][0] == letter for c in group) / len(group) for key, letter in (("old_key", old), ("new_key", new))]
    (a, b), n = Counter((c["old_key"], c["new_key"]) for c in there).most_common(1)[0]
    assert n >= ENOUGH
    return {"old": old, "new": new, "people": len(there), "luck": round(share[0] * share[1] * len(group)), "swap": [write[a], write[b], n]}


def safe(n):
    return n if n >= ENOUGH else ONE_OR_TWO if n else 0


def born_british(group):
    """Of the people who say how they came to be British: how many there are, and how many were born it."""
    said = [people.nationality(c) for c in group]
    return {"said": sum(map(bool, said)), "born": said.count("born")}


def even_draws(names, size, ordinary, draws=200):
    """Average distance from random over equal-sized samples, so big and small groups can be compared."""
    rng = random.Random(1)
    return sum(people.distance_from_random(rng.sample(names, size), ordinary) for _ in range(draws)) / draws


def summarise(changes, ordinary, readings, notices, exam, coverage):
    """Everything the page and the README quote, in one place."""
    sound = people.describe(changes, ordinary)
    dead = sound.ordinary
    write = common_spelling(Counter(c["old"] for c in changes) + Counter(c["new"] for c in changes) + ordinary)
    groups = {name: people.members(changes, name) for name, _, _ in people.GROUPS}

    table = []
    for name, label, _ in people.GROUPS:
        group = groups[name]
        kept, n = people.kept(group), len(group)
        table.append({"id": name, "label": label, "people": n, "kept": kept, "share": round(100 * kept / n, 1),
                      "interval": interval(kept, n), "luck": round(100 * people.luck(group), 1)})

    size = len(groups["children"])
    took = {name: [c["new_key"] for c in groups[name]] for name in ("children", "single", "hiding")}
    names_taken = {"dead": [[write[k], n] for k, n in dead.most_common(10)]}
    names_taken.update({name: [[write[k], n] for k, n in Counter(keys).most_common(10)] for name, keys in took.items()})

    swaps = Counter((c["old_key"], c["new_key"]) for c in changes if not c["keeps"])
    left, arrived = (Counter(c[side] for c in changes if not c["keeps"]) for side in ("old_key", "new_key"))
    lookup = {}
    for key in sorted(k for k in set(left) | set(arrived) if max(left[k], arrived[k]) >= ENOUGH):
        to = [[write[b], n] for (a, b), n in swaps.most_common() if a == key and n >= ENOUGH][:4] if left[key] >= ENOUGH else []
        lookup[key] = [write[key], safe(left[key]), safe(arrived[key]), to]

    years = defaultdict(Counter)
    for c in changes:
        years[int(c["date"][:4])]["all"] += 1
    for name in ("hiding", "single"):
        for c in groups[name]:
            years[int(c["date"][:4])][name] += 1
            years[int(c["date"][:4])][name + "_kept"] += c["old_key"][0] == c["new_key"][0]

    caught, false_alarm = check(sound.naturalised, dead)
    page = {
        "changes": len(changes), "paragraphs": notices, "readings": sum(r["kind"] == "surname" for r in readings),
        "kept_old_name": sum(c["keeps"] for c in changes), "one_letter": sum(not c["keeps"] and not c["counts"] for c in changes),
        "first_year": min(years), "last_year": max(years), "coverage": coverage,
        "groups": table,
        "grids": {"hiding": grid(groups["hiding"]), "single": grid(groups["single"])},
        "squares": [square(groups["hiding"], old, new, write) for old, new in OFF_THE_STAIRCASE],
        "taken": names_taken,
        "distance": {name: round(even_draws(keys, size, dead), 1) for name, keys in took.items()},
        "jones": {name: [Counter(keys)["jones"], round(len(keys) * dead["jones"] / sum(dead.values()))] for name, keys in took.items()},
        "single_with_children": sum(bool(WITH_CHILD.search(c["text"])) for c in groups["single"]),
        "british": {"all": born_british(groups["hiding"]),
                    "wartime": born_british([c for c in groups["hiding"] if int(c["date"][:4]) in WARTIME])},
        "naturalised_and_foreign": round(100 * sum(c["foreign"] for c in groups["naturalised"]) / len(groups["naturalised"])),
        "guardian_has_name": round(100 * sum(map(people.already_a_name_in_the_notice, groups["children"])) / size),
        "dead": sum(dead.values()),
        "sound": {"naturalised_caught": round(100 * caught), "dead_flagged": round(100 * false_alarm, 1)},
        "exam": exam,
        "names": lookup,
    }
    tables = {
        "surnames": [("surname", "left", "arrived")] + [(name, *("" if n == ONE_OR_TWO else n for n in (a, b)))
                                                      for name, a, b, _ in sorted(lookup.values(), key=lambda r: (-r[1] - r[2], r[0]))],
        "swaps": [("old", "new", "people")] + [(write[a], write[b], n) for (a, b), n in sorted(swaps.items(), key=lambda s: (-s[1], s[0])) if n >= ENOUGH],
        "years": [("year", "changes", "men_foreign_sounding", "kept_letter", "single_women", "kept_letter_single")]
                 + [(y, v["all"], v["hiding"], v["hiding_kept"], v["single"], v["single_kept"]) for y, v in sorted(years.items())],
        "groups": [tuple(table[0])[:5] + ("low", "high", "luck")]
                  + [(g["id"], g["label"], g["people"], g["kept"], g["share"], *g["interval"], g["luck"]) for g in table],
    }
    return page, tables


WITH_CHILD = re.compile(r"\b(?:infant|her|my|our)\s+(?:(?:infant|said|two|three|four|five|young|natural)\s+){0,3}"
                        r"(?:son|sons|daughter|daughters|child|children)\b(?!\s+(?:and\s+)?(?:remoter|born))", re.I)


def check_public(page, tables):
    """Refuse to publish anything that points at one person."""
    for old, new, n in tables["swaps"][1:]:
        assert n >= ENOUGH, f"{old} > {new} has only {n}"
    for name, left, arrived in tables["surnames"][1:]:
        assert all(n in ("", 0) or n >= ENOUGH for n in (left, arrived)) and {left, arrived} - {"", 0}, name
    for name, left, arrived, to in page["names"].values():
        assert all(n in (ONE_OR_TWO, 0) or n >= ENOUGH for n in (left, arrived)) and all(n >= ENOUGH for _, n in to), name
    words = json.dumps(page, ensure_ascii=False)
    assert not re.search(r"\b1[89]\d\d-\d\d", words), "a date got out"
    assert "text" not in page and "id" not in tables["surnames"][0]


def figures(page):
    """Every number the prose quotes, as it should be written."""
    out = {key: f"{page[key]:,}" for key in ("changes", "paragraphs", "kept_old_name", "one_letter", "single_with_children", "dead")}
    for g in page["groups"]:
        out |= {f"{g['id']}-people": f"{g['people']:,}", f"{g['id']}-share": f"{g['share']:.0f}%",
                f"{g['id']}-exact": f"{g['share']}%", f"{g['id']}-luck": f"{g['luck']}%"}
    for name, (n, expected) in page["jones"].items():
        out |= {f"{name}-jones": str(n), f"{name}-jones-luck": str(expected)}
    out |= {f"{name}-distance": str(d) for name, d in page["distance"].items()}
    for s in page["squares"]:
        out |= {f"{s['old']}{s['new']}-people": str(s["people"]), f"{s['old']}{s['new']}-luck": str(s["luck"])}
    dead = {name for name, _ in page["taken"]["dead"]}
    out |= {f"{name}-in-top-ten": NUMBERS[sum(n in dead for n, _ in page["taken"][name])] for name in ("children", "single", "hiding")}
    by_id = {g["id"]: g for g in page["groups"]}
    mix = [by_id[i]["share"] - by_id[i]["luck"] for i in ("women_foreign", "hiding")]
    out["mix"] = NUMBERS[round(10 * mix[0] / mix[1])]
    held, expected = page["coverage"]["regular_papers"]
    out |= {"issues": f"{page['coverage']['issues']:,}", "papers-held": f"{100 * held / expected:.0f}%"}
    for when, b in page["british"].items():
        out |= {f"born-{when}": f"{100 * b['born'] / b['said']:.0f}%", f"said-{when}": f"{b['said']:,}"}
    for old, new in (("balls", "ball"), ("daft", "deft")):
        out[f"{old}-{new}"] = str(next(n for name, n in page["names"][old][3] if letters(name) == new))
    out["pigg-left"] = str(page["names"]["pigg"][1])
    assert page["names"]["pigg"][2] == 0, "somebody has become Pigg, so the page needs a new joke"
    exam = page["exam"]
    out |= {"exam-paragraphs": str(exam["paragraphs"]), "exam-changes": str(exam["changes"]), "exam-right": str(exam["right"]),
            "exam-missed": str(exam["changes"] - exam["right"]), "guardian": f"{page['guardian_has_name']}%", "overlap": f"{page['naturalised_and_foreign']}%",
            "caught": f"{page['sound']['naturalised_caught']}%", "flagged": f"{page['sound']['dead_flagged']}%"}
    return out


NUMBERS = "none one two three four five six seven eight nine ten".split()


def stamp(text, page):
    """Put the current numbers into <span data-n="...">...</span>, so the prose can't go stale."""
    values = figures(page)
    return re.sub(r'(<span data-n="([\w-]+)">)[^<]*(</span>)', lambda m: m.group(1) + values[m.group(2)] + m.group(3), text)


def publish(page, tables, folder):
    check_public(page, tables)
    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    (folder / "page.json").write_text(json.dumps(page, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8")
    for name, rows in tables.items():
        with open(folder / f"{name}.csv", "w", encoding="utf8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
