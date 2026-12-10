import unittest

from prompttinker.checker import DIMENSIONS, TIPS, check


class CheckerTests(unittest.TestCase):
    def test_all_dimensions_scored_0_to_10(self):
        result = check("make me a workout plan")
        self.assertEqual(set(result.scores), set(DIMENSIONS))
        for value in result.scores.values():
            self.assertGreaterEqual(value, 0)
            self.assertLessEqual(value, 10)

    def test_empty_prompt_scores_low(self):
        self.assertLess(check("").overall, 3)

    def test_rough_prompt_scores_low(self):
        self.assertLess(check("make me a workout plan").overall, 4)

    def test_detailed_prompt_scores_high(self):
        prompt = (
            "You are a personal trainer. Create a 4-week workout plan for me. "
            "I am a beginner with 3 days a week, 45 minutes per session, dumbbells only. "
            "Avoid jumping exercises. For example, use goblet squats instead of jump squats. "
            "Output format: a table with Day | Exercise | Sets x Reps | Rest."
        )
        self.assertGreaterEqual(check(prompt).overall, 7)

    def test_deterministic(self):
        self.assertEqual(check("write a poem").to_dict(), check("write a poem").to_dict())

    def test_tips_only_for_low_scores(self):
        result = check("make me a workout plan")
        for dim, tip in result.tips.items():
            self.assertLess(result.scores[dim], 7)
            self.assertEqual(tip, TIPS[dim])

    def test_vague_words_lower_ambiguity(self):
        clear = check("Write a 200-word product description for a steel water bottle.")
        vague = check("Write something good about stuff and things, make it nice.")
        self.assertGreater(clear.scores["ambiguity"], vague.scores["ambiguity"])

    def test_output_format_detected(self):
        self.assertGreaterEqual(check("List the planets as a bullet list.").scores["output_format"], 3)
        self.assertEqual(check("Tell me about planets.").scores["output_format"], 0)

    def test_examples_detected(self):
        self.assertGreater(check("Name fruits, for example apples.").scores["examples"], 0)

    def test_to_dict_shape(self):
        data = check("explain gravity").to_dict()
        self.assertEqual(set(data), {"overall", "scores", "tips"})
        self.assertIsInstance(data["overall"], float)


if __name__ == "__main__":
    unittest.main()
