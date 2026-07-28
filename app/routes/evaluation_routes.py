from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models.interview_session import InterviewSession
from app.models.score import Score
import json

evaluation_bp = Blueprint("evaluation", __name__)


@evaluation_bp.route("/results/<int:session_id>")
@login_required
def results(session_id):
    interview = InterviewSession.query.get_or_404(session_id)

    if interview.user_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.home"))

    if interview.status != "completed":
        flash("This interview session is not yet completed.", "warning")
        return redirect(url_for("dashboard.home"))

    responses = interview.responses
    score_obj = interview.score

    strengths = []
    weaknesses = []
    suggestions = []

    if score_obj:
        try:
            strengths = json.loads(score_obj.strengths or "[]")
            weaknesses = json.loads(score_obj.weaknesses or "[]")
            suggestions = json.loads(score_obj.suggestions or "[]")
        except Exception:
            pass

    return render_template(
        "evaluation/results.html",
        interview=interview,
        responses=responses,
        score_obj=score_obj,
        strengths=strengths,
        weaknesses=weaknesses,
        suggestions=suggestions,
    )
