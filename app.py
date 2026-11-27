#!/usr/bin/env python3
"""Online Quiz Platform — web UI (Flask).

Reuses the logic in quiz.py; this file only adds HTTP routes and
pages. Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works: python3 quiz.py --help
"""

import os
import sys

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import quiz

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Online Quiz Platform"
APP_TAGLINE = "Create quizzes, take them, see your results"


@app.context_processor
def inject_globals():
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index():
    return render_template("index.html", stats=quiz.stats(),
                           quizzes=quiz.list_quizzes(),
                           attempts=quiz.list_attempts())


@app.route("/quiz/add", methods=["POST"])
def add_quiz():
    try:
        new_quiz = quiz.create_quiz(
            request.form.get("title", ""),
            request.form.get("description", ""),
            int(request.form.get("time_limit", 10) or 10))
        flash(f"Created quiz [{new_quiz['id']}] {new_quiz['title']}.",
              "success")
    except (quiz.QuizError, ValueError) as exc:
        flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/quiz/<int:quiz_id>/delete", methods=["POST"])
def delete_quiz(quiz_id):
    try:
        removed = quiz.delete_quiz(quiz_id)
        flash(f"Deleted quiz [{removed['id']}] {removed['title']}.",
              "success")
    except quiz.QuizError as exc:
        flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/quiz/<int:quiz_id>")
def quiz_detail(quiz_id):
    try:
        q = quiz.get_quiz(quiz_id)
        qstats = quiz.quiz_stats(quiz_id)
    except quiz.QuizError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    return render_template("quiz.html", quiz=q, qstats=qstats,
                           attempts=quiz.list_attempts(quiz_id))


@app.route("/quiz/<int:quiz_id>/question/add", methods=["POST"])
def add_question(quiz_id):
    try:
        options = [o.strip() for o in
                   request.form.getlist("options") if o.strip()]
        answer = int(request.form.get("answer", 0) or 0)
        question = quiz.add_question(quiz_id,
                                     request.form.get("text", ""),
                                     options, answer)
        flash(f"Added question [{question['id']}].", "success")
    except (quiz.QuizError, ValueError) as exc:
        flash(str(exc), "error")
    return redirect(url_for("quiz_detail", quiz_id=quiz_id))


@app.route("/quiz/<int:quiz_id>/question/<int:question_id>/delete",
           methods=["POST"])
def delete_question(quiz_id, question_id):
    try:
        quiz.delete_question(quiz_id, question_id)
        flash(f"Deleted question [{question_id}].", "success")
    except quiz.QuizError as exc:
        flash(str(exc), "error")
    return redirect(url_for("quiz_detail", quiz_id=quiz_id))


@app.route("/quiz/<int:quiz_id>/take")
def take(quiz_id):
    try:
        q = quiz.get_quiz(quiz_id)
    except quiz.QuizError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    if not q["questions"]:
        flash("This quiz has no questions yet.", "error")
        return redirect(url_for("quiz_detail", quiz_id=quiz_id))
    # Randomise question order per attempt (seeded by nothing: fresh
    # shuffle each time the page loads).
    questions = quiz.shuffled_questions(q)
    return render_template("take.html", quiz=q, questions=questions)


@app.route("/quiz/<int:quiz_id>/submit", methods=["POST"])
def submit(quiz_id):
    try:
        q = quiz.get_quiz(quiz_id)
        name = request.form.get("name", "").strip()
        # The take page posts question ids in order; map answers back
        # to the quiz's canonical question order for evaluation.
        order = [int(x) for x in request.form.get("order", "").split(",")
                 if x.strip()]
        answers_by_id: dict[int, int | None] = {}
        for qid in order:
            raw = request.form.get(f"q_{qid}")
            answers_by_id[qid] = int(raw) if raw not in (None, "") else None
        answers = [answers_by_id.get(question["id"])
                   for question in q["questions"]]
        attempt = quiz.submit_attempt(quiz_id, name, answers)
    except (quiz.QuizError, ValueError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("take", quiz_id=quiz_id))
    return redirect(url_for("result", quiz_id=quiz_id,
                            attempt_id=attempt["id"]))


@app.route("/quiz/<int:quiz_id>/result/<int:attempt_id>")
def result(quiz_id, attempt_id):
    try:
        q = quiz.get_quiz(quiz_id)
    except quiz.QuizError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    attempt = next((a for a in quiz.list_attempts(quiz_id)
                    if a["id"] == attempt_id), None)
    if attempt is None:
        flash(f"No attempt with id {attempt_id}.", "error")
        return redirect(url_for("quiz_detail", quiz_id=quiz_id))
    answers = [a if a != -1 else None for a in attempt["answers"]]
    result = quiz.evaluate(q, answers)
    attempt = {**attempt, "passed": result["passed"]}
    return render_template("result.html", quiz=q, attempt=attempt,
                           result=result)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
