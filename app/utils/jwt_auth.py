import base64
import hashlib
import hmac
import json
import time
from functools import wraps
from flask import request, jsonify, session, redirect, url_for, flash, current_app
from app.models import db, User

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")

def _b64url_decode(s: str) -> bytes:
    padding = "=" * (4 - len(s) % 4) if len(s) % 4 != 0 else ""
    return base64.urlsafe_b64decode(s + padding)

def generate_jwt(user: User, secret: str = None, expires_in: int = None) -> str:
    """Generate RFC 7519 compliant HS256 JWT token for the user."""
    if secret is None:
        secret = current_app.config["JWT_SECRET_KEY"]
    if expires_in is None:
        expires_in = current_app.config["JWT_EXPIRATION_SECONDS"]

    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user.id),
        "user_id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "iat": int(time.time()),
        "exp": int(time.time()) + expires_in
    }

    h_bytes = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_bytes = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    msg = f"{h_bytes}.{p_bytes}".encode("utf-8")
    sig = _b64url_encode(hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).digest())
    return f"{h_bytes}.{p_bytes}.{sig}"

def decode_jwt(token: str, secret: str = None) -> dict:
    """Validate signature and expiration of JWT, returning payload."""
    if secret is None:
        secret = current_app.config["JWT_SECRET_KEY"]

    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid JWT token format")

    h, p, sig = parts
    msg = f"{h}.{p}".encode("utf-8")
    expected_sig = _b64url_encode(hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).digest())
    if not hmac.compare_digest(sig, expected_sig):
        raise ValueError("Invalid JWT signature")

    payload = json.loads(_b64url_decode(p).decode("utf-8"))
    if "exp" in payload and payload["exp"] < time.time():
        raise ValueError("JWT token has expired")

    return payload

def get_current_user():
    """Extract current user from either Authorization header or Flask session."""
    # 1. Try Bearer token in header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = decode_jwt(token)
            user = db.session.get(User, payload.get("user_id"))
            return user
        except Exception:
            return None

    # 2. Try JWT token stored in session
    token = session.get("jwt_token")
    if token:
        try:
            payload = decode_jwt(token)
            user = db.session.get(User, payload.get("user_id"))
            return user
        except Exception:
            session.pop("jwt_token", None)

    # 3. Fallback to session user_id
    user_id = session.get("user_id")
    if user_id:
        return db.session.get(User, user_id)

    return None

def login_required(f):
    """Decorator requiring a logged-in user (session or Bearer token)."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Unauthorized: Authentication token is missing or invalid"}), 401
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        request.current_user = user
        return f(*args, **kwargs)
    return decorated_function

def role_required(*allowed_roles):
    """Decorator enforcing role-based access control."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user = get_current_user()
            if not user:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Unauthorized: Authentication required"}), 401
                flash("Please log in to access this page.", "warning")
                return redirect(url_for("auth.login"))
            
            request.current_user = user
            if user.role not in allowed_roles:
                if request.path.startswith("/api/"):
                    return jsonify({
                        "error": "Forbidden: You do not have permission to perform this action",
                        "user_role": user.role,
                        "required_roles": list(allowed_roles)
                    }), 403
                flash(f"Access Denied: Role '{user.role}' is not authorized to access this resource.", "danger")
                return redirect(url_for("dashboard.index"))
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator
