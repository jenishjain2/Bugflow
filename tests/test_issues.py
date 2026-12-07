import unittest
import json
from app import create_app
from app.config import Config
from app.models import db, User, Role, Project, Issue, IssueStatus, IssueType, IssueSeverity, IssuePriority, WorkflowState
from app.utils.jwt_auth import generate_jwt

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False

class IssueManagementTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

        # Generate admin token for API calls
        self.admin = User.query.filter_by(email="admin@bugflow.com").first()
        self.admin_token = generate_jwt(self.admin, secret=self.app.config["JWT_SECRET_KEY"])

        # Authenticate web session
        self.client.post("/login", data={"email": "admin@bugflow.com", "password": "admin123"}, follow_redirects=True)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_01_workflow_states_present(self):
        """Day 1 Task 3: Verify the 5 workflow states exist in workflow_states table"""
        states = [s.state_name for s in WorkflowState.query.all()]
        for expected in ["Open", "In Progress", "Testing", "Resolved", "Closed"]:
            self.assertIn(expected, states)

    def test_02_create_issue_web_form(self):
        """Day 3 Task 1 & 2: Test Add Issue form creation"""
        project = Project.query.first()
        developer = User.query.filter_by(role=Role.DEVELOPER).first()

        res = self.client.post("/issues/create", data={
            "project_id": project.id,
            "title": "Checkout payment gateway timeout",
            "description": "Payment requests exceed 30 seconds on load spikes.",
            "issue_type": IssueType.BUG,
            "severity": IssueSeverity.HIGH,
            "priority": IssuePriority.HIGH,
            "status": IssueStatus.OPEN,
            "assigned_to": developer.id
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        # Check newly created issue in DB
        created = Issue.query.filter_by(title="Checkout payment gateway timeout").first()
        self.assertIsNotNone(created)
        self.assertTrue(created.issue_code.startswith("BUG-"))
        self.assertEqual(created.assigned_to, developer.id)

    def test_03_issue_list_and_search_filter(self):
        """Day 3 Task 3 & Day 4 Task 5: Display issues with search & filter options"""
        # Filter by search keyword
        res = self.client.get("/issues?search=Login")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Login button not working", res.data)

        # Filter by status
        res_open = self.client.get("/issues?status=Open")
        self.assertEqual(res_open.status_code, 200)
        self.assertIn(b"BUG-001", res_open.data)

    def test_04_edit_and_update_issue(self):
        """Day 3 Task 4: Edit issue functionality"""
        issue = Issue.query.filter_by(issue_code="BUG-001").first()
        res = self.client.post(f"/issues/{issue.id}/edit", data={
            "project_id": issue.project_id,
            "title": "Login button completely unresponsive on Chrome",
            "description": "Updated reproduction steps: clear cookies and click submit.",
            "issue_type": issue.issue_type,
            "severity": IssueSeverity.CRITICAL,
            "priority": IssuePriority.CRITICAL,
            "status": issue.status,
            "assigned_to": issue.assigned_to
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        updated = db.session.get(Issue, issue.id)
        self.assertEqual(updated.title, "Login button completely unresponsive on Chrome")
        self.assertEqual(updated.severity, IssueSeverity.CRITICAL)

    def test_05_assign_issue_to_developer(self):
        """Day 3 Task 5: Add issue assignment to a developer with comment"""
        issue = Issue.query.filter_by(issue_code="BUG-001").first()
        dev = User.query.filter_by(email="ravi@bugflow.com").first()

        res = self.client.post(f"/issues/{issue.id}/assign", data={
            "assigned_to": dev.id,
            "comments": "Please prioritize this for Sprint 1 release."
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        updated = db.session.get(Issue, issue.id)
        self.assertEqual(updated.assigned_to, dev.id)

        # Check comment was added
        comment = updated.comments.first()
        self.assertIsNotNone(comment)
        self.assertIn("Sprint 1 release", comment.comment_text)

    def test_06_update_issue_status_workflow(self):
        """Day 3 Task 6: Allow users to update issue status: Open -> In Progress -> Testing -> Resolved -> Closed"""
        issue = Issue.query.filter_by(issue_code="BUG-001").first()

        transitions = [
            IssueStatus.IN_PROGRESS,
            IssueStatus.TESTING,
            IssueStatus.RESOLVED,
            IssueStatus.CLOSED
        ]

        for next_status in transitions:
            res = self.client.post(f"/issues/{issue.id}/status", data={
                "status": next_status,
                "comments": f"Advancing workflow to {next_status}"
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            current = db.session.get(Issue, issue.id)
            self.assertEqual(current.status, next_status)

    def test_07_delete_issue(self):
        """Day 3 Task 4: Delete issue functionality"""
        issue = Issue.query.filter_by(issue_code="BUG-005").first()
        issue_id = issue.id

        res = self.client.post(f"/issues/{issue_id}/delete", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(db.session.get(Issue, issue_id))

    def test_08_rest_api_crud(self):
        """Day 3 Task 7: Test Issue APIs with REST/JSON endpoints (like Postman)"""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        project = Project.query.first()

        # 1. API Create
        create_payload = {
            "title": "API Defect Test",
            "project_id": project.id,
            "issue_type": "Bug",
            "severity": "High",
            "priority": "High",
            "status": "Open",
            "description": "Created via REST API"
        }
        create_res = self.client.post("/api/issues", json=create_payload, headers=headers)
        self.assertEqual(create_res.status_code, 201)
        created_data = create_res.get_json()["issue"]
        issue_id = created_data["id"]

        # 2. API Get
        get_res = self.client.get(f"/api/issues/{issue_id}", headers=headers)
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.get_json()["title"], "API Defect Test")

        # 3. API Status Patch
        patch_res = self.client.patch(f"/api/issues/{issue_id}/status", json={
            "status": "In Progress",
            "comment": "Developer started working"
        }, headers=headers)
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.get_json()["new_status"], "In Progress")

        # 4. API Delete
        del_res = self.client.delete(f"/api/issues/{issue_id}", headers=headers)
        self.assertEqual(del_res.status_code, 200)

if __name__ == "__main__":
    unittest.main()
