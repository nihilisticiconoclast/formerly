"""How much of the newspaper is in the corpus?

The Gazette came out every Tuesday and Friday, and a holiday could move a paper by a day or
two. So every Tuesday and Friday in the period should have an issue on or very near it.
"""

from datetime import date, timedelta

from .source import FIRST_YEAR, LAST_YEAR, issues

TUESDAY, FRIDAY = 1, 4


def regular_papers(corpus):
    """Returns (regular papers held, regular papers there should have been)."""
    held = {date.fromisoformat(day) for _, day, _ in issues(corpus)}
    day, found, expected = date(FIRST_YEAR, 1, 1), 0, 0
    while day.year <= LAST_YEAR:
        if day.weekday() in (TUESDAY, FRIDAY):
            expected += 1
            found += any(day + timedelta(shift) in held for shift in (0, -1, 1, -2))
        day += timedelta(1)
    return found, expected
