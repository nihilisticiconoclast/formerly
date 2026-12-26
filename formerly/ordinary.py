"""The ordinary spread of British surnames, taken from the dead.

From 1943 the Gazette printed its notices about dead people's estates as tables, with the
surname first. That gives about 300,000 surnames nobody had chosen, from the same
newspaper and nearly the same years. They are the yardstick for "what surname would you
get if you weren't picking?"
"""

import re
from collections import Counter
from multiprocessing import Pool

from .read import letters, neat
from .source import issues, read_issue

TABLE = re.compile(r"<table.*?</table>", re.S)
ESTATES = re.compile(r"Name\s+of\s+Deceased", re.I)
FIRST_CELL = re.compile(r"<tr[^>]*>\s*<td[^>]*>(.*?)</td>", re.S)
SURNAME_FIRST = re.compile(r"((?:Mc|Mac|O'|D'|De |de |Von |von |Van |van )?[A-ZÀ-Þ][A-Za-zÀ-ÿ'\- ]*[A-Za-zÀ-ÿ])\s*,")


def in_issue(job):
    _, _, path = job
    found = Counter()
    for table in TABLE.findall(read_issue(path)):
        if ESTATES.search(table[:900]):
            for cell in FIRST_CELL.findall(table):
                cell = re.sub(r"<[^>]+>|[*_]", " ", cell).replace("’", "'")
                name = SURNAME_FIRST.match(" ".join(cell.split()))
                if name and len(name.group(1).split()) <= 3 and len(letters(name.group(1))) > 1:
                    found[neat(name.group(1))] += 1
    return found


def ordinary_surnames(corpus, workers=2):
    """Counter of surnames among people whose estates were advertised."""
    total = Counter()
    with Pool(workers) as pool:
        for found in pool.imap_unordered(in_issue, list(issues(corpus)), chunksize=16):
            total += found
    return total
