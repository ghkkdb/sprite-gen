// SPDX-License-Identifier: Apache-2.0
// studio/app.js — 工作台全局状态、黑白主题切换、项目侧边栏、轮询与抽卡事件调度

const appState = {
  projects: [],
  outputRoot: "",
  selectedProjectId: null,
  selectedItem: null,
  providersConfig: null,
  pollTimer: null,
};

const THEME_STORAGE_KEY = "sprite-gen-studio-theme";

function applyTheme(theme) {
  const next = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", next);
  try {
    localStorage.setItem(THEME_STORAGE_KEY, next);
  } catch {
    // ignore storage quota / private mode
  }
  const btn = document.getElementById("btn-theme-toggle");
  if (btn) {
    btn.textContent = next === "dark" ? "☀ 切换白色" : "🌙 切换黑色";
  }
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  applyTheme(current === "dark" ? "light" : "dark");
}

function showCreateView() {
  stopSpritePlayer();
  appState.selectedProjectId = null;
  document.getElementById("create-view").hidden = false;
  document.getElementById("inspect-view").hidden = true;
  renderProjectList();
}

function renderProjectList() {
  const list = document.getElementById("project-list");
  const filter = (document.getElementById("project-filter")?.value || "").trim().toLowerCase();
  const rootEl = document.getElementById("sidebar-output-root");
  if (rootEl && appState.outputRoot) {
    rootEl.textContent = `输出目录：${appState.outputRoot}`;
  }
  const items = appState.projects.filter((p) => {
    if (!filter) return true;
    const hay = `${p.name} ${p.provider || ""} ${p.model || ""} ${p.routeLabel || ""}`.toLowerCase();
    return hay.includes(filter);
  });
  if (!items.length) {
    list.innerHTML = `<div class="muted-empty">${filter ? "未匹配到项目" : "暂无项目。点击上方「+ 新建项目」开始。"}</div>`;
    return;
  }
  list.innerHTML = "";
  for (const p of items) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = `project-card ${p.id === appState.selectedProjectId ? "is-selected" : ""}`;
    const thumb = p.thumbnailUrl
      ? `<img class="project-thumb" src="${escapeHtml(p.thumbnailUrl)}" alt="">`
      : `<div class="project-thumb">占位</div>`;
    const modeTag = p.route === "atlas"
      ? (p.mode === "external"
        ? `<span class="badge badge--ext">外部生图</span>`
        : `<span class="badge badge--route">${escapeHtml(providerLabel(appState.providersConfig, p.provider || "ai"))}</span>`)
      : `<span class="badge badge--route">${escapeHtml(p.routeLabel || p.route)}</span>`;
    card.innerHTML = `
      ${thumb}
      <div class="project-card-meta">
        <div class="project-card-title">
          <span class="name">${escapeHtml(p.name)}</span>
          ${p.external ? `<span class="badge badge--ro">只读</span>` : ""}
        </div>
        <div class="project-card-sub">
          ${modeTag}
          ${renderStatusBadgeHtml(p.status)}
        </div>
        <div class="project-card-sub">${escapeHtml(p.summary || "")}</div>
      </div>
    `;
    card.addEventListener("click", () => openProject(p.id, null));
    list.appendChild(card);
  }
}

async function refreshProjects() {
  try {
    const data = await studioGet("/studio/projects");
    appState.outputRoot = data.outputRoot || "";
    appState.projects = data.projects || [];
    renderProjectList();
  } catch (e) {
    console.error("Failed to list projects:", e);
  }
}

async function openProject(projectId, item = appState.selectedItem, { preserveScroll = false } = {}) {
  const prevScrollY = preserveScroll ? window.scrollY : 0;
  appState.selectedProjectId = projectId;
  appState.selectedItem = item;
  document.getElementById("create-view").hidden = true;
  document.getElementById("inspect-view").hidden = false;
  renderProjectList();

  try {
    const q = new URLSearchParams({ id: projectId });
    if (item) q.set("item", item);
    const detail = await studioGet(`/studio/project?${q}`);
    renderProjectInspector(detail, appState.providersConfig, {
      onSelectItem: (nextItem) => openProject(projectId, nextItem),
      onRefresh: () => openProject(projectId, appState.selectedItem, { preserveScroll: true }),
      onRunStep: async (step, provider, model) => {
        try {
          const body = { id: projectId, step };
          if (provider) body.provider = provider;
          if (model !== undefined) body.model = model;
          await studioPost("/studio/run-step", body);
          startJobPolling(projectId);
        } catch (e) {
          alert(e.message);
        }
      },
      onRollCharacter: async (payload) => {
        const res = await studioPost("/studio/roll-character", payload);
        if (res.async) startJobPolling(projectId);
        else await openProject(projectId, appState.selectedItem, { preserveScroll: true });
      },
      onAdoptCharacter: async (payload) => {
        try {
          const res = await studioPost("/studio/adopt-character", payload);
          if (res.async) startJobPolling(projectId);
          else await openProject(projectId, appState.selectedItem, { preserveScroll: true });
        } catch (e) {
          alert(e.message);
        }
      },
      onRollState: async (payload) => {
        const res = await studioPost("/studio/roll-state", payload);
        if (res.async) startJobPolling(projectId);
        else await openProject(projectId, appState.selectedItem, { preserveScroll: true });
      },
      onAdoptState: async (payload) => {
        try {
          const res = await studioPost("/studio/adopt-state", payload);
          if (res.async) startJobPolling(projectId);
          else await openProject(projectId, appState.selectedItem, { preserveScroll: true });
        } catch (e) {
          alert(e.message);
        }
      },
    });
    if (preserveScroll) {
      window.scrollTo(0, prevScrollY);
    }
    if (detail.job && detail.job.status === "running") {
      ensurePollingRunning(projectId);
    }
  } catch (e) {
    alert(`加载项目失败：${e.message}`);
  }
}

function stopJobPolling() {
  if (appState.pollTimer) {
    clearTimeout(appState.pollTimer);
    appState.pollTimer = null;
  }
}

function ensurePollingRunning(projectId) {
  if (appState.pollTimer) return;
  startJobPolling(projectId);
}

function startJobPolling(projectId) {
  stopJobPolling();
  const tick = async () => {
    try {
      const st = await studioGet("/studio/status");
      await refreshProjects();
      if (appState.selectedProjectId === projectId) {
        await openProject(projectId, appState.selectedItem, { preserveScroll: true });
      }
      if (st.job && st.job.status === "running") {
        appState.pollTimer = setTimeout(tick, 1600);
      } else {
        appState.pollTimer = null;
      }
    } catch {
      appState.pollTimer = null;
    }
  };
  tick();
}

async function openExternalDirectory() {
  try {
    const res = await studioPost("/studio/open-external", {});
    if (res.cancelled) return;
    await refreshProjects();
    if (res.project && res.project.id) {
      await openProject(res.project.id);
    }
  } catch (e) {
    alert(`打开外部巡检目录失败：${e.message}`);
  }
}

async function loadProviders() {
  try {
    appState.providersConfig = await studioGet("/studio/providers");
    populateCreateProviderControls(appState.providersConfig);
    // Background non-blocking load of real local `agy models` list
    fetchAgyModelsIntoConfig(appState.providersConfig, false).then((updated) => {
      if (updated) populateCreateProviderControls(appState.providersConfig);
    });
  } catch (e) {
    console.error("Failed to load providers:", e);
  }
}

function openProvidersModal() {
  const modal = document.getElementById("providers-modal");
  document.getElementById("providers-save-msg").textContent = "";
  renderProvidersModal(appState.providersConfig);
  modal.showModal();
}

document.addEventListener("DOMContentLoaded", async () => {
  applyTheme(document.documentElement.getAttribute("data-theme") || "light");

  document.getElementById("btn-theme-toggle").addEventListener("click", toggleTheme);
  document.getElementById("btn-new-task").addEventListener("click", showCreateView);
  document.getElementById("btn-back-create").addEventListener("click", showCreateView);
  document.getElementById("btn-open-external").addEventListener("click", openExternalDirectory);
  document.getElementById("btn-sidebar-external").addEventListener("click", openExternalDirectory);
  document.getElementById("btn-open-providers").addEventListener("click", openProvidersModal);
  for (const btn of document.querySelectorAll(".open-cfg-btn")) {
    btn.addEventListener("click", openProvidersModal);
  }
  document.getElementById("btn-close-providers").addEventListener("click", () => {
    document.getElementById("providers-modal").close();
  });
  document.getElementById("btn-close-lightbox").addEventListener("click", () => {
    document.getElementById("lightbox-modal").close();
  });
  document.getElementById("btn-save-providers").addEventListener("click", async () => {
    const msg = document.getElementById("providers-save-msg");
    msg.textContent = "正在保存…";
    try {
      const updated = await studioPost("/studio/providers", collectProviderPatch());
      appState.providersConfig = updated;
      populateCreateProviderControls(updated);
      renderProvidersModal(updated);
      msg.textContent = "已保存配置 ✓";
    } catch (e) {
      msg.textContent = `保存失败：${e.message}`;
    }
  });
  document.getElementById("project-filter").addEventListener("input", renderProjectList);
  document.getElementById("btn-refresh-project").addEventListener("click", () => {
    if (appState.selectedProjectId) openProject(appState.selectedProjectId, appState.selectedItem, { preserveScroll: true });
  });
  document.getElementById("btn-reveal-dir").addEventListener("click", async () => {
    if (!appState.selectedProjectId) return;
    try {
      await studioPost("/studio/reveal", { id: appState.selectedProjectId });
    } catch (e) {
      alert(e.message);
    }
  });

  initCreateForms({
    onJobStarted: async (projectId) => {
      await refreshProjects();
      await openProject(projectId);
      startJobPolling(projectId);
    },
    onRefreshAgy: async () => {
      const ok = await fetchAgyModelsIntoConfig(appState.providersConfig, true);
      if (ok) populateCreateProviderControls(appState.providersConfig);
      else alert("未能读取本机 agy models，请检查 agy CLI 是否已登录。");
    },
  });

  await Promise.all([loadProviders(), refreshProjects()]);
  const st = await studioGet("/studio/status");
  if (st.job && st.job.id && st.job.status === "running") {
    await openProject(st.job.id);
    startJobPolling(st.job.id);
  }
});
