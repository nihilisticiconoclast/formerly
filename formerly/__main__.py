"""python -m formerly build CORPUS    read the Gazette and write data/ (about four minutes)
python -m formerly score            mark the reader against tests/labelled/
python -m formerly read "NOTICE..."  read one notice

CORPUS is a clone of github.com/jburnford/ocr_11. Notices are kept in work/, which git ignores.
"""

import json
import sys
from dataclasses import asdict
from multiprocessing import Pool
from pathlib import Path

from .find import find
from .merge import merge
from .ordinary import ordinary_surnames
from .publish import publish, summarise
from .read import read
from .score import mark, report
from .source import tidy

WORK, NOTICES = Path("work"), Path("work/notices.jsonl")
EXAM, PRACTICE = "tests/labelled/exam.csv", "tests/labelled/practice.csv"


def read_line(line):
    row = json.loads(line)
    return {**row, **asdict(read(row["text"]))}


def build(corpus):
    WORK.mkdir(exist_ok=True)
    print("%d issues opened, %d paragraphs could be a change of name" % find(corpus, NOTICES))
    with open(NOTICES, encoding="utf8") as f, Pool(2) as pool:
        readings = pool.map(read_line, f, chunksize=500)
    changes = merge(readings)
    print(f"{sum(r['kind'] == 'surname' for r in readings)} notices of a new surname, {len(changes)} different changes")
    counts, _ = mark(EXAM, NOTICES)
    exam = {"paragraphs": counts["labelled"], "changes": counts["changes"], "right": counts["right"],
            "wrong": counts["wrong"] + counts["false alarm"]}
    page, tables = summarise(changes, ordinary_surnames(corpus), readings, len(readings), exam)
    publish(page, tables, "data")
    for g in page["groups"]:
        print(f"{g['label']:<42}{g['people']:>7}  kept their letter {g['share']:>5}%   luck {g['luck']}%")


def main(args):
    if len(args) == 2 and args[0] == "build":
        build(args[1])
    elif args == ["score"]:
        for paper in (PRACTICE, EXAM):
            print(f"{paper}\n{report(paper, NOTICES)}\n")
    elif len(args) == 2 and args[0] == "read":
        print(read(tidy(args[1])))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
