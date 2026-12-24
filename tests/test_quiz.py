import unittest

from phishguard.quiz import QUIZ_QUESTIONS, get_public_questions, grade_quiz


class QuizTests(unittest.TestCase):
    def test_public_questions_do_not_include_answer_keys(self):
        public_questions = get_public_questions()

        self.assertEqual(len(public_questions), len(QUIZ_QUESTIONS))
        self.assertTrue(all("answer_index" not in item for item in public_questions))

    def test_grades_all_correct_answers(self):
        answers = {
            question["id"]: str(question["answer_index"])
            for question in QUIZ_QUESTIONS
        }

        result = grade_quiz(answers)

        self.assertEqual(result["correct_answers"], len(QUIZ_QUESTIONS))
        self.assertEqual(result["score"], 100)

    def test_grades_incorrect_answers_and_explains_them(self):
        answers = {question["id"]: "0" for question in QUIZ_QUESTIONS}

        result = grade_quiz(answers)

        self.assertLess(result["score"], 100)
        self.assertTrue(any(not item["is_correct"] for item in result["feedback"]))
        self.assertTrue(all(item["explanation"] for item in result["feedback"]))

    def test_rejects_missing_unknown_and_out_of_range_answers(self):
        for answers in (
            {},
            {**{question["id"]: "0" for question in QUIZ_QUESTIONS}, "extra": "0"},
            {
                **{question["id"]: "0" for question in QUIZ_QUESTIONS[:-1]},
                QUIZ_QUESTIONS[-1]["id"]: "99",
            },
        ):
            with self.subTest(answers=answers), self.assertRaises(ValueError):
                grade_quiz(answers)


if __name__ == "__main__":
    unittest.main()
