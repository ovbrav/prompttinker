import unittest

from prompttinker.checker import check
from prompttinker.templates import TEMPLATES, get_template, list_templates


class TemplateTests(unittest.TestCase):
    def test_fifteen_templates(self):
        self.assertEqual(len(TEMPLATES), 15)

    def test_list_sorted_with_descriptions(self):
        items = list_templates()
        names = [n for n, _ in items]
        self.assertEqual(names, sorted(names))
        for _, desc in items:
            self.assertTrue(desc)

    def test_every_template_renders_with_blanks(self):
        for name in TEMPLATES:
            body = get_template(name)
            self.assertIn("[", body, name)

    def test_templates_score_well(self):
        for name in TEMPLATES:
            self.assertGreaterEqual(check(get_template(name)).overall, 5, name)

    def test_lookup_is_case_insensitive(self):
        self.assertEqual(get_template(" Email "), get_template("email"))

    def test_unknown_template(self):
        with self.assertRaises(KeyError):
            get_template("nope")


if __name__ == "__main__":
    unittest.main()
