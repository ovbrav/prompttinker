"""Render docs/demo.gif: a simulated terminal session of `prompttinker improve`.

The output shown is the real CLI output; only the typing is simulated.
Needs Pillow (dev only, not a PromptTinker dependency):
    pip install pillow && python scripts/make_demo_gif.py
"""

import io
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from prompttinker import cli  # noqa: E402

IDEA = "make me a workout plan"
ANSWERS = ["build muscle", "beginner", "3 days a week, 45 minutes"]

COLS, ROWS = 116, 45
FONT_SIZE, LINE_H, PAD = 14, 19, 18
BG, FG = (30, 30, 46), (205, 214, 244)
COLORS = {"31": (243, 139, 168), "32": (166, 227, 161), "33": (249, 226, 175), "36": (137, 220, 235)}
DIM = (127, 132, 156)
PROMPT_COLOR = (180, 190, 254)


def find_font(bold=False):
    names = ["DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf",
             "Menlo.ttc", "Consolas.ttf"]
    for name in names:
        for base in ("/usr/share/fonts/truetype/dejavu/", "/System/Library/Fonts/", "C:/Windows/Fonts/", ""):
            try:
                return ImageFont.truetype(base + name, FONT_SIZE)
            except OSError:
                continue
    return ImageFont.load_default()


FONT, BOLD = find_font(), find_font(bold=True)
CHAR_W = FONT.getlength("M")


# ---- capture real CLI output, with the questions answered -------------------

def capture():
    """Return a list of events: ("type", text, style) for typed text, ("out", ansi_line) for output."""
    events = [("type", f'prompttinker improve "{IDEA}"', "cmd")]
    answers = iter(ANSWERS)
    buf = io.StringIO()

    def fake_terminal_ask(style):
        state = {"first": True}

        def ask(question):
            if state["first"]:
                state["first"] = False
                print(style.bold("A few quick questions make the prompt much better (press Enter to skip any):"))
            print(style.cyan("? ") + question + style.dim(" (Enter to skip) ") + "\x00ANSWER\x00")
            return next(answers, "")
        return ask

    cli.terminal_ask = fake_terminal_ask
    cli.can_ask_questions = lambda args: True
    cli.make_style = lambda args, stream=None: cli.Style(True)
    with redirect_stdout(buf):
        cli.main(["improve", IDEA])
    answers = iter(ANSWERS)
    for line in buf.getvalue().splitlines():
        if "\x00ANSWER\x00" in line:
            events.append(("out_partial", line.replace("\x00ANSWER\x00", "")))
            events.append(("type", next(answers), "answer"))
        else:
            events.append(("out", line))
    return events


# ---- terminal model ---------------------------------------------------------

ANSI = re.compile(r"\x1b\[(\d+)m")


def parse(ansi_text, base=None):
    """Split an ANSI string into (text, color, bold) runs."""
    runs, color, bold, pos = [], base or FG, False, 0
    for m in ANSI.finditer(ansi_text):
        if m.start() > pos:
            runs.append((ansi_text[pos:m.start()], color, bold))
        code = m.group(1)
        if code == "0":
            color, bold = base or FG, False
        elif code == "1":
            bold = True
        elif code == "2":
            color = DIM
        elif code in COLORS:
            color = COLORS[code]
        pos = m.end()
    if pos < len(ansi_text):
        runs.append((ansi_text[pos:], color, bold))
    return runs


def wrap(runs):
    """Wrap a line of runs at COLS columns."""
    lines, cur, width = [], [], 0
    for text, color, bold in runs:
        while text:
            room = COLS - width
            piece, text = text[:room], text[room:]
            cur.append((piece, color, bold))
            width += len(piece)
            if width >= COLS:
                lines.append(cur)
                cur, width = [], 0
    lines.append(cur)
    return lines


class Screen:
    def __init__(self):
        self.lines = [[]]

    def write_runs(self, runs):
        last = self.lines.pop()
        self.lines.extend(wrap(last + runs))

    def newline(self):
        self.lines.append([])

    def render(self, cursor=True):
        img = Image.new("RGB", (int(PAD * 2 + COLS * CHAR_W), PAD * 2 + ROWS * LINE_H + 24), BG)
        d = ImageDraw.Draw(img)
        # window buttons
        for i, c in enumerate([COLORS["31"], COLORS["33"], COLORS["32"]]):
            d.ellipse((PAD + i * 20, 10, PAD + i * 20 + 12, 22), fill=c)
        visible = self.lines[-ROWS:]
        for row, line in enumerate(visible):
            x, y = PAD, PAD + 24 + row * LINE_H
            for text, color, bold in line:
                d.text((x, y), text, font=BOLD if bold else FONT, fill=color)
                x += len(text) * CHAR_W
            if cursor and row == len(visible) - 1:
                d.rectangle((x, y + 2, x + CHAR_W - 1, y + LINE_H - 2), fill=FG)
        return img


def build():
    screen, frames = Screen(), []

    def snap(ms, cursor=True):
        frames.append((screen.render(cursor), ms))

    screen.write_runs([("$ ", PROMPT_COLOR, True)])
    snap(700)
    for kind, *rest in capture():
        if kind == "type":
            text, role = rest
            color = FG if role == "cmd" else COLORS["32"]
            for i in range(0, len(text), 2):
                screen.write_runs([(text[i:i + 2], color, False)])
                snap(45)
            snap(450)
            screen.newline()
        elif kind == "out_partial":
            screen.write_runs(parse(rest[0]))
            snap(500)
        else:
            screen.write_runs(parse(rest[0]))
            screen.newline()
            snap(70)
    frames[-1] = (screen.render(cursor=False), 6000)
    return frames


def main():
    frames = build()
    # One shared palette for every frame, so colors don't flicker between frames.
    sample = frames[-1][0].copy()
    swatch = ImageDraw.Draw(sample)
    for i, c in enumerate([BG, FG, DIM, PROMPT_COLOR, *COLORS.values()]):
        swatch.rectangle((i * 12, 0, i * 12 + 11, 8), fill=c)
    palette = sample.quantize(colors=64, dither=Image.Dither.NONE)
    images = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f, _ in frames]
    out = ROOT / "docs" / "demo.gif"
    images[0].save(out, save_all=True, append_images=images[1:], duration=[ms for _, ms in frames],
                   loop=0, optimize=True)
    print(f"wrote {out} ({len(frames)} frames, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
