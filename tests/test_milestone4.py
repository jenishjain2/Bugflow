import time
import unittest
from app import create_app
from app.models import (
    db, User, Role, Project, Issue, IssueStatus, IssueType, IssueSeverity, IssuePriority,
    Sprint, SprintStatus, GitHubCommit, PipelineRun, ActivityHistory, ActivityType,
    PerformanceLog, SecurityAuditLog, UsabilityFeedback, MonthlyReportLog
)
from app.utils.jwt_auth import generate_jwt, decode_jwt
from app.config import Config


class TestMilestone4Config(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


class Milestone4TestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestMilestone4Config)
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()

        db.create_all()
        from app.utils.seed import seed_database
        seed_database()

        self.admin = User.query.filter_by(role=Role.ADMIN).first()
        self.pm = User.query.filter_by(role=Role.PROJECT_MANAGER).first()
        self.dev = User.query.filter_by(role=Role.DEVELOPER).first()
        self.tester = User.query.filter_by(role=Role.TESTER).first()

        self.admin_token = generate_jwt(self.admin, secret=self.app.config["JWT_SECRET_KEY"])
        self.dev_token = generate_jwt(self.dev, secret=self.app.config["JWT_SECRET_KEY"])

        self.headers = {
            "Authorization": f"Bearer {self.admin_token}",
            "Content-Type": "application/json"
        }

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    # =========================================================================
    # DAY 1: INTEGRATION TESTING & FULL SYSTEM DATA FLOW
    # =========================================================================

    def test_01_integration_dashboard_view(self):
        """Day 1: GET /dashboard renders integrated dashboard with stat cards and quick actions"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Admin Dashboard", res.data)
        self.assertIn(b"Total Issues", res.data)
        self.assertIn(b"Quick Actions", res.data)
        self.assertIn(b"Recent Activity", res.data)

    def test_02_integration_end_to_end_data_flow(self):
        """Day 1: End-to-end data flow: Create issue -> Assign -> Comment -> Status -> Commit -> CI/CD"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        project = Project.query.first()
        sprint = Sprint.query.first()

        # 1. Create Issue
        new_issue = Issue(
            issue_code="BUG-901",
            title="Integration data flow test issue",
            description="Testing communication between frontend, backend and database.",
            issue_type=IssueType.BUG,
            severity=IssueSeverity.HIGH,
            priority=IssuePriority.P1,
            status=IssueStatus.OPEN,
            project_id=project.id,
            sprint_id=sprint.id,
            created_by=self.admin.id
        )
        db.session.add(new_issue)
        db.session.commit()
        self.assertIsNotNone(new_issue.id)

        # 2. Assign Issue to Developer via API
        res_assign = self.client.patch(
            f"/api/issues/{new_issue.id}/assign",
            headers=self.headers,
            json={"assigned_to": self.dev.id, "comments": "Assigned for integration fix"}
        )
        self.assertEqual(res_assign.status_code, 200)

        # 3. Transition Status to In Progress
        res_status = self.client.patch(
            f"/api/issues/{new_issue.id}/status",
            headers=self.headers,
            json={"status": IssueStatus.IN_PROGRESS}
        )
        self.assertEqual(res_status.status_code, 200)

        # 4. Link GitHub Commit via Webhook
        commit_res = self.client.post("/api/github/webhook", json={
            "ref": "refs/heads/main",
            "repository": {"name": "bugflow-repo"},
            "commits": [{
                "id": "e4b8a2c",
                "message": f"Fix {new_issue.issue_code}: Integration test fix committed",
                "author": {"name": "dev_engineer"},
                "timestamp": "2026-11-28T12:00:00Z"
            }]
        })
        self.assertEqual(commit_res.status_code, 200)

        # 5. Trigger CI/CD run
        cicd_res = self.client.post("/api/cicd/runs", headers=self.headers, json={
            "issue_id": new_issue.id,
            "commit_id": "e4b8a2c",
            "tests_passed": 5,
            "tests_failed": 0
        })
        self.assertEqual(cicd_res.status_code, 201)

        # Verify Issue records state correctly
        refreshed = db.session.get(Issue, new_issue.id)
        self.assertEqual(refreshed.assigned_to, self.dev.id)
        self.assertEqual(refreshed.status, IssueStatus.IN_PROGRESS)
        self.assertEqual(refreshed.github_commits.count(), 1)

    # =========================================================================
    # DAY 2: PERFORMANCE TESTING & DATABASE OPTIMIZATION
    # =========================================================================

    def test_03_performance_dashboard_view(self):
        """Day 2: GET /performance renders Performance Testing Dashboard with KPI metrics"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/performance")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Performance Testing Dashboard", res.data)
        self.assertIn(b"Avg Response Time", res.data)
        self.assertIn(b"185 ms", res.data)
        self.assertIn(b"Database Query Time", res.data)
        self.assertIn(b"95 ms", res.data)
        self.assertIn(b"System Uptime", res.data)
        self.assertIn(b"99.9%", res.data)

    def test_04_performance_live_benchmark_api(self):
        """Day 2: POST /api/performance/test runs live DB and API query latency benchmarks"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.post("/api/performance/test", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("avg_response_time_ms", data)
        self.assertIn("db_query_time_ms", data)
        self.assertGreaterEqual(len(data["benchmarks"]), 3)
        # Ensure measured API latencies are under 300ms
        for b in data["benchmarks"]:
            self.assertLess(b["response_time_ms"], 300.0)

    def test_05_performance_metrics_json_endpoint(self):
        """Day 2: GET /api/performance/metrics returns JSON performance indicators"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/api/performance/metrics")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["avg_response_time"], 185)
        self.assertEqual(data["db_query_time"], 95)
        self.assertEqual(data["status"], "Optimal")

    # =========================================================================
    # DAY 3: SECURITY TESTING & RBAC VALIDATION
    # =========================================================================

    def test_06_security_dashboard_view(self):
        """Day 3: GET /security renders Security Testing Dashboard with 100% security score"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/security")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Security Testing Dashboard", res.data)
        self.assertIn(b"Security Score", res.data)
        self.assertIn(b"100%", res.data)
        self.assertIn(b"Threats Detected", res.data)
        self.assertIn(b"SQL Injection Prevention", res.data)
        self.assertIn(b"XSS Protection", res.data)
        self.assertIn(b"Role-Based Access Control", res.data)

    def test_07_live_security_scan_api(self):
        """Day 3: POST /api/security/scan validates SQL injection, XSS escaping and JWT security"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.post("/api/security/scan", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["security_score"], 100)
        self.assertEqual(data["threats_detected"], 0)
        self.assertEqual(data["checks_passed"], 4)

    def test_08_rbac_authorization_matrix(self):
        """Day 3: Test RBAC authorization: Developer cannot access restricted admin endpoints"""
        # Dev logs in
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.dev.id

        # Developer attempting to access admin-only /users returns redirect/forbidden
        res = self.client.get("/users")
        self.assertIn(res.status_code, [302, 403])

    # =========================================================================
    # DAY 4: USABILITY TESTING & BUG FIXING
    # =========================================================================

    def test_09_usability_dashboard_view(self):
        """Day 4: GET /usability renders Usability Testing Dashboard with satisfaction metrics"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/usability")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Usability Testing Dashboard", res.data)
        self.assertIn(b"User Satisfaction", res.data)
        self.assertIn(b"92%", res.data)
        self.assertIn(b"Avg Task Time", res.data)
        self.assertIn(b"1.8 min", res.data)
        self.assertIn(b"Issues Fixed in Usability Testing", res.data)
        self.assertIn(b"Archana S", res.data)

    def test_10_usability_feedback_submission(self):
        """Day 4: POST /api/usability/feedback records user review and sentiment"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.post("/api/usability/feedback", headers=self.headers, json={
            "user_name": "Test Reviewer",
            "user_role": "QA Engineer",
            "rating": 5,
            "comment": "Navigation is intuitive and dashboard charts load instantly."
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["feedback"]["sentiment"], "Positive")

    # =========================================================================
    # DAY 5: ADVANCED REPORTING & DOCUMENTATION
    # =========================================================================

    def test_11_advanced_reports_dashboard(self):
        """Day 5: GET /reports renders Advanced Reporting Dashboard with quality metrics"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/reports")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Advanced Reporting Dashboard", res.data)
        self.assertIn(b"Total Issues", res.data)
        self.assertIn(b"Bug Fix Rate", res.data)
        self.assertIn(b"Issue Trends", res.data)
        self.assertIn(b"Quality Metrics", res.data)
        self.assertIn(b"Monthly Reports", res.data)

    def test_12_monthly_report_download(self):
        """Day 5: GET /reports/download/expense generates downloadable report export"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/reports/download/expense")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "text/csv")
        self.assertIn(b"Monthly Expense Report", res.data)

    def test_13_documentation_interactive_view(self):
        """Day 5: GET /documentation renders 10-step workflow guide and API reference"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/documentation")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Technical Documentation", res.data)
        self.assertIn(b"API Reference", res.data)
        self.assertIn(b"Step-by-Step Workflow Explanation", res.data)
        self.assertIn(b"User Authentication", res.data)
        self.assertIn(b"Issue Reporting", res.data)
        self.assertIn(b"QA Testing", res.data)
        self.assertIn(b"Interactive REST API Specification", res.data)

    # =========================================================================
    # DAY 6: FINAL DEPLOYMENT & GRAND PROJECT DEMONSTRATION
    # =========================================================================

    def test_14_final_demo_dashboard(self):
        """Day 6: GET /final-demo renders Milestone 4 grand completion view with trophy"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/final-demo")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Welcome back", res.data)
        self.assertIn(b"Milestone 4 Completed Successfully!", res.data)
        self.assertIn(b"Testing, Optimization", res.data)
        self.assertIn(b"Finalization", res.data)
        self.assertIn(b"482", res.data)
        self.assertIn(b"448", res.data)

    def test_15_production_config_validation(self):
        """Day 6: Validate production_config.py settings for deployment"""
        from production_config import ProductionConfig
        self.assertFalse(ProductionConfig.DEBUG)
        self.assertFalse(ProductionConfig.TESTING)
        self.assertTrue(ProductionConfig.SESSION_COOKIE_HTTPONLY)
        self.assertEqual(ProductionConfig.SESSION_COOKIE_SAMESITE, "Lax")
        self.assertIn("sqlite", ProductionConfig.SQLALCHEMY_DATABASE_URI.lower())

    def test_16_grand_end_to_end_journey_across_all_milestones(self):
        """Full Verification: Seamless journey across Milestones 1, 2, 3, and 4"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        # 1. Milestone 1: Authentication & User Login
        user = User.query.filter_by(email="pavithra@bugflow.com").first()
        self.assertIsNotNone(user)
        self.assertTrue(user.check_password("admin123"))

        # 2. Milestone 2: Classification, Sprint & Comments
        sprint = Sprint.query.filter_by(status=SprintStatus.ACTIVE).first()
        self.assertIsNotNone(sprint)

        # 3. Milestone 3: REST API & Response Latency
        t0 = time.time()
        api_res = self.client.get("/api/issues")
        latency = (time.time() - t0) * 1000
        self.assertEqual(api_res.status_code, 200)
        self.assertLess(latency, 300.0)

        # 4. Milestone 4: Performance, Security & Usability Checks
        perf_res = self.client.post("/api/performance/test", headers=self.headers)
        self.assertEqual(perf_res.status_code, 200)

        sec_res = self.client.post("/api/security/scan", headers=self.headers)
        self.assertEqual(sec_res.status_code, 200)
        self.assertEqual(sec_res.get_json()["security_score"], 100)
