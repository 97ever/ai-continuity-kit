import unittest
from count import count


class WordCount(unittest.TestCase):
    def test_spacing(self):
        self.assertEqual(count("  one\t two\nthree  "), 3)

    def test_empty(self):
        self.assertEqual(count(""), 0)

    def test_unicode(self):
        self.assertEqual(count("café 世界"), 2)


if __name__ == "__main__":
    unittest.main()
