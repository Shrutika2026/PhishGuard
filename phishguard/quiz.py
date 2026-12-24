"""Question bank and server-side scoring for the awareness quiz."""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence

QUIZ_QUESTION_COUNT = 6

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
    {
        "id": "q7",
        "prompt": "An unexpected email attachment is labeled as an overdue invoice. What should you do before opening it?",
        "options": (
            "Open it because the filename mentions your company",
            "Verify the invoice with the sender using a known contact method",
            "Disable your security software so the file opens",
            "Forward it to a personal email account",
        ),
        "answer_index": 1,
        "explanation": "Unexpected attachments can carry risk. Confirm the request through a trusted channel before opening them.",
    },
    {
        "id": "q8",
        "prompt": "A login page address contains the company name but has an extra word and a different domain ending. What is safest?",
        "options": (
            "Sign in because the company name appears in the address",
            "Check the page for a familiar logo",
            "Close it and go to the company site using a saved or known address",
            "Enter a made-up password to test the page",
        ),
        "answer_index": 2,
        "explanation": "A brand name in a URL does not prove ownership. Use a known address rather than a link you did not expect.",
    },
    {
        "id": "q9",
        "prompt": "Your phone receives an approval request for a sign-in you did not start. What should you do?",
        "options": (
            "Deny it and report the unexpected request",
            "Approve it to stop the notifications",
            "Send the request to a friend to approve",
            "Ignore it and keep approving future requests",
        ),
        "answer_index": 0,
        "explanation": "Unexpected multi-factor prompts may mean someone has your password. Deny them and report the activity.",
    },
    {
        "id": "q10",
        "prompt": "An email shows your manager’s name, but the sender address is unfamiliar and asks for gift cards. What is the safest response?",
        "options": (
            "Buy one card to confirm the request",
            "Reply to the email asking for more details",
            "Follow the request because the display name matches",
            "Verify with your manager using a known work contact method",
        ),
        "answer_index": 3,
        "explanation": "Display names can be copied. Confirm unusual requests through a contact method you already trust.",
    },
    {
        "id": "q11",
        "prompt": "A shared document link unexpectedly asks you to sign in again. What should you do?",
        "options": (
            "Enter your password because the document name looks familiar",
            "Open the organization’s document service directly and check for the file",
            "Use the same password on the page to see what happens",
            "Send your login code to the person who shared it",
        ),
        "answer_index": 1,
        "explanation": "Unexpected sign-in prompts can be used to collect credentials. Check the document through the official service.",
    },
    {
        "id": "q12",
        "prompt": "A caller claiming to be support asks you to install a remote-access app. What is the safest action?",
        "options": (
            "Install it if the caller knows your device type",
            "Install it but do not share the screen",
            "End the call and verify the request with official support",
            "Give the caller your account password first",
        ),
        "answer_index": 2,
        "explanation": "Unrequested remote access can expose your device. Verify support requests through an official channel.",
    },
    {
        "id": "q13",
        "prompt": "A text message says a small delivery fee is due and includes a payment link. What should you do?",
        "options": (
            "Pay quickly so the package is not returned",
            "Reply with your address to confirm delivery",
            "Open the delivery company’s official app or website to check",
            "Share the link with friends to ask if it is real",
        ),
        "answer_index": 2,
        "explanation": "Unexpected payment links can imitate delivery notices. Check shipment details through the company’s official service.",
    },
    {
        "id": "q14",
        "prompt": "You learn that a password you reused may have been exposed in a breach. What should you do?",
        "options": (
            "Change it on affected accounts and use unique passwords going forward",
            "Keep using it unless you see suspicious activity",
            "Add your birth year to make it stronger",
            "Send it to support so they can check it",
        ),
        "answer_index": 0,
        "explanation": "Change exposed and reused passwords, and use unique credentials for each account.",
    },
    {
        "id": "q15",
        "prompt": "Your browser warns that a site may be dangerous, but the page is needed for work. What should you do?",
        "options": (
            "Dismiss the warning and continue",
            "Stop and ask your IT or security team to verify the site",
            "Try the same page in another browser",
            "Turn off browser protection temporarily",
        ),
        "answer_index": 1,
        "explanation": "Do not bypass a security warning. Ask the appropriate team to verify the destination safely.",
    },
    {
        "id": "q16",
        "prompt": "A social media giveaway says you must enter your account password to claim a prize. What should you do?",
        "options": (
            "Enter it if the page has a padlock",
            "Use an old password instead",
            "Share it only if the prize is valuable",
            "Do not provide your password; report or ignore the giveaway",
        ),
        "answer_index": 3,
        "explanation": "Legitimate giveaways do not need your account password. HTTPS does not make an untrusted request legitimate.",
    },
    {
        "id": "q17",
        "prompt": "An unexpected calendar invitation contains a link to view meeting details after signing in. What is safest?",
        "options": (
            "Sign in through the invitation link",
            "Check your calendar or meeting service directly and report the invite if suspicious",
            "Forward the invitation to everyone on your team",
            "Download any attached meeting software",
        ),
        "answer_index": 1,
        "explanation": "Unexpected invitations can carry deceptive links. Check your known calendar service directly.",
    },
    {
        "id": "q18",
        "prompt": "You receive a suspicious message in your work inbox. What is the best way to report it?",
        "options": (
            "Reply to ask whether it is genuine",
            "Post the full message publicly",
            "Use your organization’s approved report-phishing process",
            "Forward it to an unknown address you found online",
        ),
        "answer_index": 2,
        "explanation": "Use your organization’s reporting process so the security team can investigate without spreading the message.",
    },
)


def get_next_question_ids(
    used_question_ids: Sequence[str] = (),
    previous_question_ids: Sequence[str] = (),
) -> list[str]:
    """Choose six questions without repeating any until the bank cycles."""
    question_ids = [question["id"] for question in QUIZ_QUESTIONS]
    known_ids = set(question_ids)
    used_ids = {question_id for question_id in used_question_ids if question_id in known_ids}
    available_ids = [question_id for question_id in question_ids if question_id not in used_ids]
    if len(available_ids) < QUIZ_QUESTION_COUNT:
        available_ids = question_ids

    selected_ids = random.sample(available_ids, QUIZ_QUESTION_COUNT)
    if set(selected_ids) == set(previous_question_ids):
        replacements = [question_id for question_id in available_ids if question_id not in selected_ids]
        if replacements:
            selected_ids[-1] = random.choice(replacements)
    return selected_ids


def _questions_for_ids(question_ids: Sequence[str]) -> list[dict[str, object]]:
    if (
        len(question_ids) != QUIZ_QUESTION_COUNT
        or any(not isinstance(question_id, str) for question_id in question_ids)
        or len(set(question_ids)) != QUIZ_QUESTION_COUNT
    ):
        raise ValueError("This quiz attempt is invalid. Start a new quiz.")

    questions_by_id = {question["id"]: question for question in QUIZ_QUESTIONS}
    try:
        return [questions_by_id[question_id] for question_id in question_ids]
    except KeyError as error:
        raise ValueError("This quiz attempt is invalid. Start a new quiz.") from error


def get_public_questions(
    question_ids: Sequence[str] | None = None,
) -> list[dict[str, object]]:
    """Return quiz content without exposing answer keys to the browser."""
    questions = QUIZ_QUESTIONS if question_ids is None else _questions_for_ids(question_ids)
    return [
        {
            "id": question["id"],
            "prompt": question["prompt"],
            "options": question["options"],
        }
        for question in questions
    ]


def grade_quiz(
    answers: Mapping[str, str],
    question_ids: Sequence[str] | None = None,
) -> dict[str, object]:
    questions = QUIZ_QUESTIONS if question_ids is None else _questions_for_ids(question_ids)
    expected_ids = {question["id"] for question in questions}
    if set(answers) != expected_ids:
        raise ValueError("Answer every quiz question before submitting.")

    feedback: list[dict[str, object]] = []
    correct_answers = 0
    for question in questions:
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

    total_questions = len(questions)
    return {
        "correct_answers": correct_answers,
        "total_questions": total_questions,
        "score": round(correct_answers / total_questions * 100),
        "feedback": feedback,
    }
