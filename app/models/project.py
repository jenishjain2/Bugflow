from datetime import datetime, timezone
from . import db

def utc_now():
    return datetime.now(timezone.utc)

class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(150), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=True)
    created_date = db.Column(db.DateTime, default=utc_now)

    # Relationships
    issues = db.relationship("Issue", backref="project", lazy="dynamic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_date": self.created_date.strftime("%Y-%m-%d %H:%M:%S") if self.created_date else None,
            "total_issues": self.issues.count(),
        }

    def __repr__(self):
        return f"<Project {self.id}: {self.name}>"
