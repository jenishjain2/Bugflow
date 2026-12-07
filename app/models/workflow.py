from . import db

class WorkflowState(db.Model):
    __tablename__ = "workflow_states"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    state_name = db.Column(db.String(50), nullable=False, unique=True)

    # Standard states
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    TESTING = "Testing"
    RESOLVED = "Resolved"
    CLOSED = "Closed"

    ALL_STATES = [OPEN, IN_PROGRESS, TESTING, RESOLVED, CLOSED]

    def to_dict(self):
        return {
            "id": self.id,
            "state_name": self.state_name
        }

    def __repr__(self):
        return f"<WorkflowState {self.id}: {self.state_name}>"
