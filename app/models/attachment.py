from datetime import datetime, timezone
from . import db

def utc_now():
    return datetime.now(timezone.utc)

class IssueAttachment(db.Model):
    __tablename__ = "issue_attachments"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    issue_id = db.Column(db.Integer, db.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.String(50), nullable=True) # e.g. "245 KB"
    file_type = db.Column(db.String(100), nullable=True) # e.g. "image/png" or "Error screenshot"
    description = db.Column(db.String(255), nullable=True)
    created_date = db.Column(db.DateTime, default=utc_now)

    # Relationships
    uploader = db.relationship("User", backref="uploaded_attachments")

    def to_dict(self):
        return {
            "id": self.id,
            "issue_id": self.issue_id,
            "user_id": self.user_id,
            "uploader_name": self.uploader.name if self.uploader else "Anonymous",
            "filename": self.filename,
            "file_size": self.file_size,
            "file_type": self.file_type,
            "description": self.description,
            "created_date": self.created_date.strftime("%b %d, %Y %I:%M %p") if self.created_date else None,
        }

    def __repr__(self):
        return f"<IssueAttachment {self.id}: {self.filename}>"
