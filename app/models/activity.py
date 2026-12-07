from datetime import datetime, timezone
from . import db

def utc_now():
    return datetime.now(timezone.utc)

class ActivityType:
    CREATED = "CREATED"
    STATUS_CHANGED = "STATUS_CHANGED"
    ASSIGNED = "ASSIGNED"
    COMMENT_ADDED = "COMMENT_ADDED"
    ATTACHMENT_ADDED = "ATTACHMENT_ADDED"
    SPRINT_ASSIGNED = "SPRINT_ASSIGNED"
    EDITED = "EDITED"
    GITHUB_COMMIT = "GITHUB_COMMIT"
    CICD_DEPLOYED = "CICD_DEPLOYED"


class ActivityHistory(db.Model):
    __tablename__ = "activity_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    issue_id = db.Column(db.Integer, db.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    old_value = db.Column(db.String(255), nullable=True)
    new_value = db.Column(db.String(255), nullable=True)
    created_date = db.Column(db.DateTime, default=utc_now)

    # Relationships
    actor = db.relationship("User", backref="activities")

    def to_dict(self):
        return {
            "id": self.id,
            "issue_id": self.issue_id,
            "user_id": self.user_id,
            "actor_name": self.actor.name if self.actor else "System",
            "action_type": self.action_type,
            "description": self.description,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "created_date": self.created_date.strftime("%b %d, %Y %I:%M %p") if self.created_date else None,
        }

    def __repr__(self):
        return f"<ActivityHistory {self.id}: {self.action_type} on Issue {self.issue_id}>"
