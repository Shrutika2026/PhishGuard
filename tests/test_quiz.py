import unittest

from phishguard.quiz import (
    QUIZ_QUESTIONS,
    QUIZ_QUESTION_COUNT,
    get_next_question_ids,
    get_public_questions,
    grade_quiz,
)


class QuizTests(unittest.TestCase):
    def test_public_questions_do_not_include_answer_keys(self):
        public_questions = get_public_questions()

        self.assertEqual(len(public_questions), len(QUIZ_QUESTIONS))
        self.assertTrue(all("answer_index" not in item for item in public_questions))

    def test_selected_quiz_questions_are_public_and_grade_against_selected_set(self):
        question_ids = get_next_question_ids()
        public_questions = get_public_questions(question_ids)
        questions_by_id = {question["id"]: question for question in QUIZ_QUESTIONS}
        answers = {
            question_id: str(questions_by_id[question_id]["answer_index"])
            for question_id in question_ids
        }

        result = grade_quiz(answers, question_ids)

        self.assertEqual(len(public_questions), QUIZ_QUESTION_COUNT)
        self.assertTrue(all("answer_index" not in item for item in public_questions))
        self.assertEqual(result["correct_answers"], QUIZ_QUESTION_COUNT)
        self.assertEqual(result["total_questions"], QUIZ_QUESTION_COUNT)

    def test_question_sets_do_not_repeat_until_the_bank_cycles(self):
        first_set = get_next_question_ids()
        second_set = get_next_question_ids(first_set)
        third_set = get_next_question_ids([*first_set, *second_set])

        self.assertFalse(set(first_set).intersection(second_set))
        self.assertFalse(set(first_set + second_set).intersection(third_set))

        next_round = get_next_question_ids(
            [*first_set, *second_set, *third_set],
            previous_question_ids=third_set,
        )
        self.assertEqual(len(next_round), QUIZ_QUESTION_COUNT)
        self.assertNotEqual(set(next_round), set(third_set))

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
