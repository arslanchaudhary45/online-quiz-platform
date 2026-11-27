"""Tests for quiz.py core logic."""

import pytest

import quiz
from quiz import (
    QuizError, add_question, create_quiz, evaluate, quiz_stats,
    submit_attempt,
)


@pytest.fixture(autouse=True)
def _tmp_data(tmp_path, monkeypatch):
    monkeypatch.setattr(quiz, "DATA_FILE", str(tmp_path / "quiz.json"))
    monkeypatch.setattr(quiz, "demo_data", quiz.empty_data)


def _quiz_with_questions():
    q = create_quiz("Python Basics", "Intro", 10)
    add_question(q["id"], "What is 1+1?",
                 ["1", "2", "3"], 1)
    add_question(q["id"], "Capital of Pakistan?",
                 ["Lahore", "Islamabad"], 1)
    return q


def test_create_and_add_question():
    q = _quiz_with_questions()
    assert len(quiz.get_quiz(q["id"])["questions"]) == 2


def test_add_question_validates():
    q = create_quiz("Q", "", 5)
    with pytest.raises(QuizError):
        add_question(q["id"], "Too few?", ["only one"], 0)
    with pytest.raises(QuizError):
        add_question(q["id"], "Bad index?", ["a", "b"], 5)


def test_evaluate_scores_and_pass_mark():
    q = _quiz_with_questions()
    result = evaluate(quiz.get_quiz(q["id"]), [1, 0])
    assert result["score"] == 1
    assert result["percentage"] == 50.0
    assert result["passed"] is False
    assert evaluate(quiz.get_quiz(q["id"]), [1, 1])["passed"] is True


def test_evaluate_unanswered_counts_wrong():
    q = _quiz_with_questions()
    result = evaluate(quiz.get_quiz(q["id"]), [None, None])
    assert result["score"] == 0


def test_submit_attempt_stores_and_stats():
    q = _quiz_with_questions()
    attempt = submit_attempt(q["id"], "Arslan", [1, 1])
    assert attempt["score"] == 2
    stats = quiz_stats(q["id"])
    assert stats["attempts"] == 1
    assert stats["average"] == 100.0
    assert stats["best"] == 100.0


def test_shuffled_questions_keeps_all():
    q = _quiz_with_questions()
    shuffled = quiz.shuffled_questions(quiz.get_quiz(q["id"]), seed=42)
    assert sorted(x["id"] for x in shuffled) == \
        sorted(x["id"] for x in quiz.get_quiz(q["id"])["questions"])
