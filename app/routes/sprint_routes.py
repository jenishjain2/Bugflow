from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.models import db, Sprint, SprintStatus, Issue, IssueStatus, IssueType, IssueSeverity, IssuePriority, Project, User, ActivityType
from app.utils.jwt_auth import login_required, role_required
from app.utils.workflow import validate_transition, record_activity

sprint_bp = Blueprint("sprints", __name__)

@sprint_bp.route("/sprints")
@login_required
def list_sprints():
    sprints = Sprint.query.order_by(Sprint.created_date.desc()).all()
    projects = Project.query.all()
    
    # Active sprint or first sprint for board
    active_sprint = Sprint.query.filter_by(status=SprintStatus.ACTIVE).first()
    if not active_sprint and sprints:
        active_sprint = sprints[0]

    return render_template(
        "sprints/list.html",
        user=request.current_user,
        sprints=sprints,
        active_sprint=active_sprint,
        projects=projects,
        statuses=SprintStatus.ALL_STATUSES
    )


@sprint_bp.route("/sprints/create", methods=["POST"])
@login_required
def create_sprint():
    name = request.form.get("name", "").strip()
    goal = request.form.get("goal", "").strip()
    start_date_str = request.form.get("start_date", "").strip()
    end_date_str = request.form.get("end_date", "").strip()
    project_id = request.form.get("project_id", type=int)

    if not name:
        flash("Sprint name is required.", "danger")
        return redirect(url_for("sprints.list_sprints"))

    start_date = None
    end_date = None
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        except ValueError:
            pass
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        except ValueError:
            pass

    sprint = Sprint(
        name=name,
        goal=goal,
        start_date=start_date,
        end_date=end_date,
        project_id=project_id,
        status=SprintStatus.ACTIVE
    )
    db.session.add(sprint)
    db.session.commit()

    flash(f"Sprint '{name}' created successfully!", "success")
    return redirect(url_for("sprints.sprint_board", sprint_id=sprint.id))


@sprint_bp.route("/sprints/<int:sprint_id>")
@sprint_bp.route("/sprints/<int:sprint_id>/board")
@login_required
def sprint_board(sprint_id):
    sprint = db.session.get(Sprint, sprint_id)
    if not sprint:
        flash("Sprint not found.", "warning")
        return redirect(url_for("sprints.list_sprints"))

    all_sprints = Sprint.query.order_by(Sprint.created_date.desc()).all()
    
    # Issues in sprint categorized by column
    todo_issues = sprint.issues.filter_by(status=IssueStatus.OPEN).all()
    in_progress_issues = sprint.issues.filter_by(status=IssueStatus.IN_PROGRESS).all()
    testing_issues = sprint.issues.filter_by(status=IssueStatus.TESTING).all()
    done_issues = sprint.issues.filter(db.or_(Issue.status == IssueStatus.RESOLVED, Issue.status == IssueStatus.CLOSED)).all()

    # Backlog issues (issues without sprint)
    backlog_issues = Issue.query.filter(Issue.sprint_id.is_(None)).order_by(Issue.created_date.desc()).limit(15).all()

    return render_template(
        "sprints/board.html",
        user=request.current_user,
        sprint=sprint,
        all_sprints=all_sprints,
        todo_issues=todo_issues,
        in_progress_issues=in_progress_issues,
        testing_issues=testing_issues,
        done_issues=done_issues,
        backlog_issues=backlog_issues
    )


@sprint_bp.route("/sprints/<int:sprint_id>/add-issue", methods=["POST"])
@login_required
def add_issue_to_sprint(sprint_id):
    sprint = db.session.get(Sprint, sprint_id)
    if not sprint:
        flash("Sprint not found.", "warning")
        return redirect(url_for("sprints.list_sprints"))

    issue_id = request.form.get("issue_id", type=int)
    issue = db.session.get(Issue, issue_id) if issue_id else None

    if issue:
        issue.sprint_id = sprint.id
        record_activity(
            issue.id,
            request.current_user.id,
            ActivityType.SPRINT_ASSIGNED,
            f"Assigned to sprint '{sprint.name}' by {request.current_user.name}",
            new_value=sprint.name
        )
        db.session.commit()
        flash(f"Issue {issue.issue_code} added to {sprint.name}.", "success")
    else:
        flash("Issue not found.", "danger")

    return redirect(request.referrer or url_for("sprints.sprint_board", sprint_id=sprint.id))


@sprint_bp.route("/sprints/<int:sprint_id>/remove-issue", methods=["POST"])
@login_required
def remove_issue_from_sprint(sprint_id):
    issue_id = request.form.get("issue_id", type=int)
    issue = db.session.get(Issue, issue_id) if issue_id else None

    if issue and issue.sprint_id == sprint_id:
        sprint_name = issue.sprint.name if issue.sprint else "Sprint"
        issue.sprint_id = None
        record_activity(
            issue.id,
            request.current_user.id,
            ActivityType.SPRINT_ASSIGNED,
            f"Moved from '{sprint_name}' back to Backlog by {request.current_user.name}",
            old_value=sprint_name,
            new_value="Backlog"
        )
        db.session.commit()
        flash(f"Issue {issue.issue_code} moved to Backlog.", "info")

    return redirect(request.referrer or url_for("sprints.sprint_board", sprint_id=sprint_id))


@sprint_bp.route("/sprints/move-card", methods=["POST"])
@login_required
def move_card():
    """Move issue card between columns in the Sprint Board."""
    issue_id = request.form.get("issue_id", type=int)
    new_status = request.form.get("status")
    sprint_id = request.form.get("sprint_id", type=int)

    issue = db.session.get(Issue, issue_id)
    if not issue:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
            return jsonify({"success": False, "error": "Issue not found"}), 404
        flash("Issue not found.", "danger")
        return redirect(url_for("sprints.list_sprints"))

    old_status = issue.status
    is_valid, msg, allowed = validate_transition(old_status, new_status)
    if not is_valid:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
            return jsonify({"success": False, "error": msg, "allowed": allowed}), 400
        flash(msg, "danger")
        return redirect(request.referrer or url_for("sprints.sprint_board", sprint_id=sprint_id or issue.sprint_id))

    issue.status = new_status
    record_activity(
        issue.id,
        request.current_user.id,
        ActivityType.STATUS_CHANGED,
        f"Status changed from {old_status} to {new_status} via Sprint Board",
        old_value=old_status,
        new_value=new_status
    )
    db.session.commit()

    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"success": True, "old_status": old_status, "new_status": new_status})

    flash(f"{issue.issue_code} moved to '{new_status}'.", "success")
    return redirect(request.referrer or url_for("sprints.sprint_board", sprint_id=sprint_id or issue.sprint_id))


@sprint_bp.route("/backlog")
@login_required
def backlog():
    """Dedicated Backlog view showing issues not yet in any active sprint."""
    search = request.args.get("search", "").strip()
    query = Issue.query.filter(Issue.sprint_id.is_(None))

    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            (Issue.issue_code.ilike(search_filter)) |
            (Issue.title.ilike(search_filter)) |
            (Issue.description.ilike(search_filter))
        )

    backlog_issues = query.order_by(Issue.created_date.desc()).all()
    sprints = Sprint.query.filter_by(status=SprintStatus.ACTIVE).all()
    if not sprints:
        sprints = Sprint.query.all()

    return render_template(
        "sprints/backlog.html",
        user=request.current_user,
        issues=backlog_issues,
        sprints=sprints,
        search_query=search,
        total_backlog=len(backlog_issues)
    )


# --- REST APIs for Sprints & Backlog ---
@sprint_bp.route("/api/sprints", methods=["GET"])
@login_required
def api_get_sprints():
    sprints = Sprint.query.all()
    return jsonify({
        "count": len(sprints),
        "sprints": [s.to_dict() for s in sprints]
    }), 200


@sprint_bp.route("/api/sprints", methods=["POST"])
@login_required
def api_create_sprint():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    goal = data.get("goal", "").strip()
    if not name:
        return jsonify({"error": "Sprint name is required"}), 400

    sprint = Sprint(name=name, goal=goal, status=SprintStatus.ACTIVE)
    db.session.add(sprint)
    db.session.commit()
    return jsonify({"message": "Sprint created successfully", "sprint": sprint.to_dict()}), 201


@sprint_bp.route("/api/sprints/<int:sprint_id>", methods=["GET"])
@login_required
def api_get_sprint_details(sprint_id):
    sprint = db.session.get(Sprint, sprint_id)
    if not sprint:
        return jsonify({"error": "Sprint not found"}), 404

    result = sprint.to_dict()
    result["issues"] = [i.to_dict() for i in sprint.issues]
    return jsonify(result), 200


@sprint_bp.route("/api/sprints/<int:sprint_id>/issues", methods=["POST"])
@login_required
def api_assign_issue_to_sprint(sprint_id):
    sprint = db.session.get(Sprint, sprint_id)
    if not sprint:
        return jsonify({"error": "Sprint not found"}), 404

    data = request.get_json() or {}
    issue_id = data.get("issue_id")
    issue = db.session.get(Issue, issue_id) if issue_id else None
    if not issue:
        return jsonify({"error": "Issue not found"}), 404

    issue.sprint_id = sprint.id
    record_activity(
        issue.id,
        request.current_user.id,
        ActivityType.SPRINT_ASSIGNED,
        f"Assigned to sprint '{sprint.name}' by {request.current_user.name}",
        new_value=sprint.name
    )
    db.session.commit()
    return jsonify({"message": f"Issue {issue.issue_code} assigned to {sprint.name}", "sprint": sprint.to_dict()}), 200


@sprint_bp.route("/api/backlog", methods=["GET"])
@login_required
def api_get_backlog():
    backlog_issues = Issue.query.filter(Issue.sprint_id.is_(None)).all()
    return jsonify({
        "count": len(backlog_issues),
        "backlog": [i.to_dict() for i in backlog_issues]
    }), 200
