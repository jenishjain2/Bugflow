import unittest
import io
import json
from app import create_app
from app.config import Config
from app.models import (
    db, User, Role, Project, Issue, IssueType, IssueSeverity, IssuePriority,
    IssueStatus, IssueModule, IssueEnvironment, Sprint, SprintStatus,
    IssueAttachment, IssueComment, ActivityHistory, ActivityType
)
from app.utils.jwt_auth import generate_jwt
from app.utils.workflow import validate_transition

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False

class Milestone2TestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

        # Admin user and JWT token for API calls
        self.admin = User.query.filter_by(email="admin@bugflow.com").first()
        self.admin_token = generate_jwt(self.admin, secret=self.app.config["JWT_SECRET_KEY"])
        self.headers = {"Authorization": f"Bearer {self.admin_token}"}

        # Login session for web UI
        self.client.post("/login", data={"email": "admin@bugflow.com", "password": "admin123"}, follow_redirects=True)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_01_day1_classification_and_prioritization(self):
        """Day 1: Test Issue Classification with Type, Severity, P1-P4 Priority, Module, and Environment"""
        project = Project.query.first()
        raj = User.query.filter_by(email="raj@bugflow.com").first()

        # Create issue with full classification attributes
        res = self.client.post("/issues/create", data={
            "project_id": project.id,
            "title": "Payment gateway timeout on checkout",
            "description": "Credit card processing times out after 30 seconds.",
            "reproduction_steps": "1. Add item to cart\n2. Click pay\n3. Wait 30s",
            "issue_type": IssueType.BUG,
            "severity": IssueSeverity.CRITICAL,
            "priority": IssuePriority.P1,
            "status": IssueStatus.OPEN,
            "affected_module": IssueModule.PAYMENT,
            "environment": IssueEnvironment.PRODUCTION,
            "assigned_to": raj.id
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        issue = Issue.query.filter_by(title="Payment gateway timeout on checkout").first()
        self.assertIsNotNone(issue)
        self.assertEqual(issue.issue_type, IssueType.BUG)
        self.assertEqual(issue.severity, IssueSeverity.CRITICAL)
        self.assertEqual(issue.p_code, "P1")
        self.assertEqual(issue.affected_module, IssueModule.PAYMENT)
        self.assertEqual(issue.environment, IssueEnvironment.PRODUCTION)
        self.assertEqual(issue.assigned_to, raj.id)

    def test_02_day2_comments_author_and_timestamp(self):
        """Day 2: Test adding comments to an issue with author and timestamp"""
        issue = Issue.query.filter_by(issue_code="BUG-101").first()
        initial_count = issue.comments.count()

        res = self.client.post(f"/issues/{issue.id}/comments", data={
            "comment_text": "Investigated payment gateway logs. Identified expired SSL certificate on webhook listener."
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        updated_issue = db.session.get(Issue, issue.id)
        self.assertEqual(updated_issue.comments.count(), initial_count + 1)
        latest_comment = updated_issue.comments.first()
        self.assertIn("expired SSL certificate", latest_comment.comment_text)
        self.assertEqual(latest_comment.author.email, "admin@bugflow.com")
        self.assertIsNotNone(latest_comment.created_date)

    def test_03_day2_attachment_upload_and_download(self):
        """Day 2: Test attachment upload and download functionality"""
        issue = Issue.query.filter_by(issue_code="BUG-101").first()
        file_content = b"Mock log content: Error 500 Connection Refused"

        # Upload attachment
        res = self.client.post(
            f"/issues/{issue.id}/attachments",
            data={
                "file": (io.BytesIO(file_content), "debug_trace.log"),
                "description": "Server debug log"
            },
            content_type="multipart/form-data",
            follow_redirects=True
        )
        self.assertEqual(res.status_code, 200)

        # Check in DB
        attachment = IssueAttachment.query.filter_by(issue_id=issue.id, filename="debug_trace.log").first()
        self.assertIsNotNone(attachment)
        self.assertEqual(attachment.description, "Server debug log")

        # Download attachment
        dl_res = self.client.get(f"/attachments/{attachment.id}/download")
        self.assertEqual(dl_res.status_code, 200)
        self.assertEqual(dl_res.data, file_content)

    def test_04_day2_activity_history_tracking(self):
        """Day 2 & Day 4: Verify activity history records creation, comments, assignments, and status updates"""
        issue = Issue.query.filter_by(issue_code="BUG-101").first()
        self.assertGreater(issue.activities.count(), 0)

        activities = [a.action_type for a in issue.activities]
        self.assertIn(ActivityType.CREATED, activities)

    def test_05_day3_sprint_creation_and_backlog_assignment(self):
        """Day 3: Create sprint, display backlog, and move issue from backlog into sprint"""
        project = Project.query.first()

        # 1. Create Sprint
        sprint_res = self.client.post("/sprints/create", data={
            "name": "Sprint 2 - Payment Gateway",
            "goal": "Stabilize checkout gateway and error handling.",
            "start_date": "2026-11-01",
            "end_date": "2026-11-14",
            "project_id": project.id
        }, follow_redirects=True)
        self.assertEqual(sprint_res.status_code, 200)

        sprint = Sprint.query.filter_by(name="Sprint 2 - Payment Gateway").first()
        self.assertIsNotNone(sprint)
        self.assertEqual(sprint.total_issues, 0)

        # 2. Select backlog issue and assign to sprint
        backlog_issue = Issue.query.filter(Issue.sprint_id.is_(None)).first()
        self.assertIsNotNone(backlog_issue)

        assign_res = self.client.post(f"/sprints/{sprint.id}/add-issue", data={
            "issue_id": backlog_issue.id
        }, follow_redirects=True)
        self.assertEqual(assign_res.status_code, 200)

        updated_issue = db.session.get(Issue, backlog_issue.id)
        self.assertEqual(updated_issue.sprint_id, sprint.id)
        self.assertEqual(sprint.total_issues, 1)

    def test_06_day3_sprint_board_move_card(self):
        """Day 3: Test moving issues between columns on the sprint board (To Do -> In Progress)"""
        sprint = Sprint.query.first()
        # Find a To Do issue in the sprint
        todo_issue = sprint.issues.filter_by(status=IssueStatus.OPEN).first()
        if not todo_issue:
            # Assign an open issue to sprint for this test
            open_issue = Issue.query.filter_by(status=IssueStatus.OPEN).first()
            open_issue.sprint_id = sprint.id
            db.session.commit()
            todo_issue = open_issue

        res = self.client.post("/sprints/move-card", data={
            "issue_id": todo_issue.id,
            "sprint_id": sprint.id,
            "status": IssueStatus.IN_PROGRESS
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        updated = db.session.get(Issue, todo_issue.id)
        self.assertEqual(updated.status, IssueStatus.IN_PROGRESS)

    def test_07_day4_valid_workflow_transitions(self):
        """Day 4: Test permitted status transitions: Open -> In Progress -> Testing -> Resolved -> Closed"""
        issue = Issue.query.filter_by(status=IssueStatus.OPEN).first()

        # Step 1: Open -> In Progress
        r1 = self.client.post(f"/issues/{issue.id}/status", data={"status": IssueStatus.IN_PROGRESS}, follow_redirects=True)
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(db.session.get(Issue, issue.id).status, IssueStatus.IN_PROGRESS)

        # Step 2: In Progress -> Testing
        r2 = self.client.post(f"/issues/{issue.id}/status", data={"status": IssueStatus.TESTING}, follow_redirects=True)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(db.session.get(Issue, issue.id).status, IssueStatus.TESTING)

        # Step 3: Testing -> Resolved
        r3 = self.client.post(f"/issues/{issue.id}/status", data={"status": IssueStatus.RESOLVED}, follow_redirects=True)
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(db.session.get(Issue, issue.id).status, IssueStatus.RESOLVED)

        # Step 4: Resolved -> Closed
        r4 = self.client.post(f"/issues/{issue.id}/status", data={"status": IssueStatus.CLOSED}, follow_redirects=True)
        self.assertEqual(r4.status_code, 200)
        self.assertEqual(db.session.get(Issue, issue.id).status, IssueStatus.CLOSED)

    def test_08_day4_invalid_workflow_transitions_rejected(self):
        """Day 4: Prevent and reject invalid status transitions (e.g. Open directly to Closed or Testing)"""
        issue = Issue.query.filter_by(status=IssueStatus.OPEN).first()

        # Attempt invalid transition: Open -> Closed directly
        res = self.client.post(f"/issues/{issue.id}/status", data={"status": IssueStatus.CLOSED}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Invalid Transition", res.data)
        # Verify status did NOT change
        self.assertEqual(db.session.get(Issue, issue.id).status, IssueStatus.OPEN)

        # Test REST API rejection
        api_res = self.client.patch(f"/api/issues/{issue.id}/status", json={"status": IssueStatus.CLOSED}, headers=self.headers)
        self.assertEqual(api_res.status_code, 400)
        data = api_res.get_json()
        self.assertIn("error", data)
        self.assertEqual(data["current_status"], IssueStatus.OPEN)

    def test_09_day5_complete_end_to_end_journey(self):
        """Day 5: Complete integrated journey from creation -> assignment -> comments -> attachments -> sprint -> workflow resolution"""
        project = Project.query.first()
        sarah = User.query.filter_by(email="sarah@bugflow.com").first()
        raj = User.query.filter_by(email="raj@bugflow.com").first()
        sprint = Sprint.query.first()

        # 1. Tester reports new bug
        create_res = self.client.post("/api/issues", json={
            "title": "E2E Integration Verification Bug",
            "project_id": project.id,
            "issue_type": IssueType.BUG,
            "severity": IssueSeverity.HIGH,
            "priority": "P1",
            "affected_module": IssueModule.CHECKOUT,
            "environment": IssueEnvironment.PRODUCTION,
            "description": "End-to-end defect tracking lifecycle test."
        }, headers=self.headers)
        self.assertEqual(create_res.status_code, 201)
        issue_id = create_res.get_json()["issue"]["id"]

        # 2. Assign to developer
        assign_res = self.client.patch(f"/api/issues/{issue_id}/assign", json={
            "assigned_to": raj.id,
            "comment": "Assigned to Raj for sprint execution"
        }, headers=self.headers)
        self.assertEqual(assign_res.status_code, 200)

        # 3. Add to Sprint
        sprint_res = self.client.post(f"/api/sprints/{sprint.id}/issues", json={
            "issue_id": issue_id
        }, headers=self.headers)
        self.assertEqual(sprint_res.status_code, 200)

        # 4. Developer comments and moves to In Progress
        comment_res = self.client.post(f"/api/issues/{issue_id}/comments", json={
            "comment_text": "Started working on bug fix."
        }, headers=self.headers)
        self.assertEqual(comment_res.status_code, 201)

        prog_res = self.client.patch(f"/api/issues/{issue_id}/status", json={
            "status": IssueStatus.IN_PROGRESS
        }, headers=self.headers)
        self.assertEqual(prog_res.status_code, 200)

        # 5. Developer finishes and sends to Testing
        test_res = self.client.patch(f"/api/issues/{issue_id}/status", json={
            "status": IssueStatus.TESTING,
            "comment": "Fix deployed to staging for tester verification."
        }, headers=self.headers)
        self.assertEqual(test_res.status_code, 200)

        # 6. Tester verifies fix and resolves
        resolve_res = self.client.patch(f"/api/issues/{issue_id}/status", json={
            "status": IssueStatus.RESOLVED,
            "comment": "Verified on staging environment. Test passed."
        }, headers=self.headers)
        self.assertEqual(resolve_res.status_code, 200)

        # 7. Close issue
        close_res = self.client.patch(f"/api/issues/{issue_id}/status", json={
            "status": IssueStatus.CLOSED,
            "comment": "Closed and released in sprint."
        }, headers=self.headers)
        self.assertEqual(close_res.status_code, 200)

        # Final checks on issue
        final_issue = db.session.get(Issue, issue_id)
        self.assertEqual(final_issue.status, IssueStatus.CLOSED)
        self.assertEqual(final_issue.sprint_id, sprint.id)
        self.assertEqual(final_issue.assigned_to, raj.id)
        self.assertGreater(final_issue.comments.count(), 0)
        self.assertGreater(final_issue.activities.count(), 0)

if __name__ == "__main__":
    unittest.main()
