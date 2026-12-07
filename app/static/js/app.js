/**
 * BugFlow - Interactive UI & Client-side Controllers
 * Software Issue Tracking & Resolution Platform
 */

document.addEventListener("DOMContentLoaded", function () {
  // 1. Tabs switching
  document.querySelectorAll(".tab-btn").forEach((button) => {
    button.addEventListener("click", () => {
      const container = button.closest(".tabs-container");
      if (!container) return;

      container.querySelectorAll(".tab-btn").forEach((btn) => btn.classList.remove("active"));
      container.querySelectorAll(".tab-pane").forEach((pane) => pane.classList.remove("active"));

      button.classList.add("active");
      const targetId = button.getAttribute("data-tab");
      const targetPane = document.getElementById(targetId);
      if (targetPane) targetPane.classList.add("active");
    });
  });

  // 2. Modal handlers
  window.openModal = function (modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
      modal.classList.add("active");
      const firstInput = modal.querySelector("input:not([type=hidden]), select, textarea");
      if (firstInput) firstInput.focus();
    }
  };

  window.closeModal = function (modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.classList.remove("active");
  };

  // Close modals on clicking outside overlay
  document.querySelectorAll(".modal-overlay").forEach((modal) => {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) {
        modal.classList.remove("active");
      }
    });
  });

  // Close modals on Escape key
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      document.querySelectorAll(".modal-overlay.active").forEach((modal) => {
        modal.classList.remove("active");
      });
      const notifDropdown = document.getElementById("notificationDropdown");
      if (notifDropdown && notifDropdown.style.display === "block") {
        notifDropdown.style.display = "none";
      }
    }

    // Global keyboard shortcut: '/' or Ctrl+K focuses topbar search
    if ((e.key === "/" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") ||
        (e.ctrlKey && e.key.toLowerCase() === "k")) {
      e.preventDefault();
      const globalSearch = document.querySelector(".global-search input");
      if (globalSearch) {
        globalSearch.focus();
        globalSearch.select();
      }
    }
  });

  // 3. Setup Delete Modal Dynamic population
  window.confirmDeleteIssue = function (id, code, title) {
    const form = document.getElementById("deleteIssueForm");
    const label = document.getElementById("deleteIssueLabel");
    if (form) form.action = `/issues/${id}/delete`;
    if (label) label.textContent = `${code} - ${title}`;
    openModal("deleteIssueModal");
  };

  // 4. Setup Assign Modal Dynamic population
  window.openAssignModal = function (id, code, assigneeId) {
    const form = document.getElementById("assignIssueForm");
    const codeSpan = document.getElementById("assignIssueCode");
    const select = document.getElementById("assignUserSelect");
    if (form) form.action = `/issues/${id}/assign`;
    if (codeSpan) codeSpan.textContent = code;
    if (select && assigneeId) select.value = assigneeId;
    openModal("assignIssueModal");
  };

  // 5. Valid Lifecycle Transitions Mapping (Lifecycle Sequence)
  const LIFECYCLE_RULES = {
    "Open": ["In Progress"],
    "In Progress": ["Testing", "Open"],
    "Testing": ["Resolved", "In Progress"],
    "Resolved": ["Closed", "In Progress"],
    "Closed": ["Open"]
  };

  // Setup Status Modal Dynamic population & lifecycle advice
  window.openStatusModal = function (id, code, currentStatus) {
    const form = document.getElementById("statusIssueForm");
    const codeSpan = document.getElementById("statusIssueCode");
    const select = document.getElementById("statusSelect");
    const notice = document.getElementById("statusAllowedNotice");

    if (form) form.action = `/issues/${id}/status`;
    if (codeSpan) codeSpan.textContent = `${code} (Current: ${currentStatus})`;

    if (select) {
      select.value = currentStatus;
      // Store current status on select for live validation
      select.dataset.currentStatus = currentStatus;

      // Update options display with recommended markers
      const allowed = LIFECYCLE_RULES[currentStatus] || [];
      Array.from(select.options).forEach((opt) => {
        const isAllowed = allowed.includes(opt.value);
        const isCurrent = opt.value === currentStatus;
        if (isCurrent) {
          opt.textContent = `${opt.value} (Current)`;
        } else if (isAllowed) {
          opt.textContent = `${opt.value} ✓ (Recommended)`;
        } else {
          opt.textContent = `${opt.value} ⚠`;
        }
      });
    }

    if (notice) {
      const allowed = LIFECYCLE_RULES[currentStatus] || [];
      notice.innerHTML = `
        <i class="fa-solid fa-circle-info" style="color: #2563eb;"></i>
        <div>
          <strong>Current Status: ${currentStatus}</strong><br>
          <span style="font-size: 0.82rem; color: #475569;">
            Valid next step: <strong>${allowed.join(" or ") || "None"}</strong>. Standard lifecycle: Open &rarr; In Progress &rarr; Testing &rarr; Resolved &rarr; Closed.
          </span>
        </div>
      `;
    }

    openModal("statusIssueModal");
  };

  // Live status selection listener
  const statusSelect = document.getElementById("statusSelect");
  if (statusSelect) {
    statusSelect.addEventListener("change", function () {
      const current = this.dataset.currentStatus;
      const target = this.value;
      const notice = document.getElementById("statusAllowedNotice");
      if (!notice || !current) return;

      const allowed = LIFECYCLE_RULES[current] || [];
      if (target === current) {
        notice.style.background = "#f1f5f9";
        notice.style.borderColor = "#cbd5e1";
        notice.style.color = "#475569";
        notice.innerHTML = `<i class="fa-solid fa-info-circle"></i> <span>Status is unchanged (${target}).</span>`;
      } else if (allowed.includes(target)) {
        notice.style.background = "#ecfdf5";
        notice.style.borderColor = "#a7f3d0";
        notice.style.color = "#065f46";
        notice.innerHTML = `<i class="fa-solid fa-check-circle"></i> <span><strong>Valid Transition:</strong> Moving from '${current}' to '${target}'.</span>`;
      } else {
        notice.style.background = "#fef2f2";
        notice.style.borderColor = "#fecaca";
        notice.style.color = "#991b1b";
        notice.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> <span><strong>Invalid Transition:</strong> Workflow rules restrict moving from '${current}' directly to '${target}'.</span>`;
      }
    });
  }

  // 6. Notifications Dropdown Toggle
  const notifBtn = document.getElementById("notificationBellBtn");
  const notifDropdown = document.getElementById("notificationDropdown");
  const markReadBtn = document.getElementById("markAllReadBtn");
  const notifBadge = document.getElementById("notificationBadge");
  const unreadCountText = document.getElementById("unreadCountText");

  if (notifBtn && notifDropdown) {
    notifBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      const isVisible = notifDropdown.style.display === "block";
      notifDropdown.style.display = isVisible ? "none" : "block";
    });

    document.addEventListener("click", function (e) {
      if (!notifDropdown.contains(e.target) && e.target !== notifBtn) {
        notifDropdown.style.display = "none";
      }
    });
  }

  if (markReadBtn) {
    markReadBtn.addEventListener("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      if (notifBadge) notifBadge.style.display = "none";
      if (unreadCountText) unreadCountText.textContent = "0 unread alerts";
      document.querySelectorAll(".notification-item.unread").forEach((item) => {
        item.classList.remove("unread");
      });
      markReadBtn.textContent = "All read";
      markReadBtn.disabled = true;
    });
  }

  // 7. Instant Live Client-side Table Filtering
  document.querySelectorAll(".table-live-filter").forEach((input) => {
    input.addEventListener("input", function () {
      const query = this.value.trim().toLowerCase();
      const targetSelector = this.getAttribute("data-target");
      const targetTable = document.querySelector(targetSelector);
      if (!targetTable) return;

      const rows = targetTable.querySelectorAll("tbody tr:not(.no-filter-match)");
      let visibleCount = 0;

      rows.forEach((row) => {
        const text = row.textContent.toLowerCase();
        const matches = text.includes(query);
        row.style.display = matches ? "" : "none";
        if (matches) visibleCount++;
      });

      // Show/remove no-match feedback row
      let noMatchRow = targetTable.querySelector(".no-filter-match");
      if (visibleCount === 0) {
        if (!noMatchRow) {
          const colSpan = targetTable.querySelectorAll("thead th").length || 8;
          noMatchRow = document.createElement("tr");
          noMatchRow.className = "no-filter-match";
          noMatchRow.innerHTML = `<td colspan="${colSpan}" style="text-align: center; padding: 24px; color: #94a3b8; font-size: 0.9rem;">
            <i class="fa-solid fa-magnifying-glass" style="margin-right: 8px;"></i> No records found matching "<strong>${input.value}</strong>"
          </td>`;
          targetTable.querySelector("tbody").appendChild(noMatchRow);
        } else {
          noMatchRow.style.display = "";
          noMatchRow.querySelector("strong").textContent = input.value;
        }
      } else if (noMatchRow) {
        noMatchRow.style.display = "none";
      }
    });
  });

  // Client-side live filtering for issues page search-input if on client
  const clientSearchInput = document.querySelector(".filter-bar .search-input");
  if (clientSearchInput) {
    clientSearchInput.addEventListener("input", function () {
      const query = this.value.trim().toLowerCase();
      const table = document.querySelector(".card .data-table");
      if (!table) return;

      const rows = table.querySelectorAll("tbody tr:not(.no-filter-match)");
      let visibleCount = 0;

      rows.forEach((row) => {
        const text = row.textContent.toLowerCase();
        const matches = text.includes(query);
        row.style.display = matches ? "" : "none";
        if (matches) visibleCount++;
      });

      let noMatch = table.querySelector(".no-filter-match");
      if (visibleCount === 0 && query.length > 0) {
        if (!noMatch) {
          const colSpan = table.querySelectorAll("thead th").length || 8;
          noMatch = document.createElement("tr");
          noMatch.className = "no-filter-match";
          noMatch.innerHTML = `<td colspan="${colSpan}" style="text-align: center; padding: 30px; color: #94a3b8; font-size: 0.9rem;">
            <i class="fa-solid fa-magnifying-glass" style="margin-right: 8px;"></i> No issues match "${clientSearchInput.value}"
          </td>`;
          table.querySelector("tbody").appendChild(noMatch);
        } else {
          noMatch.style.display = "";
        }
      } else if (noMatch) {
        noMatch.style.display = "none";
      }
    });
  }

  // 8. Auto-dismiss Flash Alerts after 6 seconds
  document.querySelectorAll(".alert").forEach((alert) => {
    setTimeout(() => {
      alert.style.transition = "opacity 0.4s ease, transform 0.4s ease";
      alert.style.opacity = "0";
      alert.style.transform = "translateY(-4px)";
      setTimeout(() => alert.remove(), 400);
    }, 6000);
  });
});
