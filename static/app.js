let currentView = "calendar";
let cachedDeadlineItems = [];
let viewYear = 2026;
let viewMonth = 11;
let selectedDate = "2026-12-07";
const MONTH_NAMES = ["January","February","March","April","May","June","July","August","September","October","November","December"];

function updateBadge(structure, us) {
  document.getElementById("perf-badge").textContent = `${structure} • ${us} µs`;
}

function renderTaskCards(items, isHierarchy = false) {
  const list = document.getElementById("task-list");
  list.innerHTML = "";
  if (!items || items.length === 0) {
    list.innerHTML = "<p style='color:#64748b; font-size:0.9rem;'>No tasks or events for this selection.</p>";
    return;
  }
  items.forEach((item) => {
    const card = document.createElement("div");
    card.className = "task-card" + (item.is_locked ? " locked-card" : "");
    if (isHierarchy && item.depth > 0) {
      card.style.marginLeft = `${item.depth * 26}px`;
      card.style.borderLeft = "3px solid #2563eb";
    }
    const prefix = isHierarchy ? (item.depth === 0 ? "[GOAL] " : "└─ ") : "";
    const rightControls = item.is_locked
      ? `<span class="lock-badge">SFSU Official (Locked)</span>`
      : `<button class="status-btn status-${item.status}" onclick="toggleStatus('${item.task_id}')">${item.status}</button>
         <button class="del-btn" onclick="deleteTask('${item.task_id}')">Complete & Archive</button>`;
    card.innerHTML = `<div><strong>${prefix}[${item.task_id}] ${item.title}</strong><div class="task-meta">Due: <b>${item.due_date}</b> | Category: ${item.category} | Parent: ${item.parent_goal}</div></div><div class="actions">${rightControls}</div>`;
    list.appendChild(card);
  });
}

function renderCalendar() {
  document.getElementById("cal-month-title").textContent = `${MONTH_NAMES[viewMonth]} ${viewYear}`;
  const grid = document.getElementById("cal-grid");
  grid.innerHTML = "";
  const byDate = {};
  cachedDeadlineItems.forEach((item) => {
    if (!byDate[item.due_date]) byDate[item.due_date] = [];
    byDate[item.due_date].push(item);
  });
  const firstDay = new Date(viewYear, viewMonth, 1).getDay();
  const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
  for (let i = 0; i < firstDay; i++) {
    const emptyCell = document.createElement("div");
    emptyCell.className = "cal-day empty";
    grid.appendChild(emptyCell);
  }
  for (let day = 1; day <= daysInMonth; day++) {
    const mm = String(viewMonth + 1).padStart(2, "0");
    const dd = String(day).padStart(2, "0");
    const dateStr = `${viewYear}-${mm}-${dd}`;
    const cell = document.createElement("div");
    cell.className = "cal-day";
    if (dateStr === selectedDate) cell.classList.add("selected");
    if (dateStr === "2026-12-06") cell.classList.add("today");
    let pillsHtml = "";
    const dayItems = byDate[dateStr] || [];
    dayItems.slice(0, 2).forEach((t) => {
      const cls = t.is_locked ? "pill-sfsu" : (t.status === "Done" ? "pill-done" : "pill-task");
      pillsHtml += `<div class="cal-pill ${cls}">${t.task_id}: ${t.title}</div>`;
    });
    if (dayItems.length > 2) pillsHtml += `<div class="cal-pill pill-more">+${dayItems.length - 2} more</div>`;
    cell.innerHTML = `<div class="day-num">${day}</div>${pillsHtml}`;
    cell.addEventListener("click", () => {
      selectedDate = dateStr;
      document.getElementById("due_date").value = dateStr;
      renderCalendar();
      filterBySelectedDate();
    });
    grid.appendChild(cell);
  }
}

function filterBySelectedDate() {
  const desc = document.getElementById("view-description");
  if (!selectedDate) {
    desc.innerHTML = `Showing <strong>all ${cachedDeadlineItems.length} items</strong> sorted chronologically via <strong>DeadlineBST</strong>.`;
    renderTaskCards(cachedDeadlineItems, false);
    return;
  }
  const filtered = cachedDeadlineItems.filter((item) => item.due_date === selectedDate);
  desc.innerHTML = `Selected Date: <strong>${selectedDate}</strong> (${filtered.length} due item(s))`;
  renderTaskCards(filtered, false);
}

function renderArchive(items) {
  const list = document.getElementById("task-list");
  list.innerHTML = "";
  if (!items || items.length === 0) {
    list.innerHTML = "<p style='color:#64748b;'>No archived tasks in completed_tasks.csv yet.</p>";
    return;
  }
  items.slice().reverse().forEach((item) => {
    const card = document.createElement("div");
    card.className = "task-card";
    card.style.background = "#f0fdf4";
    card.innerHTML = `<div><strong>[${item.task_id}] ${item.title}</strong><div class="task-meta">Original Due: ${item.due_date} | Category: ${item.category} | Archived At: <b>${item.archived_at}</b></div></div><div class="actions"><span class="lock-badge" style="background:#bbf7d0;color:#166534;">completed_tasks.csv</span></div>`;
    list.appendChild(card);
  });
}

async function refreshParentDropdown() {
  const select = document.getElementById("parent_goal");
  select.innerHTML = `<option value="ROOT">ROOT (Top-Level Goal)</option>`;
  cachedDeadlineItems.forEach((t) => {
    if (!t.is_locked) {
      const opt = document.createElement("option");
      opt.value = t.task_id;
      opt.textContent = `${t.task_id} - ${t.title}`;
      select.appendChild(opt);
    }
  });
}

async function loadView(view) {
  currentView = view;
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  const calWrapper = document.getElementById("calendar-wrapper");
  const desc = document.getElementById("view-description");
  calWrapper.style.display = view === "calendar" ? "block" : "none";
  if (view === "calendar") {
    const res = await fetch("/api/traverse/deadline");
    const data = await res.json();
    cachedDeadlineItems = data.items;
    updateBadge(data.structure, data.elapsed_us);
    await refreshParentDropdown();
    renderCalendar();
    filterBySelectedDate();
  } else if (view === "hierarchy") {
    desc.innerHTML = "Traversing <strong>LifeGoalTree</strong> pre-order (DFS) to visualize Goal → Sub-task hierarchy.";
    const res = await fetch("/api/traverse/hierarchy");
    const data = await res.json();
    updateBadge(data.structure, data.elapsed_us);
    renderTaskCards(data.items, true);
  } else if (view === "archive") {
    desc.innerHTML = "Completed & deleted tasks preserved in <strong>data/completed_tasks.csv</strong>.";
    const res = await fetch("/api/archive");
    const data = await res.json();
    updateBadge(data.structure, data.elapsed_us);
    renderArchive(data.items);
  }
}

document.getElementById("prev-month").addEventListener("click", () => { viewMonth -= 1; if (viewMonth < 0) { viewMonth = 11; viewYear -= 1; } renderCalendar(); });
document.getElementById("next-month").addEventListener("click", () => { viewMonth += 1; if (viewMonth > 11) { viewMonth = 0; viewYear += 1; } renderCalendar(); });
document.getElementById("btn-show-all").addEventListener("click", () => { selectedDate = null; renderCalendar(); filterBySelectedDate(); });

document.getElementById("insert-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const dueVal = document.getElementById("due_date").value;
  const payload = { title: document.getElementById("title").value, category: document.getElementById("category").value, due_date: dueVal, parent_goal: document.getElementById("parent_goal").value, status: "Todo" };
  const res = await fetch("/api/tasks", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const data = await res.json();
  if (!res.ok) { alert(data.error); return; }
  e.target.reset();
  if (dueVal) { selectedDate = dueVal; const [y, m] = dueVal.split("-").map(Number); viewYear = y; viewMonth = m - 1; document.getElementById("due_date").value = dueVal; }
  updateBadge(`Inserted ${data.task_id} → my_planner.csv`, data.elapsed_us);
  await loadView("calendar");
});

async function deleteTask(taskId) {
  const res = await fetch(`/api/tasks/${encodeURIComponent(taskId)}`, { method: "DELETE" });
  const data = await res.json();
  if (!res.ok) { alert(data.error); return; }
  updateBadge("Archived → completed_tasks.csv", data.elapsed_us);
  await loadView(currentView === "search-results" ? "calendar" : currentView);
}

async function toggleStatus(taskId) {
  const res = await fetch("/api/tasks/toggle", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ task_id: taskId }) });
  const data = await res.json();
  if (!res.ok) { alert(data.error); return; }
  await loadView(currentView === "search-results" ? "calendar" : currentView);
}

document.getElementById("btn-id-search").addEventListener("click", async () => {
  const id = document.getElementById("exact-id-input").value.trim();
  if (!id) return;
  document.getElementById("calendar-wrapper").style.display = "none";
  const res = await fetch(`/api/search?id=${encodeURIComponent(id)}`);
  const data = await res.json();
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.view === "search-results"));
  document.getElementById("view-description").innerHTML = "Exact ID lookup via <strong>CustomHashTable</strong> (O(1) bucket lookup).";
  updateBadge(data.structure, data.elapsed_us);
  renderTaskCards(data.items, false);
});

document.getElementById("btn-kw-search").addEventListener("click", async () => {
  const q = document.getElementById("keyword-input").value.trim();
  document.getElementById("calendar-wrapper").style.display = "none";
  const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
  const data = await res.json();
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.view === "search-results"));
  document.getElementById("view-description").innerHTML = "Keyword scan across <strong>CustomHashTable</strong> buckets (O(n)).";
  updateBadge(data.structure, data.elapsed_us);
  renderTaskCards(data.items, false);
});

document.querySelectorAll(".tab").forEach((btn) => { btn.addEventListener("click", () => { if (btn.dataset.view !== "search-results") loadView(btn.dataset.view); }); });

loadView("calendar");