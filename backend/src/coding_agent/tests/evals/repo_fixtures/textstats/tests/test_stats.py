import unittest

from textstats import count_chars, count_lines, count_words, top_words
from textstats.cli import format_report


class StatsTest(unittest.TestCase):
    def test_count_lines(self):
        self.assertEqual(count_lines(""), 0)
        self.assertEqual(count_lines("a"), 1)
        self.assertEqual(count_lines("a\nb\n"), 2)

    def test_count_words(self):
        self.assertEqual(count_words("the quick  brown\nfox"), 4)

    def test_count_chars(self):
        self.assertEqual(count_chars("abc\n"), 4)

    def test_top_words_is_case_insensitive_and_strips_punctuation(self):
        self.assertEqual(
            top_words("The cat. the CAT, a dog!", 2), [("the", 2), ("cat", 2)]
        )

    def test_format_report(self):
        self.assertEqual(format_report("a b\n"), "lines: 1\nwords: 2\nchars: 4")
        self.assertEqual(
            format_report("a b a\n", top=1), "lines: 1\nwords: 3\nchars: 6\na: 2"
        )


if __name__ == "__main__":
    unittest.main()
