"""Learn which surnames would have sounded foreign.

Nobody typed in a list. The model compares two crowds from the same newspaper: people whose
notice says they had been naturalised, and the ordinary dead. A surname scores high when it
was much commoner in the first crowd. For a rare surname there is little to count, so its
spelling fills in: how likely is that run of letters among the naturalised, and among the dead?

In statistical terms it is a binomial likelihood for the counts with a normal prior on the log
ratio, centred on what the spelling suggests. `check` measures it on people it hasn't seen.
"""

import math
import random
from collections import Counter, defaultdict

TRUST_IN_SPELLING = 0.7      # how much of the spelling's log ratio the prior believes
SPREAD = 2.5                 # and how far the counts may pull away from it
TIMES_COMMONER = 3           # "foreign-sounding" means at least this many times commoner among the naturalised


class Spelling:
    """The chance of each letter given the three before it, falling back on shorter runs when those are rare."""

    def __init__(self, names, reach=3):
        self.reach = reach
        self.seen = [defaultdict(Counter) for _ in range(reach + 1)]
        for name, people in names.items():
            padded = "^" * reach + name + "$"
            for i in range(reach, len(padded)):
                for back in range(reach + 1):
                    self.seen[back][padded[i - back:i]][padded[i]] += people
        self.size = [{run: (sum(after.values()), len(after)) for run, after in level.items()} for level in self.seen]

    def log_chance(self, name):
        padded, total = "^" * self.reach + name + "$", 0.0
        for i in range(self.reach, len(padded)):
            p = 1 / 28
            for back in range(self.reach + 1):
                run = padded[i - back:i]
                if run in self.size[back]:
                    n, kinds = self.size[back][run]
                    p = (self.seen[back][run][padded[i]] + kinds * p) / (n + kinds)
            total += math.log(p)
        return total


class Sound:
    def __init__(self, naturalised, ordinary):
        """Both are Counters keyed by `letters(surname)`."""
        self.naturalised, self.ordinary = naturalised, ordinary
        self.sizes = sum(naturalised.values()), sum(ordinary.values())
        self.spelling = Spelling(naturalised), Spelling(ordinary)
        self.known = {}

    def score(self, name):
        """Log of how many times commoner the name was among the naturalised than among the dead."""
        if name not in self.known:
            self.known[name] = self._score(name)
        return self.known[name]

    def _score(self, name):
        prior = TRUST_IN_SPELLING * (self.spelling[0].log_chance(name) - self.spelling[1].log_chance(name))
        x, y, (m, n) = self.naturalised[name], self.ordinary[name], self.sizes
        d = prior
        for _ in range(50 if x + y else 0):                  # Newton's method for the best compromise
            p = 1 / (1 + n / (m * math.exp(max(min(d, 30), -30))))
            slope = (prior - d) / SPREAD**2 + x - (x + y) * p
            step = slope / (1 / SPREAD**2 + (x + y) * p * (1 - p))
            d += max(min(step, 2), -2)
            if abs(step) < 1e-6:
                break
        return d

    def foreign(self, name):
        return self.score(name) > math.log(TIMES_COMMONER)


def check(naturalised, ordinary, folds=5, seed=1):
    """Share of unseen naturalised people it calls foreign-sounding, and share of the unseen dead."""
    crowds = []
    for counts in (naturalised, ordinary):
        people = [name for name in sorted(counts) for _ in range(counts[name])]
        random.Random(seed).shuffle(people)
        crowds.append(people)
    called = [0, 0]
    for fold in range(folds):
        model = Sound(*(Counter(p for i, p in enumerate(crowd) if i % folds != fold) for crowd in crowds))
        for side, crowd in enumerate(crowds):
            called[side] += sum(model.foreign(p) for i, p in enumerate(crowd) if i % folds == fold)
    return called[0] / len(crowds[0]), called[1] / len(crowds[1])
