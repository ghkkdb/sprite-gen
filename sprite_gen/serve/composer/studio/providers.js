// SPDX-License-Identifier: Apache-2.0
// studio/providers.js — 提供方 + 具体模型二级联动选择器、agy 动态模型读取与配置弹窗

const CUSTOM_MODEL_VALUE = "__custom__";

function providerLabel(config, providerId) {
  if (!providerId) return "未指定";
  if (providerId === "upload") return "本地上传";
  const p = config && config.providers && config.providers[providerId];
  return (p && (p.short || p.name)) || providerId;
}

function formatModelTag(config, providerId, modelId) {
  const pName = providerLabel(config, providerId);
  if (!providerId || providerId === "external" || providerId === "upload") return pName;
  return modelId ? `${pName} · ${modelId}` : pName;
}

function populateProviderOptions(selectEl, config, { selectedProvider = "", includeExternal = true } = {}) {
  if (!selectEl || !config || !config.providers) return;
  const ids = (config.routeOptions && config.routeOptions.image) || Object.keys(config.providers);
  const filtered = includeExternal ? ids : ids.filter((id) => id !== "external");
  const prev = selectEl.value;
  selectEl.innerHTML = "";
  for (const id of filtered) {
    const p = config.providers[id];
    if (!p) continue;
    const ready = p.status && p.status.ready;
    const opt = document.createElement("option");
    opt.value = id;
    opt.textContent = `${p.short || p.name}${id === "external" ? "" : (ready ? "（已就绪）" : "（未配置）")}`;
    selectEl.appendChild(opt);
  }
  const target = selectedProvider || prev || (config.defaults && config.defaults.imageProvider) || filtered[0];
  if (target && filtered.includes(target)) selectEl.value = target;
  else if (filtered.length) selectEl.value = filtered[0];
}

function populateModelOptions(selectEl, customInputEl, config, providerId, preferredModel = "") {
  if (!selectEl) return;
  const p = config && config.providers && config.providers[providerId];
  const models = (p && Array.isArray(p.imageModels)) ? p.imageModels : [];
  selectEl.innerHTML = "";

  if (!p || providerId === "external") {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "外部工具自行选择模型";
    selectEl.appendChild(opt);
    selectEl.disabled = true;
    if (customInputEl) {
      customInputEl.value = "";
      customInputEl.hidden = true;
    }
    return;
  }

  selectEl.disabled = false;
  const seen = new Set();
  for (const m of models) {
    if (!m || !m.id || seen.has(m.id)) continue;
    seen.add(m.id);
    const opt = document.createElement("option");
    opt.value = m.id;
    opt.textContent = m.label || m.id;
    selectEl.appendChild(opt);
  }
  const customOpt = document.createElement("option");
  customOpt.value = CUSTOM_MODEL_VALUE;
  customOpt.textContent = "自定义模型 ID…";
  selectEl.appendChild(customOpt);

  const chosen = (preferredModel || p.effectiveImageModel || p.defaultImageModel || "").trim();
  if (chosen && seen.has(chosen)) {
    selectEl.value = chosen;
    if (customInputEl) {
      customInputEl.value = "";
      customInputEl.hidden = true;
    }
  } else if (chosen) {
    selectEl.value = CUSTOM_MODEL_VALUE;
    if (customInputEl) {
      customInputEl.value = chosen;
      customInputEl.hidden = false;
    }
  } else if (models.length) {
    selectEl.value = models[0].id;
    if (customInputEl) {
      customInputEl.value = "";
      customInputEl.hidden = true;
    }
  }

  selectEl.onchange = () => {
    if (customInputEl) {
      const isCustom = selectEl.value === CUSTOM_MODEL_VALUE;
      customInputEl.hidden = !isCustom;
      if (isCustom) customInputEl.focus();
    }
  };
}

function readSelectedModel(selectEl, customInputEl) {
  if (!selectEl || selectEl.disabled) return "";
  if (selectEl.value === CUSTOM_MODEL_VALUE) {
    return (customInputEl ? customInputEl.value : "").trim();
  }
  return (selectEl.value || "").trim();
}

function populateCreateProviderControls(config) {
  if (!config || !config.providers) return;
  const provSel = document.getElementById("a-provider");
  const modelSel = document.getElementById("a-model-select");
  const customInp = document.getElementById("a-model-custom");
  const modelCol = document.getElementById("a-model-col");
  const modelLbl = document.getElementById("a-model-label");
  const refreshAgyBtn = document.getElementById("a-refresh-agy");
  const hintEl = document.getElementById("a-provider-hint");
  const calloutEl = document.getElementById("a-mode-callout");
  const submitBtn = document.getElementById("a-submit");

  populateProviderOptions(provSel, config, {
    selectedProvider: provSel.value || (config.defaults && config.defaults.imageProvider),
    includeExternal: true,
  });

  const syncModelAndHints = () => {
    const pid = provSel.value;
    const p = config.providers[pid];
    const isExt = pid === "external";
    if (modelCol) modelCol.hidden = isExt;
    if (refreshAgyBtn) refreshAgyBtn.hidden = pid !== "antigravity";
    if (modelLbl && p) {
      modelLbl.textContent = p.imageModelKind === "driver" ? "驱动会话模型（CLI 调度）" : "具体生图模型";
    }
    populateModelOptions(modelSel, customInp, config, pid, p ? p.effectiveImageModel : "");
    if (hintEl && p) {
      const st = p.status && p.status.summary ? `状态：${p.status.summary}` : "";
      const note = p.imageModelNote || "";
      hintEl.textContent = [st, note].filter(Boolean).join(" · ");
    }
    if (calloutEl) {
      if (isExt) {
        calloutEl.className = "mode-callout is-ext";
        calloutEl.innerHTML =
          "<strong>当前：外部生图（手动接力）模式</strong> — 从第 1 张角色图起由外部工具生图，工作台为你生成完整角色提示词、动作提示词与布局基准线，传回图片后自动切帧合成并实时渲染。";
      } else {
        calloutEl.className = "mode-callout is-ai";
        calloutEl.innerHTML =
          `<strong>当前：AI 全自动模式（${escapeHtml(providerLabel(config, pid))}）</strong> — 从角色基准图到全部动作条带、抠图切帧、成品图集与实时渲染，全程自动使用你选定的这个模型；完成后还支持随时切模型抽卡优化单张图。`;
      }
    }
    if (submitBtn) {
      submitBtn.textContent = isExt ? "准备外部提示词与基准线" : "启动全流程自动生成";
    }
  };

  provSel.onchange = syncModelAndHints;
  syncModelAndHints();
  updateProviderStatusPill(config);
}

function updateProviderStatusPill(config) {
  const pill = document.getElementById("provider-status-pill");
  if (!pill || !config) return;
  const defImg = (config.defaults && config.defaults.imageProvider) || "external";
  const p = config.providers[defImg];
  const ready = p && p.status && p.status.ready;
  const mText = p && p.effectiveImageModel ? ` · ${p.effectiveImageModel}` : "";
  pill.textContent = `默认生图：${p ? p.short : defImg}${mText}${ready ? " ✓" : " (需配置)"}`;
  pill.className = `status-pill ${ready ? "is-ok" : ""}`;
}

async function fetchAgyModelsIntoConfig(config, forceRefresh = false) {
  if (!config || !config.providers || !config.providers.antigravity) return false;
  if (!config.tools || !config.tools.binaries || !config.tools.binaries.agy) return false;
  try {
    const res = await studioGet(`/studio/agy-models${forceRefresh ? "?refresh=1" : ""}`);
    if (Array.isArray(res.models) && res.models.length) {
      config.providers.antigravity.imageModels = res.models;
      return true;
    }
  } catch {
    // keep preset fallback silently
  }
  return false;
}

function renderProvidersModal(config) {
  const body = document.getElementById("providers-modal-body");
  if (!body || !config) return;
  const tools = (config.tools && config.tools.binaries) || {};
  const toolList = [
    ["codex", "Codex CLI"],
    ["agy", "Antigravity CLI (agy)"],
    ["grok", "Grok CLI"],
    ["higgsfield", "Higgsfield CLI"],
    ["ffmpeg", "FFmpeg"],
  ];

  let html = `<div class="tool-badges">` +
    toolList.map(([k, label]) =>
      `<span class="badge ${tools[k] ? "badge--done" : ""}">${escapeHtml(label)}：${tools[k] ? "已检测" : "未找到"}</span>`
    ).join("") +
    `</div>`;

  const defs = config.defaults || {};
  const imageKeys = (config.routeOptions && config.routeOptions.image) || [];
  html += `<div class="provider-cfg-card">
    <label class="field-label" for="cfg-def-img">工作台默认生图提供方</label>
    <select id="cfg-def-img">
      ${imageKeys.map((k) => `<option value="${escapeHtml(k)}" ${k === defs.imageProvider ? "selected" : ""}>${escapeHtml(config.providers[k]?.name || k)}</option>`).join("")}
    </select>
  </div>`;

  for (const id of imageKeys) {
    const p = config.providers[id];
    if (!p) continue;
    const ready = p.status && p.status.ready;
    html += `<div class="provider-cfg-card" data-provider-card="${escapeHtml(id)}">
      <div class="provider-cfg-head">
        <div>
          <strong>${escapeHtml(p.name)}</strong>
          <div class="field-help">${escapeHtml(p.description)}</div>
        </div>
        <div style="display:flex;gap:6px;align-items:center">
          <span class="badge ${ready ? "badge--done" : "badge--warn"}">${escapeHtml((p.status && p.status.summary) || (ready ? "已就绪" : "未配置"))}</span>
          ${p.supportsCli ? `<button type="button" class="btn btn--sm provider-login-btn" data-login-provider="${escapeHtml(id)}">登录 CLI</button>` : ""}
        </div>
      </div>`;

    if (id !== "external") {
      html += `<div class="field-row" style="margin-top:8px">`;
      if (p.supportsCli && p.supportsApiKey) {
        html += `<div class="field-col">
          <label class="field-label">认证方式</label>
          <select class="cfg-auth-mode">
            <option value="auto" ${p.authMode === "auto" ? "selected" : ""}>自动（订阅优先，无订阅走密钥）</option>
            <option value="cli" ${p.authMode === "cli" ? "selected" : ""}>仅使用本机 CLI 登录</option>
            <option value="api" ${p.authMode === "api" ? "selected" : ""}>强制使用 API 密钥 (关闭本机登录)</option>
          </select>
        </div>`;
      }
      if (p.supportsApiKey) {
        const placeholder = p.hasKey
          ? `已保存（${p.maskedKey}）— 留空保持不变`
          : (p.envKeySet ? `已检测到环境变量 ${p.keyEnv}` : `输入 ${p.keyEnv || "API Key"}`);
        html += `<div class="field-col">
          <label class="field-label">${escapeHtml(id === "higgsfield" ? "HF API Key (id:secret)" : (p.keyEnv || "API 密钥"))}</label>
          <input type="password" class="cfg-api-key" autocomplete="off" placeholder="${escapeHtml(placeholder)}">
          ${p.hasKey ? `<label class="check-row"><input type="checkbox" class="cfg-clear-key"> 清除已保存密钥</label>` : ""}
        </div>`;
      }
      if (p.supportsBaseUrl) {
        html += `<div class="field-col">
          <label class="field-label">自定义代理 / 中转地址（${escapeHtml(p.baseUrlEnv || "")}）</label>
          <input type="url" class="cfg-base-url" value="${escapeHtml(p.baseUrl || "")}" placeholder="${escapeHtml(p.defaultBaseUrl || "留空使用官方地址")}">
        </div>`;
      }
      const modelLabel = p.imageModelKind === "driver" ? "默认驱动会话模型" : "默认生图模型";
      html += `<div class="field-col">
        <label class="field-label">${escapeHtml(modelLabel)}</label>
        <select class="cfg-image-model-sel"></select>
        <input type="text" class="cfg-image-model-custom" placeholder="输入自定义模型 ID" hidden style="margin-top:6px">
        <div class="field-help">${escapeHtml(p.imageModelNote || "")}</div>
      </div>`;
      html += `</div>`;
    }
    html += `</div>`;
  }
  body.innerHTML = html;

  for (const card of body.querySelectorAll("[data-provider-card]")) {
    const pid = card.dataset.providerCard;
    const sel = card.querySelector(".cfg-image-model-sel");
    const custom = card.querySelector(".cfg-image-model-custom");
    if (sel) {
      populateModelOptions(sel, custom, config, pid, config.providers[pid]?.imageModel || config.providers[pid]?.effectiveImageModel || "");
    }
  }

  for (const btn of body.querySelectorAll(".provider-login-btn")) {
    btn.addEventListener("click", async () => {
      const pid = btn.dataset.loginProvider;
      const msg = document.getElementById("providers-save-msg");
      try {
        const res = await studioPost("/studio/provider-login", { provider: pid });
        if (msg) msg.textContent = res.message;
      } catch (e) {
        if (msg) msg.textContent = e.message;
      }
    });
  }
}

function collectProviderPatch() {
  const patch = {
    defaults: {
      imageProvider: document.getElementById("cfg-def-img")?.value,
    },
    providers: {},
  };
  for (const card of document.querySelectorAll("[data-provider-card]")) {
    const id = card.dataset.providerCard;
    if (!id || id === "external") continue;
    const entry = {};
    const authSel = card.querySelector(".cfg-auth-mode");
    if (authSel) entry.authMode = authSel.value;
    const baseUrlInp = card.querySelector(".cfg-base-url");
    if (baseUrlInp) entry.baseUrl = baseUrlInp.value.trim();
    const imgModelSel = card.querySelector(".cfg-image-model-sel");
    const imgModelCustom = card.querySelector(".cfg-image-model-custom");
    if (imgModelSel) entry.imageModel = readSelectedModel(imgModelSel, imgModelCustom);
    const clearChk = card.querySelector(".cfg-clear-key");
    const keyInp = card.querySelector(".cfg-api-key");
    if (clearChk && clearChk.checked) {
      entry.clearKey = true;
    } else if (keyInp && keyInp.value.trim()) {
      entry.apiKey = keyInp.value.trim();
    }
    patch.providers[id] = entry;
  }
  return patch;
}
