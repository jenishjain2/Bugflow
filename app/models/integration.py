from datetime import datetime, timezone
from app.models import db

def utc_now():
    return datetime.now(timezone.utc)


class GitHubCommit(db.Model):
    __tablename__ = "github_commits"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    issue_id = db.Column(db.Integer, db.ForeignKey("issues.id", ondelete="SET NULL"), nullable=True, index=True)
    commit_id = db.Column(db.String(40), nullable=False, index=True)
    message = db.Column(db.String(500), nullable=False)
    author = db.Column(db.String(120), nullable=False, default="Developer")
    author_email = db.Column(db.String(120), nullable=True)
    repository = db.Column(db.String(120), nullable=False, default="BugFlow")
    branch = db.Column(db.String(60), nullable=False, default="main")
    files_changed = db.Column(db.String(50), nullable=False, default="+2 / -1")
    commit_url = db.Column(db.String(255), nullable=True)
    committed_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        return {
            "id": self.id,
            "issue_id": self.issue_id,
            "issue_code": self.issue.issue_code if self.issue else None,
            "commit_id": self.commit_id,
            "short_commit_id": self.commit_id[:7] if self.commit_id else "",
            "message": self.message,
            "author": self.author,
            "author_email": self.author_email,
            "repository": self.repository,
            "branch": self.branch,
            "files_changed": self.files_changed,
            "commit_url": self.commit_url or f"https://github.com/bugflow/{self.repository.lower()}/commit/{self.commit_id}",
            "committed_at": self.committed_at.strftime("%b %d, %Y %I:%M %p") if self.committed_at else None,
            "committed_at_iso": self.committed_at.isoformat() if self.committed_at else None
        }


class PipelineRun(db.Model):
    __tablename__ = "pipeline_runs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    run_number = db.Column(db.String(20), nullable=False, default="#2457")
    workflow_name = db.Column(db.String(120), nullable=False, default="BugFlow CI/CD Pipeline")
    branch = db.Column(db.String(60), nullable=False, default="main")
    commit_id = db.Column(db.String(40), nullable=False, default="a1f3e9d")
    commit_message = db.Column(db.String(255), nullable=False, default="Fixed login validation error")
    status = db.Column(db.String(30), nullable=False, default="Success")  # Success, Running, Failed
    duration = db.Column(db.String(30), nullable=False, default="2m 32s")
    triggered_at = db.Column(db.DateTime, default=utc_now)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    tests_total = db.Column(db.Integer, nullable=False, default=5)
    tests_passed = db.Column(db.Integer, nullable=False, default=5)
    tests_failed = db.Column(db.Integer, nullable=False, default=0)
    
    related_issue_id = db.Column(db.Integer, db.ForeignKey("issues.id", ondelete="SET NULL"), nullable=True, index=True)
    issue_status_updated_to = db.Column(db.String(50), nullable=True, default="In Progress")
    
    log_output = db.Column(db.Text, nullable=True)

    def to_dict(self):
        pass_rate = 100 if self.tests_total == 0 else int((self.tests_passed / self.tests_total) * 100)
        return {
            "id": self.id,
            "run_number": self.run_number,
            "workflow_name": self.workflow_name,
            "branch": self.branch,
            "commit_id": self.commit_id,
            "commit_message": self.commit_message,
            "status": self.status,
            "duration": self.duration,
            "triggered_at": self.triggered_at.strftime("%b %d, %Y • %I:%M %p") if self.triggered_at else None,
            "completed_at": self.completed_at.strftime("%b %d, %Y • %I:%M %p") if self.completed_at else None,
            "tests_total": self.tests_total,
            "tests_passed": self.tests_passed,
            "tests_failed": self.tests_failed,
            "pass_rate": pass_rate,
            "related_issue_id": self.related_issue_id,
            "related_issue_code": self.related_issue.issue_code if self.related_issue else None,
            "related_issue_title": self.related_issue.title if self.related_issue else None,
            "issue_status_updated_to": self.issue_status_updated_to
        }
