from app.extensions import db
from datetime import datetime


class InterviewSession(db.Model):
    __tablename__ = "interview_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    domain_id = db.Column(db.Integer, db.ForeignKey("domains.id"), nullable=False)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), default="in_progress")   # in_progress, completed, abandoned
    total_score = db.Column(db.Float, nullable=True)
    max_possible_score = db.Column(db.Float, nullable=True)
    feedback_summary = db.Column(db.Text, nullable=True)
    num_questions = db.Column(db.Integer, default=0)

    # Relationships
    responses = db.relationship("Response", backref="session", lazy=True, cascade="all, delete-orphan")
    score = db.relationship("Score", backref="session", uselist=False, cascade="all, delete-orphan")

    @property
    def percentage_score(self):
        if self.max_possible_score and self.max_possible_score > 0:
            return round((self.total_score / self.max_possible_score) * 100, 1)
        return 0

    @property
    def duration_minutes(self):
        if self.completed_at and self.started_at:
            delta = self.completed_at - self.started_at
            return round(delta.total_seconds() / 60, 1)
        return 0

    def __repr__(self):
        return f"<Session {self.id} user={self.user_id}>"
