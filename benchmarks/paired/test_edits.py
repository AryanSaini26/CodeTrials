import unittest

from edits import apply, candidates


class TestEdits(unittest.TestCase):
    def test_scoped(self):
        text = "if x:\n    print('ok')\nif y:\n    print('ok')"
        window = [(1, "if x:")]
        items = candidates(text, window, "preserve a supplied falsey argument")
        self.assertEqual(items[0].family, "presence")
        self.assertEqual({x.line for x in items}, {1})
        self.assertEqual(apply(text, window, items[0]), text.replace("if x:", "if x is not None:"))

    def test_invalid_edits(self):
        src = "x = a or b\n"
        window = [(1, src.strip())]
        edit = candidates(src, window, "provided")[0]
        for after in ("pass\npass", "pass\rpass", edit.before):
            with self.assertRaises(ValueError):
                apply(src, window, edit._replace(after=after))
        with self.assertRaises(ValueError):
            apply("x = 1\n", window, edit)
        with self.assertRaises(SyntaxError):
            apply(src, window, edit._replace(after="x = ("))

    def test_unicode_and_no_newline(self):
        src = "résumé = rate // size"
        window = [(1, src)]
        self.assertEqual(apply(src, window, candidates(src, window, "nearest")[0]),
                         "résumé = round((rate) / (size))")

    def test_bounded(self):
        src = "v = left or right\n" * 9
        window = list(enumerate(src.splitlines(), 1))
        self.assertEqual(len(candidates(src, window, "x")), 6)
        self.assertEqual(candidates(src, [], "x"), [])
        self.assertEqual(candidates("x = 1", [(1, "x = 1")], "x"), [])

    def test_callable_fallback(self):
        text = "value = x or (lambda x: x)\n"
        items = candidates(text, [(1, text.strip())], "false")
        self.assertEqual(len(items), 2)
        self.assertIn("x is not None", items[0].after)


if __name__ == "__main__":
    unittest.main()
