from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import login_required, current_user
from app.extensions import db
from app.models.domain import Domain
from app.models.question import Question
from app.models.interview_session import InterviewSession
from app.models.response import Response
from app.utils.evaluator import evaluate_response
import random

interview_bp = Blueprint("interview", __name__)

QUESTIONS_PER_SESSION = 7


@interview_bp.route("/select-domain")
@login_required
def select_domain():
    domains = Domain.query.all()
    return render_template("interview/select_domain.html", domains=domains)


@interview_bp.route("/start/<int:domain_id>", methods=["POST"])
@login_required
def start(domain_id):
    domain = Domain.query.get_or_404(domain_id)
    questions = Question.query.filter_by(domain_id=domain_id).all()

    if len(questions) < 3:
        flash("Not enough questions available for this domain. Please try another.", "warning")
        return redirect(url_for("interview.select_domain"))

    # Select randomized set of questions
    selected = random.sample(questions, min(QUESTIONS_PER_SESSION, len(questions)))

    # Create interview session
    interview = InterviewSession(
        user_id=current_user.id,
        domain_id=domain_id,
        num_questions=len(selected),
        status="in_progress"
    )
    db.session.add(interview)
    db.session.commit()

    # Store question order in server session
    session[f"interview_{interview.id}_questions"] = [q.id for q in selected]
    session[f"interview_{interview.id}_index"] = 0

    return redirect(url_for("interview.question", session_id=interview.id))


@interview_bp.route("/session/<int:session_id>")
@login_required
def question(session_id):
    interview = InterviewSession.query.get_or_404(session_id)

    if interview.user_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.home"))

    if interview.status == "completed":
        return redirect(url_for("evaluation.results", session_id=session_id))

    q_ids = session.get(f"interview_{session_id}_questions", [])
    q_index = session.get(f"interview_{session_id}_index", 0)

    if not q_ids:
        flash("Session expired. Please start a new interview.", "warning")
        return redirect(url_for("interview.select_domain"))

    if q_index >= len(q_ids):
        return redirect(url_for("interview.finish", session_id=session_id))

    total = len(q_ids)
    return render_template(
        "interview/question.html",
        interview=interview,
        q_index=q_index,
        total=total,
    )


@interview_bp.route("/api/question/<int:session_id>/<int:q_index>")
@login_required
def api_get_question(session_id, q_index):
    interview = InterviewSession.query.get_or_404(session_id)
    if interview.user_id != current_user.id:
        return jsonify({"error": "Access denied"}), 403

    q_ids = session.get(f"interview_{session_id}_questions", [])

    if not q_ids or q_index >= len(q_ids):
        return jsonify({"done": True})

    question = Question.query.get(q_ids[q_index])
    if not question:
        return jsonify({"error": "Question not found"}), 404

    return jsonify({
        "id": question.id,
        "text": question.text,
        "category": question.category,
        "difficulty": question.difficulty,
        "time_limit": question.time_limit,
        "index": q_index,
        "total": len(q_ids),
        "done": False,
    })


@interview_bp.route("/api/submit/<int:session_id>", methods=["POST"])
@login_required
def api_submit_answer(session_id):
    interview = InterviewSession.query.get_or_404(session_id)
    if interview.user_id != current_user.id:
        return jsonify({"error": "Access denied"}), 403

    data = request.get_json()
    question_id = data.get("question_id")
    answer_text = data.get("answer", "").strip()
    time_taken = data.get("time_taken", 0)
    q_index = data.get("q_index", 0)

    if not answer_text:
        return jsonify({"error": "Answer cannot be empty"}), 400

    question = Question.query.get(question_id)
    if not question:
        return jsonify({"error": "Invalid question"}), 400

    # Evaluate the response
    eval_result = evaluate_response(answer_text, question)

    # Save response
    response = Response(
        session_id=session_id,
        question_id=question_id,
        answer_text=answer_text,
        time_taken=time_taken,
        raw_score=eval_result["raw_score"],
        technical_score=eval_result["technical"],
        clarity_score=eval_result["clarity"],
        completeness_score=eval_result["completeness"],
        feedback=eval_result["feedback"],
        keywords_matched=",".join(eval_result["matched_keywords"]),
    )
    db.session.add(response)

    # Advance the question index
    next_index = q_index + 1
    session[f"interview_{session_id}_index"] = next_index
    db.session.commit()

    is_last = next_index >= session.get(f"interview_{session_id}_questions", []).__len__()

    return jsonify({
        "success": True,
        "score": eval_result["raw_score"],
        "feedback": eval_result["feedback"],
        "matched_keywords": eval_result["matched_keywords"],
        "next_index": next_index,
        "is_last": is_last,
    })


@interview_bp.route("/finish/<int:session_id>")
@login_required
def finish(session_id):
    interview = InterviewSession.query.get_or_404(session_id)
    if interview.user_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.home"))

    if interview.status != "completed":
        from app.utils.evaluator import finalize_session
        finalize_session(interview)

    # Clean up session keys
    session.pop(f"interview_{session_id}_questions", None)
    session.pop(f"interview_{session_id}_index", None)

    return redirect(url_for("evaluation.results", session_id=session_id))
