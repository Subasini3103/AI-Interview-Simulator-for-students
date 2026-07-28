from app.extensions import db


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    domain_id = db.Column(db.Integer, db.ForeignKey("domains.id"), nullable=False)
    text = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(80), nullable=False, default="General")  # e.g. technical, behavioral, analytical
    difficulty = db.Column(db.String(30), nullable=False, default="Medium")
    expected_keywords = db.Column(db.Text, nullable=True)   # comma-separated keywords for scoring
    ideal_answer_hint = db.Column(db.Text, nullable=True)   # short guidance for evaluation
    time_limit = db.Column(db.Integer, nullable=False, default=120)  # seconds

    # Relationships
    responses = db.relationship("Response", backref="question", lazy=True)

    def get_keywords(self):
        if self.expected_keywords:
            return [kw.strip().lower() for kw in self.expected_keywords.split(",")]
        return []

    def __repr__(self):
        return f"<Question {self.id}: {self.text[:40]}>"
