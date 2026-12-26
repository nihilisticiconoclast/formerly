"""Sort the changes into groups, and measure how often each group kept its first letter."""

import re
from collections import Counter

from .merge import near
from .read import letters, person_named
from .sound import Sound
from .wording import ASIDE

WOMEN = ("single woman", "wife", "widow", "divorced")
HIS = re.compile(r"\b(?:himself|his\s+(?:said|former|present|wife|first|surname|own))\b|\bBachelor\b|\bEsquire\b"
                 r"|\bMajesty's\s+(?:Army|Navy|Forces)\b|\bSergeant\b|\bPrivate\b", re.I)
HER = re.compile(r"\bher\s+(?:said|former|present|husband|first|surname|own|maiden)\b|\bherself\b", re.I)


BORN_BRITISH = re.compile(r"natural\W{0,3}\s*born|British\s*[- ]born|born\s+British|\bby\s+birth\b", re.I)


def nationality(change):
    """How they say they came to be British: "born", "naturalised", "mixed" for a family of both, or ""."""
    born = bool(BORN_BRITISH.search(change["text"]))
    return "mixed" if born and change["naturalised"] else "born" if born else "naturalised" if change["naturalised"] else ""


def parts(name):
    """Every whole piece of a surname: Plum-Gravel gives plum, gravel and plumgravel."""
    words = [letters(w) for w in re.split(r"[\s-]+", name)]
    return {"".join(words[i:j]) for i in range(len(words)) for j in range(i + 1, len(words) + 1)}


def keeps_old_name(change):
    """True for people who only added a name to their own, or dropped half of a double one."""
    return change["old_key"] in parts(change["new"]) or change["new_key"] in parts(change["old"])


def learn_sexes(changes):
    """Tell men from women by first name. The notices that do say teach it about the ones that don't."""
    women, men = Counter(), Counter()
    for c in changes:
        named = person_named(ASIDE.sub(" ", c["text"])).split()
        c["first_name"] = letters(named[0]) if len(named) > 1 and len(letters(named[0])) > 2 else ""
        if c["first_name"] and c["who"] != "child":
            if c["who"] in WOMEN or (HER.search(c["text"]) and not HIS.search(c["text"])):
                women[c["first_name"]] += 1
            elif HIS.search(c["text"]):
                men[c["first_name"]] += 1
    for c in changes:
        w, m = women[c["first_name"]], men[c["first_name"]]
        share = (w + 0.5) / (w + m + 1)
        if c["who"]:
            c["sex"] = "child" if c["who"] == "child" else "woman"
        elif w + m >= 2 and not 0.2 <= share <= 0.8:
            c["sex"] = "woman" if share > 0.8 else "man"
        else:
            c["sex"] = "man" if HIS.search(c["text"]) else "woman" if HER.search(c["text"]) else ""


def describe(changes, ordinary):
    """Add sex, foreign-sounding or not, and whether the change can be used in the letter test. Returns the sound model."""
    learn_sexes(changes)
    dead = Counter()
    for name, people in ordinary.items():
        dead[letters(name)] += people
    sound = Sound(Counter(c["old_key"] for c in changes if c["naturalised"] and len(c["old_key"]) > 1), dead)
    for c in changes:
        c["foreign"] = len(c["old_key"]) > 1 and sound.foreign(c["old_key"])
        c["keeps"] = keeps_old_name(c)
        # If you only add a name, or alter one letter, your first letter looks after itself. Leave both out of the test.
        c["counts"] = not c["keeps"] and not near(c["old_key"], c["new_key"], 1)
    return sound


GROUPS = (                                                   # id, label, who is in it
    ("children", "Children, by a guardian", lambda c: c["sex"] == "child" and not c["foreign"]),
    ("women_unstated", "Women, status not given", lambda c: c["sex"] == "woman" and not c["who"] and not c["foreign"]),
    ("single", "Single women", lambda c: c["who"] == "single woman" and not c["foreign"]),
    ("wives", "Wives", lambda c: c["who"] == "wife" and not c["foreign"]),
    ("divorced", "Divorced women", lambda c: c["who"] == "divorced" and not c["foreign"]),
    ("widows", "Widows", lambda c: c["who"] == "widow" and not c["foreign"]),
    ("men", "Men with ordinary surnames", lambda c: c["sex"] == "man" and not c["foreign"]),
    ("women_foreign", "Women leaving foreign-sounding surnames", lambda c: c["sex"] == "woman" and c["foreign"]),
    ("hiding", "Men leaving foreign-sounding surnames", lambda c: c["sex"] == "man" and c["foreign"]),
    ("naturalised", "Men who say they were naturalised", lambda c: c["sex"] == "man" and c["naturalised"]),
)


def members(changes, group):
    test = next(test for name, _, test in GROUPS if name == group)
    return [c for c in changes if c["counts"] and test(c)]


def kept(group):
    return sum(c["old_key"][0] == c["new_key"][0] for c in group)


def luck(group):
    """The share who would keep their letter if the same new names were dealt out at random."""
    old, new = Counter(c["old_key"][0] for c in group), Counter(c["new_key"][0] for c in group)
    return sum(old[x] * new[x] for x in old) / len(group) ** 2


def distance_from_random(names, ordinary, top=300):
    """How unlike a blind draw from the dead these new surnames are, over the commonest 300. About 1 means no different."""
    took = Counter(names)
    common = [name for name, _ in ordinary.most_common(top)]
    scale = sum(took[n] for n in common) / sum(ordinary[n] for n in common)
    return sum((took[n] - ordinary[n] * scale) ** 2 / (ordinary[n] * scale) for n in common) / (top - 1)


def already_a_name_in_the_notice(change):
    """For children: does an adult in the notice already have the new surname?"""
    text = ASIDE.sub(" ", change["text"])
    child = letters((person_named(text).split() or [""])[0])
    named = re.finditer(rf"([A-Z]\w+)(?:\s+[A-Z][\w.'’-]*)*?\s+{re.escape(change['new'])}\b", text, re.I)
    return any(m.group(1)[0].isupper() and letters(m.group(1)) not in (child, "surname", "name", "the", "said") for m in named)
