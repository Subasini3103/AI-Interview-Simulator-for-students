from app.extensions import db


class Score(db.Model):
    __tablename__ = "scores"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("interview_sessions.id"), nullable=False)
    technical_avg = db.Column(db.Float, default=0.0)
    clarity_avg = db.Column(db.Float, default=0.0)
    completeness_avg = db.Column(db.Float, default=0.0)
    overall_percentage = db.Column(db.Float, default=0.0)
    grade = db.Column(db.String(5), default="F")
    strengths = db.Column(db.Text, nullable=True)       # JSON list as text
    weaknesses = db.Column(db.Text, nullable=True)      # JSON list as text
    suggestions = db.Column(db.Text, nullable=True)     # JSON list as text

    def __repr__(self):
        return f"<Score session={self.session_id} overall={self.overall_percentage}>"
