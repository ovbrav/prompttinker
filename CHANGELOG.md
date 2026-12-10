# Changelog

## 1.0.0 (2026-12-10)

First public release.

- `improve`: offline improver that turns a rough idea into a structured prompt (expert role, direct
  task, details, requirements, output format) using 14 recipes. Asks up to 3 questions in a terminal,
  leaves clearly marked `[blanks]` otherwise, and lists only the changes it actually made.
- `improve --ai`: optional rewrite by any OpenAI-compatible model (LM Studio, Ollama, OpenAI...),
  standard library only.
- `improve --copy`: copy the result to the clipboard on macOS, Windows and Linux.
- `check`: rule-based score on six dimensions, with tips.
- `templates`: 15 fill-in-the-blank templates.
- `--no-color` and `--json` on every command.
- Web demo: a JavaScript port of the offline improver, tested to match the Python output.
- Evaluation sets (86 development, 30 held-out ideas) and `eval/evaluate.py`.
- CI: lint, tests with coverage on Linux, macOS and Windows, evaluation summary.
