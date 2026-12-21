"""Quiz grading."""
from fractions import Fraction
import math


def _blank(answer):
    return answer is None or len(answer) == 0


def score_question(q, answer, penalty_pct=0, partial=False):
    """Points earned for one question.

    q = {"id": str, "type": "single" | "multi", "correct": str | list[str], "points": int}
    """
    if q["type"] not in ("single", "multi"):
        raise ValueError("unknown question type: %r" % (q["type"],))
    if not 0 <= penalty_pct <= 100:
        raise ValueError("penalty_pct out of range")
    if _blank(answer):
        return 0
    pts = q["points"]
    if q["type"] == "multi":
        correct, chosen = set(q["correct"]), set(answer)
        if chosen == correct:
            return pts
        if partial:
            return max(0, pts * (len(chosen & correct) - len(chosen - correct)) / len(correct))
    elif answer == q["correct"]:
        return pts
    if penalty_pct == 0:
        return 0
    return -pts * penalty_pct / 100


def score_quiz(questions, answers, penalty_pct=0, partial=False):
    """answers: dict question id -> answer (a missing id = unanswered)."""
    per = {q["id"]: score_question(q, answers.get(q["id"]), penalty_pct, partial) for q in questions}
    return {
        "earned": max(0, sum(per.values())),
        "possible": sum(q["points"] for q in questions),
        "per_question": per,
    }


def percent(questions, answers, penalty_pct=0, partial=False):
    res = score_quiz(questions, answers, penalty_pct, partial)
    if res["possible"] == 0:
        return 0.0
    x = Fraction(res["earned"]) * 100 / res["possible"]
    return math.floor(x * 10 + Fraction(1, 2)) / 10


def letter(pct):
    for limit, name in ((90, "A"), (80, "B"), (70, "C"), (60, "D")):
        if pct >= limit:
            return name
    return "F"


def grade_report(questions, answers, penalty_pct=0, partial=False):
    res = score_quiz(questions, answers, penalty_pct, partial)
    pct = percent(questions, answers, penalty_pct, partial)
    return {"earned": res["earned"], "possible": res["possible"], "percent": pct, "letter": letter(pct)}
