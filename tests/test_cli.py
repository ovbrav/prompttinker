import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from prompttinker import ai, cli


def run(*argv, stdin=None):
    out, err = io.StringIO(), io.StringIO()
    fake_stdin = io.StringIO(stdin if stdin is not None else "")
    fake_stdin.isatty = lambda: stdin is None
    with mock.patch("sys.stdin", fake_stdin), redirect_stdout(out), redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_no_command_prints_help(self):
        code, out, _ = run()
        self.assertEqual(code, 0)
        self.assertIn("improve", out)

    def test_check(self):
        code, out, _ = run("check", "make", "me", "a", "workout", "plan")
        self.assertEqual(code, 0)
        self.assertIn("Overall:", out)
        self.assertIn("Tips:", out)

    def test_check_json(self):
        code, out, _ = run("check", "--json", "write a poem")
        self.assertEqual(json.loads(out)["scores"].keys(), {"clear_task", "context", "constraints", "output_format", "examples", "ambiguity"})

    def test_check_file_and_stdin(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("write a poem")
        try:
            self.assertIn("Overall", run("check", "-f", f.name)[1])
        finally:
            os.unlink(f.name)
        self.assertIn("Overall", run("check", stdin="write a poem")[1])

    def test_check_empty(self):
        code, _, err = run("check")
        self.assertEqual(code, 2)
        self.assertIn("Give me a prompt", err)

    def test_improve_default_is_offline(self):
        code, out, _ = run("improve", "make me a workout plan")
        self.assertEqual(code, 0)
        self.assertIn("=== Your improved prompt ===", out)
        self.assertIn("Task: Create a workout plan for me.", out)
        self.assertIn("What changed:", out)
        self.assertIn("(offline improver)", out)
        self.assertIn("->", out)

    def test_improve_json(self):
        code, out, _ = run("improve", "--json", "poem about rain")
        data = json.loads(out)
        self.assertGreater(data["score_after"], data["score_before"])
        self.assertEqual(data["source"], "local")

    def test_improve_prompt_only(self):
        _, out, _ = run("improve", "--prompt-only", stdin="poem about rain")
        self.assertTrue(out.startswith("You are"))
        self.assertNotIn("What changed", out)

    def test_improve_ai_unreachable(self):
        with mock.patch.object(ai, "post_chat_completion", side_effect=ai.AIError("Could not reach")):
            code, _, err = run("improve", "--ai", "x")
        self.assertEqual(code, 1)
        self.assertIn("Could not reach", err)

    def test_improve_ai_ok(self):
        body = json.dumps({"improved_prompt": "P", "changes": ["c"], "questions": []})
        with mock.patch.object(ai, "post_chat_completion", return_value=body):
            code, out, _ = run("improve", "--ai", "--model", "m", "x")
        self.assertEqual(code, 0)
        self.assertIn("(AI improver)", out)

    def test_templates_list_and_show(self):
        code, out, _ = run("templates", "list")
        self.assertEqual(code, 0)
        self.assertIn("workout-plan", out)
        code, out, _ = run("templates", "show", "email")
        self.assertIn("Write an email", out)
        code, _, err = run("templates", "show", "nope")
        self.assertEqual(code, 2)
        self.assertIn("Available:", err)

    def test_templates_defaults_to_list(self):
        self.assertIn("workout-plan", run("templates")[1])

    def test_no_color_accepted_everywhere(self):
        for argv in (
            ("check", "--no-color", "x"),
            ("improve", "--no-color", "x"),
            ("templates", "--no-color"),
            ("templates", "--no-color", "list"),
            ("templates", "list", "--no-color"),
            ("templates", "show", "email", "--no-color"),
        ):
            code, out, _ = run(*argv)
            self.assertEqual(code, 0, argv)
            self.assertNotIn("\033[", out, argv)

    def test_json_on_templates(self):
        self.assertEqual(len(json.loads(run("templates", "list", "--json")[1])), 15)
        self.assertIn("body", json.loads(run("templates", "show", "email", "--json")[1]))


class StyleTests(unittest.TestCase):
    def test_disabled_style_is_plain(self):
        s = cli.Style(False)
        self.assertEqual(s.bold("x"), "x")
        self.assertEqual(s.score(8), "8/10")

    def test_enabled_style_colours_by_score(self):
        s = cli.Style(True)
        self.assertIn("\033[32m", s.score(8))
        self.assertIn("\033[33m", s.score(5))
        self.assertIn("\033[31m", s.score(2))


if __name__ == "__main__":
    unittest.main()
