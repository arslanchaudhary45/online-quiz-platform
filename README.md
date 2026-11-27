# Online Quiz Platform

Create quizzes, randomize questions, evaluate answers, and display results. Data is stored in `quiz.json` next to the code. Use it from the
command line or from the web app below. The project ships with a
small amount of realistic demo data so the interface is not empty
on first run.

## Web app

```bash
cd online-quiz-platform
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. Create quizzes and add multiple-choice questions; take a quiz with questions in random order; get an instant score with per-question feedback and a pass/fail result; see attempt statistics per quiz. Set the `PORT`
environment variable to run on a different port.

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Command line

```bash
cd online-quiz-platform
python3 quiz.py --help
```

## Commands

### Quizzes

```bash
python3 quiz.py quiz create --title "Python Basics" --description "Variables and types" --time-limit 10
python3 quiz.py quiz list
python3 quiz.py quiz delete --id 2
```

### Questions

```bash
python3 quiz.py question add --quiz 1 --text "Which keyword defines a function?" --options "func|def|define|function" --answer 1
python3 quiz.py question list --quiz 1
python3 quiz.py question delete --quiz 1 --id 3
```

Options are separated by `|`, and `--answer` is the 0-based index of the correct option.

### Take a quiz and see results

```bash
python3 quiz.py take 1 --name "Arslan Nasir"
python3 quiz.py results
python3 quiz.py results --quiz 1
```

## Tests

```bash
pip install pytest
python3 -m pytest tests/ -q
```

## Data

Data is saved in `quiz.json` in this folder: quizzes with their questions, and attempts with scores. The pass mark is 60%.
