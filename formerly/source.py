"""Open the Gazette text and hand back whole notices.

The machine-read text runs each page straight into the next, with the page
heading and page number stuck in the middle of whatever was being said:

    ...and that I have assumedTHE LONDON GAZETTE, 1 JANUARY, 19301234

    and intend henceforth...

`paragraphs` takes the page headings out and joins the halves back together.
"""

import csv
import gzip
import re
from datetime import datetime
from pathlib import Path

FIRST_YEAR, LAST_YEAR = 1910, 1960

MONTHS = "JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER"
PAGE_HEADING = re.compile(
    r"THE LONDON GAZETTE\s*[,.]?\s*(?:OF\s+)?\d{1,2}(?:<sup>\w+</sup>|ST|ND|RD|TH)?[\s.,-]*"
    rf"(?:{MONTHS})\s*[,.]?\s*1\d{{3}}\s*[.,]?\s*(?:\d{{1,5}}(?!\d))?"      # the year, then the page number
)
BEFORE_HEADING = re.compile(r"\d{0,5}\s*(?:(?:[A-Z]+\s+)?SUPPLEMENT\s+TO\s+)?$")    # or the number comes first
PAGE_BREAK = "\f"
ENDS_CLEANLY = re.compile(r"[.!?:;)\]”\"’'|>*_]\s*$")
STARTS_MID_SENTENCE = re.compile(r"^[\s*_]*[a-z,;)]")


def issues(corpus):
    """Yield (issue number, ISO date, path) for every issue in the period, oldest first."""
    corpus = Path(corpus)
    with open(corpus / "manifest" / "issues.tsv", encoding="utf8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if FIRST_YEAR <= int(row["year"]) <= LAST_YEAR:
                date = datetime.strptime(row["date"], "%d %B %Y").date()
                yield int(row["issue"]), date.isoformat(), corpus / row["text_path"]


def read_issue(path):
    with gzip.open(path, "rt", encoding="utf8", errors="replace") as f:
        return f.read()


def tidy(text):
    """Strip the Markdown and HTML and squeeze the white space."""
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&amp;", "&").replace("\\", "")
    text = re.sub(r"[*_#]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def mark_page_breaks(text):
    out, last = [], 0
    for m in PAGE_HEADING.finditer(text):
        start = BEFORE_HEADING.search(text, max(last, m.start() - 40), m.start()).start()
        out += [text[last:start], f"\n\n{PAGE_BREAK}\n\n"]
        last = m.end()
    return "".join(out) + text[last:]


def paragraphs(text):
    """Split one issue into paragraphs, rejoining any that a page turn cut in two."""
    out, broken = [], False
    for part in re.split(r"\n[ \t]*\n\s*", mark_page_breaks(text).replace(PAGE_BREAK, "\0")):
        part = part.strip()
        if part == "\0":
            broken = True
        elif not part or part.isdigit():                 # nothing, or a stray page number
            continue
        else:
            cut = broken and out and "<table" not in part and "<table" not in out[-1]
            if cut and (STARTS_MID_SENTENCE.match(part) or not ENDS_CLEANLY.search(out[-1])):
                out[-1] += " " + part
            else:
                out.append(part)
            broken = False
    return out
