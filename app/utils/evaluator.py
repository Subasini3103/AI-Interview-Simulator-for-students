"""
Keyword + rubric-based evaluation engine.
Scores each dimension 0-10, then aggregates per session.
"""
from __future__ import annotations
import re
import json
from datetime import datetime
from app.extensions import db
from app.models.score import Score


# ---------------------------------------------------------------------------
# Per-response evaluation
# ---------------------------------------------------------------------------

def evaluate_response(answer: str, question) -> dict:
    """Score a single answer against a question's keyword list and heuristics."""
    answer_lower = answer.lower()
    keywords = question.get_keywords()

    # 1. Keyword matching (technical accuracy)
    matched = [kw for kw in keywords if _keyword_present(kw, answer_lower)]
    keyword_ratio = len(matched) / len(keywords) if keywords else 0.5
    technical_score = round(min(10.0, keyword_ratio * 10 + _length_bonus(answer, 0.5)), 1)

    # 2. Clarity – penalise very short, very long, or incoherent answers
    clarity_score = round(_clarity_heuristic(answer), 1)

    # 3. Completeness – word count + structural markers
    completeness_score = round(_completeness_heuristic(answer, keywords), 1)

    raw_score = round((technical_score * 0.5 + clarity_score * 0.25 + completeness_score * 0.25), 1)

    feedback = _generate_feedback(
        question, answer, matched, keywords,
        technical_score, clarity_score, completeness_score
    )

    return {
        "raw_score": raw_score,
        "technical": technical_score,
        "clarity": clarity_score,
        "completeness": completeness_score,
        "feedback": feedback,
        "matched_keywords": matched,
    }


def _keyword_present(keyword: str, text: str) -> bool:
    """Check if a keyword (or partial phrase) appears in the text."""
    pattern = re.compile(r'\b' + re.escape(keyword) + r'\b', re.IGNORECASE)
    return bool(pattern.search(text))


def _length_bonus(answer: str, weight: float) -> float:
    words = len(answer.split())
    if words >= 80:
        return weight
    if words >= 40:
        return weight * 0.6
    return 0.0


def _clarity_heuristic(answer: str) -> float:
    words = answer.split()
    word_count = len(words)
    if word_count < 10:
        return 2.0
    if word_count < 20:
        return 5.0
    sentences = re.split(r'[.!?]+', answer.strip())
    sentence_count = max(1, len([s for s in sentences if s.strip()]))
    avg_words_per_sentence = word_count / sentence_count

    score = 7.0
    if 10 <= avg_words_per_sentence <= 25:
        score += 1.5
    if word_count > 30:
        score += 0.5
    # Deduct for excessive repetition
    unique_ratio = len(set(w.lower() for w in words)) / word_count
    if unique_ratio < 0.4:
        score -= 2.0
    return max(0.0, min(10.0, score))


def _completeness_heuristic(answer: str, keywords: list) -> float:
    words = answer.split()
    word_count = len(words)

    score = 0.0
    # Word count tiers
    if word_count >= 100:
        score += 4.0
    elif word_count >= 60:
        score += 3.0
    elif word_count >= 30:
        score += 2.0
    elif word_count >= 10:
        score += 1.0

    # Structural markers
    structure_words = ["first", "second", "third", "finally", "because", "therefore",
                       "example", "such as", "for instance", "in conclusion", "however",
                       "moreover", "additionally", "step", "approach"]
    answer_lower = answer.lower()
    matched_structure = sum(1 for sw in structure_words if sw in answer_lower)
    score += min(3.0, matched_structure * 0.6)

    # Keyword coverage bonus
    if keywords:
        matched = sum(1 for kw in keywords if kw in answer_lower)
        score += min(3.0, (matched / len(keywords)) * 3.0)

    return max(0.0, min(10.0, score))


def _generate_feedback(question, answer, matched_kws, all_kws,
                        tech, clarity, completeness) -> str:
    parts = []

    if tech >= 8:
        parts.append("Excellent technical coverage.")
    elif tech >= 5:
        parts.append("Good technical response, but could be more thorough.")
    else:
        parts.append("Needs stronger technical depth.")

    if all_kws:
        missing = [kw for kw in all_kws if kw not in matched_kws]
        if missing:
            shown = missing[:4]
            parts.append(f"Consider mentioning: {', '.join(shown)}.")

    if clarity >= 8:
        parts.append("Your answer is clearly communicated.")
    elif clarity < 5:
        parts.append("Work on structuring your answer more clearly.")

    if completeness < 5:
        parts.append("Try to provide a more complete answer with examples or structured points.")

    if question.ideal_answer_hint:
        parts.append(f"Hint: {question.ideal_answer_hint}")

    return " ".join(parts) if parts else "Good attempt. Keep practising!"


# ---------------------------------------------------------------------------
# Session finalisation
# ---------------------------------------------------------------------------

def finalize_session(interview) -> None:
    """Aggregate scores, generate grade and suggestions, mark session complete."""
    from app.models.response import Response
    responses = Response.query.filter_by(session_id=interview.id).all()

    if not responses:
        interview.status = "completed"
        interview.total_score = 0
        interview.max_possible_score = 10
        interview.completed_at = datetime.utcnow()
        db.session.commit()
        return

    tech_scores = [r.technical_score or 0 for r in responses]
    clarity_scores = [r.clarity_score or 0 for r in responses]
    comp_scores = [r.completeness_score or 0 for r in responses]
    raw_scores = [r.raw_score or 0 for r in responses]

    n = len(responses)
    tech_avg = round(sum(tech_scores) / n, 2)
    clarity_avg = round(sum(clarity_scores) / n, 2)
    comp_avg = round(sum(comp_scores) / n, 2)
    overall = round((sum(raw_scores) / (n * 10)) * 100, 1)

    grade = _compute_grade(overall)
    strengths, weaknesses, suggestions = _generate_suggestions(
        tech_avg, clarity_avg, comp_avg, overall, interview.domain.name
    )

    # Upsert Score
    score_obj = Score.query.filter_by(session_id=interview.id).first()
    if not score_obj:
        score_obj = Score(session_id=interview.id)
        db.session.add(score_obj)

    score_obj.technical_avg = tech_avg
    score_obj.clarity_avg = clarity_avg
    score_obj.completeness_avg = comp_avg
    score_obj.overall_percentage = overall
    score_obj.grade = grade
    score_obj.strengths = json.dumps(strengths)
    score_obj.weaknesses = json.dumps(weaknesses)
    score_obj.suggestions = json.dumps(suggestions)

    # Update session
    interview.total_score = round(sum(raw_scores), 2)
    interview.max_possible_score = n * 10
    interview.status = "completed"
    interview.completed_at = datetime.utcnow()
    interview.feedback_summary = f"Overall: {overall}% ({grade}). {suggestions[0] if suggestions else ''}"

    db.session.commit()


def _compute_grade(percentage: float) -> str:
    if percentage >= 90: return "A+"
    if percentage >= 80: return "A"
    if percentage >= 70: return "B+"
    if percentage >= 60: return "B"
    if percentage >= 50: return "C"
    if percentage >= 40: return "D"
    return "F"


def _generate_suggestions(tech: float, clarity: float, comp: float, overall: float, domain: str):
    strengths = []
    weaknesses = []
    suggestions = []

    if tech >= 7.5:
        strengths.append("Strong technical knowledge demonstrated.")
    elif tech >= 5:
        strengths.append("Basic technical understanding is present.")
    else:
        weaknesses.append("Technical depth needs significant improvement.")
        suggestions.append(f"Study core {domain} concepts and practice explaining them out loud.")

    if clarity >= 7.5:
        strengths.append("Answers are well-structured and clear.")
    elif clarity >= 5:
        strengths.append("Communication is reasonably clear.")
    else:
        weaknesses.append("Answer clarity and structure need work.")
        suggestions.append("Use the STAR method (Situation, Task, Action, Result) for structured responses.")

    if comp >= 7.5:
        strengths.append("Answers cover topics comprehensively.")
    elif comp >= 5:
        strengths.append("Answers are moderately complete.")
    else:
        weaknesses.append("Answers lack completeness and examples.")
        suggestions.append("Practice giving detailed answers with concrete examples and edge cases.")

    if overall < 50:
        suggestions.append(f"Dedicate time to reviewing {domain} fundamentals before your next session.")
        suggestions.append("Try mock interviews with peers or review sample Q&A resources.")
    elif overall < 70:
        suggestions.append("Focus on articulating your reasoning clearly — interviewers value thought process.")
        suggestions.append("Work on time complexity explanations and real-world application examples.")
    else:
        suggestions.append("Great progress! Challenge yourself with harder problems and advanced topics.")
        if overall >= 85:
            suggestions.append("Consider practicing system design or leadership questions for senior roles.")

    if not weaknesses:
        weaknesses.append("Keep practising to maintain this level of performance.")
    if not suggestions:
        suggestions.append("Maintain your current study habits and explore advanced topics.")

    return strengths, weaknesses, suggestions
