from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.models import db, Issue, IssueStatus, GitHubCommit, PipelineRun, Project, ActivityHistory, ActivityType
from app.utils.jwt_auth import login_required
from app.utils.analytics import compute_project_analytics

integration_bp = Blueprint("integrations", __name__)

def utc_now():
    return datetime.now(timezone.utc)


@integration_bp.route("/github")
@login_required
def github_view():
    """
    Day 5: GitHub Integration Dashboard.
    Shows connected repository status, latest commits, and linked defect issues.
    """
    commits = GitHubCommit.query.order_by(GitHubCommit.committed_at.desc()).all()
    issues = Issue.query.order_by(Issue.id.desc()).all()
    projects = Project.query.all()
    
    # Active latest commit
    latest_commit = commits[0] if commits else None

    return render_template(
        "integrations/github.html",
        commits=commits,
        issues=issues,
        projects=projects,
        latest_commit=latest_commit,
        user=request.current_user
    )


@integration_bp.route("/github/link-commit", methods=["POST"])
@login_required
def link_commit():
    """Manual / UI trigger to simulate pushing code to GitHub and linking to an issue."""
    issue_id = request.form.get("issue_id", type=int)
    commit_id = request.form.get("commit_id", "").strip() or f"c{datetime.now().strftime('%f')[:6]}"
    message = request.form.get("message", "").strip()
    author = request.form.get("author", request.current_user.name).strip()
    files_changed = request.form.get("files_changed", "+2 / -1").strip()
    repository = request.form.get("repository", "BugFlow").strip()

    if not message:
        flash("Commit message cannot be empty.", "danger")
        return redirect(url_for("integrations.github_view"))

    commit = GitHubCommit(
        issue_id=issue_id if issue_id else None,
        commit_id=commit_id,
        message=message,
        author=author,
        files_changed=files_changed,
        repository=repository
    )
    db.session.add(commit)

    if issue_id:
        issue = db.session.get(Issue, issue_id)
        if issue:
            record_activity(
                issue.id,
                request.current_user.id,
                ActivityType.GITHUB_COMMIT,
                f"Code pushed to GitHub: Commit {commit_id[:7]} by {author} - '{message}'"
            )

    db.session.commit()
    flash(f"GitHub commit {commit_id[:7]} successfully linked to development activity!", "success")
    return redirect(url_for("integrations.github_view"))


@integration_bp.route("/cicd")
@login_required
def cicd_view():
    """
    Day 6: CI/CD Integration - Automated Testing & Deployment Pipeline.
    Matches Page 31 mockup:
    - GitHub Actions Workflow Completed Successfully! banner
    - Pipeline stages: Code Push (5:18 PM) -> Build & Test (5:19 PM) -> Tests Passed (5:20 PM) -> Deployment (5:21 PM)
    - Workflow Details: Run ID #2457, Branch main, Commit a1f3e9d, Duration 2m 32s, Status Success
    - Test Results: 100% Tests Passed radial gauge + checklist of 5 tests
    - Related Issue Update: BUG-101 Login Page Error, Status Updated: In Progress via CI/CD Workflow
    """
    runs = PipelineRun.query.order_by(PipelineRun.triggered_at.desc()).all()
    latest_run = runs[0] if runs else None
    issues = Issue.query.order_by(Issue.id.desc()).all()
    projects = Project.query.all()

    # Predefined automated checklist
    test_suite = [
        {"name": "Login API Test", "status": "Passed", "duration": "0.12s"},
        {"name": "Issue Creation Test", "status": "Passed", "duration": "0.24s"},
        {"name": "Analytics API Test", "status": "Passed", "duration": "0.18s"},
        {"name": "Dashboard Load Test", "status": "Passed", "duration": "0.31s"},
        {"name": "GitHub Integration Test", "status": "Passed", "duration": "0.15s"},
    ]

    return render_template(
        "integrations/cicd.html",
        runs=runs,
        latest_run=latest_run,
        test_suite=test_suite,
        issues=issues,
        projects=projects,
        user=request.current_user
    )


@integration_bp.route("/cicd/trigger", methods=["POST"])
@login_required
def trigger_cicd():
    """Interactive trigger to simulate running the automated CI/CD pipeline."""
    issue_id = request.form.get("issue_id", type=int)
    workflow_name = request.form.get("workflow_name", "BugFlow CI/CD Pipeline")
    branch = request.form.get("branch", "main")
    commit_id = request.form.get("commit_id", "a1f3e9d")
    commit_msg = request.form.get("commit_message", "Fixed login validation error")

    run_number = f"#{2450 + PipelineRun.query.count() + 1}"

    run = PipelineRun(
        run_number=run_number,
        workflow_name=workflow_name,
        branch=branch,
        commit_id=commit_id,
        commit_message=commit_msg,
        status="Success",
        duration="2m 32s",
        tests_total=5,
        tests_passed=5,
        tests_failed=0,
        related_issue_id=issue_id,
        issue_status_updated_to="In Progress"
    )
    db.session.add(run)

    if issue_id:
        issue = db.session.get(Issue, issue_id)
        if issue:
            if issue.status == IssueStatus.OPEN:
                issue.status = IssueStatus.IN_PROGRESS
            record_activity(
                issue.id,
                request.current_user.id,
                ActivityType.CICD_DEPLOYED,
                f"CI/CD Workflow {run_number} completed: Code fix deployed and issue moved to {issue.status}."
            )

    db.session.commit()
    flash(f"CI/CD Workflow {run_number} completed successfully! All 5 tests passed and code deployed.", "success")
    return redirect(url_for("integrations.cicd_view"))


@integration_bp.route("/milestone3-summary")
@login_required
def milestone3_summary():
    # Deprecated page per user feedback: redirect directly to main dashboard
    return redirect(url_for("dashboard.index"))
