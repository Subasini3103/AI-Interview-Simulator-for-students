from app.extensions import db


class Domain(db.Model):
    __tablename__ = "domains"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(60), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    icon = db.Column(db.String(60), nullable=False, default="bi-briefcase")
    difficulty = db.Column(db.String(30), nullable=False, default="Medium")
    color_tag = db.Column(db.String(30), nullable=False, default="primary")

    # Relationships
    questions = db.relationship("Question", backref="domain", lazy=True, cascade="all, delete-orphan")
    sessions = db.relationship("InterviewSession", backref="domain", lazy=True)

    def __repr__(self):
        return f"<Domain {self.name}>"
