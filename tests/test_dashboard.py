import unittest
from app import create_app
from app.config import Config
from app.models import db, User, Role, Issue, IssueStatus
from app.utils.jwt_auth import generate_jwt

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False

class DashboardTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_01_dashboard_metrics_counts(self):
        """Day 4 Task 1: Check issue counts on dashboard matching milestone prompt"""
        total = Issue.query.count()
        open_c = Issue.query.filter_by(status=IssueStatus.OPEN).count()
        prog_c = Issue.query.filter_by(status=IssueStatus.IN_PROGRESS).count()
        res_c = Issue.query.filter_by(status=IssueStatus.RESOLVED).count()

        self.assertEqual(total, 25)
        self.assertEqual(open_c, 12)
        self.assertEqual(prog_c, 8)
        self.assertEqual(res_c, 5)

    def test_02_admin_dashboard_render(self):
        """Day 4 Task 1: Test Admin dashboard view with summary cards and recent issues"""
        self.client.post("/login", data={"email": "admin@bugflow.com", "password": "admin123"}, follow_redirects=True)
        res = self.client.get("/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Total Issues", res.data)
        self.assertIn(b"Open Issues", res.data)
        self.assertIn(b"In Progress", res.data)
        self.assertIn(b"Resolved", res.data)
        self.assertIn(b"Recent Issues", res.data)

    def test_03_developer_dashboard_render(self):
        """Day 4 Task 7: Show appropriate menus and cards based on Developer role"""
        self.client.post("/login", data={"email": "ravi@bugflow.com", "password": "dev123"}, follow_redirects=True)
        res = self.client.get("/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Developer Dashboard", res.data)
        self.assertIn(b"My Assigned Issues", res.data)
        self.assertIn(b"Assigned Issues", res.data)

    def test_04_reports_page_and_csv_export(self):
        """Day 4 Task 1: Basic reports and export capability"""
        self.client.post("/login", data={"email": "admin@bugflow.com", "password": "admin123"}, follow_redirects=True)
        
        # Reports View
        rep_res = self.client.get("/reports")
        self.assertEqual(rep_res.status_code, 200)
        self.assertIn(b"Issues by Type", rep_res.data)
        self.assertIn(b"Issues by Status", rep_res.data)

        # CSV Export
        csv_res = self.client.get("/reports/export-csv")
        self.assertEqual(csv_res.status_code, 200)
        self.assertEqual(csv_res.mimetype, "text/csv")
        self.assertIn(b"BUG-001", csv_res.data)
        self.assertIn(b"Payment failure", csv_res.data)

    def test_05_database_tables_viewer(self):
        """Day 1 Mockups #3 & #4: Test Database tables view and connection status"""
        self.client.post("/login", data={"email": "admin@bugflow.com", "password": "admin123"}, follow_redirects=True)
        res = self.client.get("/database-tables")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Database Connected Successfully!", res.data)
        self.assertIn(b"users", res.data)
        self.assertIn(b"projects", res.data)
        self.assertIn(b"issues", res.data)
        self.assertIn(b"workflow_states", res.data)

    def test_06_dashboard_stats_api(self):
        """Test REST API endpoint /api/dashboard/stats"""
        admin = User.query.filter_by(email="admin@bugflow.com").first()
        token = generate_jwt(admin, secret=self.app.config["JWT_SECRET_KEY"])
        res = self.client.get("/api/dashboard/stats", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["total_issues"], 25)
        self.assertEqual(data["open_issues"], 12)
        self.assertEqual(data["in_progress_issues"], 8)
        self.assertEqual(data["resolved_issues"], 5)

if __name__ == "__main__":
    unittest.main()
