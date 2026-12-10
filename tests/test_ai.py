import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from prompttinker import ai
from prompttinker.ai import AIConfig, AIError, extract_json, improve_ai, load_config_file, resolve_config

CFG = AIConfig(base_url="http://example.invalid/v1", model="m")


def reply(prompt="You are X.\n\nTask: Do Y.", changes=("Added a role",), questions=()):
    return json.dumps({"improved_prompt": prompt, "changes": list(changes), "questions": list(questions)})


class ConfigTests(unittest.TestCase):
    def test_defaults(self):
        c = resolve_config(cli={}, env={}, file_data={})
        self.assertEqual(c.base_url, "http://localhost:1234/v1")
        self.assertEqual(c.model, "local-model")
        self.assertEqual(c.api_key, "")

    def test_precedence_cli_env_file(self):
        file_data = {"base_url": "http://file/v1", "model": "file-model", "api_key": "file-key"}
        env = {"PROMPTTINKER_MODEL": "env-model", "PROMPTTINKER_API_KEY": "env-key"}
        c = resolve_config(cli={"api_key": "cli-key"}, env=env, file_data=file_data)
        self.assertEqual(c.api_key, "cli-key")
        self.assertEqual(c.model, "env-model")
        self.assertEqual(c.base_url, "http://file/v1")

    def test_trailing_slash_removed(self):
        self.assertEqual(resolve_config(cli={"base_url": "http://x/v1/"}, env={}, file_data={}).base_url, "http://x/v1")

    def test_config_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            p.write_text(json.dumps({"model": "abc"}))
            self.assertEqual(load_config_file(p), {"model": "abc"})
            self.assertEqual(load_config_file(Path(d) / "missing.json"), {})
            p.write_text("not json")
            with self.assertRaises(AIError):
                load_config_file(p)

    def test_config_path_env_override(self):
        with mock.patch.dict(os.environ, {"PROMPTTINKER_CONFIG": "/tmp/x.json"}):
            self.assertEqual(ai.config_path(), Path("/tmp/x.json"))


class ExtractJsonTests(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(extract_json('{"a": 1}'), {"a": 1})

    def test_fenced(self):
        self.assertEqual(extract_json('Sure!\n```json\n{"a": 1}\n```\nDone.'), {"a": 1})

    def test_chatter_around(self):
        self.assertEqual(extract_json('Here you go: {"a": {"b": 2}} hope it helps'), {"a": {"b": 2}})

    def test_no_json(self):
        with self.assertRaises(AIError):
            extract_json("no json here")


class ImproveAITests(unittest.TestCase):
    def test_basic(self):
        with mock.patch.object(ai, "post_chat_completion", return_value=reply(questions=["Who is it for?"])) as post:
            r = improve_ai("make me a workout plan", CFG)
        self.assertEqual(r.source, "ai")
        self.assertEqual(r.prompt, "You are X.\n\nTask: Do Y.")
        self.assertEqual(r.changes, ["Added a role"])
        self.assertEqual(r.open_questions, ["Who is it for?"])
        messages = post.call_args[0][1]
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("make me a workout plan", messages[1]["content"])

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            improve_ai("  ", CFG)

    def test_missing_improved_prompt(self):
        with mock.patch.object(ai, "post_chat_completion", return_value='{"changes": []}'):
            with self.assertRaises(AIError):
                improve_ai("x", CFG)

    def test_interactive_second_round(self):
        replies = [reply(questions=["Goal?", "Level?"]), reply(prompt="Better prompt")]
        with mock.patch.object(ai, "post_chat_completion", side_effect=replies) as post:
            r = improve_ai("workout plan", CFG, ask=lambda q: "build muscle" if q == "Goal?" else "")
        self.assertEqual(post.call_count, 2)
        self.assertIn("Q: Goal?\nA: build muscle", post.call_args[0][1][1]["content"])
        self.assertEqual(r.prompt, "Better prompt")
        self.assertEqual(r.open_questions, ["Level?"])

    def test_no_second_round_when_all_skipped(self):
        with mock.patch.object(ai, "post_chat_completion", return_value=reply(questions=["Goal?"])) as post:
            improve_ai("workout plan", CFG, ask=lambda q: "")
        self.assertEqual(post.call_count, 1)

    def test_questions_capped_at_three(self):
        with mock.patch.object(ai, "post_chat_completion", return_value=reply(questions=list("abcde"))):
            self.assertEqual(len(improve_ai("x", CFG).open_questions), 3)


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class HttpTests(unittest.TestCase):
    def test_request_shape_and_auth(self):
        body = json.dumps({"choices": [{"message": {"content": "hi"}}]}).encode()
        cfg = AIConfig(base_url="http://h/v1", model="m", api_key="k")
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)) as op:
            self.assertEqual(ai.post_chat_completion(cfg, [{"role": "user", "content": "x"}]), "hi")
        req = op.call_args[0][0]
        self.assertEqual(req.full_url, "http://h/v1/chat/completions")
        self.assertEqual(req.get_header("Authorization"), "Bearer k")
        self.assertEqual(json.loads(req.data)["model"], "m")

    def test_no_auth_header_without_key(self):
        body = json.dumps({"choices": [{"message": {"content": "hi"}}]}).encode()
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)) as op:
            ai.post_chat_completion(CFG, [])
        self.assertIsNone(op.call_args[0][0].get_header("Authorization"))

    def test_unreachable_server_has_friendly_error(self):
        import urllib.error
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("refused")):
            with self.assertRaises(AIError) as ctx:
                ai.post_chat_completion(CFG, [])
        self.assertIn("without --ai", str(ctx.exception))

    def test_bad_shape(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(b'{"oops": 1}')):
            with self.assertRaises(AIError):
                ai.post_chat_completion(CFG, [])


if __name__ == "__main__":
    unittest.main()
