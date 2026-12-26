"""Joining up what a page turn cut in half."""

import unittest

from formerly.source import paragraphs, tidy


class Pages(unittest.TestCase):
    def test_rejoins_a_notice_cut_by_a_page_turn(self):
        text = ("...and that I have assumedTHE LONDON GAZETTE, 1 JANUARY, 19301234\n\n"
                "and intend henceforth to use the name of Plum.\n\nAnother notice.")
        self.assertEqual([tidy(p) for p in paragraphs(text)],
                         ["...and that I have assumed and intend henceforth to use the name of Plum.", "Another notice."])

    def test_page_number_before_the_heading(self):
        text = "...the surname of\n\n1234 THE LONDON GAZETTE, 1 JANUARY, 1930\n\nPlum, of Mudford."
        self.assertEqual([tidy(p) for p in paragraphs(text)], ["...the surname of Plum, of Mudford."])

    def test_whole_notices_stay_apart(self):
        text = "The first notice ends here.\n\nTHE LONDON GAZETTE, 1 JANUARY, 1930 1234\n\nThe second begins here."
        self.assertEqual(len(paragraphs(text)), 2)

    def test_tidy(self):
        self.assertEqual(tidy("**NOTICE** is <i>hereby</i>\n given &amp; so on"), "NOTICE is hereby given & so on")


if __name__ == "__main__":
    unittest.main()
