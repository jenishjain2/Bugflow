from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.models import (
    db, Issue, IssueType, IssueSeverity, IssuePriority, IssueStatus, IssueModule, IssueEnvironment,
    Project, User, Role, IssueComment, Sprint, ActivityType
)
from app.utils.jwt_auth import login_required, role_required
from app.utils.workflow import validate_transition, record_activity, utc_now

issue_bp = Blueprint("issues", __name__)

def generate_next_code(issue_type: str) -> str:
    """Generate sequential issue code e.g. BUG-101, FR-103, ENH-104, TD-105."""
    prefix = "BUG"
    if issue_type in [IssueType.FEATURE_REQUEST, IssueType.FEATURE]:
        prefix = "FR"
    elif issue_type == IssueType.ENHANCEMENT:
        prefix = "ENH"
    elif issue_type == IssueType.TECHNICAL_DEBT:
        prefix = "TD"
    elif issue_type == IssueType.TASK:
        prefix = "TASK"
    elif issue_type == IssueType.SUPPORT:
        prefix = "SUPP"

    # Find highest number with prefix
    last_issue = Issue.query.filter(Issue.issue_code.like(f"{prefix}-%")).order_by(Issue.id.desc()).first()
    if last_issue and last_issue.issue_code.startswith(f"{prefix}-"):
        try:
            num = int(last_issue.issue_code.split("-")[1])
            return f"{prefix}-{num + 1:03d}"
        except Exception:
            pass
    total = Issue.query.count() + 100
    return f"{prefix}-{total:03d}"


@issue_bp.route("/issues")
@login_required
def list_issues():
    user = request.current_user
    
    # Query parameters for filters
    search_query = request.args.get("search", "").strip()
    project_id = request.args.get("project_id", type=int)
    issue_type = request.args.get("issue_type", "").strip()
    status = request.args.get("status", "").strip()
    severity = request.args.get("severity", "").strip()
    priority = request.args.get("priority", "").strip()
    module = request.args.get("module", "").strip()
    assigned_to = request.args.get("assigned_to", type=int)
    sprint_id = request.args.get("sprint_id", type=int)

    query = Issue.query

    # Quick filters
    if request.args.get("view") == "my":
        query = query.filter_by(assigned_to=user.id)
    elif request.args.get("view") == "backlog":
        query = query.filter(Issue.sprint_id.is_(None))

    if search_query:
        search_filter = f"%{search_query}%"
        query = query.filter(
            (Issue.issue_code.ilike(search_filter)) |
            (Issue.title.ilike(search_filter)) |
            (Issue.description.ilike(search_filter)) |
            (Issue.affected_module.ilike(search_filter))
        )

    if project_id:
        query = query.filter_by(project_id=project_id)
    if issue_type:
        query = query.filter_by(issue_type=issue_type)
    if status:
        query = query.filter_by(status=status)
    if severity:
        query = query.filter_by(severity=severity)
    if priority:
        # Match either exact word or P-code
        p_code = IssuePriority.to_p_code(priority)
        query = query.filter(db.or_(Issue.priority == priority, Issue.priority == p_code))
    if module:
        query = query.filter_by(affected_module=module)
    if assigned_to:
        query = query.filter_by(assigned_to=assigned_to)
    if sprint_id:
        query = query.filter_by(sprint_id=sprint_id)

    issues = query.order_by(Issue.id.desc()).all()

    projects = Project.query.order_by(Project.name.asc()).all()
    users = User.query.order_by(User.name.asc()).all()
    sprints = Sprint.query.all()

    # Status summary counts for bottom card row (Day 1 Mockup)
    total_count = len(issues)
    open_count = sum(1 for i in issues if i.status == IssueStatus.OPEN)
    in_prog_count = sum(1 for i in issues if i.status == IssueStatus.IN_PROGRESS)
    resolved_count = sum(1 for i in issues if i.status == IssueStatus.RESOLVED)
    closed_count = sum(1 for i in issues if i.status == IssueStatus.CLOSED)

    return render_template(
        "issues/list.html",
        user=user,
        issues=issues,
        projects=projects,
        users=users,
        sprints=sprints,
        types=IssueType.DISPLAY_TYPES,
        all_types=IssueType.ALL_TYPES,
        statuses=IssueStatus.ALL_STATUSES,
        priorities=IssuePriority.DISPLAY_PRIORITIES,
        severities=IssueSeverity.ALL_SEVERITIES,
        modules=IssueModule.ALL_MODULES,
        selected_search=search_query,
        selected_project=project_id,
        selected_type=issue_type,
        selected_status=status,
        selected_severity=severity,
        selected_priority=priority,
        selected_module=module,
        total_count=total_count,
        open_count=open_count,
        in_prog_count=in_prog_count,
        resolved_count=resolved_count,
        closed_count=closed_count
    )


@issue_bp.route("/issues/create", methods=["GET", "POST"])
@login_required
def create_issue():
    user = request.current_user

    if request.method == "POST":
        project_id = request.form.get("project_id", type=int)
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        reproduction_steps = request.form.get("reproduction_steps", "").strip()
        issue_type = request.form.get("issue_type", IssueType.BUG)
        severity = request.form.get("severity", IssueSeverity.MEDIUM)
        priority = request.form.get("priority", IssuePriority.P2)
        status = request.form.get("status", IssueStatus.OPEN)
        affected_module = request.form.get("affected_module", IssueModule.LOGIN)
        environment = request.form.get("environment", IssueEnvironment.PRODUCTION)
        assigned_to = request.form.get("assigned_to", type=int)
        sprint_id = request.form.get("sprint_id", type=int)

        # Default to first project if not provided
        if not project_id:
            first_p = Project.query.first()
            project_id = first_p.id if first_p else 1

        if not title:
            flash("Issue title is required.", "danger")
            projects = Project.query.all()
            users = User.query.all()
            sprints = Sprint.query.all()
            return render_template(
                "issues/create.html",
                user=user, projects=projects, users=users, sprints=sprints,
                types=IssueType.DISPLAY_TYPES, severities=IssueSeverity.ALL_SEVERITIES,
                priorities=IssuePriority.DISPLAY_PRIORITIES, statuses=IssueStatus.ALL_STATUSES,
                modules=IssueModule.ALL_MODULES, environments=IssueEnvironment.ALL_ENVIRONMENTS
            )

        code = generate_next_code(issue_type)

        issue = Issue(
            issue_code=code,
            title=title,
            description=description,
            reproduction_steps=reproduction_steps,
            issue_type=issue_type,
            severity=severity,
            priority=priority,
            status=status,
            affected_module=affected_module,
            environment=environment,
            project_id=project_id,
            assigned_to=assigned_to if assigned_to else None,
            created_by=user.id,
            sprint_id=sprint_id if sprint_id else None
        )
        db.session.add(issue)
        db.session.flush()

        # Record activity history (Day 2 & Day 4 requirement)
        record_activity(
            issue.id,
            user.id,
            ActivityType.CREATED,
            f"Issue created by {user.name}"
        )

        if assigned_to:
            dev = db.session.get(User, assigned_to)
            record_activity(
                issue.id,
                user.id,
                ActivityType.ASSIGNED,
                f"Assigned to {dev.name if dev else 'Developer'}",
                new_value=dev.name if dev else str(assigned_to)
            )

        db.session.commit()

        flash(f"Issue {code} created successfully!", "success")
        return redirect(url_for("issues.view_issue", issue_id=issue.id))

    projects = Project.query.all()
    users = User.query.all()
    sprints = Sprint.query.all()
    return render_template(
        "issues/create.html",
        user=user,
        projects=projects,
        users=users,
        sprints=sprints,
        types=IssueType.DISPLAY_TYPES,
        severities=IssueSeverity.ALL_SEVERITIES,
        priorities=IssuePriority.DISPLAY_PRIORITIES,
        statuses=IssueStatus.ALL_STATUSES,
        modules=IssueModule.ALL_MODULES,
        environments=IssueEnvironment.ALL_ENVIRONMENTS
    )


@issue_bp.route("/issues/<int:issue_id>")
@login_required
def view_issue(issue_id):
    issue = db.session.get(Issue, issue_id)
    if not issue:
        flash("Issue not found.", "warning")
        return redirect(url_for("issues.list_issues"))

    users = User.query.all()
    sprints = Sprint.query.all()
    
    # Validation helpers: compute allowed transitions from current status
    _, _, allowed_transitions = validate_transition(issue.status, issue.status)

    return render_template(
        "issues/detail.html",
        user=request.current_user,
        issue=issue,
        users=users,
        sprints=sprints,
        statuses=IssueStatus.ALL_STATUSES,
        allowed_transitions=allowed_transitions
    )


@issue_bp.route("/issues/<int:issue_id>/edit", methods=["GET", "POST"])
@login_required
def edit_issue(issue_id):
    issue = db.session.get(Issue, issue_id)
    if not issue:
        flash("Issue not found.", "warning")
        return redirect(url_for("issues.list_issues"))
    user = request.current_user

    if request.method == "POST":
        issue.title = request.form.get("title", issue.title).strip()
        issue.description = request.form.get("description", issue.description).strip()
        issue.reproduction_steps = request.form.get("reproduction_steps", issue.reproduction_steps).strip()
        issue.project_id = request.form.get("project_id", issue.project_id, type=int)
        issue.issue_type = request.form.get("issue_type", issue.issue_type)
        issue.severity = request.form.get("severity", issue.severity)
        issue.priority = request.form.get("priority", issue.priority)
        issue.affected_module = request.form.get("affected_module", issue.affected_module)
        issue.environment = request.form.get("environment", issue.environment)
        
        assigned_to = request.form.get("assigned_to", type=int)
        if assigned_to != issue.assigned_to:
            dev = db.session.get(User, assigned_to) if assigned_to else None
            record_activity(
                issue.id,
                user.id,
                ActivityType.ASSIGNED,
                f"Assigned to {dev.name if dev else 'Unassigned'}",
                old_value=issue.assignee.name if issue.assignee else "Unassigned",
                new_value=dev.name if dev else "Unassigned"
            )
            issue.assigned_to = assigned_to if assigned_to else None

        sprint_id = request.form.get("sprint_id", type=int)
        issue.sprint_id = sprint_id if sprint_id else None

        record_activity(issue.id, user.id, ActivityType.EDITED, f"Issue updated by {user.name}")
        db.session.commit()

        flash(f"Issue {issue.issue_code} updated successfully!", "success")
        return redirect(url_for("issues.view_issue", issue_id=issue.id))

    projects = Project.query.all()
    users = User.query.all()
    sprints = Sprint.query.all()
    return render_template(
        "issues/edit.html",
        user=user,
        issue=issue,
        projects=projects,
        users=users,
        sprints=sprints,
        types=IssueType.DISPLAY_TYPES,
        severities=IssueSeverity.ALL_SEVERITIES,
        priorities=IssuePriority.DISPLAY_PRIORITIES,
        statuses=IssueStatus.ALL_STATUSES,
        modules=IssueModule.ALL_MODULES,
        environments=IssueEnvironment.ALL_ENVIRONMENTS
    )


@issue_bp.route("/issues/<int:issue_id>/delete", methods=["POST"])
@login_required
def delete_issue(issue_id):
    issue = db.session.get(Issue, issue_id)
    if not issue:
        flash("Issue not found.", "warning")
        return redirect(url_for("issues.list_issues"))
    code = issue.issue_code
    db.session.delete(issue)
    db.session.commit()
    flash(f"Issue {code} has been deleted.", "info")
    return redirect(url_for("issues.list_issues"))


@issue_bp.route("/issues/<int:issue_id>/status", methods=["POST"])
@login_required
def update_status(issue_id):
    """
    Day 4 Requirement:
    Validate permitted status changes: Open -> In Progress -> Testing -> Resolved -> Closed.
    Prevent invalid transitions and record status change in activity history.
    """
    issue = db.session.get(Issue, issue_id)
    if not issue:
        flash("Issue not found.", "warning")
        return redirect(url_for("issues.list_issues"))

    new_status = request.form.get("status")
    comment_text = request.form.get("comments", "").strip()

    if not new_status:
        flash("Status is required.", "danger")
        return redirect(url_for("issues.view_issue", issue_id=issue.id))

    old_status = issue.status

    # Validate transition rule
    is_valid, message, allowed = validate_transition(old_status, new_status)
    if not is_valid:
        flash(message, "danger")
        return redirect(request.referrer or url_for("issues.view_issue", issue_id=issue.id))

    issue.status = new_status
    if new_status == IssueStatus.RESOLVED:
        issue.resolved_date = utc_now()
        if comment_text:
            issue.resolution_notes = comment_text

    # Record in ActivityHistory
    desc = f"Status changed from {old_status} to {new_status}"
    if comment_text:
        desc += f" (Note: {comment_text})"
    record_activity(
        issue.id,
        request.current_user.id,
        ActivityType.STATUS_CHANGED,
        desc,
        old_value=old_status,
        new_value=new_status
    )

    # Also log as a comment if note provided
    if comment_text:
        c = IssueComment(
            issue_id=issue.id,
            user_id=request.current_user.id,
            comment_text=f"Status update ({old_status} → {new_status}): {comment_text}"
        )
        db.session.add(c)

    db.session.commit()
    flash(f"Status successfully updated to '{new_status}'.", "success")
    return redirect(request.referrer or url_for("issues.view_issue", issue_id=issue.id))


@issue_bp.route("/issues/<int:issue_id>/assign", methods=["POST"])
@login_required
def assign_issue(issue_id):
    issue = db.session.get(Issue, issue_id)
    if not issue:
        flash("Issue not found.", "warning")
        return redirect(url_for("issues.list_issues"))

    assign_to_id = request.form.get("assigned_to", type=int)
    comment_text = request.form.get("comments", "").strip()

    assigned_user = db.session.get(User, assign_to_id) if assign_to_id else None
    old_assignee = issue.assignee.name if issue.assignee else "Unassigned"
    new_assignee = assigned_user.name if assigned_user else "Unassigned"

    issue.assigned_to = assign_to_id if assigned_user else None

    # Record Activity
    record_activity(
        issue.id,
        request.current_user.id,
        ActivityType.ASSIGNED,
        f"Assigned to {new_assignee}",
        old_value=old_assignee,
        new_value=new_assignee
    )

    if comment_text:
        comment = IssueComment(
            issue_id=issue.id,
            user_id=request.current_user.id,
            comment_text=f"Reassigned to {new_assignee}. Note: {comment_text}"
        )
        db.session.add(comment)

    db.session.commit()
    flash(f"Issue assigned to {new_assignee}.", "success")
    return redirect(request.referrer or url_for("issues.view_issue", issue_id=issue.id))


@issue_bp.route("/issues/<int:issue_id>/comments", methods=["POST"])
@login_required
def add_comment(issue_id):
    """Day 2 Requirement: Add comments to an issue with author and timestamp."""
    issue = db.session.get(Issue, issue_id)
    if not issue:
        flash("Issue not found.", "warning")
        return redirect(url_for("issues.list_issues"))

    text = request.form.get("comment_text", "").strip()
    if text:
        comment = IssueComment(
            issue_id=issue.id,
            user_id=request.current_user.id,
            comment_text=text
        )
        db.session.add(comment)
        
        # Record Activity
        record_activity(
            issue.id,
            request.current_user.id,
            ActivityType.COMMENT_ADDED,
            f"Comment added by {request.current_user.name}"
        )
        db.session.commit()
        flash("Comment posted.", "success")
    return redirect(url_for("issues.view_issue", issue_id=issue.id))
