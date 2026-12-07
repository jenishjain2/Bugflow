import os
import uuid
from flask import Blueprint, request, redirect, url_for, flash, send_from_directory, current_app, jsonify
from werkzeug.utils import secure_filename
from app.models import db, Issue, IssueAttachment, ActivityType
from app.utils.jwt_auth import login_required
from app.utils.workflow import record_activity

attachment_bp = Blueprint("attachments", __name__)

def allowed_file(filename):
    allowed_exts = current_app.config.get("ALLOWED_EXTENSIONS", {"png", "jpg", "jpeg", "gif", "txt", "pdf", "log", "csv"})
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_exts

def format_size(num_bytes):
    if num_bytes < 1024:
        return f"{num_bytes} B"
    elif num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    else:
        return f"{num_bytes / (1024 * 1024):.1f} MB"

@attachment_bp.route("/issues/<int:issue_id>/attachments", methods=["POST"])
@login_required
def upload_attachment(issue_id):
    issue = db.session.get(Issue, issue_id)
    if not issue:
        flash("Issue not found.", "warning")
        return redirect(url_for("issues.list_issues"))

    if "file" not in request.files:
        flash("No file part in upload request.", "danger")
        return redirect(url_for("issues.view_issue", issue_id=issue.id))

    file = request.files["file"]
    if file.filename == "":
        flash("No file selected.", "warning")
        return redirect(url_for("issues.view_issue", issue_id=issue.id))

    if not allowed_file(file.filename):
        flash("File type not allowed. Allowed types: png, jpg, jpeg, gif, txt, pdf, log, csv.", "danger")
        return redirect(url_for("issues.view_issue", issue_id=issue.id))

    # Read file data to check length and compute size
    file_bytes = file.read()
    file_size_num = len(file_bytes)
    max_size = current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)
    if file_size_num > max_size:
        flash("File is too large. Maximum size is 5MB.", "danger")
        return redirect(url_for("issues.view_issue", issue_id=issue.id))

    original_filename = secure_filename(file.filename) or f"file_{uuid.uuid4().hex[:8]}"
    ext = original_filename.rsplit(".", 1)[1].lower() if "." in original_filename else "dat"
    unique_stored_name = f"{uuid.uuid4().hex}_{original_filename}"
    save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_stored_name)

    # Save to disk
    with open(save_path, "wb") as f:
        f.write(file_bytes)

    description = request.form.get("description", "").strip()
    if not description:
        if ext in ["png", "jpg", "jpeg", "gif"]:
            description = "Error screenshot"
        elif ext in ["txt", "log"]:
            description = "Application log"
        else:
            description = "Attached document"

    attachment = IssueAttachment(
        issue_id=issue.id,
        user_id=request.current_user.id,
        filename=original_filename,
        stored_filename=unique_stored_name,
        file_size=format_size(file_size_num),
        file_type=file.mimetype or f"application/{ext}",
        description=description
    )
    db.session.add(attachment)

    # Log in activity history (Day 2 requirement)
    record_activity(
        issue.id,
        request.current_user.id,
        ActivityType.ATTACHMENT_ADDED,
        f"Attachment added by {request.current_user.name}: {original_filename} ({format_size(file_size_num)})",
        new_value=original_filename
    )
    db.session.commit()

    flash(f"File '{original_filename}' uploaded successfully!", "success")
    return redirect(url_for("issues.view_issue", issue_id=issue.id))


@attachment_bp.route("/attachments/<int:attachment_id>/download")
@login_required
def download_attachment(attachment_id):
    attachment = db.session.get(IssueAttachment, attachment_id)
    if not attachment:
        flash("Attachment not found.", "warning")
        return redirect(url_for("issues.list_issues"))

    upload_folder = current_app.config["UPLOAD_FOLDER"]
    return send_from_directory(
        upload_folder,
        attachment.stored_filename,
        as_attachment=True,
        download_name=attachment.filename
    )


@attachment_bp.route("/attachments/<int:attachment_id>/delete", methods=["POST"])
@login_required
def delete_attachment(attachment_id):
    attachment = db.session.get(IssueAttachment, attachment_id)
    if not attachment:
        flash("Attachment not found.", "warning")
        return redirect(request.referrer or url_for("issues.list_issues"))

    issue_id = attachment.issue_id
    fname = attachment.filename
    stored = attachment.stored_filename

    # Delete from disk
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], stored)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception:
            pass

    db.session.delete(attachment)
    record_activity(
        issue_id,
        request.current_user.id,
        ActivityType.EDITED,
        f"Attachment removed: {fname}"
    )
    db.session.commit()

    flash(f"Attachment '{fname}' deleted.", "info")
    return redirect(url_for("issues.view_issue", issue_id=issue_id))
