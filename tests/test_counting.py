"""Merging repeats, sorting people into groups, and keeping individuals out of the public files."""

import csv
import json
import unittest
from dataclasses import asdict
from pathlib import Path

from formerly import people
from formerly.merge import merge
from formerly.publish import ENOUGH, ONE_OR_TWO, check_public, safe, stamp
from formerly.read import read
from formerly.score import agrees, seal

ROOT = Path(__file__).resolve().parent.parent
AHEAD = ("NOTICE is hereby given that {first} GRAVEL of 9 Puddle Lane, Mudford, intends after the expiration of twenty-one days "
         "from the date of publication hereof to assume the name of {first} PLUM.")
SIGNED = ("NOTICE is hereby given that {first} PLUM of 9 Puddle Lane, Mudford, by a deed poll dated the 2nd day of March 1941 "
          "renounced and abandoned the name of {first} GRAVEL.")


def lines(path):
    return (ROOT / path).read_text(encoding="utf8").splitlines()


def reading(text, date, issue=1):
    return {"id": str(hash(text)), "issue": issue, "date": date, "text": text, **asdict(read(text))}


class Merging(unittest.TestCase):
    def test_one_person_printed_twice(self):
        changes = merge([reading(AHEAD.format(first="CUTHBERT"), "1941-01-10"), reading(SIGNED.format(first="CUTHBERT"), "1941-03-07")])
        self.assertEqual([c["printed"] for c in changes], [2])

    def test_two_brothers(self):
        changes = merge([reading(AHEAD.format(first="CUTHBERT"), "1941-01-10"), reading(AHEAD.format(first="EGBERT"), "1941-01-10")])
        self.assertEqual(len(changes), 2)

    def test_years_apart(self):
        changes = merge([reading(AHEAD.format(first="CUTHBERT"), "1941-01-10"), reading(SIGNED.format(first="CUTHBERT"), "1946-03-07")])
        self.assertEqual(len(changes), 2)


def change(old, new, text=""):
    return {"old": old, "new": new, "old_key": old.lower(), "new_key": new.lower(), "text": text, "naturalised": "naturalis" in text}


class Groups(unittest.TestCase):
    def test_kept_and_luck(self):
        group = [change("Plum", "Peach"), change("Gravel", "Grit"), change("Marl", "Loam"), change("Loam", "Marl")]
        self.assertEqual(people.kept(group), 2)
        self.assertAlmostEqual(people.luck(group), 4 / 16)          # four different letters, dealt out at random

    def test_adding_or_dropping_half_a_name(self):
        self.assertTrue(people.keeps_old_name(change("Plum", "Plum-Gravel")))
        self.assertTrue(people.keeps_old_name({**change("Plum-Gravel", "Gravel"), "old_key": "plumgravel"}))
        self.assertFalse(people.keeps_old_name(change("Plum", "Plumley")))

    def test_nationality(self):
        said = {"a natural born British subject": "born", "a citizen of the United Kingdom and Colonies by birth": "born",
                "a naturalised British subject": "naturalised", "a British subject": "",
                "a naturalised British subject, and his wife, a natural born British subject": "mixed"}
        for words, expected in said.items():
            with self.subTest(words):
                self.assertEqual(people.nationality(change("Gravel", "Plum", words)), expected)


class Privacy(unittest.TestCase):
    page = {"names": {"plum": ["Plum", 3, ONE_OR_TWO, [["Peach", 3]]]}}
    tables = {"swaps": [("old", "new", "people"), ("Plum", "Peach", 3)], "surnames": [("surname", "left", "arrived"), ("Plum", 3, "")]}

    def test_small_counts_are_hidden(self):
        self.assertEqual([safe(n) for n in (0, 1, 2, 3)], [0, ONE_OR_TWO, ONE_OR_TWO, 3])
        check_public(self.page, self.tables)

    def test_refuses_what_could_point_at_somebody(self):
        two = {**self.tables, "swaps": [("old", "new", "people"), ("Plum", "Peach", ENOUGH - 1)]}
        rare = {**self.tables, "surnames": [("surname", "left", "arrived"), ("Plum", 2, 0)]}
        for page, tables in ((self.page, two), (self.page, rare), ({**self.page, "when": "1941-01-10"}, self.tables)):
            with self.assertRaises(AssertionError):
                check_public(page, tables)

    def test_published_files_obey_the_rules(self):
        page = json.loads((ROOT / "data/page.json").read_text(encoding="utf8"))
        rows = {name: list(csv.reader(lines(f"data/{name}.csv"))) for name in ("swaps", "surnames")}
        number = lambda cell: int(cell) if cell.isdigit() else cell
        check_public(page, {name: [table[0]] + [tuple(map(number, row)) for row in table[1:]] for name, table in rows.items()})

    def test_labels_name_nobody(self):
        for path in (ROOT / "tests/labelled").glob("*.csv"):
            for row in csv.DictReader(lines(path)):
                self.assertNotIn("text", row)
                for side in ("old", "new"):
                    self.assertRegex(row[side], r"^([0-9a-f]{16}(/[0-9a-f]{16})*)?$")

    def test_a_seal_still_checks_an_answer(self):
        row = {"id": "abc", "old": "/".join((seal("abc", "Gravel"), seal("abc", "von Gravel")))}
        self.assertTrue(agrees("VON GRAVEL", row, "old") and agrees("gravel", row, "old"))
        self.assertFalse(agrees("Plum", row, "old"))
        self.assertNotEqual(seal("abc", "Plum"), seal("abd", "Plum"))


class Page(unittest.TestCase):
    def test_numbers_in_the_prose_match_the_data(self):
        page = json.loads((ROOT / "data/page.json").read_text(encoding="utf8"))
        for name in ("index.html", "README.md"):
            with self.subTest(name):
                text = (ROOT / name).read_text(encoding="utf8")
                self.assertEqual(stamp(text, page), text)

    def test_every_person_is_in_one_square(self):
        page = json.loads((ROOT / "data/page.json").read_text(encoding="utf8"))
        people_in = {g["id"]: (g["people"], g["kept"]) for g in page["groups"]}
        for name, grid in page["grids"].items():
            self.assertEqual((sum(map(sum, grid)), sum(grid[i][i] for i in range(26))), people_in[name])


if __name__ == "__main__":
    unittest.main()
