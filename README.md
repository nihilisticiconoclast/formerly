# Formerly

**[nihilisticiconoclast.github.io/formerly](https://nihilisticiconoclast.github.io/formerly/)**

If you changed your surname and wanted it on the record, you announced it in the London Gazette. This project
reads those notices from 1910 to 1960, <span data-n="changes">65,389</span> changes of name, and finds that you can tell why people did it by whether
they kept the first letter.

| Who | People | Kept their first letter | Luck |
|---|--:|--:|--:|
| Children, by a guardian | <span data-n="children-people">3,136</span> | <span data-n="children-exact">6.6%</span> | <span data-n="children-luck">6.5%</span> |
| Single women leaving an ordinary surname | <span data-n="single-people">12,477</span> | <span data-n="single-exact">7.9%</span> | <span data-n="single-luck">6.5%</span> |
| Men leaving an ordinary surname | <span data-n="men-people">13,202</span> | <span data-n="men-exact">25.5%</span> | <span data-n="men-luck">6.4%</span> |
| Women leaving a foreign-sounding surname | <span data-n="women_foreign-people">2,761</span> | <span data-n="women_foreign-exact">41.8%</span> | <span data-n="women_foreign-luck">6.5%</span> |
| Men leaving a foreign-sounding surname | <span data-n="hiding-people">14,415</span> | <span data-n="hiding-exact">63.9%</span> | <span data-n="hiding-luck">6.7%</span> |

If you make a name up, you can keep your initials. If you take somebody else's, you get whatever letter they had.
Children are the check: in <span data-n="guardian">74%</span> of their notices an adult already has the new surname, and they sit on luck.

## Run it

You need Python 3.9 or later and a bit over 1 GB of disk for the Gazette text. There's nothing else to install.

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/jburnford/ocr_11
git -C ocr_11 sparse-checkout set manifest text/1910s text/1920s text/1930s text/1940s text/1950s text/1960s

git clone https://github.com/nihilisticiconoclast/formerly
cd formerly
python3 -m formerly build ../ocr_11    # about three minutes on two cores
python3 -m formerly score              # mark the reader against the labelled notices
python3 -m unittest                    # doesn't need the Gazette text
python3 -m http.server                 # then open http://localhost:8000
```

`python3 -m formerly read "NOTICE is hereby given that ..."` reads a single notice.

## How it works

1. `source.py` opens each issue and rejoins any notice that a page turn cut in half.
2. `find.py` casts a wide net for anything that could be a change of name.
3. `read.py` walks each notice from left to right with two piles, old and new. `wording.py` holds every phrase it knows.
4. `merge.py` turns repeat printings into one row per change. In wartime a notice often ran twice.
5. `ordinary.py` counts the surnames of <span data-n="dead">307,591</span> dead people from the estate notices. `sound.py` compares them with the
   surnames of people who say they were naturalised, and learns which names would have sounded foreign.
6. `people.py` sorts people into groups and runs the letter test. `publish.py` writes `data/`, and updates the numbers
   in `index.html` and in this file.

"Luck" is the share who would have kept their letter if the same new names had been dealt out at random within the
group. People who only added a name to their own, or altered one letter, are left out of the letter test.

## How well it reads

The reader was tuned on 337 labelled passages, frozen, and then marked once on <span data-n="exam-paragraphs">240</span> it had never seen.

- It gave <span data-n="exam-right">206</span> pairs of surnames and all of them were right (95% interval 98.2 to 100%).
- It found <span data-n="exam-right">206</span> of the <span data-n="exam-changes">210</span> changes that were there (95% interval 95.2 to 99.3%).

Claude wrote the reader and also the labels. It labelled each passage by reading it, before running the reader on it,
but no person has checked them.

The exam only covers what the net caught. Searching what the net threw away turned up roughly 200 more notices, beside
the 72,220 it kept.

If you change the reader, that exam is used up. Draw a new one:

```sh
python3 -m formerly draw exam2 12345   # 240 fresh notices, in work/labels/exam2.csv
# fill in kind, old, new, who and naturalised by reading each notice
python3 -m formerly seal exam2         # writes a public copy with no names in it
python3 -m formerly score
```

## What's missing

- The corpus has <span data-n="issues">5,335</span> issues, about <span data-n="papers-held">95%</span> of the regular Tuesday and Friday papers. The other 5% and the supplements aren't in it.
- Only advertised changes are here. You could always change your name just by using a new one.
- "Foreign-sounding" is learned, not certain. On people it hadn't seen, the rule caught <span data-n="caught">83%</span> of the naturalised and
  wrongly flagged <span data-n="flagged">2.8%</span> of the dead.
- Why anybody did it is an inference about groups. It says nothing about any one person.

## Privacy

Some of these people may be alive, and the Gazette's licence doesn't cover personal data. So:

- There are no first names, addresses, exact dates or notice numbers in this repository.
- A surname is listed only if at least three people left it or took it, and a swap only if at least three people made
  it. Smaller counts are given as "one or two".
- The labelled notices are a fingerprint and a sealed answer. You can mark the reader with them if you have the
  Gazette text, but you can't read a name off them. The seal isn't encryption: somebody determined, with a list of
  surnames, could work an answer back out.
- The notices themselves stay in `work/`, which git ignores.

`publish.py` refuses to write files that break the first two rules, and the tests check what's been committed.

## The data

| File | What's in it |
|---|---|
| `data/surnames.csv` | How many people left each surname and how many took it. Blank means one or two |
| `data/swaps.csv` | Old surname, new surname, and how many people made that swap |
| `data/groups.csv` | The letter test for each group, with 95% intervals |
| `data/years.csv` | Changes per year, with the letter test for the two groups in the grids |
| `data/page.json` | Everything the page draws. In `names`, `-1` means one or two |

## Source

The text is [ocr_11](https://github.com/jburnford/ocr_11) by Jim Clifford, HGIS Lab, University of Saskatchewan. Built with commit
[`a60f4c4`](https://github.com/jburnford/ocr_11/tree/a60f4c4401f4e3ca9bdd123901957e3feb85f9f0). Contains public sector information from The Gazette (thegazette.co.uk), licensed under
the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
The page uses the [cuddly-lamp](https://github.com/nihilisticiconoclast/cuddly-lamp) house style.
