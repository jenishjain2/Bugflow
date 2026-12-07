from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify, current_app
from app.models import db, User, Role
from app.utils.jwt_auth import generate_jwt, decode_jwt, login_required, get_current_user

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    # If already logged in, redirect to dashboard
    if get_current_user():
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            token = generate_jwt(user)
            session["user_id"] = user.id
            session["jwt_token"] = token
            session["user_role"] = user.role
            session["user_name"] = user.name
            session.permanent = remember

            # Directly redirect to dashboard or next url (no token intermediary screen)
            next_url = request.args.get("next") or url_for("dashboard.index")
            return redirect(next_url)
        else:
            flash("Invalid email address or password. Please try again.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        role = request.form.get("role", Role.DEVELOPER)

        if not name or not email or not password:
            flash("Please fill in all required fields.", "warning")
            return render_template("auth/register.html", name=name, email=email, role=role)

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html", name=name, email=email, role=role)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "warning")
            return render_template("auth/register.html", name=name, email=email, role=role)

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists. Please log in.", "warning")
            return redirect(url_for("auth.login"))

        if role not in Role.ALL_ROLES:
            role = Role.DEVELOPER

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash(f"Account registered successfully as {role}! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", roles=Role.ALL_ROLES)


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been successfully logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/demo-login/<role_slug>")
def demo_login(role_slug):
    """Convenience helper for 1-click demo login across all roles (M1 & M2)."""
    role_map = {
        "pavithra": ("pavithra@bugflow.com", "admin123"),
        "admin": ("admin@bugflow.com", "admin123"),
        "john": ("john@bugflow.com", "admin123"),
        "sarah": ("sarah@bugflow.com", "tester123"),
        "raj": ("raj@bugflow.com", "dev123"),
        "priya_pm": ("priya.pm@bugflow.com", "pm123"),
        "pm": ("arun@bugflow.com", "pm123"),
        "dev": ("ravi@bugflow.com", "dev123"),
        "tester": ("priya@bugflow.com", "tester123"),
    }
    creds = role_map.get(role_slug.lower())
    if creds:
        email, pwd = creds
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(pwd):
            token = generate_jwt(user)
            session["user_id"] = user.id
            session["jwt_token"] = token
            session["user_role"] = user.role
            session["user_name"] = user.name
            flash(f"Logged in as {user.name} ({user.role})", "success")
            return redirect(url_for("dashboard.index"))

    flash("Demo user not found.", "warning")
    return redirect(url_for("auth.login"))


# API Endpoints (for Day 2 JWT Authentication and Postman / REST testing)
@auth_bp.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    role = data.get("role", Role.DEVELOPER)

    if not name or not email or not password:
        return jsonify({"error": "Name, email, and password are required"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email is already registered"}), 409

    if role not in Role.ALL_ROLES:
        role = Role.DEVELOPER

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = generate_jwt(user)
    return jsonify({
        "message": "User registered successfully",
        "user": user.to_dict(),
        "token": token
    }), 201


@auth_bp.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401

    token = generate_jwt(user)
    return jsonify({
        "message": "Login successful",
        "token": token,
        "token_type": "Bearer",
        "user": user.to_dict()
    }), 200


@auth_bp.route("/api/auth/me", methods=["GET"])
@login_required
def api_me():
    user = request.current_user
    return jsonify({
        "user": user.to_dict()
    }), 200
