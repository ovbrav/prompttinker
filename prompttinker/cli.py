"""Command-line interface: prompttinker check | improve | templates."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

from . import __version__
from .ai import AIError, improve_ai, resolve_config
from .checker import DIMENSIONS, LABELS, check
from .local import improve_local
from .templates import get_template, list_templates

# ---------------------------------------------------------------- output helpers

class Style:
    def __init__(self, enabled: bool):
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.enabled else text

    def bold(self, t): return self._wrap("1", t)
    def dim(self, t): return self._wrap("2", t)
    def green(self, t): return self._wrap("32", t)
    def yellow(self, t): return self._wrap("33", t)
    def red(self, t): return self._wrap("31", t)
    def cyan(self, t): return self._wrap("36", t)

    def score(self, value: float) -> str:
        text = f"{value:g}/10"
        if value >= 7:
            return self.green(text)
        if value >= 4:
            return self.yellow(text)
        return self.red(text)


def make_style(args, stream=None) -> Style:
    stream = stream or sys.stdout
    enabled = (
        not getattr(args, "no_color", False)
        and "NO_COLOR" not in os.environ
        and hasattr(stream, "isatty")
        and stream.isatty()
    )
    return Style(enabled)


def read_input(args) -> str:
    """Prompt text from the argument, a file (-f), or piped stdin."""
    if getattr(args, "file", None):
        with open(args.file, encoding="utf-8") as fh:
            return fh.read()
    if args.text:
        return " ".join(args.text)
    if not sys.stdin.isatty():
        return sys.stdin.read()
    return ""


def can_ask_questions(args) -> bool:
    if getattr(args, "no_questions", False) or getattr(args, "json", False):
        return False
    if getattr(args, "file", None) is None and not args.text:
        return False  # input came from a pipe, so stdin isn't the user
    return sys.stdin.isatty() and sys.stdout.isatty()


def terminal_ask(style: Style):
    state = {"first": True}

    def ask(question: str) -> str:
        if state["first"]:
            state["first"] = False
            print(style.bold("A few quick questions make the prompt much better (press Enter to skip any):"))
        try:
            return input(style.cyan("? ") + question + style.dim(" (Enter to skip) "))
        except EOFError:
            return ""
    return ask


CLIPBOARD_COMMANDS = (
    ("pbcopy",),                       # macOS
    ("clip",),                         # Windows
    ("wl-copy",),                      # Linux, Wayland
    ("xclip", "-selection", "clipboard"),  # Linux, X11
    ("xsel", "--clipboard", "--input"),
)


def copy_to_clipboard(text: str) -> bool:
    """Copy text with the system's clipboard tool. Returns False if none worked."""
    for cmd in CLIPBOARD_COMMANDS:
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, input=text, text=True, check=True, timeout=5,
                               encoding="utf-16" if cmd[0] == "clip" else "utf-8")
                return True
            except (OSError, subprocess.SubprocessError):
                continue
    return False


# ---------------------------------------------------------------- commands

def cmd_check(args) -> int:
    text = read_input(args)
    if not text.strip():
        print("Give me a prompt to check, e.g.  prompttinker check \"write a poem\"", file=sys.stderr)
        return 2
    result = check(text)
    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
        return 0
    s = make_style(args)
    print(s.bold("Overall: ") + s.score(result.overall))
    print()
    for dim in DIMENSIONS:
        print(f"  {LABELS[dim]:<14} {s.score(result.scores[dim])}")
    if result.tips:
        print()
        print(s.bold("Tips:"))
        for dim, tip in result.tips.items():
            print(f"  - {LABELS[dim]}: {tip}")
    print()
    print(s.dim("Tip: run  prompttinker improve \"...\"  to get a rewritten version."))
    return 0


def cmd_improve(args) -> int:
    text = read_input(args)
    if not text.strip():
        print("Give me an idea to improve, e.g.  prompttinker improve \"make me a workout plan\"", file=sys.stderr)
        return 2
    s = make_style(args)
    ask = terminal_ask(s) if can_ask_questions(args) else None

    try:
        if args.ai:
            config = resolve_config(cli={"base_url": args.base_url, "model": args.model, "api_key": args.api_key})
            result = improve_ai(text, config, ask=ask)
        else:
            result = improve_local(text, ask=ask)
    except AIError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    before, after = check(text).overall, check(result.prompt).overall
    if args.json:
        data = result.to_dict()
        data["score_before"], data["score_after"] = before, after
        print(json.dumps(data, indent=2))
        return 0

    copied = copy_to_clipboard(result.prompt) if args.copy else False

    if args.prompt_only:
        print(result.prompt)
        if args.copy and not copied:
            print("Couldn't copy: no clipboard tool found.", file=sys.stderr)
        return 0

    print()
    print(s.bold("=== Your improved prompt ==="))
    print()
    print(result.prompt)
    print()
    print(s.bold("What changed:"))
    for change in result.changes:
        print(f"  - {change}")
    if result.open_questions:
        print()
        print(s.bold("Fill in the [brackets] to make it even better. It's asking:"))
        for q in result.open_questions:
            print(f"  - {q}")
    print()
    source = "AI" if result.source == "ai" else "offline"
    print(f"Score: {s.score(before)} -> {s.score(after)}  " + s.dim(f"({source} improver)"))
    if args.copy:
        print(s.green("Copied to your clipboard.") if copied else s.yellow("Couldn't copy: no clipboard tool found."))
    return 0


def cmd_templates_list(args) -> int:
    items = list_templates()
    if args.json:
        print(json.dumps([{"name": n, "description": d} for n, d in items], indent=2))
        return 0
    s = make_style(args)
    width = max(len(n) for n, _ in items)
    for name, desc in items:
        print(f"  {s.bold(name.ljust(width))}  {desc}")
    print()
    print(s.dim("Show one with:  prompttinker templates show <name>"))
    return 0


def cmd_templates_show(args) -> int:
    try:
        body = get_template(args.name)
    except KeyError:
        names = ", ".join(n for n, _ in list_templates())
        print(f"No template called \"{args.name}\". Available: {names}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"name": args.name, "body": body}, indent=2))
        return 0
    s = make_style(args)
    print(s.dim(f"# {args.name}: replace every [BRACKETED] part with your own details"))
    print()
    print(body)
    return 0


# ---------------------------------------------------------------- parser

def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    hidden = argparse.SUPPRESS  # so the flags work before or after a subcommand
    common.add_argument("--no-color", action="store_true", default=hidden, help="plain output without colors")
    common.add_argument("--json", action="store_true", default=hidden, help="machine-readable JSON output")

    parser = argparse.ArgumentParser(
        prog="prompttinker",
        description="Turn rough ideas into better AI prompts. Works offline; no account or API key needed.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    p_check = sub.add_parser("check", parents=[common], help="score a prompt and get tips")
    p_check.add_argument("text", nargs="*", help="the prompt (or use -f, or pipe it in)")
    p_check.add_argument("-f", "--file", help="read the prompt from a file")
    p_check.set_defaults(func=cmd_check)

    p_imp = sub.add_parser("improve", parents=[common], help="rewrite a rough idea into a better prompt")
    p_imp.add_argument("text", nargs="*", help="your rough idea (or use -f, or pipe it in)")
    p_imp.add_argument("-f", "--file", help="read the idea from a file")
    p_imp.add_argument("--no-questions", action="store_true", help="don't ask follow-up questions")
    p_imp.add_argument("--prompt-only", action="store_true", help="print only the improved prompt (good for piping)")
    p_imp.add_argument("-c", "--copy", action="store_true", help="copy the improved prompt to your clipboard")
    ai = p_imp.add_argument_group("AI mode (optional)")
    ai.add_argument("--ai", action="store_true", help="use an OpenAI-compatible model (LM Studio, Ollama, OpenAI...)")
    ai.add_argument("--base-url", help="API base URL (default http://localhost:1234/v1)")
    ai.add_argument("--model", help="model name")
    ai.add_argument("--api-key", help="API key, if your server needs one")
    p_imp.set_defaults(func=cmd_improve)

    p_tpl = sub.add_parser("templates", parents=[common], help="fill-in-the-blank prompt templates")
    tsub = p_tpl.add_subparsers(dest="templates_command", metavar="<list|show>")
    p_list = tsub.add_parser("list", parents=[common], help="list templates")
    p_list.set_defaults(func=cmd_templates_list)
    p_show = tsub.add_parser("show", parents=[common], help="show one template")
    p_show.add_argument("name")
    p_show.set_defaults(func=cmd_templates_show)
    p_tpl.set_defaults(func=cmd_templates_list)

    return parser


def main(argv: list | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # --no-color/--json work at any level (e.g. "templates --no-color list").
    for flag in ("no_color", "json"):
        if not hasattr(args, flag):
            setattr(args, flag, False)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
