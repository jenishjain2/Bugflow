from datetime import datetime, timezone
from app.models import db, Issue, IssueStatus, ActivityHistory, ActivityType

def utc_now():
    return datetime.now(timezone.utc)

# Issue Lifecycle State Transitions (Day 4 Requirement):
# Open -> In Progress -> Testing -> Resolved -> Closed
VALID_TRANSITIONS = {
    IssueStatus.OPEN: [IssueStatus.IN_PROGRESS],
    IssueStatus.IN_PROGRESS: [IssueStatus.TESTING, IssueStatus.OPEN],
    IssueStatus.TESTING: [IssueStatus.RESOLVED, IssueStatus.IN_PROGRESS],
    IssueStatus.RESOLVED: [IssueStatus.CLOSED, IssueStatus.IN_PROGRESS],
    IssueStatus.CLOSED: [IssueStatus.OPEN], # Reopen allowed
}

def validate_transition(current_status: str, new_status: str) -> tuple[bool, str, list]:
    """
    Validate whether transitioning from current_status to new_status is allowed.
    Returns: (is_valid: bool, message: str, allowed_transitions: list)
    """
    if current_status == new_status:
        return True, "Status unchanged", VALID_TRANSITIONS.get(current_status, [])

    allowed = VALID_TRANSITIONS.get(current_status, [])
    if new_status in allowed:
        return True, f"Valid transition: {current_status} → {new_status}", allowed

    # Detailed rejection reason
    if current_status == IssueStatus.OPEN and new_status == IssueStatus.CLOSED:
        reason = f"Invalid Transition: Cannot close an issue directly from '{current_status}'. Issue must be resolved and verified first."
    elif current_status == IssueStatus.TESTING and new_status == IssueStatus.CLOSED:
        reason = f"Invalid Transition: Testing issues must be marked as 'Resolved' before closure."
    elif current_status == IssueStatus.OPEN and new_status == IssueStatus.TESTING:
        reason = f"Invalid Transition: Issue must be 'In Progress' before moving to 'Testing'."
    elif current_status == IssueStatus.RESOLVED and new_status == IssueStatus.OPEN:
        reason = f"Invalid Transition: Resolved issues must be reopened via 'In Progress' or closed first."
    else:
        allowed_str = ", ".join(f"'{s}'" for s in allowed) if allowed else "None"
        reason = f"Invalid Transition: You cannot move from '{current_status}' to '{new_status}'. Allowed transitions: [{allowed_str}]."

    return False, reason, allowed


def record_activity(issue_id: int, user_id: int, action_type: str, description: str, old_value=None, new_value=None):
    """Utility to record an audit log entry in ActivityHistory."""
    try:
        activity = ActivityHistory(
            issue_id=issue_id,
            user_id=user_id,
            action_type=action_type,
            description=description,
            old_value=str(old_value) if old_value is not None else None,
            new_value=str(new_value) if new_value is not None else None,
            created_date=utc_now()
        )
        db.session.add(activity)
        db.session.flush()
        return activity
    except Exception as e:
        # Avoid crashing primary action if audit log fails
        return None
