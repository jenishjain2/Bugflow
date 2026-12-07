import os
from datetime import datetime, timezone, timedelta
from app.models import (
    db, User, Role, Project, WorkflowState, Sprint, SprintStatus,
    Issue, IssueComment, IssueType, IssueSeverity, IssuePriority,
    IssueStatus, IssueModule, IssueEnvironment, IssueAttachment,
    ActivityHistory, ActivityType, GitHubCommit, PipelineRun,
    PerformanceLog, SecurityAuditLog, UsabilityFeedback, MonthlyReportLog
)

def utc_now():
    return datetime.now(timezone.utc)

def seed_database():
    """Seed initial data connecting Milestone 1 and Milestone 2 seamlessly."""
    # 1. Seed Workflow States
    for state_name in WorkflowState.ALL_STATES:
        if not WorkflowState.query.filter_by(state_name=state_name).first():
            state = WorkflowState(state_name=state_name)
            db.session.add(state)
    db.session.commit()

    # 2. Seed Users (Milestone 1 + Milestone 2 roles)
    sample_users = [
        {"name": "Pavithra V", "email": "pavithra@bugflow.com", "role": Role.ADMIN, "pass": "admin123"},
        {"name": "Admin User", "email": "admin@bugflow.com", "role": Role.ADMIN, "pass": "admin123"},
        {"name": "John Doe", "email": "john@bugflow.com", "role": Role.ADMIN, "pass": "admin123"},
        {"name": "Sneha R", "email": "sneha@bugflow.com", "role": Role.ADMIN, "pass": "admin123"},
        {"name": "Arun S", "email": "arun@bugflow.com", "role": Role.PROJECT_MANAGER, "pass": "pm123"},
        {"name": "Priya Manager", "email": "priya.pm@bugflow.com", "role": Role.PROJECT_MANAGER, "pass": "pm123"},
        {"name": "Ravi Kumar", "email": "ravi@bugflow.com", "role": Role.DEVELOPER, "pass": "dev123"},
        {"name": "Raj Developer", "email": "raj@bugflow.com", "role": Role.DEVELOPER, "pass": "dev123"},
        {"name": "Karthik P", "email": "karthik@bugflow.com", "role": Role.DEVELOPER, "pass": "dev123"},
        {"name": "Priya Sharma", "email": "priya@bugflow.com", "role": Role.TESTER, "pass": "tester123"},
        {"name": "Sarah Tester", "email": "sarah@bugflow.com", "role": Role.TESTER, "pass": "tester123"},
    ]

    users_map = {}
    for u in sample_users:
        existing = User.query.filter_by(email=u["email"]).first()
        if not existing:
            user = User(name=u["name"], email=u["email"], role=u["role"])
            user.set_password(u["pass"])
            db.session.add(user)
            db.session.flush()
            users_map[u["email"]] = user
        else:
            users_map[u["email"]] = existing
    db.session.commit()

    # 3. Seed Projects
    sample_projects = [
        {"name": "Smart Finance Insights", "description": "Financial analytics, payments and reporting dashboard platform."},
        {"name": "Online Shopping", "description": "E-commerce web application with payments, orders, and inventory."},
        {"name": "Hospital Management", "description": "Patient care and hospital records management system."},
    ]

    projects_map = {}
    for p in sample_projects:
        existing = Project.query.filter_by(name=p["name"]).first()
        if not existing:
            proj = Project(name=p["name"], description=p["description"])
            db.session.add(proj)
            db.session.flush()
            projects_map[p["name"]] = proj
        else:
            projects_map[p["name"]] = existing
    db.session.commit()

    # 4. Seed Sprints (Milestone 2 Day 3)
    p_online = projects_map["Online Shopping"].id
    p_hosp = projects_map["Hospital Management"].id

    sprint_1 = Sprint.query.filter_by(name="Sprint 1").first()
    now = utc_now()

    if not sprint_1:
        sprint_1 = Sprint(
            name="Sprint 1",
            goal="Focus on fixing critical bugs and improving core features.",
            start_date=now - timedelta(days=4),
            end_date=now + timedelta(days=3),
            status=SprintStatus.ACTIVE,
            project_id=p_online
        )
        db.session.add(sprint_1)
        db.session.flush()
    db.session.commit()

    # 5. Seed Issues (Exact 25 Issues: 12 Open, 8 In Progress, 5 Resolved)
    if Issue.query.count() == 0:
        u_admin = users_map["admin@bugflow.com"].id
        u_john = users_map["john@bugflow.com"].id
        u_raj = users_map["raj@bugflow.com"].id
        u_ravi = users_map["ravi@bugflow.com"].id
        u_sarah = users_map["sarah@bugflow.com"].id
        u_priya_m = users_map["priya.pm@bugflow.com"].id
        u_arun = users_map["arun@bugflow.com"].id
        u_priya_s = users_map["priya@bugflow.com"].id
        u_sneha = users_map["sneha@bugflow.com"].id
        u_karthik = users_map["karthik@bugflow.com"].id

        seed_issues = [
            # --- 12 OPEN ISSUES ---
            # 1. BUG-001 (M1 & M2)
            {
                "code": "BUG-001",
                "title": "Login button not working",
                "desc": "The payment button or login button on the checkout page is not responding when clicked.",
                "steps": "1. Go to checkout/login\n2. Click button\n3. No response",
                "type": IssueType.BUG, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.OPEN, "module": IssueModule.LOGIN, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_priya_s, "creator": u_priya_s, "sprint": None, "days": 3
            },
            # 2. BUG-005 (M1 & M2)
            {
                "code": "BUG-005",
                "title": "UI alignment issue",
                "desc": "Footer links are overlapping on smaller mobile screen widths.",
                "steps": "Switch to responsive mobile width < 600px and inspect footer.",
                "type": IssueType.BUG, "sev": IssueSeverity.LOW, "prio": "P4",
                "status": IssueStatus.OPEN, "module": IssueModule.UI, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_arun, "creator": u_priya_s, "sprint": None, "days": 2
            },
            # 3. FEAT-001 / FR-103 (M1 & M2)
            {
                "code": "FEAT-001",
                "title": "Add dark mode",
                "desc": "Implement system-wide dark mode toggle for dashboard.",
                "steps": "Click theme toggle in navigation bar.",
                "type": IssueType.FEATURE_REQUEST, "sev": IssueSeverity.MEDIUM, "prio": "P2",
                "status": IssueStatus.OPEN, "module": IssueModule.UI, "env": IssueEnvironment.PRODUCTION,
                "proj": p_hosp, "assign": u_sneha, "creator": u_arun, "sprint": None, "days": 3
            },
            # 4. BUG-105 (M2 Sprint 1 To-Do)
            {
                "code": "BUG-105",
                "title": "Payment gateway error",
                "desc": "Credit card webhook fails on timeout causing order status to remain pending.",
                "steps": "1. Add item to cart\n2. Select Stripe test card\n3. Gateway times out",
                "type": IssueType.BUG, "sev": IssueSeverity.CRITICAL, "prio": "P1",
                "status": IssueStatus.OPEN, "module": IssueModule.PAYMENT, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_raj, "creator": u_sarah, "sprint": sprint_1.id, "days": 2
            },
            # 5. ENH-103 (M2 Sprint 1 To-Do)
            {
                "code": "ENH-103",
                "title": "Improve dashboard performance",
                "desc": "Dashboard query response time exceeds 2.5s due to unindexed foreign keys.",
                "steps": "Inspect network waterfall on loading dashboard.",
                "type": IssueType.ENHANCEMENT, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.OPEN, "module": IssueModule.DASHBOARD, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_john, "creator": u_john, "sprint": sprint_1.id, "days": 3
            },
            # 6. ENH-104 (M2 Backlog)
            {
                "code": "ENH-104",
                "title": "Improve search functionality",
                "desc": "Add fuzzy matching and debounce input handling in search bar.",
                "steps": "Search items with minor typos.",
                "type": IssueType.ENHANCEMENT, "sev": IssueSeverity.MEDIUM, "prio": "P2",
                "status": IssueStatus.OPEN, "module": IssueModule.SEARCH, "env": IssueEnvironment.STAGING,
                "proj": p_online, "assign": u_sarah, "creator": u_john, "sprint": None, "days": 2
            },
            # 7. TD-105 (M2 Backlog)
            {
                "code": "TD-105",
                "title": "Remove unused code",
                "desc": "Purge abandoned prototype modules from payment gateway refactor.",
                "steps": "Review dead branches.",
                "type": IssueType.TECHNICAL_DEBT, "sev": IssueSeverity.LOW, "prio": "P4",
                "status": IssueStatus.OPEN, "module": IssueModule.BACKEND, "env": IssueEnvironment.DEVELOPMENT,
                "proj": p_online, "assign": u_raj, "creator": u_john, "sprint": None, "days": 3
            },
            # 8. FR-106 (M2 Backlog)
            {
                "code": "FR-106",
                "title": "Add export report",
                "desc": "Export issue summary and defect density reports to CSV and PDF formats.",
                "steps": "Click export button on reports page.",
                "type": IssueType.FEATURE_REQUEST, "sev": IssueSeverity.MEDIUM, "prio": "P2",
                "status": IssueStatus.OPEN, "module": IssueModule.REPORTS, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_sarah, "creator": u_priya_m, "sprint": None, "days": 3
            },
            # 9. BUG-006 (M1)
            {
                "code": "BUG-006",
                "title": "Login error on timeout",
                "desc": "Session timeout returns 500 error instead of redirecting to login page.",
                "steps": "Wait for session expiration and click any link.",
                "type": IssueType.BUG, "sev": IssueSeverity.MEDIUM, "prio": "P2",
                "status": IssueStatus.OPEN, "module": IssueModule.LOGIN, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_ravi, "creator": u_priya_s, "sprint": None, "days": 4
            },
            # 10. BUG-007 (M1)
            {
                "code": "BUG-007",
                "title": "Password reset email not sent",
                "desc": "SMTP connection times out during forgot password requests.",
                "steps": "Click forgot password.",
                "type": IssueType.BUG, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.OPEN, "module": IssueModule.LOGIN, "env": IssueEnvironment.PRODUCTION,
                "proj": p_hosp, "assign": u_karthik, "creator": u_priya_s, "sprint": None, "days": 2
            },
            # 11. SUPP-001 (M1)
            {
                "code": "SUPP-001",
                "title": "Update SSL certificate on staging",
                "desc": "Renew staging wildcard SSL certificate before expiration.",
                "steps": "Check SSL validity.",
                "type": IssueType.SUPPORT, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.OPEN, "module": IssueModule.BACKEND, "env": IssueEnvironment.STAGING,
                "proj": p_online, "assign": u_sneha, "creator": u_admin, "sprint": None, "days": 4
            },
            # 12. FEAT-003 (M1)
            {
                "code": "FEAT-003",
                "title": "Two-factor authentication support",
                "desc": "Provide authenticator app TOTP option for staff accounts.",
                "steps": "Enable 2FA in profile settings.",
                "type": IssueType.FEATURE_REQUEST, "sev": IssueSeverity.MEDIUM, "prio": "P2",
                "status": IssueStatus.OPEN, "module": IssueModule.LOGIN, "env": IssueEnvironment.PRODUCTION,
                "proj": p_hosp, "assign": u_karthik, "creator": u_arun, "sprint": None, "days": 5
            },

            # --- 8 IN PROGRESS ISSUES ---
            # 13. BUG-002 (M1 & M2)
            {
                "code": "BUG-002",
                "title": "Payment failure",
                "desc": "Payment is failing while using credit card. Need to check the payment gateway logs.",
                "steps": "1. Enter credit card\n2. Submit\n3. Gateway error",
                "type": IssueType.BUG, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.IN_PROGRESS, "module": IssueModule.PAYMENT, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_arun, "creator": u_priya_s, "sprint": None, "days": 3
            },
            # 14. BUG-101 (M2 Sprint 1 Active)
            {
                "code": "BUG-101",
                "title": "Login page not working",
                "desc": "User is unable to login with valid credentials. The login page shows an error message.",
                "steps": "1. Go to login page\n2. Enter valid credentials (admin@bugflow.com)\n3. Click Login",
                "type": IssueType.BUG, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.IN_PROGRESS, "module": IssueModule.LOGIN, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_raj, "creator": u_sarah, "sprint": sprint_1.id, "days": 4
            },
            # 15. BUG-102 (M2 Sprint 1 Active)
            {
                "code": "BUG-102",
                "title": "Search function not working",
                "desc": "Search query returns empty results when special characters are included in search terms.",
                "steps": "1. Enter 'order #101' in search\n2. Returns 0 results",
                "type": IssueType.BUG, "sev": IssueSeverity.MEDIUM, "prio": "P2",
                "status": IssueStatus.IN_PROGRESS, "module": IssueModule.SEARCH, "env": IssueEnvironment.STAGING,
                "proj": p_online, "assign": u_sarah, "creator": u_sarah, "sprint": sprint_1.id, "days": 3
            },
            # 16. TD-104 (M2 Sprint 1 Active)
            {
                "code": "TD-104",
                "title": "Code cleanup",
                "desc": "Remove deprecated session keys and refactor legacy ORM queries to modern syntax.",
                "steps": "Static code analysis review.",
                "type": IssueType.TECHNICAL_DEBT, "sev": IssueSeverity.LOW, "prio": "P3",
                "status": IssueStatus.IN_PROGRESS, "module": IssueModule.BACKEND, "env": IssueEnvironment.DEVELOPMENT,
                "proj": p_online, "assign": u_priya_m, "creator": u_john, "sprint": sprint_1.id, "days": 5
            },
            # 17. BUG-004 (M1)
            {
                "code": "BUG-004",
                "title": "Application crash on report generation",
                "desc": "Crash occurs when generating 100+ pages patient summary PDF.",
                "steps": "Generate discharge summary for entire ward.",
                "type": IssueType.BUG, "sev": IssueSeverity.CRITICAL, "prio": "P1",
                "status": IssueStatus.IN_PROGRESS, "module": IssueModule.REPORTS, "env": IssueEnvironment.PRODUCTION,
                "proj": p_hosp, "assign": u_karthik, "creator": u_priya_s, "sprint": None, "days": 4
            },
            # 18. BUG-011 (M1)
            {
                "code": "BUG-011",
                "title": "API error 502 in checkout gateway",
                "desc": "Gateway proxy timeout under concurrent load.",
                "steps": "Load test /checkout endpoint.",
                "type": IssueType.BUG, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.IN_PROGRESS, "module": IssueModule.PAYMENT, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_ravi, "creator": u_priya_s, "sprint": None, "days": 2
            },
            # 19. BUG-109 (M2)
            {
                "code": "BUG-109",
                "title": "Notification not working",
                "desc": "Email dispatch fails when SMTP port 587 is blocked by staging firewall.",
                "steps": "Trigger password reset email in staging.",
                "type": IssueType.BUG, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.IN_PROGRESS, "module": IssueModule.BACKEND, "env": IssueEnvironment.STAGING,
                "proj": p_online, "assign": u_raj, "creator": u_sarah, "sprint": None, "days": 1
            },
            # 20. FEAT-005 (M1)
            {
                "code": "FEAT-005",
                "title": "Doctor prescription digital signature",
                "desc": "Integrate cryptographic signing for prescriptions.",
                "steps": "Sign prescription button.",
                "type": IssueType.FEATURE_REQUEST, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.IN_PROGRESS, "module": IssueModule.REPORTS, "env": IssueEnvironment.PRODUCTION,
                "proj": p_hosp, "assign": u_karthik, "creator": u_arun, "sprint": None, "days": 2
            },

            # --- 5 RESOLVED ISSUES ---
            # 21. BUG-003 (M1)
            {
                "code": "BUG-003",
                "title": "Wrong total in dashboard",
                "desc": "Sales tax was added twice on aggregated monthly view.",
                "steps": "Check dashboard monthly billing card.",
                "type": IssueType.BUG, "sev": IssueSeverity.MEDIUM, "prio": "P3",
                "status": IssueStatus.RESOLVED, "module": IssueModule.DASHBOARD, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_ravi, "creator": u_priya_s, "sprint": None, "days": 5
            },
            # 22. BUG-099 (M2 Sprint 1 Done)
            {
                "code": "BUG-099",
                "title": "UI alignment issue",
                "desc": "Footer and navigation icons slightly misaligned on mobile screen sizes below 768px.",
                "steps": "Switch to responsive mobile view.",
                "type": IssueType.BUG, "sev": IssueSeverity.LOW, "prio": "P4",
                "status": IssueStatus.RESOLVED, "module": IssueModule.UI, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_raj, "creator": u_sarah, "sprint": sprint_1.id, "days": 5
            },
            # 23. BUG-107 (M2 Done)
            {
                "code": "BUG-107",
                "title": "UI alignment issue on checkout",
                "desc": "Radio button labels overlap payment summary box on iPad layout.",
                "steps": "Checkout page on tablet view.",
                "type": IssueType.BUG, "sev": IssueSeverity.LOW, "prio": "P4",
                "status": IssueStatus.RESOLVED, "module": IssueModule.UI, "env": IssueEnvironment.STAGING,
                "proj": p_online, "assign": u_john, "creator": u_sarah, "sprint": None, "days": 4
            },
            # 24. FEAT-006 (M1)
            {
                "code": "FEAT-006",
                "title": "CSV export of transaction logs",
                "desc": "Implemented CSV download for finance department.",
                "steps": "Click export CSV.",
                "type": IssueType.FEATURE_REQUEST, "sev": IssueSeverity.MEDIUM, "prio": "P2",
                "status": IssueStatus.RESOLVED, "module": IssueModule.REPORTS, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_arun, "creator": u_admin, "sprint": None, "days": 7
            },
            # 25. BUG-016 (M1)
            {
                "code": "BUG-016",
                "title": "Data sync error in inventory cache",
                "desc": "Redis cache TTL was infinite causing stale stock levels.",
                "steps": "Order inventory cache refresh.",
                "type": IssueType.BUG, "sev": IssueSeverity.HIGH, "prio": "P1",
                "status": IssueStatus.RESOLVED, "module": IssueModule.BACKEND, "env": IssueEnvironment.PRODUCTION,
                "proj": p_online, "assign": u_ravi, "creator": u_priya_s, "sprint": None, "days": 3
            }
        ]

        issues_map = {}
        for item in seed_issues:
            c_date = now - timedelta(days=item["days"])
            u_date = now - timedelta(days=max(0, item["days"] - 1))
            issue = Issue(
                issue_code=item["code"],
                title=item["title"],
                description=item["desc"],
                reproduction_steps=item["steps"],
                issue_type=item["type"],
                severity=item["sev"],
                priority=item["prio"],
                status=item["status"],
                affected_module=item["module"],
                environment=item["env"],
                project_id=item["proj"],
                assigned_to=item["assign"],
                created_by=item["creator"],
                sprint_id=item["sprint"],
                created_date=c_date,
                updated_date=u_date
            )
            db.session.add(issue)
            db.session.flush()
            issues_map[item["code"]] = issue

            # Initial activity log
            act_create = ActivityHistory(
                issue_id=issue.id,
                user_id=item["creator"],
                action_type=ActivityType.CREATED,
                description=f"Issue created by {issue.reporter.name if issue.reporter else 'System'}",
                created_date=c_date
            )
            db.session.add(act_create)

            if item["assign"]:
                act_assign = ActivityHistory(
                    issue_id=issue.id,
                    user_id=u_priya_m,
                    action_type=ActivityType.ASSIGNED,
                    description=f"Assigned to {issue.assignee.name if issue.assignee else 'Developer'}",
                    new_value=issue.assignee.name if issue.assignee else str(item['assign']),
                    created_date=c_date + timedelta(minutes=10)
                )
                db.session.add(act_assign)

        db.session.commit()

        # Seed comments for BUG-002 (M1)
        b2 = issues_map.get("BUG-002")
        if b2:
            c2 = IssueComment(
                issue_id=b2.id,
                user_id=u_arun,
                comment_text="Working on the fix. Need to check the payment gateway logs.",
                created_date=now - timedelta(days=2)
            )
            db.session.add(c2)

        # Seed Comments & Attachments for BUG-101 / BUG-001 (Day 2 Mockup)
        bug_target = issues_map.get("BUG-101") or issues_map.get("BUG-001")
        if bug_target:
            comments_data = [
                (u_sarah, "I am facing this issue while trying to login with valid credentials. Please find the screenshot below.", 120),
                (u_raj, "I have checked the logs. It seems to be a configuration issue. I am working on a fix and will update soon.", 80),
                (u_priya_m, "Please prioritize this issue as it is blocking the production users.", 40),
                (u_john, "I am working on this issue and coordinating with staging devops.", 20),
            ]
            for uid, text, mins in comments_data:
                c = IssueComment(
                    issue_id=bug_target.id,
                    user_id=uid,
                    comment_text=text,
                    created_date=now - timedelta(minutes=mins)
                )
                db.session.add(c)
                act = ActivityHistory(
                    issue_id=bug_target.id,
                    user_id=uid,
                    action_type=ActivityType.COMMENT_ADDED,
                    description=f"Comment added by {c.author.name if c.author else 'User'}",
                    created_date=now - timedelta(minutes=mins)
                )
                db.session.add(act)

            # Sample files on disk
            upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
            os.makedirs(upload_dir, exist_ok=True)

            img_path = os.path.join(upload_dir, "sample_login_error.png")
            if not os.path.exists(img_path):
                with open(img_path, "wb") as f:
                    f.write(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82")

            log_path = os.path.join(upload_dir, "sample_error_log.txt")
            if not os.path.exists(log_path):
                with open(log_path, "w", encoding="utf-8") as f:
                    f.write("[2025-04-26 10:15:22 ERROR] AuthModule: Invalid token signature for user admin@bugflow.com\n[2025-04-26 10:15:23 WARN] Session timeout triggered prematurely.")

            # Attachments
            att1 = IssueAttachment(
                issue_id=bug_target.id,
                user_id=u_sarah,
                filename="login_error.png",
                stored_filename="sample_login_error.png",
                file_size="245 KB",
                file_type="image/png",
                description="Error screenshot",
                created_date=now - timedelta(minutes=115)
            )
            att2 = IssueAttachment(
                issue_id=bug_target.id,
                user_id=u_raj,
                filename="error_log.txt",
                stored_filename="sample_error_log.txt",
                file_size="12 KB",
                file_type="text/plain",
                description="Application log",
                created_date=now - timedelta(minutes=75)
            )
            db.session.add(att1)
            db.session.add(att2)

            act_att = ActivityHistory(
                issue_id=bug_target.id,
                user_id=u_sarah,
                action_type=ActivityType.ATTACHMENT_ADDED,
                description="Attachment added by Sarah Tester: login_error.png (245 KB)",
                created_date=now - timedelta(minutes=115)
            )
            db.session.add(act_att)

            act_status = ActivityHistory(
                issue_id=bug_target.id,
                user_id=u_sarah,
                action_type=ActivityType.STATUS_CHANGED,
                description="Status changed from Open to In Progress",
                old_value="Open",
                new_value="In Progress",
                created_date=now - timedelta(minutes=100)
            )
            db.session.add(act_status)

        # 6. Seed Milestone 3: GitHub Commits & CI/CD Pipeline Runs
        if GitHubCommit.query.count() == 0:
            bug101 = Issue.query.filter_by(issue_code="BUG-101").first() or Issue.query.first()
            bug105 = Issue.query.filter_by(issue_code="BUG-105").first() or Issue.query.first()
            
            commit1 = GitHubCommit(
                issue_id=bug101.id if bug101 else None,
                commit_id="a1f3e9d",
                message="Fixed login validation error",
                author="Ravi",
                author_email="ravi@bugflow.com",
                repository="BugFlow",
                branch="main",
                files_changed="+2 / -1",
                committed_at=now - timedelta(minutes=45)
            )
            commit2 = GitHubCommit(
                issue_id=bug105.id if bug105 else None,
                commit_id="f8b2c4e",
                message="Add unit tests for payment webhook (BUG-105)",
                author="Raj Developer",
                author_email="raj@bugflow.com",
                repository="BugFlow",
                branch="main",
                files_changed="+14 / -2",
                committed_at=now - timedelta(hours=3)
            )
            db.session.add(commit1)
            db.session.add(commit2)

            if bug101:
                act_push = ActivityHistory(
                    issue_id=bug101.id,
                    user_id=bug101.assigned_to or 1,
                    action_type=ActivityType.GITHUB_COMMIT,
                    description="Code pushed to GitHub: Commit a1f3e9d - 'Fixed login validation error'",
                    new_value="a1f3e9d",
                    created_date=now - timedelta(minutes=40)
                )
                db.session.add(act_push)

        if PipelineRun.query.count() == 0:
            bug101 = Issue.query.filter_by(issue_code="BUG-101").first() or Issue.query.first()
            run1 = PipelineRun(
                run_number="#2457",
                workflow_name="BugFlow CI/CD Pipeline",
                branch="main",
                commit_id="a1f3e9d",
                commit_message="Fixed login validation error",
                status="Success",
                duration="2m 32s",
                tests_total=5,
                tests_passed=5,
                tests_failed=0,
                triggered_at=now - timedelta(minutes=25),
                completed_at=now - timedelta(minutes=23),
                related_issue_id=bug101.id if bug101 else None,
                issue_status_updated_to="In Progress"
            )
            run2 = PipelineRun(
                run_number="#2456",
                workflow_name="BugFlow CI/CD Pipeline",
                branch="main",
                commit_id="f8b2c4e",
                commit_message="Add unit tests for payment webhook",
                status="Success",
                duration="1m 58s",
                tests_total=5,
                tests_passed=5,
                tests_failed=0,
                triggered_at=now - timedelta(hours=2, minutes=40),
                completed_at=now - timedelta(hours=2, minutes=38)
            )
            db.session.add(run1)
            db.session.add(run2)

        # 9. Seed Milestone 4 Testing, Performance & Security data
        if PerformanceLog.query.count() == 0:
            db.session.add(PerformanceLog(endpoint="/api/issues", method="GET", response_time_ms=180.0, db_query_time_ms=88.0, status_code=200, status_label="Good"))
            db.session.add(PerformanceLog(endpoint="/api/comments", method="GET", response_time_ms=210.0, db_query_time_ms=95.0, status_code=200, status_label="Good"))
            db.session.add(PerformanceLog(endpoint="/api/sprints", method="GET", response_time_ms=160.0, db_query_time_ms=72.0, status_code=200, status_label="Good"))
            db.session.add(PerformanceLog(endpoint="/api/analytics/summary", method="GET", response_time_ms=195.0, db_query_time_ms=90.0, status_code=200, status_label="Good"))

        if SecurityAuditLog.query.count() == 0:
            db.session.add(SecurityAuditLog(event_type="Login Attempt", details="Failed login from unknown IP", user_email="unknown@external.net", ip_address="192.168.1.105", status="Blocked", timestamp=now - timedelta(hours=8, minutes=28)))
            db.session.add(SecurityAuditLog(event_type="Role Access", details="Developer accessed issue #104", user_email="ravi@bugflow.com", ip_address="127.0.0.1", status="Allowed", timestamp=now - timedelta(hours=9, minutes=45)))
            db.session.add(SecurityAuditLog(event_type="Data Access", details="Viewed reports", user_email="priya.pm@bugflow.com", ip_address="127.0.0.1", status="Allowed", timestamp=now - timedelta(hours=10, minutes=10)))
            db.session.add(SecurityAuditLog(event_type="Configuration", details="Security policy updated", user_email="admin@bugflow.com", ip_address="127.0.0.1", status="Info", timestamp=now - timedelta(hours=11, minutes=40)))

        if UsabilityFeedback.query.count() == 0:
            db.session.add(UsabilityFeedback(user_name="Archana S", user_role="QA Lead", rating=5, comment="Great dashboard! Very easy to use.", sentiment="Positive", created_at=now - timedelta(days=1)))
            db.session.add(UsabilityFeedback(user_name="Vyshnavi K", user_role="Developer", rating=5, comment="Reports are helpful and clear.", sentiment="Positive", created_at=now - timedelta(days=2)))
            db.session.add(UsabilityFeedback(user_name="Manisha Bangi", user_role="Product Owner", rating=4, comment="Can we add more chart options?", sentiment="Neutral", created_at=now - timedelta(days=3)))

        if MonthlyReportLog.query.count() == 0:
            db.session.add(MonthlyReportLog(report_name="Monthly Expense Report", report_type="Expense", generated_on=now - timedelta(days=1), file_format="PDF", status="Ready"))
            db.session.add(MonthlyReportLog(report_name="Budget Utilization Report", report_type="Budget", generated_on=now - timedelta(days=2), file_format="PDF", status="Ready"))
            db.session.add(MonthlyReportLog(report_name="Investment Performance", report_type="Investment", generated_on=now - timedelta(days=3), file_format="PDF", status="Ready"))
            db.session.add(MonthlyReportLog(report_name="Goal Progress Report", report_type="Goal", generated_on=now - timedelta(days=4), file_format="PDF", status="Ready"))

        db.session.commit()
