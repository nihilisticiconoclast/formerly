"""The main ways a notice is worded. Every person here is invented."""

import unittest

from formerly.find import CUE, NAME, RUN_TOGETHER, WINDING_UP
from formerly.read import read
from formerly.source import tidy

NOTICES = {
    "renounced and assumed": (
        "NOTICE is hereby given that by a deed poll dated the 3rd day of May 1949 and enrolled in the Supreme Court of "
        "Judicature on the 9th day of May 1949, ADA MAY PLUM of 4 Orchard Row, Mudford, Spinster, a natural born British "
        "subject, renounced and abandoned the surname of Gravel and assumed the surname of Plum.",
        "Gravel", "Plum", "single woman"),
    "heretofore called": (
        "I, CUTHBERT PLUM, of 4, Orchard-row, Mudford, in the county of Loam, Grocer, heretofore called and known by the "
        "name of Cuthbert Gravel, hereby give public notice, that on the 1st day of June, 1921, I formally and absolutely "
        "renounced, relinquished and abandoned the use of my said surname of Gravel, and then assumed and adopted, and "
        "determined thenceforth on all occasions whatsoever to use and subscribe the name of Cuthbert Plum instead of the "
        "said name of Cuthbert Gravel.",
        "Gravel", "Plum", ""),
    "in wartime, 21 days ahead": (
        "NOTICE is hereby given that EGBERT GRAVEL of 9 Puddle Lane, Mudford, Private Soldier, intends after the expiration "
        "of twenty-one days from the date of publication hereof to assume the name of Egbert Plum in lieu of his present "
        "name of Egbert Gravel.",
        "Gravel", "Plum", ""),
    "only the old name in words": (
        "NOTICE is hereby given that ADA PLUM of 9 Puddle Lane, Mudford, Widow, by a deed poll dated the 2nd day of March "
        "1951 renounced and abandoned the surname of Gravel.",
        "Gravel", "Plum", "widow"),
    "only the new name in words": (
        "NOTICE is hereby given that BETSY GRAVEL of 9 Puddle Lane, Mudford, a married woman, intends 21 days after "
        "publication to assume the name of Betsy Plum.",
        "Gravel", "Plum", "wife"),
    "a child, by a guardian": (
        "NOTICE is hereby given that by a Deed Poll dated the 1st day of April 1955 and enrolled in the Supreme Court of "
        "Judicature on the 8th day of April 1955, HILDA PLUM of 9 Puddle Lane, Mudford, the legal guardian of EGBERT PLUM, "
        "an infant, on behalf of the said infant renounced and abandoned the surname of Gravel and assumed the surname of Plum.",
        "Gravel", "Plum", "child"),
    "thereof turns it round": (
        "ADA PLUM, of Mudford, hereby gives notice that she has renounced the name of Ada Gravel and has assumed in lieu "
        "thereof the name of Ada Plum.",
        "Gravel", "Plum", ""),
    "a German particle": (
        "I, OTTO PLUM, of Mudford, Baker, heretofore known as Otto von Gravel, hereby give notice that I have assumed and "
        "intend henceforth upon all occasions to be called and known by the surname of Plum.",
        "von Gravel", "Plum", ""),
}

NOT_NOTICES = {
    "a bankrupt": "PLUM, Cuthbert, formerly known as Cuthbert Gravel, 9, Puddle Lane, Mudford. GROCER. Court—MUDFORD. "
                  "No. of Matter—7 of 1931. Date of Receiving Order—May 1, 1931.",
    "a ship": "Under the Merchant Shipping Act, 1894, application has been made to change the name of the ship Ada Gravel to Ada Plum.",
}


class Reader(unittest.TestCase):
    def test_wordings(self):
        for how, (text, old, new, who) in NOTICES.items():
            with self.subTest(how):
                got = read(text)
                self.assertEqual((got.kind, got.old, got.new, got.who), ("surname", old, new, who))

    def test_leaves_other_things_alone(self):
        for what, text in NOT_NOTICES.items():
            with self.subTest(what):
                self.assertNotEqual(read(text).kind, "surname")

    def test_adding_a_name(self):
        got = read("I, CUTHBERT PLUM-GRAVEL, of Mudford, hereby give notice that I have assumed the surname of Gravel in "
                   "addition to and after my surname of Plum, and shall henceforth be known as Cuthbert Plum-Gravel.")
        self.assertEqual((got.old, got.new), ("Plum", "Plum-Gravel"))

    def test_only_a_first_name_changed(self):
        got = read("NOTICE is hereby given that ADA PLUM of Mudford, Spinster, by deed poll dated the 2nd day of March 1951 "
                   "renounced the name of Adelaide Plum and assumed the name of Ada Plum.")
        self.assertEqual(got.kind, "same surname")


class Net(unittest.TestCase):
    def test_catches_every_wording(self):
        for how, (text, *_) in NOTICES.items():
            with self.subTest(how):
                self.assertTrue(NAME.search(text) and CUE.search(text) and not WINDING_UP.match(text))

    def test_splits_notices_run_together(self):
        two = "NOTICE is hereby given that ADA PLUM is late. NOTICE is hereby given that BETSY GRAVEL is early."
        self.assertEqual(len(RUN_TOGETHER.split(tidy(two))), 2)


if __name__ == "__main__":
    unittest.main()
