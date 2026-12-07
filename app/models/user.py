from datetime import datetime, timezone
import bcrypt
from . import db

def utc_now():
    return datetime.now(timezone.utc)

class Role:
    ADMIN = "Admin"
    PROJECT_MANAGER = "Project Manager"
    DEVELOPER = "Developer"
    TESTER = "Tester"

    ALL_ROLES = [ADMIN, PROJECT_MANAGER, DEVELOPER, TESTER]


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default=Role.DEVELOPER)
    created_date = db.Column(db.DateTime, default=utc_now)

    # Relationships
    assigned_issues = db.relationship("Issue", foreign_keys="Issue.assigned_to", backref="assignee", lazy="dynamic")
    reported_issues = db.relationship("Issue", foreign_keys="Issue.created_by", backref="reporter", lazy="dynamic")

    def set_password(self, password: str):
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def check_password(self, password: str) -> bool:
        if not self.password_hash or not password:
            return False
        try:
            return bcrypt.checkpw(password.encode("utf-8"), self.password_hash.encode("utf-8"))
        except Exception:
            return False

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "created_date": self.created_date.strftime("%Y-%m-%d %H:%M:%S") if self.created_date else None,
        }

    def __repr__(self):
        return f"<User {self.id}: {self.name} ({self.role})>"
