import unittest

from texdiff.diff_engine import (
    compare, find_headings, inline_spans, normalize, strip_comment, to_html, tokenize,
)


class DiffEngineTests(unittest.TestCase):
    def test_strip_comment_keeps_escaped_percent(self):
        self.assertEqual(strip_comment(r"50\% of x % note"), r"50\% of x")
        self.assertEqual(strip_comment(r"a \\% comment"), r"a \\")
        self.assertEqual(strip_comment("no comment"), "no comment")

    def test_tokenize_latex(self):
        self.assertEqual(tokenize(r"\section*{Intro} 5\%"),
                         ["\\section*", "{", "Intro", "}", " ", "5", "\\%"])

    def test_inline_spans_mark_changed_word(self):
        left, right, ratio = inline_spans("the principle vector", "the principal vector")
        self.assertEqual(left, [(4, 13)])
        self.assertEqual(right, [(4, 13)])
        self.assertGreater(ratio, 0.5)

    def test_rows_are_aligned_and_classified(self):
        old = "a\nb\nc\nd\n"
        new = "a\nB\nc\nx\nd\n"
        result = compare(old, new)
        self.assertEqual([r.tag for r in result.rows],
                         ["equal", "replace", "equal", "insert", "equal"])
        self.assertEqual(len(result.changes), 2)
        self.assertEqual(result.stats, {"changes": 2, "modified": 1, "deleted": 0, "added": 1})
        # Both sides always have the same number of rows (fillers for inserts).
        self.assertIsNone(result.rows[3].left)
        self.assertEqual(result.rows[3].right_no, 4)

    def test_ignore_options(self):
        old = "x =  1 % old note\ny\n"
        new = "x = 1 % new note\ny\n"
        self.assertFalse(compare(old, new).identical)
        self.assertFalse(compare(old, new, ignore_whitespace=True).identical)
        self.assertTrue(compare(old, new, ignore_whitespace=True, ignore_comments=True).identical)
        self.assertEqual(normalize("  a   b ", ignore_whitespace=True), "a b")

    def test_sections_are_reported(self):
        new = "\\section{Intro}\ntext\n\\subsection{Setup}\nnew line\n"
        old = "\\section{Intro}\ntext\n\\subsection{Setup}\n"
        result = compare(old, new)
        self.assertEqual(result.changes[0].section, "Setup")
        self.assertEqual([h[2] for h in find_headings(new.splitlines())], ["Intro", "Setup"])

    def test_html_export(self):
        page = to_html(compare("a\nb <c>\n", "a\nb <d>\n"), "old.tex", "new.tex")
        self.assertIn("&lt;", page)
        self.assertIn("class=\"del\"", page)
        self.assertIn("class=\"ins\"", page)


if __name__ == "__main__":
    unittest.main()
