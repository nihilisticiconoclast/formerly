"""Pick out every paragraph that could be a change of name.

The net is deliberately too wide: it lets through bankrupts "formerly known as",
ships changing their names, and contents pages. `read` throws those back. A notice
missed here is gone for good, so this stage only cares about missing none.
"""

import hashlib
import json
import re
from multiprocessing import Pool

from .source import issues, paragraphs, read_issue, tidy

NAME = re.compile(r"\b(?:sur|fore|christian\s+|family\s+)?names?\b|\bpatronymic\b", re.I)
CUE = re.compile(
    r"deed\W{0,3}poll|enrolled|renounc|relinquish|abandon|discontinu|\bassum|\badopt|\bresum(?:e|ed|ing)\b"
    r"|\bin\s+(?:lieu|place|stead|substitution)\b|\binstead\b|\bchang\w*\s+(?:of\s+|(?:my|his|her|their|the)\s+)?(?:\w+\s+)?(?:sur)?name"
    r"|\b(?:heretofore|hitherto|formerly|lately|previously|henceforth|thenceforth|hereafter)\b[^.]{0,60}\b(?:called|known|name)"
    r"|\btake\s+(?:and\s+(?:henceforth\s+)?use\s+)?the\s+(?:sur)?name|\bbe\s+(?:called|known)\b|\bintends?\b",
    re.I,
)
LONGEST = 6000        # longer paragraphs are lists and Orders in Council, never one person's notice
RUN_TOGETHER = re.compile(r"\s+(?=(?:TAKE\s+)?NOTICE\s+is\s+hereby\s+given)")
WINDING_UP = re.compile(r"NOTE\W{0,4}\s*Any\s+person", re.I)      # "...who intends to appear on the hearing of the said petition"


def fingerprint(text):
    """A short id for a notice that says nothing about who is in it."""
    return hashlib.sha1(re.sub(r"[^a-z0-9]", "", text.lower()).encode()).hexdigest()[:12]


def in_issue(job):
    number, date, path = job
    found = []
    for part in paragraphs(read_issue(path)):
        if not 40 <= len(part) <= LONGEST or "name" not in part.lower() or "<table" in part:
            continue
        for text in RUN_TOGETHER.split(tidy(part)):
            if NAME.search(text) and CUE.search(text) and not WINDING_UP.match(text):
                found.append({"id": fingerprint(text), "issue": number, "date": date, "text": text})
    return found


def find(corpus, out, workers=2):
    """Write every candidate paragraph to `out` as JSON lines. Returns (issues read, paragraphs kept)."""
    jobs, kept = list(issues(corpus)), 0
    with Pool(workers) as pool, open(out, "w", encoding="utf8") as f:
        for found in pool.imap(in_issue, jobs, chunksize=16):
            for row in found:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                kept += 1
    return len(jobs), kept
