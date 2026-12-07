import time
import unittest
from app import create_app
from app.models import (
    db, User, Role, Project, Issue, IssueStatus, IssueType, IssueSeverity, IssuePriority,
    GitHubCommit, PipelineRun, ActivityHistory, ActivityType
)
from app.utils.jwt_auth import generate_jwt
from app.config import Config


class TestMilestone3Config(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


class Milestone3TestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestMilestone3Config)
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()

        db.create_all()
        from app.utils.seed import seed_database
        seed_database()

        self.admin = User.query.filter_by(role=Role.ADMIN).first()
        self.dev = User.query.filter_by(role=Role.DEVELOPER).first()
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
    # DAY 1: REST API DEVELOPMENT
    # =========================================================================

    def test_01_api_get_all_issues(self):
        """Day 1 Task 3 & Page 11: GET /api/issues returns 200 OK with metadata and issues list"""
        res = self.client.get("/api/issues")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["message"], "Issues fetched successfully")
        self.assertIn("total_issues", data)
        self.assertIn("open_issues", data)
        self.assertIn("resolved_issues", data)
        self.assertIn("in_progress", data)
        self.assertIn("issues", data)
        self.assertGreaterEqual(data["total_issues"], 1)

    def test_02_api_create_issue(self):
        """Day 1 Task 2: POST /api/issues creates a defect returning 201 Created"""
        project = Project.query.first()
        payload = {
            "title": "API response delay",
            "project_id": project.id,
            "issue_type": "Bug",
            "severity": "High",
            "priority": "P1",
            "affected_module": "Backend",
            "description": "API takes more than 2 seconds to respond."
        }
        res = self.client.post("/api/issues", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertEqual(data["message"], "Issue created successfully")
        self.assertEqual(data["issue"]["title"], "API response delay")
        self.assertEqual(data["issue"]["p_code"], "P1")

    def test_03_api_get_single_issue(self):
        """Day 1 Task 3: GET /api/issues/<id> returns 200 with details and transitions"""
        issue = Issue.query.first()
        res = self.client.get(f"/api/issues/{issue.id}", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["id"], issue.id)
        self.assertEqual(data["issue_code"], issue.issue_code)
        self.assertIn("allowed_transitions", data)

    def test_04_api_update_issue(self):
        """Day 1 Task 4: PUT /api/issues/<id> updates issue details returning 200 OK"""
        issue = Issue.query.first()
        payload = {
            "title": "API response delay optimized",
            "severity": "Medium"
        }
        res = self.client.put(f"/api/issues/{issue.id}", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["issue"]["title"], "API response delay optimized")
        self.assertEqual(data["issue"]["severity"], "Medium")

    def test_05_api_delete_issue(self):
        """Day 1 Task 5: DELETE /api/issues/<id> removes issue returning 200 OK"""
        project = Project.query.first()
        issue = Issue(
            issue_code="BUG-TEMP",
            title="Temporary Bug to Delete",
            project_id=project.id,
            created_by=self.admin.id
        )
        db.session.add(issue)
        db.session.commit()
        temp_id = issue.id

        res = self.client.delete(f"/api/issues/{temp_id}", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(db.session.get(Issue, temp_id))

    # =========================================================================
    # DAY 2: API TESTING & REPORTING OPERATIONS
    # =========================================================================

    def test_06_api_assign_issue(self):
        """Day 2 Task 2: PATCH /api/issues/<id>/assign assigns developer returning 200 OK"""
        issue = Issue.query.first()
        res = self.client.patch(f"/api/issues/{issue.id}/assign", json={
            "assigned_to": self.dev.id
        }, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["issue"]["assigned_to"], self.dev.id)

    def test_07_api_status_update_valid(self):
        """Day 2 Task 3: PATCH /api/issues/<id>/status validates allowed lifecycle transition"""
        issue = Issue.query.filter_by(status=IssueStatus.OPEN).first()
        res = self.client.patch(f"/api/issues/{issue.id}/status", json={
            "status": IssueStatus.IN_PROGRESS,
            "comment": "Developer began investigating root cause."
        }, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["new_status"], IssueStatus.IN_PROGRESS)

    def test_08_api_status_update_invalid(self):
        """Day 2 Task 5: PATCH /api/issues/<id>/status rejects invalid transition with 400 Bad Request"""
        issue = Issue.query.filter_by(status=IssueStatus.OPEN).first()
        res = self.client.patch(f"/api/issues/{issue.id}/status", json={
            "status": IssueStatus.CLOSED
        }, headers=self.headers)
        self.assertEqual(res.status_code, 400)
        data = res.get_json()
        self.assertIn("error", data)

    def test_09_api_project_wise_issues(self):
        """Day 2 Task 4: GET /api/projects/<id>/issues retrieves project-specific issues"""
        project = Project.query.first()
        res = self.client.get(f"/api/projects/{project.id}/issues")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["project_id"], project.id)
        self.assertIn("issues", data)

    def test_10_api_reporting_summary(self):
        """Day 2 Task 5: GET /api/reports/summary returns project reporting data"""
        res = self.client.get("/api/reports/summary")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("project_reports", data)

    def test_11_postman_collection_download(self):
        """Day 2 Postman Export: GET /api/postman/collection.json returns valid Postman v2.1 collection"""
        res = self.client.get("/api/postman/collection.json")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["info"]["name"], "BugFlow REST APIs - Milestone 3")
        self.assertGreaterEqual(len(data["item"]), 5)

    # =========================================================================
    # DAY 3: PROJECT ANALYTICS & SOFTWARE QUALITY MONITORING
    # =========================================================================

    def test_12_project_analytics_calculations(self):
        """Day 3 Task 1-5: GET /api/analytics/summary calculates defect density, resolution rate & trends"""
        res = self.client.get("/api/analytics/summary")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("defect_density", data)
        self.assertIn("avg_resolution_time", data)
        self.assertIn("resolution_rate", data)
        self.assertIn("monthly_trends", data)
        self.assertIn("top_modules", data)
        self.assertIn("insights", data)

    def test_13_project_specific_analytics(self):
        """Day 3 Task 1-5: GET /api/analytics/project/<id> calculates metrics for specific project"""
        project = Project.query.first()
        res = self.client.get(f"/api/analytics/project/{project.id}")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["project_id"], project.id)
        self.assertGreaterEqual(data["total_issues"], 0)

    def test_14_project_analytics_view(self):
        """Day 3 Page 16: GET /analytics web dashboard renders correctly with charts"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/analytics")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Project Analytics", res.data)
        self.assertIn(b"Defect Trend", res.data)
        self.assertIn(b"Issue Status Distribution", res.data)
        self.assertIn(b"Export Report (PDF)", res.data)

    # =========================================================================
    # DAY 4: ADMIN DASHBOARD & DEFECT TREND VISUALIZATION
    # =========================================================================

    def test_15_admin_dashboard_with_analytics(self):
        """Day 4 Page 22: GET /dashboard renders Admin Dashboard with charts & quality metrics"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Admin Dashboard", res.data)
        self.assertIn(b"Project Analytics & Quality Insights", res.data)
        self.assertIn(b"Top Modules by Defects", res.data)
        self.assertIn(b"Recent Activity", res.data)

    def test_16_dashboard_stats_api(self):
        """Day 4: GET /api/dashboard/stats returns consolidated counts"""
        res = self.client.get("/api/dashboard/stats")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("total_issues", data)
        self.assertIn("total_projects", data)
        self.assertIn("total_users", data)

    # =========================================================================
    # DAY 5: GITHUB INTEGRATION
    # =========================================================================

    def test_17_github_dashboard_view(self):
        """Day 5: GET /github renders GitHub Integration dashboard with commits"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/github")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"GitHub Integration", res.data)
        self.assertIn(b"Commit History", res.data)

    def test_18_create_github_commit_api(self):
        """Day 5 Task 3: POST /api/github/commits links commit to issue"""
        issue = Issue.query.first()
        payload = {
            "issue_id": issue.id,
            "commit_id": "a1f3e9d",
            "message": "Fixed login validation error",
            "author": "Ravi",
            "files_changed": "+2 / -1"
        }
        res = self.client.post("/api/github/commits", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertEqual(data["commit"]["commit_id"], "a1f3e9d")
        self.assertEqual(data["commit"]["author"], "Ravi")

    def test_19_github_webhook_commit_linking(self):
        """Day 5 Task 5: POST /api/github/webhook auto-detects BUG-101 and links commit"""
        issue = Issue.query.first()
        webhook_payload = {
            "repository": {"name": "BugFlow"},
            "ref": "refs/heads/main",
            "commits": [
                {
                    "id": "e4f5a6b7c8d9",
                    "message": f"Fixed payment gateway crash ({issue.issue_code})",
                    "author": {"name": "Ravi", "email": "ravi@bugflow.com"},
                    "added": ["app/routes/payment.py"],
                    "removed": []
                }
            ]
        }
        res = self.client.post("/api/github/webhook", json=webhook_payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")

        # Check commit was linked
        linked_commit = GitHubCommit.query.filter_by(issue_id=issue.id).first()
        self.assertIsNotNone(linked_commit)

    def test_20_issue_details_github_tab(self):
        """Day 5 Page 27: GET /issues/<id> renders GitHub Activity tab with commit details"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        issue = Issue.query.first()
        res = self.client.get(f"/issues/{issue.id}")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"GitHub Activity", res.data)
        self.assertIn(b"GitHub Integration", res.data)
        self.assertIn(b"Commit Details", res.data)

    # =========================================================================
    # DAY 6: CI/CD INTEGRATION & FINAL VALIDATION
    # =========================================================================

    def test_21_cicd_dashboard_view(self):
        """Day 6 Page 31: GET /cicd renders automated testing & deployment pipeline view"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/cicd")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"CI/CD Integration", res.data)
        self.assertIn(b"BugFlow CI/CD Pipeline", res.data)
        self.assertIn(b"Workflow Details", res.data)
        self.assertIn(b"Test Results", res.data)

    def test_22_trigger_cicd_run_api(self):
        """Day 6 Task 2-4: POST /api/cicd/runs triggers workflow, logs tests and synchronizes issue status"""
        issue = Issue.query.filter_by(status=IssueStatus.OPEN).first()
        payload = {
            "workflow_name": "BugFlow CI/CD Pipeline",
            "branch": "main",
            "commit_id": "a1f3e9d",
            "issue_id": issue.id
        }
        res = self.client.post("/api/cicd/runs", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertEqual(data["run"]["status"], "Success")
        self.assertEqual(data["run"]["tests_passed"], 5)

        # Verify issue status was synchronized to In Progress
        refreshed = db.session.get(Issue, issue.id)
        self.assertEqual(refreshed.status, IssueStatus.IN_PROGRESS)

    def test_23_cicd_webhook_sync(self):
        """Day 6 Task 4: POST /api/cicd/webhook logs automated testing results"""
        res = self.client.post("/api/cicd/webhook", json={
            "status": "Success",
            "tests_total": 5,
            "tests_passed": 5
        })
        self.assertEqual(res.status_code, 200)

    def test_24_milestone3_summary_view(self):
        """Day 6: GET /milestone3-summary redirects to the unified dashboard"""
        with self.client.session_transaction() as sess:
            sess["user_id"] = self.admin.id

        res = self.client.get("/milestone3-summary", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Admin Dashboard", res.data)

    # =========================================================================
    # EVALUATION CRITERIA & SEAMLESS INTEGRATION (MILESTONE 1 + 2 + 3)
    # =========================================================================

    def test_25_api_response_time_benchmark(self):
        """Milestone 3 Evaluation Criteria: REST APIs respond in < 300ms under load"""
        durations = []
        for _ in range(10):
            t0 = time.time()
            res = self.client.get("/api/issues")
            t1 = time.time()
            self.assertEqual(res.status_code, 200)
            durations.append((t1 - t0) * 1000.0)

        avg_latency = sum(durations) / len(durations)
        self.assertLess(avg_latency, 300.0, f"Average API latency {avg_latency:.2f}ms exceeds 300ms limit")

    def test_26_end_to_end_journey(self):
        """
        Complete Seamless Journey:
        Milestone 1 (Auth, DB, Issue CRUD) ->
        Milestone 2 (Sprints, Classification, Workflow Validation, Comments) ->
        Milestone 3 (REST API, GitHub Commit Link, CI/CD Pipeline Run, Analytics)
        """
        # 1. Milestone 1: Create Issue via API
        project = Project.query.first()
        create_res = self.client.post("/api/issues", json={
            "title": "E2E Milestone Integration Verification",
            "project_id": project.id,
            "issue_type": "Bug",
            "severity": "High",
            "priority": "P1",
            "description": "Verifying M1, M2 and M3 work as one unified system"
        }, headers=self.headers)
        self.assertEqual(create_res.status_code, 201)
        issue_id = create_res.get_json()["issue"]["id"]

        # 2. Milestone 2: Add Comment & Validate Workflow
        comm_res = self.client.post(f"/api/issues/{issue_id}/comments", json={
            "comment_text": "Investigating code in repository."
        }, headers=self.headers)
        self.assertEqual(comm_res.status_code, 201)

        # 3. Milestone 3: Push GitHub Commit
        commit_res = self.client.post("/api/github/commits", json={
            "issue_id": issue_id,
            "commit_id": "c1f9e8a",
            "message": "Fixed E2E Milestone Integration Verification",
            "author": "Ravi",
            "files_changed": "+5 / -1"
        }, headers=self.headers)
        self.assertEqual(commit_res.status_code, 201)

        # 4. Milestone 3: Trigger CI/CD Pipeline
        cicd_res = self.client.post("/api/cicd/runs", json={
            "issue_id": issue_id,
            "commit_id": "c1f9e8a",
            "commit_message": "Automated build and test for E2E verification"
        }, headers=self.headers)
        self.assertEqual(cicd_res.status_code, 201)

        # 5. Advance Workflow to Resolved
        stat_res = self.client.patch(f"/api/issues/{issue_id}/status", json={
            "status": IssueStatus.TESTING,
            "comment": "CI/CD deployed to test environment."
        }, headers=self.headers)
        self.assertEqual(stat_res.status_code, 200)

        stat_res2 = self.client.patch(f"/api/issues/{issue_id}/status", json={
            "status": IssueStatus.RESOLVED,
            "comment": "Verified and passed all tests."
        }, headers=self.headers)
        self.assertEqual(stat_res2.status_code, 200)

        # 6. Verify Analytics Updates
        ana_res = self.client.get("/api/analytics/summary")
        self.assertEqual(ana_res.status_code, 200)
        self.assertGreaterEqual(ana_res.get_json()["resolved_issues"], 1)


if __name__ == "__main__":
    unittest.main()
