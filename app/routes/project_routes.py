from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import db, Project, Role
from app.utils.jwt_auth import login_required, role_required

project_bp = Blueprint("projects", __name__)

@project_bp.route("/projects")
@login_required
def list_projects():
    projects = Project.query.order_by(Project.created_date.desc()).all()
    return render_template("projects/list.html", user=request.current_user, projects=projects)

@project_bp.route("/projects/create", methods=["POST"])
@login_required
@role_required(Role.ADMIN, Role.PROJECT_MANAGER)
def create_project():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    if not name:
        flash("Project name is required.", "danger")
        return redirect(url_for("projects.list_projects"))

    if Project.query.filter_by(name=name).first():
        flash("A project with this name already exists.", "warning")
        return redirect(url_for("projects.list_projects"))

    proj = Project(name=name, description=description)
    db.session.add(proj)
    db.session.commit()
    flash(f"Project '{name}' created successfully!", "success")
    return redirect(url_for("projects.list_projects"))

@project_bp.route("/projects/<int:project_id>/edit", methods=["POST"])
@login_required
@role_required(Role.ADMIN, Role.PROJECT_MANAGER)
def edit_project(project_id):
    proj = Project.query.get_or_404(project_id)
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    if name:
        proj.name = name
    proj.description = description
    db.session.commit()
    flash(f"Project '{proj.name}' updated successfully!", "success")
    return redirect(url_for("projects.list_projects"))

@project_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
@login_required
@role_required(Role.ADMIN)
def delete_project(project_id):
    proj = Project.query.get_or_404(project_id)
    name = proj.name
    db.session.delete(proj)
    db.session.commit()
    flash(f"Project '{name}' deleted.", "info")
    return redirect(url_for("projects.list_projects"))
