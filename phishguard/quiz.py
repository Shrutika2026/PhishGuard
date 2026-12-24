"""Question bank and server-side scoring for the awareness quiz."""

from __future__ import annotations

from collections.abc import Mapping

QUIZ_QUESTIONS = (
    {
        "id": "q1",
        "prompt": "A message says your account will be closed in 10 minutes unless you sign in. What is the safest next step?",
        "options": (
            "Use the message link immediately",
            "Open the organization’s known website or app yourself",
            "Reply and ask the sender to confirm your password",
            "Forward it to coworkers to see what they think",
        ),
        "answer_index": 1,
        "explanation": "Urgency is a common pressure tactic. Reach the organization through a trusted address or app instead of the message link.",
    },
    {
        "id": "q2",
        "prompt": "A page uses HTTPS and shows a padlock, but the domain has an unfamiliar spelling. What does HTTPS prove?",
        "options": (
            "The website is operated by the real organization",
            "The page has no malicious content",
            "The connection is encrypted, not that the site is legitimate",
            "The link was checked by your bank",
        ),
        "answer_index": 2,
        "explanation": "HTTPS protects the connection. Scammers can also use HTTPS, so check the domain and how you reached the page.",
    },
    {
        "id": "q3",
        "prompt": "Someone claiming to be IT asks you to send a one-time sign-in code. What should you do?",
        "options": (
            "Share it if they know your name",
            "Share only the first half",
            "Do not share it; verify the request through an official channel",
            "Post it in your team chat",
        ),
        "answer_index": 2,
        "explanation": "One-time codes are authentication credentials. A legitimate support worker should not need you to reveal one.",
    },
    {
        "id": "q4",
        "prompt": "A QR code arrives in an unexpected delivery notice. What is a safer way to continue?",
        "options": (
            "Scan it because QR codes cannot hide destinations",
            "Visit the delivery company’s official site and check there",
            "Enter your card details to reveal the sender",
            "Send the QR code to an unknown person for decoding",
        ),
        "answer_index": 1,
        "explanation": "QR codes can hide a destination just like links. Use a known official site or app instead of an unexpected code.",
    },
    {
        "id": "q5",
        "prompt": "A vendor emails new payment details and asks for an urgent transfer. What is the best verification?",
        "options": (
            "Reply to the same email address",
            "Call a known, independently verified phone number",
            "Trust the logo and email signature",
            "Make a small test transfer first",
        ),
        "answer_index": 1,
        "explanation": "Payment changes should be confirmed through a previously trusted contact method, not contact details in the request.",
    },
    {
        "id": "q6",
        "prompt": "You entered your password on a page you now suspect was fake. What should you do first?",
        "options": (
            "Wait to see whether anything happens",
            "Change the password from the official site and report the incident",
            "Delete the email and do nothing else",
            "Send the password to IT so they can test it",
        ),
        "answer_index": 1,
        "explanation": "Change the exposed password through the legitimate site, update reused passwords, and report the event promptly.",
    },
)


def get_public_questions() -> list[dict[str, object]]:
    """Return quiz content without exposing answer keys to the browser."""
    return [
        {
            "id": question["id"],
            "prompt": question["prompt"],
            "options": question["options"],
        }
        for question in QUIZ_QUESTIONS
    ]


def grade_quiz(answers: Mapping[str, str]) -> dict[str, object]:
    expected_ids = {question["id"] for question in QUIZ_QUESTIONS}
    if set(answers) != expected_ids:
        raise ValueError("Answer every quiz question before submitting.")

    feedback: list[dict[str, object]] = []
    correct_answers = 0
    for question in QUIZ_QUESTIONS:
        selected = answers[question["id"]]
        options = question["options"]
        if (
            not isinstance(selected, str)
            or not selected.isdecimal()
            or not 0 <= int(selected) < len(options)
        ):
            raise ValueError("One or more selected answers are invalid.")

        selected_index = int(selected)
        correct_index = question["answer_index"]
        is_correct = selected_index == correct_index
        correct_answers += int(is_correct)
        feedback.append(
            {
                "prompt": question["prompt"],
                "is_correct": is_correct,
                "selected_answer": options[selected_index],
                "correct_answer": options[correct_index],
                "explanation": question["explanation"],
            }
        )

    total_questions = len(QUIZ_QUESTIONS)
    return {
        "correct_answers": correct_answers,
        "total_questions": total_questions,
        "score": round(correct_answers / total_questions * 100),
        "feedback": feedback,
    }
