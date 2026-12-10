import unittest

from prompttinker.checker import check
from prompttinker.local import improve_local, rewrite_task
from prompttinker.recipes import RECIPES, find_recipe

IDEAS = [
    "make me a workout plan",
    "write an email to my professor asking for an extension",
    "explain quantum computing",
    "give me ideas for my little sister's birthday party",
    "python script that renames all the photos in a folder by date",
]


class RecipeTests(unittest.TestCase):
    def test_find_recipe(self):
        cases = {
            "make me a workout plan": "workout",
            "meal plan to lose weight": "meal",
            "plan a 5 day trip to tokyo": "travel",
            "help me write a cover letter": "job",
            "write an email to my landlord": "message",
            "python script that renames files": "code",
            "write a poem about rain": "creative",
            "instagram caption for my bakery": "social",
            "summarize this article": "summarize",
            "iphone vs android": "compare",
            "explain how vaccines work": "learn",
            "ideas for a science fair project": "ideas",
            "make a plan to save money": "plan",
            "tell me a fun fact": "general",
        }
        for text, expected in cases.items():
            self.assertEqual(find_recipe(text).name, expected, text)

    def test_general_recipe_is_last_and_matches_anything(self):
        self.assertEqual(RECIPES[-1].name, "general")
        self.assertEqual(find_recipe("zzz").name, "general")

    def test_every_recipe_is_complete(self):
        for r in RECIPES:
            self.assertTrue(r.role and r.verb and r.output_format and r.requirements and r.slots, r.name)


class RewriteTaskTests(unittest.TestCase):
    def rw(self, text):
        return rewrite_task(text, find_recipe(text))

    def test_generic_verb_replaced(self):
        self.assertEqual(self.rw("make me a workout plan"), "Create a workout plan for me.")

    def test_politeness_stripped(self):
        self.assertEqual(self.rw("hey can you please write a poem about my dog"), "Write a poem about my dog.")

    def test_specific_verb_kept(self):
        self.assertEqual(self.rw("explain quantum computing"), "Explain quantum computing.")

    def test_question(self):
        self.assertEqual(self.rw("what is a black hole?"), "Answer this question: What is a black hole?")

    def test_want_to(self):
        self.assertEqual(self.rw("i want to learn python"), "Help me learn python.")

    def test_noun_phrase_gets_verb_and_article(self):
        self.assertEqual(self.rw("email to my boss about friday"), "Write an email to my boss about friday.")
        self.assertEqual(self.rw("poem about rain"), "Write a poem about rain.")

    def test_plural_no_article(self):
        self.assertEqual(self.rw("ideas for a birthday party"), "Brainstorm ideas for a birthday party.")

    def test_summary_of(self):
        self.assertEqual(self.rw("summary of this article"), "Summarize this article.")

    def test_question_without_question_mark(self):
        self.assertEqual(
            self.rw("what should I eat before a run"), "Answer this question: What should I eat before a run?"
        )

    def test_weak_question_word_needs_question_mark(self):
        self.assertEqual(self.rw("do my homework"), "Help me with my homework.")

    def test_pronoun_object_keeps_wording(self):
        self.assertEqual(self.rw("make it better"), "Make it better.")

    def test_things_to_make_are_created_not_explained(self):
        self.assertEqual(self.rw("study plan for my calc exam"), "Create a study plan for my calc exam.")

    def test_video_script_is_not_code(self):
        self.assertEqual(find_recipe("tiktok script for my roblox game").name, "social")
        self.assertEqual(find_recipe("write a script to back up my photos").name, "code")

    def test_capital_i(self):
        self.assertIn("I", self.rw("write a speech i can give at graduation"))


class ImproveLocalTests(unittest.TestCase):
    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            improve_local("   ")

    def test_structure(self):
        r = improve_local("make me a workout plan")
        self.assertTrue(r.prompt.startswith("You are a certified personal trainer"))
        for part in ("Task: Create a workout plan for me.", "About me:", "Requirements:", "Output format:"):
            self.assertIn(part, r.prompt)
        self.assertEqual(r.source, "local")

    def test_much_better_score(self):
        for idea in IDEAS:
            before = check(idea).overall
            after = check(improve_local(idea).prompt).overall
            self.assertGreaterEqual(after, 7, idea)
            self.assertGreaterEqual(after - before, 3, idea)

    def test_outputs_differ_by_kind_of_request(self):
        prompts = [improve_local(i).prompt for i in IDEAS]
        roles = {p.splitlines()[0] for p in prompts}
        formats = {p.splitlines()[-1] for p in prompts}
        self.assertEqual(len(roles), len(IDEAS))
        self.assertEqual(len(formats), len(IDEAS))

    def test_user_wording_kept(self):
        r = improve_local("write an email to my professor asking for an extension")
        self.assertIn("my professor asking for an extension", r.prompt)

    def test_extra_sentences_kept_as_context(self):
        r = improve_local("make me a meal plan. I'm vegetarian and broke.")
        self.assertIn("Context: I'm vegetarian and broke.", r.prompt)

    def test_given_details_not_asked_again(self):
        r = improve_local("make me a workout plan, I'm a beginner with dumbbells at home, 3 days a week")
        self.assertNotIn("Fitness level:", r.prompt)
        self.assertNotIn("Equipment:", r.prompt)
        self.assertNotIn("Schedule:", r.prompt)
        self.assertTrue(any("Kept details you already gave" in c for c in r.changes))

    def test_missing_details_are_blanks_and_open_questions(self):
        r = improve_local("make me a workout plan")
        self.assertIn("- Goal: [", r.prompt)
        self.assertEqual(len(r.open_questions), 5)
        self.assertIn("still in [brackets]", r.prompt)

    def test_ask_fills_up_to_three(self):
        asked = []

        def ask(q):
            asked.append(q)
            return {0: "build muscle", 1: "beginner", 2: "3 days, 45 minutes"}[len(asked) - 1]

        r = improve_local("make me a workout plan", ask=ask)
        self.assertEqual(len(asked), 3)
        self.assertIn("- Goal: build muscle", r.prompt)
        self.assertIn("- Fitness level: beginner", r.prompt)
        self.assertIn("- Schedule: 3 days, 45 minutes", r.prompt)
        self.assertIn("- Equipment: [", r.prompt)
        self.assertEqual(len(r.open_questions), 2)
        self.assertTrue(any("Added your answers for goal, fitness level, schedule" in c for c in r.changes))

    def test_skipped_answer_stays_blank(self):
        r = improve_local("make me a workout plan", ask=lambda q: "")
        self.assertIn("- Goal: [", r.prompt)
        self.assertEqual(len(r.open_questions), 5)

    def test_no_blank_instruction_when_all_answered(self):
        r = improve_local("explain photosynthesis", ask=lambda q: "an answer")
        self.assertNotIn("[brackets]", r.prompt)
        self.assertEqual(r.open_questions, [])
        self.assertFalse(any("assumptions" in c for c in r.changes))

    def test_changes_are_truthful(self):
        r = improve_local("Explain quantum computing")
        # The task line was already a direct instruction, so we don't claim to rewrite it.
        self.assertFalse(any(c.startswith("Rewrote") for c in r.changes))
        r = improve_local("make me a workout plan")
        self.assertTrue(any(c.startswith("Rewrote") for c in r.changes))
        self.assertTrue(any("4 requirements" in c for c in r.changes))

    def test_to_dict(self):
        d = improve_local("poem about rain").to_dict()
        self.assertEqual(set(d), {"original", "prompt", "changes", "open_questions", "source"})

    def test_deterministic(self):
        self.assertEqual(improve_local("poem about rain").prompt, improve_local("poem about rain").prompt)


if __name__ == "__main__":
    unittest.main()
