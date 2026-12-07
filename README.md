# BugFlow – Software Issue Tracking & Resolution Platform

> **Milestone 1 & Milestone 2: Foundation, Workflow Automation & Collaboration (Python Implementation)**

BugFlow is a centralized, agile-driven defect tracking and resolution platform built with **Python, Flask, SQLAlchemy, and modern HTML/CSS/JavaScript**. It transforms software defect lifecycle management into a transparent, data-driven, and collaborative workflow.

---

## 🎯 Milestones Deliverables Overview

### Milestone 1: Issue Tracking Foundation
- **Day 1: Project Setup & Database**: Dual-database support (PostgreSQL via `DATABASE_URL` / embedded SQLite), relational schema (`users`, `projects`, `issues`, `workflow_states`), database health check UI at `/database-tables`.
- **Day 2: Authentication & RBAC**: Secure user registration, bcrypt password hashing, RFC 7519 standard HS256 JWT tokens, 4 system roles (`Admin`, `Project Manager`, `Developer`, `Tester`).
- **Day 3: Issue Management**: Full CRUD operations, sequential issue codes (`BUG-001`, `FEAT-001`, `TASK-001`), developer assignment, activity comments.
- **Day 4: Dashboard & UI**: Summary metric counters (Total: 25, Open: 12, In Progress: 8, Resolved: 5), SVG donut status chart, search and filter toolbar, defect analytics with CSV export.
- **Day 5: Testing & Demonstration**: Initial 20-test test suite verifying authentication, RBAC, CRUD, and reporting.

### Milestone 2: Workflow Automation & Collaboration
- **Day 1: Issue Classification & Prioritization**:
  - Issue Types: `Bug`, `Feature Request`, `Enhancement`, `Technical Debt`.
  - Severity Levels: `Critical`, `High`, `Medium`, `Low`.
  - Priority Rankings: `P1` (Fix immediately), `P2` (Fix soon), `P3` (Fix when possible), `P4` (Low-priority fix).
  - Affected Module (`Login`, `Dashboard`, `Payment`, `Reports`, `UI`, `Backend`, `Search`, etc.) and Environment (`Production`, `Staging`, `Development`, `Testing`).
- **Day 2: Collaboration & Comments**:
  - Team comment discussion thread with author avatar, role badge, and timestamp.
  - Multi-file attachment upload support (screenshots, error logs, PDFs, CSVs up to 5MB) with download handlers.
  - Granular activity history timeline recording creation, reassignments, comments, and file attachments.
- **Day 3: Sprint Planning & Backlog Management**:
  - Sprint creation with sprint name, goal, start/end dates.
  - Product backlog view displaying unassigned issues awaiting sprint assignment.
  - Interactive Kanban Sprint Board organized into **To Do**, **In Progress / Testing**, and **Done** columns with 1-click status advancement.
- **Day 4: Workflow Automation & Lifecycle State Validation**:
  - Validates and enforces sequential issue transitions:
    $$\text{Open} \longrightarrow \text{In Progress} \longrightarrow \text{Testing} \longrightarrow \text{Resolved} \longrightarrow \text{Closed}$$
  - Enforces rejection of invalid state jumps (e.g. `Open` directly to `Closed` or `Testing` without development fix).
  - Automatically records state changes in `ActivityHistory` with user and timestamp.
- **Day 5: Full Integration & Demonstration**:
  - Complete seamless connection between Milestone 1 foundation and Milestone 2 workflows.
  - 29 automated test cases covering regression, security, workflows, sprints, and API endpoints.

---

## 🏗️ Architecture & Project Structure

```
bugflow/
├── app/
│   ├── __init__.py           # Flask app factory, upload setup, blueprint registry
│   ├── config.py             # Config (Database URI, JWT secret, Upload folder & size)
│   ├── models/
│   │   ├── __init__.py       # Database models export
│   │   ├── user.py           # User model with bcrypt password hashing
│   │   ├── project.py        # Project model
│   │   ├── workflow.py       # WorkflowState model
│   │   ├── sprint.py         # Sprint model (Planning, Active, Completed)
│   │   ├── attachment.py     # IssueAttachment model (File storage, size, type)
│   │   ├── activity.py       # ActivityHistory model (Action type, old/new value, timestamp)
│   │   └── issue.py          # Issue & IssueComment with Classification, Module & P1-P4 Priority
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── jwt_auth.py       # HS256 JWT generation, decoding & @role_required guards
│   │   ├── workflow.py       # State machine validation & audit activity logging
│   │   └── seed.py           # Connected Milestone 1 & 2 pre-seeded dataset
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth_routes.py    # Login, registration, 1-click demo logins & JWT auth API
│   │   ├── dashboard_routes.py# Role-aware dashboards, reports, and database tables viewer
│   │   ├── issue_routes.py   # Issue CRUD, classification, reassignments & comments
│   │   ├── sprint_routes.py  # Sprint management, backlog view & Kanban board operations
│   │   ├── attachment_routes.py# File upload, download & deletion handlers
│   │   ├── project_routes.py # Project management routes
│   │   ├── user_routes.py    # Admin user management routes
│   │   └── api_routes.py     # Complete REST API (Postman ready)
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css     # Responsive design system matching all Milestone 1 & 2 mockups
│   │   └── js/
│   │       └── app.js        # Tab switcher, dynamic modals, status helpers & filters
│   └── templates/
│       ├── base.html         # Sidebar, topbar, alert flashes, dynamic modals
│       ├── auth/             # Login, Login Success (JWT display), Register
│       ├── dashboard/        # Admin, PM, Developer, Tester, Reports
│       ├── database/         # UI database tables viewer
│       ├── issues/           # Issue list, Create (with P1-P4 & Module), Edit, Detail view
│       ├── sprints/          # Sprints list, Sprint Board (Kanban), Backlog
│       ├── projects/         # Projects management
│       └── users/            # Team management
├── tests/
│   ├── __init__.py
│   ├── test_auth.py          # Authentication, JWT, and RBAC tests
│   ├── test_issues.py        # Issue CRUD and legacy tests
│   ├── test_dashboard.py     # Dashboard counters, analytics, reports & CSV export
│   └── test_milestone2.py    # Milestone 2 Classification, Attachments, Sprints, Lifecycle validation
├── uploads/                  # Uploaded screenshots and log files
├── app.py                    # Server runner
├── run_tests.py              # Automated 29-test verification suite
├── seed_data.py              # CLI database seeder
└── requirements.txt          # Python dependencies
```

---

## 🗄️ Relational Database Schema (Milestone 1 + Milestone 2)

```
       ┌──────────────────┐
       │     PROJECTS     │
       └────────┬─────────┘
                │ 1
                │
                │ *
       ┌────────▼─────────┐             ┌──────────────────┐
       │      ISSUES      │◄────────────┤     SPRINTS      │
       └────────┬─────────┘ *         1 └──────────────────┘
                │
    ┌───────────┼───────────┬──────────────┐
    │ *         │ *         │ *            │ *
┌───▼───┐   ┌───▼───┐   ┌───▼───┐     ┌────▼──────────┐
│USERS  │   │COMMENTS│  │ATTACH-│     │ACTIVITY_      │
│       │   │       │   │MENTS  │     │HISTORY        │
└───────┘   └───────┘   └───────┘     └───────────────┘
```

### Table Details:
1. **`issues`**:
   - `id`, `issue_code` (`BUG-101`, `BUG-001`, `ENH-103`, `FR-106`, `TD-104`)
   - `title`, `description`, `reproduction_steps`
   - `issue_type` (`Bug`, `Feature Request`, `Enhancement`, `Technical Debt`)
   - `severity` (`Critical`, `High`, `Medium`, `Low`)
   - `priority` (`P1`, `P2`, `P3`, `P4`)
   - `status` (`Open`, `In Progress`, `Testing`, `Resolved`, `Closed`)
   - `affected_module` (`Login`, `Dashboard`, `Payment`, `Reports`, `UI`, `Backend`, `Search`, etc.)
   - `environment` (`Production`, `Staging`, `Development`, `Testing`)
   - `project_id`, `assigned_to`, `created_by`, `sprint_id`, `created_date`, `updated_date`
2. **`sprints`**:
   - `id`, `name`, `goal`, `start_date`, `end_date`, `status` (`Planning`, `Active`, `Completed`), `project_id`
3. **`issue_attachments`**:
   - `id`, `issue_id`, `user_id`, `filename`, `stored_filename`, `file_size`, `file_type`, `description`, `created_date`
4. **`issue_comments`**:
   - `id`, `issue_id`, `user_id`, `comment_text`, `created_date`
5. **`activity_history`**:
   - `id`, `issue_id`, `user_id`, `action_type`, `description`, `old_value`, `new_value`, `created_date`
6. **`users`** & **`workflow_states`**:
   - Role-based user accounts and workflow stage definitions.

---

## 🚦 Issue Lifecycle & Transition Rules (Day 4 Validation)

BugFlow implements a state machine that enforces permitted status transitions:

```
┌──────┐      ┌─────────────┐      ┌─────────┐      ┌──────────┐      ┌────────┐
│ Open │ ───► │ In Progress │ ───► │ Testing │ ───► │ Resolved │ ───► │ Closed │
└──────┘      └─────────────┘      └─────────┘      └──────────┘      └────────┘
   ▲                 │                  │                │                 │
   │                 └──────────────────┘                │                 │
   │                 (Code changes needed)               │                 │
   │                                                     │                 │
   └────────────────────── (Reopened) ───────────────────┴─────────────────┘
```

- **Permitted Transitions**:
  - `Open` $\rightarrow$ `In Progress`
  - `In Progress` $\rightarrow$ `Testing`, or back to `Open`
  - `Testing` $\rightarrow$ `Resolved`, or back to `In Progress` (if testing fails)
  - `Resolved` $\rightarrow$ `Closed`, or back to `In Progress`
  - `Closed` $\rightarrow$ `Open` (Reopen defect)
- **Blocked / Invalid Transitions**:
  - `Open` $\rightarrow$ `Closed` (Rejected with alert: *Cannot close an issue directly from Open*).
  - `Open` $\rightarrow$ `Testing` (Rejected: *Issue must be In Progress before testing*).
  - `Testing` $\rightarrow$ `Closed` (Rejected: *Must be marked Resolved and verified first*).

---

## 🏃 Sprint Board & Backlog Workflow (Day 3)

1. **Backlog (`/backlog`)**: Lists unassigned issues. Allows selecting any issue and assigning it directly to an active sprint.
2. **Sprint Board (`/sprints/<id>/board`)**: Displays sprint progress organized into:
   - **Backlog Drawer**: Quick list of backlog issues to add with 1 click.
   - **To Do**: Issues ready for development.
   - **In Progress / Testing**: Active coding and QA verification.
   - **Done**: Verified and closed sprint deliverables.

---

## 🚀 How to Run

### 1. Start Web Server
```powershell
python app.py
```
Open **[http://localhost:8080](http://localhost:8080)** in your browser.

### 2. Run Complete Verification Suite (29 Automated Tests)
```powershell
python run_tests.py
```

### 3. Re-seed Demo Data
```powershell
python seed_data.py --reset
```

---

## 👥 Demo Logins & User Personas

| Role | Name | Email | Password | Quick Persona Focus |
|---|---|---|---|---|
| **Admin** | John Doe / Admin User | `john@bugflow.com` | `admin123` | System oversight, full sprint & issue access |
| **Project Manager** | Priya Manager / Arun S | `priya.pm@bugflow.com` | `pm123` | Backlog triage, sprint planning & metrics |
| **Developer** | Raj Developer / Ravi Kumar | `raj@bugflow.com` | `dev123` | Assigned tasks, development fix & technical notes |
| **Tester** | Sarah Tester / Priya Sharma | `sarah@bugflow.com` | `tester123` | Defect reporting, attachments & test verification |

*(You can switch between any demo user with **1 click** using the pills in the bottom left sidebar).*

---

## 🔌 REST API Endpoints (Milestone 2 Additions)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/issues` | Query issues with filters (`search`, `status`, `severity`, `priority`, `module`, `sprint_id`) |
| `POST` | `/api/issues` | Create issue with Type, Severity, P1-P4 Priority, Module, and Environment |
| `GET` | `/api/issues/<id>` | Retrieve issue details, comments, attachments, activity history, and permitted transitions |
| `PATCH` | `/api/issues/<id>/status` | Advance issue status through validated lifecycle (`Open` $\rightarrow$ `In Progress` $\rightarrow$ etc.) |
| `POST` | `/api/issues/<id>/comments` | Post discussion comment with author and timestamp |
| `GET` | `/api/issues/<id>/activities` | Fetch complete audit trail of state changes and events |
| `GET` | `/api/sprints` | List all development sprints with completion percentages |
| `POST` | `/api/sprints` | Create new sprint with start/end dates and goal |
| `GET` | `/api/sprints/<id>` | Get sprint details and assigned issues grouped by column |
| `POST` | `/api/sprints/<id>/issues` | Assign issue from backlog to sprint |
| `GET` | `/api/backlog` | Retrieve all issues currently in backlog |
| `GET` | `/api/dashboard/stats` | Dashboard counters including active sprint progress |

---

## 🧪 Verification & Test Results

```
===========================================================================
   BugFlow - Complete Milestone 1 & Milestone 2 Verification Suite
   Workflow Automation, Collaboration, Sprints & Defect Lifecycle
===========================================================================

test_01_user_model_password_hashing ... ok
test_02_all_four_roles_login ... ok
test_03_invalid_password_rejection ... ok
test_04_jwt_generation_and_decoding ... ok
test_05_api_login_and_jwt_bearer_auth ... ok
test_06_role_based_access_control ... ok
test_01_dashboard_metrics_counts ... ok
test_02_admin_dashboard_render ... ok
test_03_developer_dashboard_render ... ok
test_04_reports_page_and_csv_export ... ok
test_05_database_tables_viewer ... ok
test_06_dashboard_stats_api ... ok
test_01_workflow_states_present ... ok
test_02_create_issue_web_form ... ok
test_03_issue_list_and_search_filter ... ok
test_04_edit_and_update_issue ... ok
test_05_assign_issue_to_developer ... ok
test_06_update_issue_status_workflow ... ok
test_07_delete_issue ... ok
test_08_rest_api_crud ... ok
test_01_day1_classification_and_prioritization ... ok
test_02_day2_comments_author_and_timestamp ... ok
test_03_day2_attachment_upload_and_download ... ok
test_04_day2_activity_history_tracking ... ok
test_05_day3_sprint_creation_and_backlog_assignment ... ok
test_06_day3_sprint_board_move_card ... ok
test_07_day4_valid_workflow_transitions ... ok
test_08_day4_invalid_workflow_transitions_rejected ... ok
test_09_day5_complete_end_to_end_journey ... ok

----------------------------------------------------------------------
Ran 29 tests in 124.865s

OK
===========================================================================
Total Tests Run: 29 in 126.74s
Failures: 0 | Errors: 0

  [SUCCESS] All Milestone 1 & Milestone 2 deliverables verified successfully!
===========================================================================
```
