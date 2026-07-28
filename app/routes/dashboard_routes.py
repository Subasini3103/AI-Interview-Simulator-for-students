from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models.interview_session import InterviewSession
from app.models.domain import Domain
from app.models.score import Score
from app.models.user import User
import json

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def home():
    sessions = (
        InterviewSession.query
        .filter_by(user_id=current_user.id, status="completed")
        .order_by(InterviewSession.completed_at.desc())
        .all()
    )

    total_interviews = len(sessions)
    avg_score = 0.0
    best_domain = "—"
    improvement_trend = "neutral"

    if sessions:
        scores = [s.percentage_score for s in sessions if s.percentage_score is not None]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0

        # Best domain by average score
        domain_scores = {}
        for s in sessions:
            dname = s.domain.name
            if dname not in domain_scores:
                domain_scores[dname] = []
            domain_scores[dname].append(s.percentage_score)
        if domain_scores:
            best_domain = max(domain_scores, key=lambda d: sum(domain_scores[d]) / len(domain_scores[d]))

        # Trend: compare last 3 sessions
        if len(scores) >= 2:
            recent = scores[:3]
            older = scores[3:6] if len(scores) > 3 else scores
            recent_avg = sum(recent) / len(recent)
            older_avg = sum(older) / len(older)
            if recent_avg > older_avg + 2:
                improvement_trend = "up"
            elif recent_avg < older_avg - 2:
                improvement_trend = "down"

    # Chart data: last 10 sessions (oldest first)
    chart_sessions = sessions[:10][::-1]
    chart_labels = [f"{s.domain.name[:12]}…" if len(s.domain.name) > 12 else s.domain.name for s in chart_sessions]
    chart_scores = [s.percentage_score for s in chart_sessions]

    domains = Domain.query.all()

    return render_template(
        "dashboard/home.html",
        sessions=sessions[:8],
        total_interviews=total_interviews,
        avg_score=avg_score,
        best_domain=best_domain,
        improvement_trend=improvement_trend,
        chart_labels=json.dumps(chart_labels),
        chart_scores=json.dumps(chart_scores),
        domains=domains,
    )


@dashboard_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        college = request.form.get("college", "").strip()
        department = request.form.get("department", "").strip()

        if not name or len(name) < 2:
            flash("Name must be at least 2 characters.", "danger")
            return redirect(url_for("dashboard.profile"))

        current_user.name = name
        current_user.college = college
        current_user.department = department
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("dashboard.profile"))

    return render_template("dashboard/profile.html")


@dashboard_bp.route("/history")
@login_required
def history():
    page = request.args.get("page", 1, type=int)
    sessions = (
        InterviewSession.query
        .filter_by(user_id=current_user.id, status="completed")
        .order_by(InterviewSession.completed_at.desc())
        .paginate(page=page, per_page=10, error_out=False)
    )
    return render_template("dashboard/history.html", sessions=sessions)
