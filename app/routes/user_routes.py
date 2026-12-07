from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import db, User, Role
from app.utils.jwt_auth import login_required, role_required

user_bp = Blueprint("users", __name__)

@user_bp.route("/users")
@login_required
@role_required(Role.ADMIN)
def list_users():
    users = User.query.order_by(User.id.asc()).all()
    return render_template("users/list.html", user=request.current_user, users=users, roles=Role.ALL_ROLES)

@user_bp.route("/users/create", methods=["POST"])
@login_required
@role_required(Role.ADMIN)
def create_user():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    role = request.form.get("role", Role.DEVELOPER)

    if not name or not email or not password:
        flash("Name, email and password are required.", "danger")
        return redirect(url_for("users.list_users"))

    if User.query.filter_by(email=email).first():
        flash("User with this email already exists.", "warning")
        return redirect(url_for("users.list_users"))

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    flash(f"User {name} ({role}) created successfully!", "success")
    return redirect(url_for("users.list_users"))

@user_bp.route("/users/<int:user_id>/edit", methods=["POST"])
@login_required
@role_required(Role.ADMIN)
def edit_user(user_id):
    target_user = User.query.get_or_404(user_id)
    target_user.name = request.form.get("name", target_user.name).strip()
    target_user.email = request.form.get("email", target_user.email).strip().lower()
    target_user.role = request.form.get("role", target_user.role)
    
    password = request.form.get("password")
    if password:
        target_user.set_password(password)

    db.session.commit()
    flash(f"User {target_user.name} updated.", "success")
    return redirect(url_for("users.list_users"))

@user_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@role_required(Role.ADMIN)
def delete_user(user_id):
    if user_id == request.current_user.id:
        flash("You cannot delete your own admin account.", "danger")
        return redirect(url_for("users.list_users"))

    target_user = User.query.get_or_404(user_id)
    name = target_user.name
    db.session.delete(target_user)
    db.session.commit()
    flash(f"User {name} deleted.", "info")
    return redirect(url_for("users.list_users"))
