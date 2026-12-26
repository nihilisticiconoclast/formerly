# Working on Formerly

The README says what this is and how to run it. This file is what you need before changing anything.

## Rules that matter

**Nobody is identifiable.** The Gazette names real people and some may be alive.
- Never commit Gazette text, first names, addresses, exact dates or notice numbers. That includes code comments, tests
  and commit messages. Invent the examples: Ada Plum, Cuthbert Gravel.
- No surname or swap is published unless at least three people share it. `publish.check_public` enforces it. Don't loosen it.
- The page says single women were probably taking the name of a man they couldn't marry. That is a finding about 12,000
  people. Never attach it to a surname, a swap or a person.
- Labels with readable names go in `work/labels/`. `python3 -m formerly seal NAME` makes the public copy.

**The exam was marked once.** `tests/labelled/exam.csv` was labelled and marked after `source.py`, `find.py`, `wording.py` and
`read.py` were frozen. Fixing the reader until it gets those 240 right would make the score on the page meaningless. If
you change any of those four files, draw and label a fresh exam, and put the new score on the page. `practice.csv` is for tuning.

**Say who labelled it.** Claude labelled both papers and no person has checked them. The page and the README both say so.

## Where the numbers come from

Every number in the prose sits in `<span data-n="...">`, in both `index.html` and `README.md`. `build` fills them in from
`publish.figures`. Don't type numbers in by hand: add a key there. A test fails if the prose and `data/page.json` disagree.

Three figures aren't stamped, because they were measured once: the 337 practice passages, the 72,220 notices kept, and
the roughly 200 the net missed.

## The page

- One file, no build step, served by GitHub Pages from `main`.
- House style is `cuddly-lamp`: link its `tokens.css` and `tunnel-figure.js`, never copy them. Its rules: teal for data, one red
  element (here, "kept the letter"), amber only for high ground, hard edges, no shadows or gradients.
- It has to work with every outside address blocked and with `data/page.json` missing. Check both.
- Look at it at 340, 380, 820, 1024, 1240 and 1920 pixels wide. The mountains have three layouts: phone, tablet, and one
  with the text in the sky from 1240 up.
- In the code, `hiding` means "men leaving foreign-sounding surnames". Don't use the word on the page.

## Not done yet

- Arrivals and departures: which surnames gained people and which lost them.
- The changes month by month from 1914 to 1960, against the news.
- The translators, such as Schneider to Taylor.
- The Home Office lists of foreigners given permission to change their names, 1920s to 1940s. They're laid out as
  "NEW NAME; Old name; occupation; address", and `find.py` doesn't read them.
- Notices with no "name" in them ("lately called Ada Gravel"). `find.py` drops them. Fixing that needs a fresh exam.
