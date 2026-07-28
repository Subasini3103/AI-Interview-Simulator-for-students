from app.extensions import db
from datetime import datetime


class Response(db.Model):
    __tablename__ = "responses"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("interview_sessions.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    answer_text = db.Column(db.Text, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    time_taken = db.Column(db.Integer, nullable=True)   # seconds
    raw_score = db.Column(db.Float, nullable=True)      # out of 10
    technical_score = db.Column(db.Float, nullable=True)  # 0-10
    clarity_score = db.Column(db.Float, nullable=True)    # 0-10
    completeness_score = db.Column(db.Float, nullable=True)  # 0-10
    feedback = db.Column(db.Text, nullable=True)
    keywords_matched = db.Column(db.Text, nullable=True)   # comma-separated matched keywords

    def get_matched_keywords(self):
        if self.keywords_matched:
            return [kw.strip() for kw in self.keywords_matched.split(",")]
        return []

    def __repr__(self):
        return f"<Response session={self.session_id} q={self.question_id}>"
