"""Read one notice: which surname was given up, and which was taken.

Solicitors wrote these, so they are long-winded but regular. The reader walks through the
text from left to right with two piles, OLD and NEW. Some words mean the next name is being
left ("renounced", "heretofore called", "in lieu of"). Others mean it is being taken
("assumed", "henceforth", "in lieu thereof"). Whenever the text says "name of So-and-so",
So-and-so goes on whichever pile is current.

Many notices name only one side and leave the other to the capitals:

    ADA MAY PLUM ... renounced and abandoned the surname of Gravel
    BETSY GRAVEL ... intends ... to assume the name of Betty Plum

so the person in capitals fills the empty pile. (Every name in these comments is invented.)
"""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

from . import wording as w


@dataclass
class Reading:
    kind: str                  # "surname", "same surname" (only first names or a hyphen changed), "cut off", "not a notice"
    old: str = ""
    new: str = ""
    who: str = ""              # "single woman", "wife", "widow", "divorced", "child", or "" when it doesn't say
    naturalised: bool = False
    initial: str = ""          # first letter of the first name, used only to merge repeat printings


# ------------------------------------------------------------------------------------ names
def letters(s):
    """Just the letters, lower case, accents off. This is how two spellings are compared."""
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s or "").lower().replace("ø", "o").replace("ł", "l"))


def trim(name):
    """Cut a run of capitalised words back to the part that is a name."""
    out = []
    for word in name.split():
        bare = word.strip(".,'’`\"").lower()
        if bare in w.NOT_A_NAME or word in ("I", "We") or (len(out) > 1 and w.INITIALS_AFTER.fullmatch(word)):
            break
        out.append(word)
        if word.endswith(".") and len(bare) > 2:             # a full stop ends the name, unless it was an initial
            break
        if len(out) > 1 and len(bare) > 2 and word.isupper() and not out[0].isupper():
            out.pop()                                        # "Plum ADA PLUM": the signature has run on
            break
    while len(out) > 1 and (out[-1].islower() or len(out[-1].strip(".")) == 1):
        out.pop()                                            # a dangling "de", or the letters R N R
    return " ".join(out).strip(" .,;:'\"“”‘’`-")


def surname(name):
    """The last word of a full name, with any "de la" or "von" that belongs to it."""
    words = name.split()
    if not words:
        return ""
    i = len(words) - 1
    while i > 1 and words[i - 1].lower().strip(".") in w.LITTLE:
        i -= 1
    return " ".join(words[i:])


def neat(name):
    """SMITH-JONES -> Smith-Jones, MCKAY -> McKay."""
    name = re.sub(r"[’`]", "'", name).strip(" .'-")
    if name.isupper() or name.islower() or re.search(r"[a-z][A-Z]{2,}", name):
        name = re.sub(r"[^\W\d_]+", lambda m: m.group(0).capitalize(), name)
        name = re.sub(r"'S\b", "'s", name)
        name = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), name)
    return name


# ------------------------------------------------------------------------------- the person
def person_named(text):
    """The full name of whoever the notice is about, normally printed in capitals."""
    head = text[:1100]
    runs = [m for m in w.CAPITALS.finditer(head) if not w.NOT_CAPITALS.search(m.group(0)) and len(letters(m.group(0))) > 4]
    if runs:
        if w.CHILD.search(text):                             # the guardian may be in capitals too
            for m in runs:
                if w.CHILD_IS_NEXT.search(head[:m.start()]):
                    return trim(m.group(0))
        return trim(runs[0].group(0))
    for m in w.IN_SMALL_LETTERS.finditer(head):
        name = trim(m.group("name"))
        if len(name.split()) > 1 and name.split()[0].lower() not in w.RANK:
            return name
    return ""


def description(text, person):
    """Single woman, wife, widow, divorced or child, if the notice says so about this person."""
    if w.CHILD.search(text) and not w.AND_SELF.search(text):
        return "child"
    if w.HIMSELF.search(text):
        return ""
    about = text[max(text.find(person), 0):]
    someone_else = w.SOMEONE_ELSE_NEXT.search(about)
    about = about[:someone_else.start()] if someone_else else about
    if person.isupper():
        for other in w.CAPITALS.finditer(about, len(person)):    # "ADA PLUM Widow and BETSY PLUM Spinster"
            if not w.NOT_CAPITALS.search(other.group(0)) and letters(other.group(0))[:3] != letters(person)[:3]:
                about = about[:other.start()]
                break
    return next((label for label, pattern in w.DESCRIBED if pattern.search(about)), "")


# -------------------------------------------------------------------------------- the piles
@dataclass
class Piles:
    old: list = field(default_factory=list)                  # (how it was named, name) in the order they came
    new: list = field(default_factory=list)
    unsure: list = field(default_factory=list)               # named before any word said which pile
    first_names: list = field(default_factory=list)
    adding: str = None                                       # the words after "in addition to", if a surname was added on


def sort_names(text):
    """Walk the notice from left to right and put each name on a pile."""
    p = Piles()
    pile = None
    owed = False                                             # true after "assume" until the new name turns up

    def put(name, how, end):
        nonlocal pile, owed
        name = trim(name)
        if not name or re.match(r"\W?\d", text[end:end + 2]):            # "known as M12345 Pte. ..."
            return
        if pile == "new" or w.TAKEN_FOR.match(text, end):                # "Plum in lieu of Gravel"
            p.new.append((how, name))
            owed = False
        elif pile == "old":
            p.old.append((how, name))
            if owed:                                         # "assume in place of my name of A the name of B"
                pile, owed = "new", False
        else:
            p.unsure.append((how, name))

    for m in w.STEP.finditer(text):
        if m.group("new"):
            pile, owed = "new", True

        elif m.group("old"):
            pile, word = "old", m.group("old").lower()
            owed = owed and word.startswith("in")
            if word.startswith("in addition") and not w.FIRST_NAMES.match(text[m.end():m.end() + 90]):
                p.adding = text[m.end():m.end() + 90]
            after = w.AND_OLD_BEFORE_NAME.match(word) and w.STRAIGHT_AFTER.match(text, m.end())
            name = trim(after.group("named")) if after else ""           # "instead of Gravel", "formerly Ada Gravel"
            if name and name.split()[0].lower() not in w.RANK and name.split()[-1].lower() not in w.ADDRESS:
                if len(name.split()) > 1 or word.startswith(("in", "sub")):
                    put(name, "plain", after.end())

        elif m.group("fore"):
            if m.group("named"):
                p.first_names += [letters(word) for word in trim(m.group("named")).split()] or ["?"]

        elif m.group("direct"):                              # "called Ada Gravel", "that of Plum"
            name = trim(m.group("named2"))
            if name and name.split()[0].lower() not in w.RANK:
                put(name, "surname" if m.group("direct").lower().startswith("that") else "plain", m.end())

        elif m.group("named"):                               # "name of ..." or "surname of ..."
            alone = len(trim(m.group("named")).split()) < 2
            if w.AS_A_FIRST_NAME.match(text, m.end()):
                p.first_names.append(letters(m.group("named")))
            elif not (alone and (m.group("plain") or "").lower() == "names"):     # "the names of Ada, Betsy Plum"
                if (m.group("sur") or "").lower().startswith("additional"):
                    p.adding = p.adding or ""
                put(m.group("named"), "surname" if m.group("sur") else "plain", m.end())

        elif pile == "old" and owed:                         # "in lieu of the said surname the surname of Plum"
            pile, owed = "new", False

    for heap in (p.old, p.new, p.unsure):                    # "the said name of Cuthbert" was only a first name
        heap[:] = [(how, n) for how, n in heap if how == "surname" or letters(n) not in p.first_names] or heap
    return p


# --------------------------------------------------------------------------------- the reading
def added_on(was, became, person, adding):
    """Plum "in addition to" Gravel: work out which way round the two halves go."""
    theirs = surname(person)
    base = was or (surname(person[:-len(theirs)].strip()) if letters(theirs) == letters(became) else theirs)
    if not letters(base) or letters(base) in letters(became):
        return was, became
    base, extra = neat(base), neat(became)
    orders = [f"{base} {extra}", f"{extra} {base}"] if adding["last"] else [f"{extra} {base}", f"{base} {extra}"]
    ends = (letters(extra), letters(base))
    for n in range(1, 5):                                    # best of all, however they print it themselves
        tail = " ".join(person.split()[-n:])
        if person.isupper() and letters(tail).startswith(ends) and letters(tail).endswith(ends) and len(letters(tail)) >= len("".join(ends)):
            return base, tail
    return base, orders[0]


def read(text):
    """Read one tidied paragraph and return a Reading."""
    text = w.ASIDE.sub(" ", text)
    if not w.ACT.search(text) or w.SOMETHING_ELSE.search(text):
        return Reading("not a notice")
    piles = sort_names(text)
    person = person_named(text)
    theirs = surname(person)
    forenames = [letters(word) for word in person.split()[:-1]]
    not_yet = w.NOT_YET_DONE.search(text)

    def last_name(how, name):
        words = name.split()
        if how != "surname":
            return surname(name)
        if forenames and letters(words[0]) == forenames[0]:              # "the surname Ada May Plum"
            while len(words) > 1 and letters(words[0]) in forenames:
                words = words[1:]
        small = any(word.lower() in w.LITTLE for word in words)
        return surname(name) if len(words) > 2 and not small else " ".join(words)

    def top(pile):
        """The surname a pile gives most often. A slip in the printing or scanning rarely happens twice."""
        found = [last_name(how, name) for how, name in pile
                 if not (how == "plain" and letters(name) in forenames and letters(name) != letters(theirs))]
        votes = Counter(letters(n) for n in found if letters(n))
        return max(found, key=lambda n: votes[letters(n)], default="")

    was, became = top(piles.old), top(piles.new)
    change = w.CHANGED_TO.search(text)
    if change:
        was = surname(trim(change.group("old") or "")) or was
        became = surname(trim(change.group("new"))) or became
    if not_yet and became and letters(theirs) not in ("", letters(became)):
        was = theirs                                         # nothing has happened yet, so the capitals are the old name

    if piles.adding:                                         # "in addition to my original name of Cuthbert" adds no surname
        kept = w.KEPT_NAME.search(piles.adding)
        kept = [letters(word) for word in trim(kept.group(1)).split()] if kept else []
        if kept and letters(theirs) not in kept and letters(was) not in kept and all(k in forenames for k in kept):
            piles.adding = None
    if piles.adding is not None and became:
        was, became = added_on(was, became, person, {"last": w.GOES_LAST.search(piles.adding + text)})

    if not not_yet and letters(theirs):
        if letters(was) == letters(became) != letters(theirs):
            became = theirs                                  # the capitals beat a slip in the small print
        if letters(became) in forenames and letters(theirs) not in (letters(was), letters(became)):
            became = theirs                                  # cut off after "known by the name of Ada May"
    for spare in (theirs, top(piles.unsure)):                # fill an empty pile from the capitals, or failing that
        if was and not became and letters(spare) != letters(was):        # from a fragment that opens mid-sentence
            became = spare
        elif became and not was and letters(spare) != letters(became):
            was = spare

    result = Reading("cut off", neat(was), neat(became), description(text, person),
                     bool(w.NATURALISED.search(text)), letters(person)[:1])
    named = piles.old or piles.new or piles.unsure
    if was and became:
        result.kind = "surname" if letters(was) != letters(became) else "same surname"
    elif (piles.first_names and not (was or became or piles.unsure)) or (theirs and letters(theirs) in (letters(was), letters(became))):
        result.kind = "same surname"
    elif not named and not w.SUCH_CHANGE.search(text):
        result.kind = "not a notice"
    return result
