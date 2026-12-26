"""python -m formerly build CORPUS      read the Gazette and write data/ (about four minutes)
python -m formerly score             mark the reader against tests/labelled/
python -m formerly read "NOTICE..."  read one notice
python -m formerly draw NAME SEED    pick 240 fresh notices to label by hand, in work/labels/NAME.csv
python -m formerly seal NAME         once labelled, write the public copy to tests/labelled/NAME.csv

CORPUS is a clone of github.com/jburnford/ocr_11. Notices are kept in work/, which git ignores.
"""

import json
import sys
from dataclasses import asdict
from multiprocessing import Pool
from pathlib import Path

from .coverage import regular_papers
from .find import find
from .merge import merge
from .ordinary import ordinary_surnames
from .publish import publish, stamp, summarise
from .read import read
from .score import draw, mark, report, seal_labels
from .source import tidy

WORK, NOTICES, LABELS = Path("work"), Path("work/notices.jsonl"), Path("tests/labelled")


def read_line(line):
    row = json.loads(line)
    return {**row, **asdict(read(row["text"]))}


def build(corpus):
    WORK.mkdir(exist_ok=True)
    opened, kept = find(corpus, NOTICES)
    print(f"{opened} issues opened, {kept} paragraphs could be a change of name")
    with open(NOTICES, encoding="utf8") as f, Pool(2) as pool:
        readings = pool.map(read_line, f, chunksize=500)
    changes = merge(readings)
    print(f"{sum(r['kind'] == 'surname' for r in readings)} notices of a new surname, {len(changes)} different changes")
    counts, _ = mark(LABELS / "exam.csv", NOTICES)
    exam = {"paragraphs": counts["labelled"], "changes": counts["changes"], "right": counts["right"],
            "wrong": counts["wrong"] + counts["false alarm"]}
    coverage = {"issues": opened, "regular_papers": regular_papers(corpus)}
    page, tables = summarise(changes, ordinary_surnames(corpus), readings, len(readings), exam, coverage)
    publish(page, tables, "data")
    for name in ("index.html", "README.md"):
        if Path(name).exists():
            Path(name).write_text(stamp(Path(name).read_text(encoding="utf8"), page), encoding="utf8")
    for g in page["groups"]:
        print(f"{g['label']:<42}{g['people']:>7}  kept their letter {g['share']:>5}%   luck {g['luck']}%")


def main(args):
    if len(args) == 2 and args[0] == "build":
        build(args[1])
    elif args == ["score"]:
        for paper in sorted(LABELS.glob("*.csv"), reverse=True):
            print(f"{paper}\n{report(paper, NOTICES)}\n")
    elif len(args) == 2 and args[0] == "read":
        print(read(tidy(args[1])))
    elif len(args) == 3 and args[0] == "draw":
        print(draw(NOTICES, WORK / "labels" / f"{args[1]}.csv", LABELS, int(args[2])))
    elif len(args) == 2 and args[0] == "seal":
        seal_labels(WORK / "labels" / f"{args[1]}.csv", LABELS / f"{args[1]}.csv")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
