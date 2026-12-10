# Contributing

Ideas and fixes are welcome.

1. Fork the repo and create a branch.
2. Make your change. PromptTinker has no runtime dependencies; please keep it that way.
3. Run the tests: `python3 -m unittest discover -s tests -t .`
4. If you changed the offline improver, regenerate the examples: `python3 scripts/make_examples.py`
5. Open a pull request describing what changed and why.

The easiest way to help is a new recipe for a kind of request PromptTinker doesn't handle well yet.
See [docs/GUIDE.md](docs/GUIDE.md#add-your-own-recipe).
