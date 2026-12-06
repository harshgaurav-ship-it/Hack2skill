const byId = (id) => document.getElementById(id);
const statusNames = [
  ["modelStatus", "model_ready", "MODEL API", "Not configured"],
  ["gitStatus", "git_ready", "GIT", "Missing"],
  ["dockerStatus", "docker_ready", "DOCKER", "Missing"],
  ["harborStatus", "harbor_ready", "HARBOR 0.25", "Missing"],
];
let currentRunId = null;
let pollHandle = null;
let toastHandle = null;
let lastRunList = [];

function setText(node, value) { node.textContent = value == null ? "" : String(value); }

function showToast(message) {
  const toast = byId("toast");
  setText(toast, message);
  toast.classList.add("show");
  window.clearTimeout(toastHandle);
  toastHandle = window.setTimeout(() => toast.classList.remove("show"), 4200);
}

function readinessRow(item) {
  const [id, key, label, missing] = item;
  const row = byId(id);
  const ready = Boolean(window.taskforgeStatus && window.taskforgeStatus[key]);
  row.classList.toggle("ready", ready);
  row.classList.toggle("missing", !ready);
  setText(row.querySelector(".status-icon"), ready ? "✓" : "!");
  setText(row.querySelector("strong"), ready ? (key === "model_ready" ? window.taskforgeStatus.model_name || "Ready" : "Ready") : missing);
}

async function loadStatus() {
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    const status = await response.json();
    window.taskforgeStatus = status;
    statusNames.forEach(readinessRow);
    const ready = status.generation_ready;
    byId("startRun").disabled = !ready;
    setText(byId("readinessSummary"), ready ? (status.validation_ready ? "All systems ready" : "Generation ready · validation setup needed") : "Complete setup to enable generation");
    const commit = byId("commitField").value.trim();
    const validCommit = /^[0-9a-fA-F]{40}$/.test(commit);
    byId("startRun").disabled = !ready || !validCommit || isActiveRun();
    renderSetup(status);
  } catch (error) {
    setText(byId("readinessSummary"), "Could not read local setup");
  }
}

function renderSetup(status) {
  const rows = [
    ["Model endpoint and key", status.model_ready],
    ["Git", status.git_ready],
    ["Docker CLI and engine", status.docker_ready],
    ["Harbor 0.25.x", status.harbor_ready],
  ];
  const container = byId("setupChecks");
  container.replaceChildren();
  rows.forEach(([label, ready]) => {
    const row = document.createElement("div");
    row.className = "setup-check";
    const name = document.createElement("strong");
    setText(name, label);
    const value = document.createElement("span");
    value.className = ready ? "ready-text" : "missing-text";
    setText(value, ready ? "READY" : "NEEDS SETUP");
    row.append(name, value);
    container.append(row);
  });
}

function isActiveRun() {
  const badge = byId("runStatusBadge");
  return !byId("activeRun").hidden && badge.classList.contains("running");
}

function statusLabel(status) {
  const labels = {
    queued: "QUEUED",
    running: "RUNNING",
    complete: "COMPLETE",
    "awaiting-validation": "AWAITING VALIDATION",
    "validation-failed": "VALIDATION FAILED",
    failed: "FAILED",
  };
  return labels[status] || String(status || "READY").toUpperCase();
}

function renderTasks(tasks) {
  const grid = byId("taskGrid");
  grid.replaceChildren();
  for (let index = 0; index < 5; index += 1) {
    const task = tasks[index];
    const card = document.createElement("article");
    card.className = "task-card";
    const top = document.createElement("div");
    top.className = "task-card-top";
    const number = document.createElement("span");
    number.className = "task-card-index";
    setText(number, "TASK 0" + (index + 1));
    const state = document.createElement("span");
    state.className = "task-card-state" + (task && task.status ? " " + task.status : "");
    setText(state, task ? statusLabel(task.status) : "WAITING");
    top.append(number, state);
    card.append(top);
    const title = document.createElement("strong");
    title.className = "task-card-title";
    setText(title, task ? task.title : "Task plan pending");
    card.append(title);
    if (task) {
      const summary = document.createElement("small");
      summary.className = "task-card-summary";
      setText(summary, task.primary_area + " · " + (task.feature_test_count || 0) + " feature test files");
      card.append(summary);
      if (task.local_validation && task.local_validation.status === "passed") {
        const localCheck = document.createElement("small");
        localCheck.className = "task-card-summary";
        setText(localCheck, "Local pytest preflight passed · Harbor pending");
        card.append(localCheck);
      }
      if (task.nop_reward != null || task.oracle_reward != null) {
        const rewards = document.createElement("small");
        rewards.className = "task-card-summary";
        setText(rewards, "No-op " + (task.nop_reward ?? "—") + " / Oracle " + (task.oracle_reward ?? "—"));
        card.append(rewards);
      }
    }
    grid.append(card);
  }
}

function renderRun(job) {
  currentRunId = job.id;
  byId("activeRun").hidden = false;
  setText(byId("runTitle"), "Click · " + (job.base_commit || "").slice(0, 10));
  setText(byId("runPhase"), job.phase || "Waiting");
  const progress = Math.max(0, Math.min(100, Number(job.progress || 0)));
  byId("progressBar").style.width = progress + "%";
  setText(byId("progressValue"), progress + "%");
  const badge = byId("runStatusBadge");
  badge.className = "run-status-badge " + (job.status || "queued");
  setText(badge, statusLabel(job.status));
  renderTasks(Array.isArray(job.tasks) ? job.tasks : []);
  const logLines = Array.isArray(job.logs) ? job.logs : [];
  setText(byId("runLogs"), logLines.join("\n"));
  setText(byId("logCount"), logLines.length + " entries");
  const download = byId("downloadButton");
  download.hidden = !job.output_dir;
  download.href = job.output_dir ? "/api/runs/" + encodeURIComponent(job.id) + "/download" : "#";
  setText(byId("outputPath"), job.output_dir ? "Packages · " + job.output_dir : (job.error || "Task packages will appear here after generation."));
  if (job.error) {
    byId("inlineError").hidden = false;
    setText(byId("inlineError"), job.error);
  } else {
    byId("inlineError").hidden = true;
  }
  const running = job.status === "queued" || job.status === "running";
  byId("startRun").disabled = running || !(window.taskforgeStatus && window.taskforgeStatus.generation_ready);
  if (running) {
    window.clearTimeout(pollHandle);
    pollHandle = window.setTimeout(() => pollRun(job.id), 1800);
  } else {
    window.clearTimeout(pollHandle);
    loadRuns();
    loadStatus();
  }
}

async function pollRun(runId) {
  try {
    const response = await fetch("/api/runs/" + encodeURIComponent(runId), { cache: "no-store" });
    const job = await response.json();
    if (!response.ok) throw new Error(job.error || "Run could not be loaded.");
    renderRun(job);
  } catch (error) {
    showToast(error.message || "Could not refresh the run.");
  }
}

function renderHistory(runs) {
  lastRunList = runs;
  const container = byId("historyList");
  container.replaceChildren();
  setText(byId("runCount"), runs.length);
  if (!runs.length) {
    const empty = document.createElement("div");
    empty.className = "empty-history";
    const icon = document.createElement("span");
    icon.className = "empty-icon";
    setText(icon, "◷");
    const copy = document.createElement("div");
    const title = document.createElement("strong");
    setText(title, "No runs yet");
    const description = document.createElement("small");
    setText(description, "Your generated task sets will show up here.");
    copy.append(title, description);
    empty.append(icon, copy);
    container.append(empty);
    return;
  }
  runs.forEach((job) => {
    const row = document.createElement("button");
    row.className = "history-row";
    row.type = "button";
    const icon = document.createElement("span");
    icon.className = "history-icon";
    setText(icon, "◈");
    const copy = document.createElement("span");
    copy.className = "history-row-copy";
    const title = document.createElement("strong");
    setText(title, "Click · " + String(job.base_commit || "").slice(0, 10));
    const detail = document.createElement("small");
    setText(detail, (job.tasks || []).length + " task packages · " + formatDate(job.created_at));
    copy.append(title, detail);
    const status = document.createElement("span");
    status.className = "history-state " + String(job.status || "");
    setText(status, statusLabel(job.status));
    row.append(icon, copy, status);
    row.addEventListener("click", () => pollRun(job.id));
    container.append(row);
  });
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

async function loadRuns() {
  try {
    const response = await fetch("/api/runs", { cache: "no-store" });
    const result = await response.json();
    renderHistory(Array.isArray(result.runs) ? result.runs : []);
  } catch (error) {
    showToast("Could not load run history.");
  }
}

async function startRun() {
  const commit = byId("commitField").value.trim();
  byId("inlineError").hidden = true;
  if (!/^[0-9a-fA-F]{40}$/.test(commit)) {
    setText(byId("inlineError"), "Enter a complete 40-character Git commit SHA.");
    byId("inlineError").hidden = false;
    return;
  }
  byId("startRun").disabled = true;
  setText(byId("startRun").querySelector("span:first-child"), "Starting…");
  try {
    const response = await fetch("/api/runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ commit }),
    });
    const job = await response.json();
    if (!response.ok) throw new Error(job.error || "Could not start a run.");
    renderRun(job);
    byId("activeRun").scrollIntoView({ behavior: "smooth", block: "start" });
    showToast("Generation run queued.");
  } catch (error) {
    setText(byId("inlineError"), error.message || "Could not start the run.");
    byId("inlineError").hidden = false;
    showToast(error.message || "Could not start the run.");
  } finally {
    setText(byId("startRun").querySelector("span:first-child"), "Start generation");
    loadStatus();
  }
}

function openSetup() {
  const dialog = byId("setupDialog");
  if (typeof dialog.showModal === "function") dialog.showModal();
}

byId("startRun").addEventListener("click", startRun);
byId("commitField").addEventListener("input", loadStatus);
byId("helpButton").addEventListener("click", openSetup);
byId("setupLink").addEventListener("click", openSetup);
byId("closeDialog").addEventListener("click", () => byId("setupDialog").close());
document.querySelectorAll("a.nav-item").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelectorAll("a.nav-item").forEach((item) => item.classList.remove("active"));
    link.classList.add("active");
  });
});

loadStatus();
loadRuns();

