#!/usr/bin/env python3
"""Online Quiz Platform — create quizzes, randomise questions,
evaluate answers and display results.

Service layer: pure functions owning the data and rules. The CLI and
the Flask app (``app.py``) both call these functions.

Data lives in ``quiz.json`` next to this file. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from datetime import datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "quiz.json")


class QuizError(ValueError):
    """Raised on invalid input or a missing record."""


def demo_data() -> dict:
    """Small realistic demo dataset (clearly marked demo data)."""
    return {
        "quizzes": [
            {"id": 1, "title": "Python Basics", "description":
             "Variables, types and control flow.", "time_limit": 10,
             "questions": [
                 {"id": 1, "text": "Which keyword defines a function in Python?",
                  "options": ["func", "def", "define", "function"],
                  "answer": 1},
                 {"id": 2, "text": "What does len([1, 2, 3]) return?",
                  "options": ["2", "3", "4", "0"], "answer": 1},
                 {"id": 3, "text": "Which of these is a mutable type?",
                  "options": ["tuple", "str", "list", "int"], "answer": 2},
             ]},
            {"id": 2, "title": "General Knowledge", "description":
             "A quick general-knowledge round.", "time_limit": 5,
             "questions": [
                 {"id": 4, "text": "What is the capital of Pakistan?",
                  "options": ["Lahore", "Karachi", "Islamabad", "Rawalpindi"],
                  "answer": 2},
                 {"id": 5, "text": "How many days are in a leap year?",
                  "options": ["365", "366", "364", "367"], "answer": 1},
             ]},
        ],
        "attempts": [
            {"id": 1, "quiz_id": 1, "name": "Arslan Nasir", "score": 2,
             "total": 3, "percentage": 66.7,
             "answers": [1, 1, 0], "taken_at": "2026-11-26 10:30"},
        ],
    }


def empty_data() -> dict:
    """Return an empty store."""
    return {"quizzes": [], "attempts": []}


def load_data() -> dict:
    """Load the store, seeding demo data on first run."""
    if not os.path.exists(DATA_FILE):
        data = demo_data()
        save_data(data)
        return data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting fresh.",
                  file=sys.stderr)
            return empty_data()
    for key in empty_data():
        data.setdefault(key, [])
    return data


def save_data(data: dict) -> None:
    """Persist the store as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _next_id(items: list[dict]) -> int:
    return max((i["id"] for i in items), default=0) + 1


def _find(items: list[dict], item_id: int) -> dict | None:
    return next((i for i in items if i["id"] == item_id), None)


def _require(items: list[dict], item_id: int, what: str) -> dict:
    item = _find(items, item_id)
    if item is None:
        raise QuizError(f"No {what} with id {item_id}.")
    return item


# ---------------------------------------------------------------------------
# Quizzes & questions
# ---------------------------------------------------------------------------

def create_quiz(title: str, description: str = "",
                time_limit: int = 10) -> dict:
    """Create a quiz and return it."""
    title = (title or "").strip()
    if not title:
        raise QuizError("Quiz title is required.")
    if time_limit < 1 or time_limit > 180:
        raise QuizError("Time limit must be 1–180 minutes.")
    data = load_data()
    quiz = {"id": _next_id(data["quizzes"]), "title": title,
            "description": (description or "").strip(),
            "time_limit": time_limit, "questions": []}
    data["quizzes"].append(quiz)
    save_data(data)
    return quiz


def add_question(quiz_id: int, text: str, options: list[str],
                 answer: int) -> dict:
    """Add a multiple-choice question to a quiz and return it."""
    text = (text or "").strip()
    options = [o.strip() for o in options if o.strip()]
    if not text:
        raise QuizError("Question text is required.")
    if len(options) < 2 or len(options) > 6:
        raise QuizError("A question needs 2–6 options.")
    if answer < 0 or answer >= len(options):
        raise QuizError(
            f"Correct answer index {answer} is out of range "
            f"(0–{len(options) - 1}).")
    data = load_data()
    quiz = _require(data["quizzes"], quiz_id, "quiz")
    all_q = [q for quiz_ in data["quizzes"] for q in quiz_["questions"]]
    question = {"id": _next_id(all_q), "text": text, "options": options,
                "answer": answer}
    quiz["questions"].append(question)
    save_data(data)
    return question


def delete_quiz(quiz_id: int) -> dict:
    """Delete a quiz and its attempts."""
    data = load_data()
    quiz = _require(data["quizzes"], quiz_id, "quiz")
    data["quizzes"].remove(quiz)
    data["attempts"] = [a for a in data["attempts"]
                        if a["quiz_id"] != quiz_id]
    save_data(data)
    return quiz


def delete_question(quiz_id: int, question_id: int) -> dict:
    """Delete one question from a quiz."""
    data = load_data()
    quiz = _require(data["quizzes"], quiz_id, "quiz")
    question = _require(quiz["questions"], question_id, "question")
    quiz["questions"].remove(question)
    save_data(data)
    return question


def list_quizzes() -> list[dict]:
    """Return all quizzes."""
    return load_data()["quizzes"]


def get_quiz(quiz_id: int) -> dict:
    """Return one quiz by id."""
    return _require(load_data()["quizzes"], quiz_id, "quiz")


def shuffled_questions(quiz: dict, seed: int | None = None) -> list[dict]:
    """Return the quiz's questions in random order (seeded if given)."""
    questions = list(quiz["questions"])
    rng = random.Random(seed)
    rng.shuffle(questions)
    return questions


# ---------------------------------------------------------------------------
# Attempts & evaluation
# ---------------------------------------------------------------------------

def evaluate(quiz: dict, answers: list[int | None]) -> dict:
    """Score ``answers`` against a quiz.

    ``answers`` lines up with ``quiz["questions"]`` in order; a
    ``None`` counts as unanswered (wrong). Returns score, total,
    percentage, pass/fail (60% to pass) and per-question detail.
    """
    questions = quiz["questions"]
    detail = []
    score = 0
    for i, question in enumerate(questions):
        given = answers[i] if i < len(answers) else None
        correct = given is not None and given == question["answer"]
        score += 1 if correct else 0
        detail.append({"question": question, "given": given,
                       "correct": correct})
    total = len(questions)
    percentage = round(100 * score / total, 1) if total else 0.0
    return {"score": score, "total": total, "percentage": percentage,
            "passed": percentage >= 60.0, "detail": detail}


def submit_attempt(quiz_id: int, name: str,
                   answers: list[int | None]) -> dict:
    """Evaluate answers, store the attempt and return it."""
    name = (name or "").strip()
    if not name:
        raise QuizError("Your name is required to take a quiz.")
    data = load_data()
    quiz = _require(data["quizzes"], quiz_id, "quiz")
    if not quiz["questions"]:
        raise QuizError("This quiz has no questions yet.")
    result = evaluate(quiz, answers)
    attempt = {"id": _next_id(data["attempts"]), "quiz_id": quiz_id,
               "name": name, "score": result["score"],
               "total": result["total"],
               "percentage": result["percentage"],
               "answers": [a if a is not None else -1 for a in answers],
               "taken_at": datetime.now().strftime("%Y-%m-%d %H:%M")}
    data["attempts"].append(attempt)
    save_data(data)
    return {**attempt, "passed": result["passed"]}


def list_attempts(quiz_id: int | None = None) -> list[dict]:
    """Return attempts, newest first, optionally for one quiz."""
    attempts = load_data()["attempts"]
    if quiz_id is not None:
        attempts = [a for a in attempts if a["quiz_id"] == quiz_id]
    return sorted(attempts, key=lambda a: a["id"], reverse=True)


def quiz_stats(quiz_id: int) -> dict:
    """Return attempt statistics for one quiz."""
    quiz = get_quiz(quiz_id)
    attempts = list_attempts(quiz_id)
    if not attempts:
        return {"quiz": quiz, "attempts": 0, "average": None,
                "best": None, "pass_rate": None}
    scores = [a["percentage"] for a in attempts]
    return {"quiz": quiz, "attempts": len(attempts),
            "average": round(sum(scores) / len(scores), 1),
            "best": max(scores),
            "pass_rate": round(100 * sum(1 for s in scores if s >= 60)
                               / len(scores), 1)}


def stats() -> dict[str, int]:
    """Return headline counts."""
    data = load_data()
    return {"quizzes": len(data["quizzes"]),
            "questions": sum(len(q["questions"]) for q in data["quizzes"]),
            "attempts": len(data["attempts"])}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_quiz(args) -> int:
    try:
        if args.action == "create":
            q = create_quiz(args.title, args.description or "",
                            args.time_limit)
            print(f"Created quiz [{q['id']}] {q['title']}.")
        elif args.action == "delete":
            q = delete_quiz(args.id)
            print(f"Deleted quiz [{q['id']}] {q['title']}.")
        else:
            quizzes = list_quizzes()
            if not quizzes:
                print("No quizzes yet.")
            for q in quizzes:
                print(f"[{q['id']}] {q['title']} — "
                      f"{len(q['questions'])} question(s), "
                      f"{q['time_limit']} min")
    except QuizError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_question(args) -> int:
    try:
        if args.action == "add":
            options = [o for o in (args.options or "").split("|")]
            q = add_question(args.quiz, args.text, options, args.answer)
            print(f"Added question [{q['id']}] to quiz {args.quiz}.")
        elif args.action == "delete":
            q = delete_question(args.quiz, args.id)
            print(f"Deleted question [{q['id']}].")
        else:
            quiz = get_quiz(args.quiz)
            if not quiz["questions"]:
                print("No questions yet.")
            for q in quiz["questions"]:
                opts = ", ".join(
                    f"{i}. {o}" for i, o in enumerate(q["options"]))
                print(f"[{q['id']}] {q['text']} — {opts} "
                      f"(correct: {q['answer']})")
    except QuizError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_take(args) -> int:
    try:
        quiz = get_quiz(args.quiz)
        if not quiz["questions"]:
            print("Error: this quiz has no questions yet.", file=sys.stderr)
            return 1
        print(f"Quiz: {quiz['title']} ({quiz['time_limit']} min)")
        answers: list[int | None] = []
        for i, question in enumerate(quiz["questions"], 1):
            print(f"\nQ{i}. {question['text']}")
            for j, option in enumerate(question["options"]):
                print(f"   {j}. {option}")
            while True:
                raw = input("Your answer (number, blank to skip): ").strip()
                if raw == "":
                    answers.append(None)
                    break
                try:
                    value = int(raw)
                except ValueError:
                    print("Enter a number from the list.")
                    continue
                if 0 <= value < len(question["options"]):
                    answers.append(value)
                    break
                print("That option does not exist.")
        attempt = submit_attempt(args.quiz, args.name, answers)
        print(f"\nResult: {attempt['score']}/{attempt['total']} "
              f"({attempt['percentage']}%) — "
              f"{'PASSED' if attempt['passed'] else 'FAILED'}")
    except QuizError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_results(args) -> int:
    try:
        attempts = list_attempts(args.quiz)
        if not attempts:
            print("No attempts yet.")
            return 0
        for a in attempts:
            print(f"[{a['id']}] {a['name']} — quiz {a['quiz_id']}: "
                  f"{a['score']}/{a['total']} ({a['percentage']}%) "
                  f"on {a['taken_at']}")
    except QuizError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="quiz.py",
        description="Online Quiz Platform — create quizzes, randomise "
                    "questions, evaluate answers and display results.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("quiz", help="Create, list or delete quizzes.")
    p.add_argument("action", choices=("create", "list", "delete"))
    p.add_argument("--title"); p.add_argument("--description")
    p.add_argument("--time-limit", type=int, default=10)
    p.add_argument("--id", type=int)
    p.set_defaults(func=cmd_quiz)

    p = sub.add_parser("question", help="Manage quiz questions.")
    p.add_argument("action", choices=("add", "list", "delete"))
    p.add_argument("--quiz", type=int, required=True)
    p.add_argument("--text")
    p.add_argument("--options", help="Options separated by |, e.g. 'a|b|c'.")
    p.add_argument("--answer", type=int, default=0,
                   help="Index of the correct option (0-based).")
    p.add_argument("--id", type=int)
    p.set_defaults(func=cmd_question)

    p = sub.add_parser("take", help="Take a quiz interactively.")
    p.add_argument("quiz", type=int, help="Quiz id.")
    p.add_argument("--name", required=True, help="Your name.")
    p.set_defaults(func=cmd_take)

    p = sub.add_parser("results", help="Show quiz results.")
    p.add_argument("--quiz", type=int, help="Filter to one quiz.")
    p.set_defaults(func=cmd_results)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
