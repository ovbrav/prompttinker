"""Optional AI improver: works with any OpenAI-compatible chat endpoint.

That includes LM Studio, Ollama, llama.cpp server, OpenRouter and OpenAI itself.
Uses only the standard library (urllib), so PromptTinker has no runtime
dependencies.

Config is resolved in this order (first one set wins):
  1. command-line flags (--base-url, --model, --api-key)
  2. environment variables (PROMPTTINKER_BASE_URL, PROMPTTINKER_MODEL, PROMPTTINKER_API_KEY)
  3. config file (~/.config/prompttinker/config.json, or PROMPTTINKER_CONFIG)
  4. defaults (LM Studio on this computer)
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from .result import ImproveResult

DEFAULTS = {
    "base_url": "http://localhost:1234/v1",
    "model": "local-model",
    "api_key": "",
    "timeout": 120,
}

ENV_VARS = {
    "base_url": "PROMPTTINKER_BASE_URL",
    "model": "PROMPTTINKER_MODEL",
    "api_key": "PROMPTTINKER_API_KEY",
}

SYSTEM_PROMPT = """You improve prompts that people will give to an AI assistant.
The user gives you a rough prompt. Rewrite it into a much better prompt that:
- gives the assistant a fitting expert role,
- states the task as one direct instruction,
- includes the details the answer depends on (use [brackets] for details the user must fill in),
- lists concrete requirements,
- specifies the output format.
Keep everything the user asked for. Do not answer the prompt yourself.

Reply with JSON only, no other text:
{"improved_prompt": "...", "changes": ["short description of each change"], "questions": ["up to 3 questions whose answers would improve the prompt most"]}"""


class AIError(Exception):
    """Raised when the AI endpoint can't be reached or returns something unusable."""


@dataclass
class AIConfig:
    base_url: str
    model: str
    api_key: str = ""
    timeout: int = 120


def config_path() -> Path:
    custom = os.environ.get("PROMPTTINKER_CONFIG")
    if custom:
        return Path(custom).expanduser()
    return Path("~/.config/prompttinker/config.json").expanduser()


def load_config_file(path: Optional[Path] = None) -> dict:
    path = path or config_path()
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError) as exc:
        raise AIError(f"Could not read config file {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise AIError(f"Config file {path} must contain a JSON object.")
    return data


def resolve_config(cli: Optional[dict] = None, env: Optional[dict] = None, file_data: Optional[dict] = None) -> AIConfig:
    cli = cli or {}
    env = os.environ if env is None else env
    file_data = load_config_file() if file_data is None else file_data
    values = {}
    for key, default in DEFAULTS.items():
        value = cli.get(key)
        if value in (None, "") and key in ENV_VARS:
            value = env.get(ENV_VARS[key])
        if value in (None, ""):
            value = file_data.get(key)
        if value in (None, ""):
            value = default
        values[key] = value
    values["base_url"] = str(values["base_url"]).rstrip("/")
    values["timeout"] = int(values["timeout"])
    return AIConfig(**values)


def post_chat_completion(config: AIConfig, messages: list) -> str:
    """Send a chat request and return the assistant's text. All HTTP lives here."""
    url = config.base_url + "/chat/completions"
    body = json.dumps({"model": config.model, "messages": messages, "temperature": 0.3}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=config.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise AIError(f"The AI server at {config.base_url} returned HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
        raise AIError(
            f"Could not reach an AI server at {config.base_url}.\n"
            "Start LM Studio (or another OpenAI-compatible server), or run without --ai "
            "to use the built-in offline improver."
        ) from exc
    except json.JSONDecodeError as exc:
        raise AIError("The AI server sent back something that isn't JSON.") from exc
    try:
        return payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AIError("The AI server's reply didn't have the expected shape.") from exc


def extract_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply (handles ```json fences and chatter)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    candidates = [fenced.group(1)] if fenced else []
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start:end + 1])
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    raise AIError("The AI's reply didn't contain the JSON PromptTinker asked for. Try again or use another model.")


def _ask_model(config: AIConfig, user_content: str) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
    data = extract_json(post_chat_completion(config, messages))
    if not str(data.get("improved_prompt", "")).strip():
        raise AIError("The AI's reply had no improved prompt in it.")
    return data


def improve_ai(
    idea: str,
    config: AIConfig,
    ask: Optional[Callable[[str], str]] = None,
    max_questions: int = 3,
) -> ImproveResult:
    """Improve a prompt with an AI model. If `ask` is given, the model's questions
    are put to the user and a second, better version is requested with the answers."""
    text = (idea or "").strip()
    if not text:
        raise ValueError("Please give a prompt or idea to improve.")

    data = _ask_model(config, f"Rough prompt:\n{text}")
    questions = [str(q) for q in data.get("questions", []) if str(q).strip()][:max_questions]

    if ask is not None and questions:
        answered = []
        for q in questions:
            reply = (ask(q) or "").strip()
            if reply:
                answered.append((q, reply))
        if answered:
            qa = "\n".join(f"Q: {q}\nA: {a}" for q, a in answered)
            data = _ask_model(config, f"Rough prompt:\n{text}\n\nExtra details from the user:\n{qa}")
            asked = {q for q, _ in answered}
            questions = [q for q in questions if q not in asked]

    changes = [str(c) for c in data.get("changes", []) if str(c).strip()]
    return ImproveResult(
        original=idea,
        prompt=str(data["improved_prompt"]).strip(),
        changes=changes,
        open_questions=questions,
        source="ai",
    )
