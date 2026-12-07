from datetime import datetime, timezone
from . import db

def utc_now():
    return datetime.now(timezone.utc)

class SprintStatus:
    PLANNING = "Planning"
    ACTIVE = "Active"
    COMPLETED = "Completed"

    ALL_STATUSES = [PLANNING, ACTIVE, COMPLETED]


class Sprint(db.Model):
    __tablename__ = "sprints"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    goal = db.Column(db.Text, nullable=True)
    start_date = db.Column(db.DateTime, nullable=True)
    end_date = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(50), nullable=False, default=SprintStatus.ACTIVE)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    created_date = db.Column(db.DateTime, default=utc_now)

    # Relationships
    issues = db.relationship("Issue", backref="sprint", lazy="dynamic")

    @property
    def total_issues(self):
        return self.issues.count()

    @property
    def completed_count(self):
        return self.issues.filter(db.or_(db.text("status = 'Resolved'"), db.text("status = 'Closed'"))).count()

    @property
    def in_progress_count(self):
        return self.issues.filter(db.text("status = 'In Progress'")).count()

    @property
    def testing_count(self):
        return self.issues.filter(db.text("status = 'Testing'")).count()

    @property
    def todo_count(self):
        return self.issues.filter(db.text("status = 'Open'")).count()

    @property
    def remaining_count(self):
        return self.total_issues - self.completed_count

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "goal": self.goal,
            "start_date": self.start_date.strftime("%b %d, %Y") if self.start_date else None,
            "end_date": self.end_date.strftime("%b %d, %Y") if self.end_date else None,
            "status": self.status,
            "project_id": self.project_id,
            "total_issues": self.total_issues,
            "completed": self.completed_count,
            "in_progress": self.in_progress_count,
            "testing": self.testing_count,
            "todo": self.todo_count,
            "remaining": self.remaining_count
        }

    def __repr__(self):
        return f"<Sprint {self.id}: {self.name} ({self.status})>"
