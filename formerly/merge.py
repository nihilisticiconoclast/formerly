"""Turn readings into one row per change of name.

The same change is often printed more than once. In wartime a notice had to run 21 days
ahead, and then a second one followed when the deed was signed. A page turn can also leave
half a notice behind. Two readings are the same change when the surnames match, the dates
are within a year, and the first names match too.
"""

from collections import defaultdict
from datetime import date

from .read import letters, person_named, sort_names
from .wording import ASIDE, NOT_YET_DONE

A_YEAR = 366
SAME_PAGES = 45          # half a notice carries no first names, so only merge it with a near neighbour


def first_names(text):
    """The first names before and after, such as ({"egbert"}, {"cuthbert"}). Never published."""
    text = ASIDE.sub(" ", text)
    piles = sort_names(text)
    before, after = ([name for how, name in pile if how == "plain"] for pile in (piles.old, piles.new))
    (before if NOT_YET_DONE.search(text) else after).append(person_named(text))
    return tuple({letters(" ".join(name.split()[:-1])) for name in names} - {""} for names in (before, after))


def near(a, b, slack=2):
    """True when two spellings are within a couple of letters of each other."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > slack or min(len(a), len(b)) < 5:
        return False
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row, last = [i], row
        for j, y in enumerate(b, 1):
            row.append(min(last[j] + 1, row[-1] + 1, last[j - 1] + (x != y)))
        if min(row) > slack:
            return False
    return row[-1] <= slack


def same_change(a, b, days):
    if not (near(a["old_key"], b["old_key"]) and near(a["new_key"], b["new_key"])):
        return False
    if not any(a["first"]) or not any(b["first"]):
        return days <= SAME_PAGES and a["old_key"] == b["old_key"] and a["new_key"] == b["new_key"]
    for side in (0, 1):                                      # compare like with like if both notices allow it
        if a["first"][side] and b["first"][side]:
            return any(near(x, y) for x in a["first"][side] for y in b["first"][side])
    return any(near(x, y) for x in set.union(*a["first"]) for y in set.union(*b["first"]))


def merge(readings):
    """`readings` are dicts from `read`, with the text and date. Returns one dict per change, oldest first."""
    changes, by_old, by_new = [], defaultdict(list), defaultdict(list)
    for r in sorted((r for r in readings if r["kind"] == "surname"), key=lambda r: (r["date"], r["issue"])):
        row = {**r, "old_key": letters(r["old"]), "new_key": letters(r["new"]), "first": first_names(r["text"]),
               "day": date.fromisoformat(r["date"]).toordinal(), "printed": 1}
        for earlier in reversed(by_old[row["old_key"]] + by_new[row["new_key"]]):
            days = row["day"] - earlier["last_day"]
            if days <= A_YEAR and same_change(earlier, row, days):
                earlier["printed"] += 1
                earlier["first"] = tuple(a or b for a, b in zip(earlier["first"], row["first"]))
                earlier["who"] = earlier["who"] or row["who"]
                earlier["naturalised"] = earlier["naturalised"] or row["naturalised"]
                break
        else:
            row["last_day"] = row["day"]
            changes.append(row)
            by_old[row["old_key"]].append(row)
            by_new[row["new_key"]].append(row)
    return changes
