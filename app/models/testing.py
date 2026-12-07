from datetime import datetime, timezone
from . import db

def utc_now():
    return datetime.now(timezone.utc)

class PerformanceLog(db.Model):
    """Stores performance test runs and benchmark metrics (Milestone 4 Day 2)."""
    __tablename__ = "performance_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    endpoint = db.Column(db.String(100), nullable=False)
    method = db.Column(db.String(10), default="GET")
    response_time_ms = db.Column(db.Float, nullable=False)
    db_query_time_ms = db.Column(db.Float, nullable=False, default=45.0)
    status_code = db.Column(db.Integer, default=200)
    status_label = db.Column(db.String(20), default="Good")
    timestamp = db.Column(db.DateTime, default=utc_now, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "endpoint": self.endpoint,
            "method": self.method,
            "response_time_ms": round(self.response_time_ms, 1),
            "db_query_time_ms": round(self.db_query_time_ms, 1),
            "status_code": self.status_code,
            "status_label": self.status_label,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class SecurityAuditLog(db.Model):
    """Stores security audit events and access control checks (Milestone 4 Day 3)."""
    __tablename__ = "security_audit_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_type = db.Column(db.String(50), nullable=False)  # Login Attempt, Role Access, Data Access, Configuration
    details = db.Column(db.String(255), nullable=False)
    user_email = db.Column(db.String(120), nullable=True)
    ip_address = db.Column(db.String(50), default="127.0.0.1")
    status = db.Column(db.String(20), default="Allowed")   # Blocked, Allowed, Info
    timestamp = db.Column(db.DateTime, default=utc_now, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "event_type": self.event_type,
            "details": self.details,
            "user_email": self.user_email,
            "ip_address": self.ip_address,
            "status": self.status,
            "timestamp": self.timestamp.strftime("%b %d, %Y %H:%M") if self.timestamp else None,
        }


class UsabilityFeedback(db.Model):
    """Stores UAT and user usability feedback reviews (Milestone 4 Day 4)."""
    __tablename__ = "usability_feedbacks"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_name = db.Column(db.String(100), nullable=False)
    user_role = db.Column(db.String(50), default="User")
    rating = db.Column(db.Integer, default=5)
    comment = db.Column(db.Text, nullable=False)
    sentiment = db.Column(db.String(20), default="Positive")  # Positive, Neutral, Negative
    created_at = db.Column(db.DateTime, default=utc_now, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_name": self.user_name,
            "user_role": self.user_role,
            "rating": self.rating,
            "comment": self.comment,
            "sentiment": self.sentiment,
            "created_at": self.created_at.strftime("%b %d, %Y") if self.created_at else None,
        }


class MonthlyReportLog(db.Model):
    """Tracks generated project performance reports (Milestone 4 Day 5)."""
    __tablename__ = "monthly_report_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    report_name = db.Column(db.String(120), nullable=False)
    report_type = db.Column(db.String(50), default="Expense")  # Expense, Budget, Investment, Goal
    generated_on = db.Column(db.DateTime, default=utc_now)
    file_format = db.Column(db.String(10), default="PDF")
    status = db.Column(db.String(20), default="Ready")

    def to_dict(self):
        return {
            "id": self.id,
            "report_name": self.report_name,
            "report_type": self.report_type,
            "generated_on": self.generated_on.strftime("%b %d, %Y") if self.generated_on else None,
            "file_format": self.file_format,
            "status": self.status,
        }
