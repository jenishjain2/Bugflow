from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from app.models import db, Project, Issue, User
from app.utils.jwt_auth import login_required
from app.utils.analytics import compute_project_analytics

analytics_bp = Blueprint("analytics", __name__)

@analytics_bp.route("/analytics")
@login_required
def project_analytics():
    """
    Day 3: Project Analytics & Software Quality Monitoring.
    Matches Page 16 mockup:
    - Smart Finance Insights / Project Selector
    - Total Issues (100), Open Issues (40), In Progress (20), Resolved Issues (40)
    - Donut Chart: Issue Status Distribution
    - Line Chart: Defect Trend
    - Bar Chart: Severity-wise Issues
    - Key Metrics: Avg Resolution Time (2.5 days), Resolution Rate (80%), Defect Density (0.8 / KLOC)
    - Project Quality Insights: On Track!
    """
    selected_project_id = request.args.get("project_id", "all")
    projects = Project.query.all()

    current_project = None
    if selected_project_id != "all":
        try:
            current_project = db.session.get(Project, int(selected_project_id))
        except (ValueError, TypeError):
            pass

    metrics = compute_project_analytics(selected_project_id)

    return render_template(
        "analytics/project_analytics.html",
        projects=projects,
        selected_project_id=selected_project_id,
        current_project=current_project,
        metrics=metrics,
        user=request.current_user
    )


@analytics_bp.route("/analytics/export-pdf")
@login_required
def export_analytics_pdf():
    """Downloadable / printable PDF report of software quality metrics."""
    selected_project_id = request.args.get("project_id", "all")
    metrics = compute_project_analytics(selected_project_id)
    projects = Project.query.all()
    current_project = db.session.get(Project, int(selected_project_id)) if selected_project_id != "all" else None
    
    return render_template(
        "analytics/pdf_report.html",
        metrics=metrics,
        projects=projects,
        current_project=current_project,
        user=request.current_user
    )
