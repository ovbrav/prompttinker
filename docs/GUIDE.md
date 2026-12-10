# PromptTinker guide

## What makes a prompt good

PromptTinker's checker looks for six things. Each is scored 0-10 and the overall score is the average.

| Dimension | What it looks for | Quick fix |
|---|---|---|
| Clear task | An instruction verb (Write, Explain, Create...) near the start | Start with what you want done |
| Context | Who it's for, why, or a role ("You are a...") | Add one line about you or the reader |
| Constraints | Limits: length, numbers, "avoid", "must", a Requirements list | Say how long and what to avoid |
| Output format | Table, bullet list, steps, headings, JSON... | Say how the answer should look |
| Examples | "for example", "e.g.", a sample | Show one example of what you want |
| Ambiguity | Vague words: something, stuff, good, better, nice | Swap them for specific words |

The scores come from simple rules, not an AI, so they are a guide rather than a verdict.
A short prompt can still work well; the checker tells you what's missing, not what's wrong.

## How the offline improver works

`prompttinker/recipes.py` holds 14 recipes, one per kind of request:
workout, meal, travel, job applications, emails and messages, code, creative writing,
social posts, summaries, comparisons, learning and explanations, brainstorming, plans,
and a general fallback.

Each recipe has:

- **keywords**: a pattern that recognises the request. The recipe with the most distinct keyword matches wins;
  ties go to the earliest match, and the broad recipes (`plan`, `ideas`) lose ties to specific ones
- **role**: the expert the AI should act as
- **slots**: the details the answer depends on, each with a question, a `[placeholder]`,
  and a pattern that spots whether your request already mentions it
- **requirements** and an **output format** that make that kind of answer good

`prompttinker/local.py` then:

1. Rewrites your first sentence into a direct instruction ("make me a workout plan" becomes
   "Create a workout plan for me."). Extra sentences are kept as context.
2. Picks the recipe and finds which details you haven't given.
3. In a terminal, asks for up to 3 of those. The rest become `[blanks]`.
4. Builds the prompt: role, task, details, requirements, output format.
5. Lists only the changes it actually made.

## Add your own recipe

Add a `Recipe(...)` to `RECIPES` in `prompttinker/recipes.py`, above the `general` recipe. Then:

1. Add a few example ideas for it to `eval/ideas.csv` and a line to `test_find_recipe` in `tests/test_local.py`.
2. Regenerate the web demo's data and the examples: `python3 scripts/build_web.py && python3 scripts/make_examples.py`
3. Run the tests and the evaluation:

```bash
python3 -m unittest discover -s tests -t .
python3 eval/evaluate.py
```

Don't add the held-out ideas' words to your recipe just to raise its score: that set only means
something if the rules never saw it.

## AI mode

`prompttinker improve --ai` sends your idea to any server that speaks the OpenAI chat API:
LM Studio (default, `http://localhost:1234/v1`), Ollama (`http://localhost:11434/v1`), llama.cpp,
OpenRouter or OpenAI. The model is asked to reply in JSON with the improved prompt, a list of changes
and up to 3 questions. In a terminal, PromptTinker asks you those questions and makes a second request
with your answers.

If the server can't be reached, you get a short message suggesting you run without `--ai`.
