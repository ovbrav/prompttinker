# PromptTinker

**Turn rough ideas into prompts that get much better answers from ChatGPT, Claude, Gemini or a local model.**

You type what you'd normally type. PromptTinker gives you back a prompt with an expert role, a clear task,
the details the answer depends on, requirements and an output format. It runs **offline**, needs **no
account or API key**, and has **zero dependencies**: just Python.

![PromptTinker turning "make me a workout plan" into a full prompt](docs/demo.gif)

Copy the prompt into any AI chat. More before/after examples are in **[examples.md](examples.md)**.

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
- `improve --prompt-only`: print just the prompt, e.g. `prompttinker improve --prompt-only "poem about rain" | pbcopy` to copy it on a Mac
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

- **`check`** scores six dimensions with plain rules (no AI): clear task, context, constraints,
  output format, examples and ambiguity. Same prompt, same score, every time.
- **`improve`** (offline) recognises what kind of request you made (workout plan, email, code,
  explanation, travel plan and 9 more) and applies a *recipe* for it: the right expert role, the details
  that kind of answer depends on, requirements that make it good, and a fitting output format. It only
  asks for details you didn't already give, and "What changed" lists only what it actually did.
- **`improve --ai`** sends your idea to an OpenAI-compatible endpoint using Python's built-in `urllib`,
  so there's still nothing extra to install.

More detail, including how to add your own recipe, is in **[docs/GUIDE.md](docs/GUIDE.md)**.

## Development

```bash
python3 -m unittest discover -s tests -t .   # run the tests
python3 scripts/make_examples.py               # regenerate examples.md
pip install pillow && python3 scripts/make_demo_gif.py   # regenerate docs/demo.gif (Pillow is only needed for this)
```

Tests run on Linux, macOS and Windows on every push (see `.github/workflows/tests.yml`).
All network calls in the tests are mocked.

## License

[MIT](LICENSE)
