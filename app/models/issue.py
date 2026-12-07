from datetime import datetime, timezone
from . import db

def utc_now():
    return datetime.now(timezone.utc)

class IssueType:
    BUG = "Bug"
    FEATURE_REQUEST = "Feature Request"
    FEATURE = "Feature"
    ENHANCEMENT = "Enhancement"
    TECHNICAL_DEBT = "Technical Debt"
    TASK = "Task"
    SUPPORT = "Support"

    ALL_TYPES = [BUG, FEATURE_REQUEST, ENHANCEMENT, TECHNICAL_DEBT, TASK, SUPPORT, FEATURE]
    DISPLAY_TYPES = [BUG, FEATURE_REQUEST, ENHANCEMENT, TECHNICAL_DEBT]


class IssueSeverity:
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

    ALL_SEVERITIES = [CRITICAL, HIGH, MEDIUM, LOW]


class IssuePriority:
    P1 = "P1" # Critical / Fix immediately
    P2 = "P2" # High / Fix soon
    P3 = "P3" # Medium / Fix when possible
    P4 = "P4" # Low / Low-priority fix

    # Backward compatibility with Milestone 1
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"

    ALL_PRIORITIES = [P1, P2, P3, P4, CRITICAL, HIGH, MEDIUM, LOW]
    DISPLAY_PRIORITIES = [P1, P2, P3, P4]

    @staticmethod
    def to_p_code(priority_str: str) -> str:
        """Map word priority to P-code: Critical->P1, High->P1, Medium->P2, Low->P4."""
        if not priority_str:
            return "P2"
        p = priority_str.strip()
        if p in ["P1", "P2", "P3", "P4"]:
            return p
        lowered = p.lower()
        if "crit" in lowered:
            return "P1"
        if "high" in lowered:
            return "P1"
        if "med" in lowered:
            return "P2"
        if "low" in lowered:
            return "P4"
        return "P2"


class IssueStatus:
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    TESTING = "Testing"
    RESOLVED = "Resolved"
    CLOSED = "Closed"

    ALL_STATUSES = [OPEN, IN_PROGRESS, TESTING, RESOLVED, CLOSED]


class IssueModule:
    LOGIN = "Login"
    DASHBOARD = "Dashboard"
    PAYMENT = "Payment"
    REPORTS = "Reports"
    UI = "UI"
    BACKEND = "Backend"
    SEARCH = "Search"
    CHECKOUT = "Checkout"
    DATABASE = "Database"

    ALL_MODULES = [LOGIN, DASHBOARD, PAYMENT, REPORTS, UI, BACKEND, SEARCH, CHECKOUT, DATABASE]


class IssueEnvironment:
    PRODUCTION = "Production"
    STAGING = "Staging"
    DEVELOPMENT = "Development"
    TESTING = "Testing"

    ALL_ENVIRONMENTS = [PRODUCTION, STAGING, DEVELOPMENT, TESTING]


class Issue(db.Model):
    __tablename__ = "issues"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    issue_code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    reproduction_steps = db.Column(db.Text, nullable=True)
    
    issue_type = db.Column(db.String(50), nullable=False, default=IssueType.BUG, index=True)
    severity = db.Column(db.String(50), nullable=False, default=IssueSeverity.MEDIUM, index=True)
    priority = db.Column(db.String(50), nullable=False, default=IssuePriority.P2, index=True)
    status = db.Column(db.String(50), nullable=False, default=IssueStatus.OPEN, index=True)
    
    affected_module = db.Column(db.String(100), nullable=True, default=IssueModule.LOGIN)
    environment = db.Column(db.String(50), nullable=True, default=IssueEnvironment.PRODUCTION)
    
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    sprint_id = db.Column(db.Integer, db.ForeignKey("sprints.id", ondelete="SET NULL"), nullable=True, index=True)
    
    created_date = db.Column(db.DateTime, default=utc_now, index=True)
    updated_date = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    resolved_date = db.Column(db.DateTime, nullable=True)
    resolution_notes = db.Column(db.Text, nullable=True)

    # Relationships
    comments = db.relationship("IssueComment", backref="issue", lazy="dynamic", cascade="all, delete-orphan", order_by="IssueComment.created_date.desc()")
    attachments = db.relationship("IssueAttachment", backref="issue", lazy="dynamic", cascade="all, delete-orphan", order_by="IssueAttachment.created_date.desc()")
    activities = db.relationship("ActivityHistory", backref="issue", lazy="dynamic", cascade="all, delete-orphan", order_by="ActivityHistory.created_date.desc()")
    github_commits = db.relationship("GitHubCommit", backref="issue", lazy="dynamic", cascade="all, delete-orphan", order_by="GitHubCommit.committed_at.desc()")
    pipeline_runs = db.relationship("PipelineRun", backref="related_issue", lazy="dynamic")

    @property
    def p_code(self):
        """Returns standard P1, P2, P3, P4 priority representation."""
        return IssuePriority.to_p_code(self.priority)

    @property
    def is_in_sprint(self):
        return self.sprint_id is not None

    def to_dict(self):
        return {
            "id": self.id,
            "issue_code": self.issue_code,
            "title": self.title,
            "description": self.description,
            "reproduction_steps": self.reproduction_steps,
            "issue_type": self.issue_type,
            "severity": self.severity,
            "priority": self.priority,
            "p_code": self.p_code,
            "status": self.status,
            "affected_module": self.affected_module,
            "environment": self.environment,
            "project_id": self.project_id,
            "project_name": self.project.name if self.project else None,
            "assigned_to": self.assigned_to,
            "assigned_name": self.assignee.name if self.assignee else "Unassigned",
            "created_by": self.created_by,
            "created_name": self.reporter.name if self.reporter else "System",
            "sprint_id": self.sprint_id,
            "sprint_name": self.sprint.name if self.sprint else "Backlog",
            "created_date": self.created_date.strftime("%b %d, %Y") if self.created_date else None,
            "created_date_iso": self.created_date.strftime("%Y-%m-%d %H:%M:%S") if self.created_date else None,
            "created_at_time": self.created_date.strftime("%b %d, %Y %I:%M %p") if self.created_date else None,
            "updated_date": self.updated_date.strftime("%b %d, %Y") if self.updated_date else None,
            "comments_count": self.comments.count(),
            "attachments_count": self.attachments.count(),
            "commits_count": self.github_commits.count(),
            "latest_commit_id": self.github_commits.first().commit_id if self.github_commits.first() else None
        }

    def __repr__(self):
        return f"<Issue {self.issue_code}: {self.title}>"


class IssueComment(db.Model):
    __tablename__ = "issue_comments"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    issue_id = db.Column(db.Integer, db.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    comment_text = db.Column(db.Text, nullable=False)
    created_date = db.Column(db.DateTime, default=utc_now)

    author = db.relationship("User", backref="comments")

    def to_dict(self):
        return {
            "id": self.id,
            "issue_id": self.issue_id,
            "user_id": self.user_id,
            "author_name": self.author.name if self.author else "Anonymous",
            "comment_text": self.comment_text,
            "created_date": self.created_date.strftime("%b %d, %Y %I:%M %p") if self.created_date else None,
        }
