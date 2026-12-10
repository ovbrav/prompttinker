# PromptTinker

[![tests](https://github.com/ovbrav/prompttinker/actions/workflows/tests.yml/badge.svg)](https://github.com/ovbrav/prompttinker/actions/workflows/tests.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)
![coverage 96%](https://img.shields.io/badge/coverage-96%25-brightgreen)
[![license: MIT](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

**Turn rough ideas into prompts that get much better answers from ChatGPT, Claude, Gemini or a local model.**

You type what you'd normally type. PromptTinker gives you back a prompt with an expert role, a clear task,
the details the answer depends on, requirements and an output format. It runs **offline**, needs **no
account or API key**, and has **zero dependencies**: just Python.

![PromptTinker turning "make me a workout plan" into a full prompt](docs/demo.gif)

Copy the prompt into any AI chat. More before/after examples are in **[examples.md](examples.md)**.

**Try it without installing anything:** the [web demo](https://ovbrav.github.io/prompttinker/) runs the same
improver in your browser.

## Install

You need Python 3.9 or newer. Check with `python3 --version`
(on a Mac, install it from [python.org](https://www.python.org/downloads/) if it's missing).

```bash
pip install git+https://github.com/ovbrav/prompttinker.git
```

Or, to try it without installing anything, download the code and run it from the folder:

```bash
git clone https://github.com/ovbrav/prompttinker.git
cd prompttinker
python3 -m prompttinker improve "write a cover letter for a barista job"
```

## Use it

| Command | What it does |
|---|---|
| `prompttinker improve "your idea"` | Rewrites your idea into a strong prompt (asks up to 3 quick questions) |
| `prompttinker check "your prompt"` | Scores a prompt 0-10 on six things and gives tips |
| `prompttinker templates list` | Lists 15 fill-in-the-blank templates |
| `prompttinker templates show email` | Prints one template |

Handy options (they work on every command):

- `--no-color`: plain text output
- `--json`: machine-readable output, for scripts
- `-f notes.txt`: read the prompt from a file instead of typing it
- `improve --copy` (or `-c`): copy the improved prompt to your clipboard
- `improve --prompt-only`: print just the prompt, for piping into other tools
- `improve --no-questions`: skip the questions and leave [blanks] instead

## Optional: use an AI model to improve prompts

The default improver is rule-based and works anywhere. If you run a local model in
[LM Studio](https://lmstudio.ai) or [Ollama](https://ollama.com), or have an OpenAI-compatible API key,
add `--ai` and a model rewrites the prompt instead:

```bash
# LM Studio: load a model and start the server (it listens on localhost:1234)
prompttinker improve --ai "make me a workout plan"

# Ollama
prompttinker improve --ai --base-url http://localhost:11434/v1 --model llama3.1 "make me a workout plan"
```

Settings can also come from environment variables (`PROMPTTINKER_BASE_URL`, `PROMPTTINKER_MODEL`,
`PROMPTTINKER_API_KEY`) or a config file at `~/.config/prompttinker/config.json`:

```json
{ "base_url": "http://localhost:1234/v1", "model": "qwen2.5-7b-instruct" }
```

Command-line flags win over environment variables, which win over the config file.

## How it works

```mermaid
flowchart LR
    A["Rough idea<br/>'make me a workout plan'"] --> B["Pick a recipe<br/>(14 kinds of request)"]
    B --> C["Rewrite the task<br/>as a direct instruction"]
    C --> D["Find missing details<br/>ask up to 3 questions"]
    D --> E["Build the prompt<br/>role, task, details,<br/>requirements, format"]
    E --> F["Score before and after<br/>with the checker"]
```

- **`improve`** (offline) recognises what kind of request you made: a workout plan, an email, code,
  an explanation, a travel plan and 9 more. Each kind has a *recipe* in
  [`recipes.py`](prompttinker/recipes.py): the right expert role, the details that kind of answer
  depends on, requirements that make it good, and a fitting output format. The recipe with the most
  keyword matches wins. PromptTinker only asks for details you didn't already give, and
  "What changed" lists only what it actually did.
- **`check`** scores six dimensions with plain rules (no AI): clear task, context, constraints,
  output format, examples and ambiguity. Same prompt, same score, every time.
- **`improve --ai`** sends your idea to an OpenAI-compatible endpoint using Python's built-in `urllib`,
  so there's still nothing extra to install.
- **The web demo** ([`web/`](web)) is a JavaScript port of the offline improver. Its recipes are
  exported from the Python code, and a test runs both versions on 127 ideas to check they give
  identical output.

More detail, including how to add your own recipe, is in **[docs/GUIDE.md](docs/GUIDE.md)**.

## Evaluation

[`eval/`](eval) holds rough ideas written the way people actually type, each labelled with the
kind of request it is. `python eval/evaluate.py` measures two things: whether PromptTinker picks the
right recipe, and how much the checker score improves.

| Set | Ideas | Right recipe | Average score before -> after | Improved prompts scoring 7+ |
|---|---:|---:|---:|---:|
| Development (used to build the rules) | 86 | 98% | 2.3 -> 8.0 | 90% |
| Held-out (never used to tune the rules) | 30 | 77% | 2.3 -> 8.0 | 90% |

The gap between the two rows is the honest finding: keyword rules work well on requests like the
ones they were built from, but miss new vocabulary ("deadlift", "discord bot", "limerick"). A first
held-out set exposed that the original first-match rule only got 60% right, which led to the current
most-matches rule. Even when the recipe is wrong, the general recipe still produces a usable prompt;
`--ai` mode handles unusual requests better.

## Development

```bash
python3 -m unittest discover -s tests -t .   # run the tests (the web parity test needs Node.js)
python3 eval/evaluate.py                       # measure recipe accuracy and score lift
python3 scripts/make_examples.py               # regenerate examples.md
python3 scripts/build_web.py                   # regenerate web/data.js after changing recipes
pip install pillow && python3 scripts/make_demo_gif.py   # regenerate docs/demo.gif
```

Every push runs lint (ruff), the tests with coverage on Linux, macOS and Windows, and the evaluation
(see [`.github/workflows`](.github/workflows)). All network calls in the tests are mocked.

```
prompttinker/   the package: cli.py, checker.py, local.py (offline improver), recipes.py, ai.py, templates.py
tests/          unit tests, CLI tests, evaluation and web parity checks
eval/           evaluation sets and evaluate.py
web/            browser demo (index.html + JavaScript port)
scripts/        generators for examples.md, web/data.js and docs/demo.gif
```

## License

[MIT](LICENSE)
