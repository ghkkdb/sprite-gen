// SPDX-License-Identifier: Apache-2.0
// studio/inspector.js — 纵向全流程可视化（阶段 0→4 全显示+未产出占位、角色与动作抽卡、直接实时渲染）

const _gachaDrafts = new Map();

function _draftKey(projectId, scope) {
  return `${projectId}::${scope}`;
}

function _getGachaDraft(projectId, scope, defaultProvider, defaultModel, defaultPrompt = "") {
  const key = _draftKey(projectId, scope);
  if (!_gachaDrafts.has(key)) {
    _gachaDrafts.set(key, {
      provider: defaultProvider,
      model: defaultModel,
      prompt: defaultPrompt,
      adopt: true,
    });
  }
  return _gachaDrafts.get(key);
}

function _defaultAiProvider(config, projMeta) {
  if (projMeta && projMeta.provider && projMeta.provider !== "external") {
    return { provider: projMeta.provider, model: projMeta.model || "" };
  }
  const def = (config && config.defaults && config.defaults.imageProvider) || "openai";
  if (def !== "external") {
    const p = config && config.providers && config.providers[def];
    return { provider: def, model: (p && p.effectiveImageModel) || "" };
  }
  return { provider: "external", model: "" };
}

function renderProjectInspector(data, config, handlers) {
  const proj = data.project || {};
  const steps = data.steps || [];
  const isExternalRO = Boolean(proj.external);
  const projectId = proj.id;

  document.getElementById("inspect-title").textContent = proj.name || projectId || "项目详情";
  document.getElementById("inspect-ro-badge").hidden = !isExternalRO;
  document.getElementById("inspect-path-line").textContent = proj.path || "";

  const modeBadge = document.getElementById("inspect-mode-badge");
  const projMeta = data.projectMeta || {};
  if (proj.route === "atlas") {
    if (projMeta.mode === "external") {
      modeBadge.textContent = "外部生图模式（手动接力）";
      modeBadge.className = "badge badge--ext";
    } else {
      modeBadge.textContent = `AI 全自动 · ${formatModelTag(config, projMeta.provider || proj.provider, projMeta.model || proj.model)}`;
      modeBadge.className = "badge badge--route";
    }
  } else {
    modeBadge.textContent = proj.routeLabel || proj.route || "";
    modeBadge.className = "badge badge--route";
  }

  const stBadge = document.getElementById("inspect-status-badge");
  const m = STATUS_META[proj.status] || { label: proj.status || "未知", cls: "" };
  stBadge.textContent = m.label;
  stBadge.className = `badge ${m.cls}`;

  // Live Job Banner
  const jobBar = document.getElementById("live-job-bar");
  const job = data.job;
  if (job) {
    jobBar.hidden = false;
    const stageText = STAGE_LABELS[job.stage] || job.stage || job.status;
    const stateNote = job.state ? `（动作：${job.state}）` : "";
    const modelNote = job.provider ? ` · ${formatModelTag(config, job.provider, job.model)}` : "";
    document.getElementById("job-banner-stage").textContent = `当前阶段：${stageText}${stateNote}${modelNote}`;
    document.getElementById("job-banner-summary").innerHTML = renderStatusBadgeHtml(job.status);
    const errEl = document.getElementById("job-banner-error");
    if (job.error) {
      errEl.hidden = false;
      errEl.textContent = job.error;
    } else {
      errEl.hidden = true;
      errEl.textContent = "";
    }
    const logs = job.logs || [];
    document.getElementById("job-logs-pre").textContent = logs.join("\n") || "暂无日志";
  } else {
    jobBar.hidden = true;
  }

  const verticalWrap = document.getElementById("vertical-pipeline");
  const legacyWrap = document.getElementById("legacy-inspector");

  // Route A: Full Top-to-Bottom Vertical Pipeline View (with placeholders for empty stages)
  if (proj.route === "atlas") {
    verticalWrap.hidden = false;
    legacyWrap.hidden = true;
    const runningStep = steps.find((s) => s.status === "running");
    const waitingStep = steps.find((s) => s.status === "waiting_handoff");
    const activeId = (runningStep || waitingStep || steps[steps.length - 1] || {}).id || "character";
    renderFlowStepper(document.getElementById("flow-stepper"), steps, activeId, (stepId) => {
      const target = document.getElementById(`stage-${stepId}`);
      if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    renderVerticalAtlas(verticalWrap, data, config, handlers);
    return;
  }

  // Fallback for external read-only folders of Route B / C / Logo / Scene / Single Character
  verticalWrap.hidden = true;
  legacyWrap.hidden = false;
  renderLegacyReadonlyInspector(data, handlers);
}

function renderVerticalAtlas(container, data, config, handlers) {
  stopSpritePlayer();
  container.innerHTML = "";
  const proj = data.project || {};
  const projectId = proj.id;
  const isExternalRO = Boolean(proj.external);
  const projMeta = data.projectMeta || {};
  const isExternalMode = projMeta.mode === "external";
  const stepsById = Object.fromEntries((data.steps || []).map((s) => [s.id, s]));
  const atlasStates = Array.isArray(data.atlasStates) ? data.atlasStates : [];
  const job = data.job || null;
  const isRunning = Boolean(job && job.status === "running");
  const bust = String(Math.floor((proj.updatedAt || Date.now() / 1000) * 1000));

  // ── Stage 0: 角色基准图与抽卡 ──────────────────────────────────────
  const s0 = stepsById.character || { id: "character", title: "0. 角色基准图", subtitle: "", status: "pending" };
  const sec0 = _createStageSection(0, s0);
  const body0 = document.createElement("div");

  // External mode character prompt + upload (if no base image yet or external mode)
  if (isExternalMode && !isExternalRO && (!data.baseImage || data.characterPrompt)) {
    const extCharBox = document.createElement("div");
    extCharBox.className = "gacha-bar";
    extCharBox.innerHTML = `
      <div class="gacha-bar-head">
        <strong>外部生图 · 角色基准图提示词与上传</strong>
        ${renderStatusBadgeHtml(data.baseImage ? "done" : "waiting_handoff")}
      </div>
      ${data.characterPrompt ? `
        <p class="field-help">复制下面提示词到 Gemini App 网页版 / ChatGPT / 即梦等生成纯绿背景全身角色图，然后传回此处：</p>
        <pre class="prompt-box">${escapeHtml(data.characterPrompt)}</pre>
        <div class="studio-buttons" style="margin-top:8px">
          <button type="button" class="btn btn--sm btn--accent copy-char-prompt">一键复制角色提示词</button>
        </div>
      ` : ""}
      <div class="dropzone char-ext-dz" style="margin-top:10px">
        <input type="file" accept=".png,.jpg,.jpeg,.webp" class="char-ext-file" hidden>
        <p class="field-help">${data.baseImage ? "上传新角色图替换当前基准图（自动加入候选池）" : "上传生成好的角色基准图，上传后自动运行 prepare 生成全部动作提示词与布局基准线。"}</p>
        <div class="studio-buttons" style="justify-content:center;margin-top:6px">
          <button type="button" class="btn btn--sm btn--accent char-ext-native">系统弹窗选图</button>
          <button type="button" class="btn btn--sm btn--ghost char-ext-browse">拖拽或浏览文件…</button>
        </div>
        <div class="field-help char-ext-fb"></div>
      </div>
    `;
    const cpBtn = extCharBox.querySelector(".copy-char-prompt");
    if (cpBtn) cpBtn.addEventListener("click", (ev) => copyPromptText(data.characterPrompt || "", ev.currentTarget));
    _bindImageUploadZone(extCharBox, ".char-ext-dz", ".char-ext-file", ".char-ext-native", ".char-ext-browse", ".char-ext-fb", async (b64) => {
      const res = await studioPost("/studio/upload-raw", { id: projectId, state: "__character__", image: b64 });
      await handlers.onRefresh();
      return res.warning || "角色基准图已上传，动作提示词与布局基准线已准备就绪 ✓";
    });
    body0.appendChild(extCharBox);
  }

  const charGrid = document.createElement("div");
  charGrid.className = "char-stage-grid";

  // Left: active base character or placeholder
  const left0 = document.createElement("div");
  if (data.baseImage) {
    const imgSrc = `${data.baseImage.url}&_v=${encodeURIComponent(bust)}`;
    left0.className = "char-main-card";
    left0.innerHTML = `
      <div class="char-main-preview checker-bg" title="点击灯箱放大">
        <img src="${escapeHtml(imgSrc)}" alt="当前角色基准图">
      </div>
      <div class="char-main-foot">
        <span>当前采用基准图${data.baseImage.width ? ` · ${data.baseImage.width}×${data.baseImage.height}` : ""}</span>
        <a class="btn btn--sm btn--ghost" href="${escapeHtml(imgSrc)}" download="${escapeHtml(data.baseImage.name)}">下载</a>
      </div>
    `;
    left0.querySelector(".char-main-preview").addEventListener("click", () => openLightbox(imgSrc, "当前角色基准图"));
  } else {
    left0.className = "placeholder-box";
    left0.style.minHeight = "240px";
    left0.style.display = "flex";
    left0.style.flexDirection = "column";
    left0.style.justifyContent = "center";
    left0.innerHTML = `
      <strong>角色基准图占位区</strong>
      <p class="field-help">${s0.status === "running" ? "正在使用所选模型绘制角色基准图…" : (isExternalMode ? "等待从外部工具生成并上传第 1 张角色基准图" : "尚未生成角色基准图")}</p>
    `;
  }
  charGrid.appendChild(left0);

  // Right: Character Gacha Controls + Candidate Roll Gallery
  const right0 = document.createElement("div");
  if (!isExternalRO) {
    const defInit = _defaultAiProvider(config, projMeta);
    const draft = _getGachaDraft(projectId, "base", defInit.provider, defInit.model, data.characterPrompt || "");
    const gachaBox = document.createElement("div");
    gachaBox.className = "gacha-bar";
    gachaBox.innerHTML = `
      <div class="gacha-bar-head">
        <strong>🎲 角色基准图抽卡</strong>
        <span class="field-help">默认使用项目初始配置模型，可随时临时切换其他提供方与具体模型抽卡对比</span>
      </div>
      <div class="gacha-controls">
        <div>
          <label class="field-label" style="margin-top:0">抽卡提供方</label>
          <select class="g-prov"></select>
        </div>
        <div>
          <label class="field-label" style="margin-top:0">抽卡具体模型</label>
          <select class="g-model"></select>
          <input type="text" class="g-model-custom" placeholder="自定义模型 ID" hidden style="margin-top:5px">
        </div>
        <div>
          <button type="button" class="btn btn--accent g-roll-btn" ${isRunning ? "disabled" : ""}>🎲 抽一张角色卡</button>
        </div>
      </div>
      <div class="g-ext-upload" hidden style="margin-top:8px">
        <input type="file" accept=".png,.jpg,.jpeg,.webp" class="g-ext-file" hidden>
        <div class="studio-buttons" style="margin-top:0">
          <button type="button" class="btn btn--sm g-ext-native">系统弹窗选图加入候选池</button>
          <button type="button" class="btn btn--sm btn--ghost g-ext-browse">浏览文件…</button>
        </div>
      </div>
      <details style="margin-top:8px" ${draft.prompt ? "" : "open"}>
        <summary style="cursor:pointer;font-size:12px;color:var(--muted)">编辑本次角色抽卡提示词（可选）</summary>
        <textarea class="g-prompt" rows="2" style="margin-top:6px" placeholder="描述角色外观、朝向与风格…">${escapeHtml(draft.prompt)}</textarea>
      </details>
      <label class="check-row" style="margin-top:8px;font-size:12.5px">
        <input type="checkbox" class="g-adopt" ${draft.adopt ? "checked" : ""}> 抽卡完成后直接设为当前基准图（并更新布局基准线）
      </label>
      <div class="field-help g-fb"></div>
    `;
    const provSel = gachaBox.querySelector(".g-prov");
    const modelSel = gachaBox.querySelector(".g-model");
    const customInp = gachaBox.querySelector(".g-model-custom");
    const promptInp = gachaBox.querySelector(".g-prompt");
    const adoptChk = gachaBox.querySelector(".g-adopt");
    const rollBtn = gachaBox.querySelector(".g-roll-btn");
    const extWrap = gachaBox.querySelector(".g-ext-upload");
    const fb = gachaBox.querySelector(".g-fb");

    populateProviderOptions(provSel, config, { selectedProvider: draft.provider, includeExternal: true });
    const syncCharGacha = () => {
      const pid = provSel.value;
      draft.provider = pid;
      const isExt = pid === "external";
      extWrap.hidden = !isExt;
      rollBtn.hidden = isExt;
      populateModelOptions(modelSel, customInp, config, pid, draft.model);
      draft.model = readSelectedModel(modelSel, customInp);
    };
    provSel.addEventListener("change", () => {
      draft.model = "";
      syncCharGacha();
    });
    modelSel.addEventListener("change", () => {
      if (modelSel.value === CUSTOM_MODEL_VALUE) customInp.hidden = false;
      else customInp.hidden = true;
      draft.model = readSelectedModel(modelSel, customInp);
    });
    customInp.addEventListener("input", () => { draft.model = readSelectedModel(modelSel, customInp); });
    promptInp.addEventListener("input", () => { draft.prompt = promptInp.value; });
    adoptChk.addEventListener("change", () => { draft.adopt = adoptChk.checked; });
    syncCharGacha();

    rollBtn.addEventListener("click", async () => {
      fb.textContent = "正在提交角色抽卡任务…";
      try {
        await handlers.onRollCharacter({
          id: projectId,
          provider: provSel.value,
          model: readSelectedModel(modelSel, customInp),
          prompt: promptInp.value.trim(),
          adopt: adoptChk.checked,
        });
      } catch (e) {
        fb.textContent = `抽卡失败：${e.message}`;
      }
    });

    _bindImageUploadZone(gachaBox, ".g-ext-upload", ".g-ext-file", ".g-ext-native", ".g-ext-browse", ".g-fb", async (b64) => {
      const res = await studioPost("/studio/roll-character", {
        id: projectId,
        provider: "external",
        image: b64,
        adopt: adoptChk.checked,
      });
      await handlers.onRefresh();
      return res.warning || `已加入角色候选池（${res.roll.id}）✓`;
    });

    right0.appendChild(gachaBox);
  }

  // Character Candidate Pool Gallery
  const baseRolls = (data.baseRolls && data.baseRolls.rolls) || [];
  if (baseRolls.length) {
    const galTitle = document.createElement("div");
    galTitle.className = "field-help";
    galTitle.style.marginBottom = "6px";
    galTitle.textContent = `角色候选卡池（共 ${baseRolls.length} 张）`;
    right0.appendChild(galTitle);
    const gal = document.createElement("div");
    gal.className = "roll-gallery";
    for (const r of baseRolls) {
      const rSrc = `${r.url}&_v=${encodeURIComponent(bust)}`;
      const rc = document.createElement("div");
      rc.className = `roll-card ${r.active ? "is-active" : ""}`;
      rc.innerHTML = `
        <div class="roll-thumb checker-bg" title="点击放大查看">
          <img src="${escapeHtml(rSrc)}" alt="${escapeHtml(r.id)}">
        </div>
        <div class="roll-meta">
          <div class="roll-meta-top">
            <span>${escapeHtml(r.id)}</span>
            ${r.active ? `<span class="badge badge--done">采用中</span>` : ""}
          </div>
          <div class="roll-model-tag" title="${escapeHtml(formatModelTag(config, r.provider, r.model))}">${escapeHtml(formatModelTag(config, r.provider, r.model))}</div>
          ${(!isExternalRO && r.id !== "current") ? `
            <div style="display:flex;gap:4px;margin-top:3px;flex-wrap:wrap">
              ${r.active ? "" : `<button type="button" class="btn btn--sm btn--accent adopt-char-btn">设为基准图</button>`}
              ${!isExternalMode ? `<button type="button" class="btn btn--sm btn--ghost adopt-rerun-btn" ${isRunning ? "disabled" : ""}>采用并重跑动作</button>` : ""}
            </div>
          ` : ""}
        </div>
      `;
      rc.querySelector(".roll-thumb").addEventListener("click", () => openLightbox(rSrc, `角色候选 ${r.id} (${formatModelTag(config, r.provider, r.model)})`));
      const adoptBtn = rc.querySelector(".adopt-char-btn");
      if (adoptBtn) {
        adoptBtn.addEventListener("click", () => handlers.onAdoptCharacter({ id: projectId, rollId: r.id, reprepare: true, rerunActions: false }));
      }
      const rerunBtn = rc.querySelector(".adopt-rerun-btn");
      if (rerunBtn) {
        rerunBtn.addEventListener("click", () => handlers.onAdoptCharacter({ id: projectId, rollId: r.id, reprepare: true, rerunActions: true }));
      }
      gal.appendChild(rc);
    }
    right0.appendChild(gal);
  } else {
    const emptyGal = document.createElement("div");
    emptyGal.className = "placeholder-box";
    emptyGal.textContent = "候选角色卡池为空，生成或抽卡后所有历史结果会保留在这里随时切换对比。";
    right0.appendChild(emptyGal);
  }
  charGrid.appendChild(right0);
  body0.appendChild(charGrid);
  sec0.appendChild(body0);
  container.appendChild(sec0);

  // ── Stage 1: 动作提示词与布局基准线 ─────────────────────────────────
  const s1 = stepsById.prepare || { id: "prepare", title: "1. 动作提示词与布局基准线", subtitle: "", status: "pending" };
  const sec1 = _createStageSection(1, s1);
  if (!atlasStates.length) {
    sec1.appendChild(_placeholder("尚未配置动作列表，将在准备阶段生成每个动作的布局基准线与提示词。"));
  } else {
    const pGrid = document.createElement("div");
    pGrid.className = "prepare-state-grid";
    for (const st of atlasStates) {
      const card = document.createElement("div");
      card.className = "prepare-card";
      const keyLabel = (st.chromaKey && (st.chromaKey.hex || st.chromaKey.kind)) || "纯色底";
      if (!st.guide && !st.promptText) {
        card.innerHTML = `
          <div class="card-head-row" style="margin-bottom:4px">
            <strong>${escapeHtml(st.state)}</strong>
            <span class="badge">${st.frames} 帧 · ${st.fps} FPS</span>
          </div>
          <div class="placeholder-strip" style="height:76px">
            <span>等待角色基准图就绪后生成布局基准线与提示词…</span>
          </div>
        `;
      } else {
        const gSrc = st.guide ? `${st.guide.url}&_v=${encodeURIComponent(bust)}` : "";
        const refBtns = (st.refs || []).map((r) => `
          <a class="btn btn--sm btn--ghost" href="${escapeHtml(r.url)}" download="${escapeHtml(r.name)}">下载${escapeHtml(r.label.split(" ")[0])}</a>
        `).join("");
        card.innerHTML = `
          <div class="card-head-row" style="margin-bottom:2px">
            <div>
              <strong>${escapeHtml(st.state)}</strong>
              <span class="field-help"> ${st.frames} 帧 · ${st.fps} FPS · 色键 ${escapeHtml(keyLabel)}</span>
            </div>
            <button type="button" class="btn btn--sm btn--accent copy-state-prompt">复制提示词</button>
          </div>
          ${gSrc ? `
            <div class="guide-preview checker-bg" title="点击放大查看布局基准线">
              <img src="${escapeHtml(gSrc)}" alt="布局基准线 ${escapeHtml(st.state)}">
            </div>
          ` : ""}
          <div class="studio-buttons" style="margin-top:0">${refBtns}</div>
          <details ${isExternalMode ? "open" : ""}>
            <summary style="cursor:pointer;font-size:12px;color:var(--muted)">${isExternalMode ? "动作生成提示词（复制给外部生图工具）" : "查看该动作生成提示词"}</summary>
            <pre class="prompt-box">${escapeHtml(st.promptText || "")}</pre>
          </details>
        `;
        if (gSrc) {
          card.querySelector(".guide-preview").addEventListener("click", () => openLightbox(gSrc, `布局基准线 · ${st.state}`));
        }
        card.querySelector(".copy-state-prompt").addEventListener("click", (ev) => copyPromptText(st.promptText || "", ev.currentTarget));
      }
      pGrid.appendChild(card);
    }
    sec1.appendChild(pGrid);
  }
  container.appendChild(sec1);

  // ── Stage 2: 动作行条带原图与独立抽卡 ───────────────────────────────
  const s2 = stepsById.generate || { id: "generate", title: "2. 动作行条带原图", subtitle: "", status: "pending" };
  const s2Actions = [];
  if (!isExternalRO && s1.status === "done") {
    if (!isExternalMode) {
      s2Actions.push({
        label: "用项目模型全部重新生成",
        cls: "btn btn--sm",
        disabled: isRunning,
        onClick: () => handlers.onRunStep("generate", projMeta.provider, projMeta.model),
      });
    }
    if (atlasStates.some((st) => st.hasRaw)) {
      s2Actions.push({
        label: "⚡ 下一步：切帧并实时渲染",
        cls: "btn btn--sm btn--accent",
        disabled: isRunning,
        onClick: () => handlers.onRunStep("extract_and_atlas"),
      });
    }
  }
  const sec2 = _createStageSection(2, s2, s2Actions);

  if (!atlasStates.length) {
    sec2.appendChild(_placeholder("尚未配置动作行，启动后各动作条带将在此逐行显示。"));
  } else {
    for (const st of atlasStates) {
      const rowCard = document.createElement("div");
      rowCard.className = "state-row-card";
      const isThisRolling = isRunning && job && job.stage === "roll_state" && job.state === st.state;
      const isGenRunning = isRunning && job && job.stage === "generate" && !st.hasRaw;

      const head = document.createElement("div");
      head.className = "card-head-row";
      head.innerHTML = `
        <div>
          <strong>动作：${escapeHtml(st.state)}</strong>
          <span class="field-help"> ${st.frames} 帧 · ${st.fps} FPS · ${st.loop ? "循环" : "单次"}</span>
        </div>
        ${renderStatusBadgeHtml(isThisRolling || isGenRunning ? "running" : (st.hasRaw ? "done" : (isExternalMode && s1.status === "done" ? "waiting_handoff" : "pending")))}
      `;
      rowCard.appendChild(head);

      // Active Strip Preview or Placeholder
      if (st.raw) {
        const rawSrc = `${st.raw.url}&_v=${encodeURIComponent(bust)}`;
        const prev = document.createElement("div");
        prev.className = "state-strip-preview checker-bg";
        prev.title = "点击灯箱放大检查条带";
        prev.innerHTML = `<img src="${escapeHtml(rawSrc)}" alt="动作条带 ${escapeHtml(st.state)}">`;
        prev.addEventListener("click", () => openLightbox(rawSrc, `当前采用动作条带 · ${st.state}`));
        rowCard.appendChild(prev);
      } else {
        const ph = document.createElement("div");
        ph.className = "placeholder-strip";
        ph.style.marginBottom = "10px";
        ph.innerHTML = `
          <strong>${escapeHtml(st.state)} 条带占位区（${st.frames} 帧横向条带）</strong>
          <span>${isThisRolling || isGenRunning ? `正在使用 ${escapeHtml(formatModelTag(config, job.provider, job.model))} 生成…` : (isExternalMode ? "请使用阶段 1 提供的提示词与布局基准线在外部生图后上传至下方" : "排队等待自动生成中…")}</span>
        `;
        rowCard.appendChild(ph);
      }

      // External Mode Upload Box (ONLY shown when project mode === "external"!)
      if (isExternalMode && !isExternalRO && s1.status === "done") {
        const extUp = document.createElement("div");
        extUp.className = "dropzone state-ext-dz";
        extUp.style.marginBottom = "10px";
        extUp.innerHTML = `
          <input type="file" accept=".png,.jpg,.jpeg,.webp" class="state-ext-file" hidden>
          <div class="studio-buttons" style="justify-content:center;margin-top:0">
            <button type="button" class="btn btn--sm btn--accent state-ext-native">系统弹窗选图上传 ${escapeHtml(st.state)} 条带</button>
            <button type="button" class="btn btn--sm btn--ghost state-ext-browse">拖拽或浏览文件…</button>
            <label class="check-row" style="margin-top:0;font-size:12px"><input type="checkbox" class="state-as-cand"> 仅加入候选池对比（暂不覆盖主条带）</label>
          </div>
          <div class="field-help state-ext-fb"></div>
          <div class="warn-box state-ext-warn" hidden></div>
        `;
        const asCandChk = extUp.querySelector(".state-as-cand");
        const warnEl = extUp.querySelector(".state-ext-warn");
        _bindImageUploadZone(extUp, ".state-ext-dz", ".state-ext-file", ".state-ext-native", ".state-ext-browse", ".state-ext-fb", async (b64) => {
          warnEl.hidden = true;
          const res = await studioPost("/studio/roll-state", {
            id: projectId,
            state: st.state,
            provider: "external",
            image: b64,
            adopt: !asCandChk.checked,
          });
          if (res.warning) {
            warnEl.textContent = res.warning;
            warnEl.hidden = false;
          }
          await handlers.onRefresh();
          return `已保存 ${st.state} 条带（${res.roll.id}）✓`;
        });
        rowCard.appendChild(extUp);
      }

      // Per-Action Gacha Bar (Available for AI mode, or external mode when user wants to switch model to draw a single action)
      if (!isExternalRO && s1.status === "done") {
        const defInit = _defaultAiProvider(config, projMeta);
        const draft = _getGachaDraft(projectId, `state::${st.state}`, defInit.provider, defInit.model, "");
        const gBar = document.createElement("div");
        gBar.className = "gacha-bar";
        gBar.innerHTML = `
          <div class="gacha-bar-head">
            <strong>🎲 动作「${escapeHtml(st.state)}」抽卡</strong>
            <span class="field-help">默认沿用初始配置模型；可临时换模型/提供方重抽该动作，不破坏当前条带</span>
          </div>
          <div class="gacha-controls">
            <div>
              <label class="field-label" style="margin-top:0">抽卡提供方</label>
              <select class="g-prov"></select>
            </div>
            <div>
              <label class="field-label" style="margin-top:0">抽卡具体模型</label>
              <select class="g-model"></select>
              <input type="text" class="g-model-custom" placeholder="自定义模型 ID" hidden style="margin-top:5px">
            </div>
            <div>
              <button type="button" class="btn btn--accent g-roll-btn" ${isRunning ? "disabled" : ""}>🎲 抽一张 ${escapeHtml(st.state)}</button>
            </div>
          </div>
          <div class="g-ext-upload" hidden style="margin-top:8px">
            <input type="file" accept=".png,.jpg,.jpeg,.webp" class="g-ext-file" hidden>
            <div class="studio-buttons" style="margin-top:0">
              <button type="button" class="btn btn--sm g-ext-native">上传外部候选条带加入对比</button>
              <button type="button" class="btn btn--sm btn--ghost g-ext-browse">浏览文件…</button>
            </div>
          </div>
          <details style="margin-top:6px">
            <summary style="cursor:pointer;font-size:12px;color:var(--muted)">微调本次动作提示词（留空则使用阶段 1 标准提示词）</summary>
            <textarea class="g-prompt" rows="2" style="margin-top:6px" placeholder="留空自动沿用阶段 1 动作提示词…">${escapeHtml(draft.prompt)}</textarea>
          </details>
          <label class="check-row" style="margin-top:6px;font-size:12px">
            <input type="checkbox" class="g-adopt" ${draft.adopt ? "checked" : ""}> 抽完自动采用并立即刷新切帧与实时渲染
          </label>
          <div class="field-help g-fb"></div>
        `;
        const provSel = gBar.querySelector(".g-prov");
        const modelSel = gBar.querySelector(".g-model");
        const customInp = gBar.querySelector(".g-model-custom");
        const promptInp = gBar.querySelector(".g-prompt");
        const adoptChk = gBar.querySelector(".g-adopt");
        const rollBtn = gBar.querySelector(".g-roll-btn");
        const extWrap = gBar.querySelector(".g-ext-upload");
        const fb = gBar.querySelector(".g-fb");

        populateProviderOptions(provSel, config, { selectedProvider: draft.provider, includeExternal: true });
        const syncStateGacha = () => {
          const pid = provSel.value;
          draft.provider = pid;
          const isExt = pid === "external";
          extWrap.hidden = !isExt;
          rollBtn.hidden = isExt;
          populateModelOptions(modelSel, customInp, config, pid, draft.model);
          draft.model = readSelectedModel(modelSel, customInp);
        };
        provSel.addEventListener("change", () => {
          draft.model = "";
          syncStateGacha();
        });
        modelSel.addEventListener("change", () => {
          customInp.hidden = modelSel.value !== CUSTOM_MODEL_VALUE;
          draft.model = readSelectedModel(modelSel, customInp);
        });
        customInp.addEventListener("input", () => { draft.model = readSelectedModel(modelSel, customInp); });
        promptInp.addEventListener("input", () => { draft.prompt = promptInp.value; });
        adoptChk.addEventListener("change", () => { draft.adopt = adoptChk.checked; });
        syncStateGacha();

        rollBtn.addEventListener("click", async () => {
          fb.textContent = `正在提交动作 ${st.state} 抽卡…`;
          try {
            await handlers.onRollState({
              id: projectId,
              state: st.state,
              provider: provSel.value,
              model: readSelectedModel(modelSel, customInp),
              promptOverride: promptInp.value.trim(),
              adopt: adoptChk.checked,
            });
          } catch (e) {
            fb.textContent = `抽卡失败：${e.message}`;
          }
        });

        _bindImageUploadZone(gBar, ".g-ext-upload", ".g-ext-file", ".g-ext-native", ".g-ext-browse", ".g-fb", async (b64) => {
          const res = await studioPost("/studio/roll-state", {
            id: projectId,
            state: st.state,
            provider: "external",
            image: b64,
            adopt: adoptChk.checked,
          });
          if (adoptChk.checked) {
            await handlers.onRunStep("extract_and_atlas");
            return `已采用外部条带（${res.roll.id}），正在自动刷新实时渲染…`;
          }
          await handlers.onRefresh();
          return `已加入 ${st.state} 候选池（${res.roll.id}）✓`;
        });
        rowCard.appendChild(gBar);
      }

      // Action Candidate Roll Gallery
      const rolls = (st.rolls && st.rolls.rolls) || [];
      if (rolls.length) {
        const galLabel = document.createElement("div");
        galLabel.className = "field-help";
        galLabel.style.marginBottom = "6px";
        galLabel.textContent = `${st.state} 候选条带卡池（共 ${rolls.length} 张）`;
        rowCard.appendChild(galLabel);
        const gal = document.createElement("div");
        gal.className = "roll-gallery";
        for (const r of rolls) {
          const rSrc = `${r.url}&_v=${encodeURIComponent(bust)}`;
          const rc = document.createElement("div");
          rc.className = `roll-card roll-card--strip ${r.active ? "is-active" : ""}`;
          rc.innerHTML = `
            <div class="roll-thumb checker-bg" title="点击放大查看">
              <img src="${escapeHtml(rSrc)}" alt="${escapeHtml(r.id)}">
            </div>
            <div class="roll-meta">
              <div class="roll-meta-top">
                <span>${escapeHtml(r.id)}</span>
                ${r.active ? `<span class="badge badge--done">当前采用</span>` : ""}
              </div>
              <div class="roll-model-tag" title="${escapeHtml(formatModelTag(config, r.provider, r.model))}">${escapeHtml(formatModelTag(config, r.provider, r.model))}</div>
              ${(!isExternalRO && !r.active && r.id !== "current") ? `
                <button type="button" class="btn btn--sm btn--accent adopt-state-btn" style="margin-top:3px" ${isRunning ? "disabled" : ""}>采用此条带并刷新实时渲染</button>
              ` : ""}
            </div>
          `;
          rc.querySelector(".roll-thumb").addEventListener("click", () => openLightbox(rSrc, `${st.state} · ${r.id} (${formatModelTag(config, r.provider, r.model)})`));
          const adoptBtn = rc.querySelector(".adopt-state-btn");
          if (adoptBtn) {
            adoptBtn.addEventListener("click", () => handlers.onAdoptState({ id: projectId, state: st.state, rollId: r.id, rebuild: true }));
          }
          gal.appendChild(rc);
        }
        rowCard.appendChild(gal);
      }

      sec2.appendChild(rowCard);
    }
  }
  container.appendChild(sec2);

  // ── Stage 3: 透明单帧切图与像素对齐 ─────────────────────────────────
  const s3 = stepsById.extract || { id: "extract", title: "3. 透明单帧切图与像素对齐", subtitle: "", status: "pending" };
  const s3Actions = (!isExternalRO && atlasStates.some((st) => st.hasRaw))
    ? [{ label: "重新切帧并更新图集", cls: "btn btn--sm btn--accent", disabled: isRunning, onClick: () => handlers.onRunStep("extract_and_atlas") }]
    : [];
  const sec3 = _createStageSection(3, s3, s3Actions);

  if (!atlasStates.length) {
    sec3.appendChild(_placeholder("完成动作条带后将在此展示切好的透明单帧序列。"));
  } else {
    for (const st of atlasStates) {
      const box = document.createElement("div");
      box.className = "state-row-card";
      box.innerHTML = `
        <div class="card-head-row" style="margin-bottom:8px">
          <strong>${escapeHtml(st.state)} · 透明单帧（${st.extractedCount} / ${st.frames} 帧）</strong>
          ${renderStatusBadgeHtml(st.extractedCount > 0 ? "done" : (s3.status === "running" ? "running" : "pending"))}
        </div>
      `;
      if (st.extractedFrames && st.extractedFrames.length) {
        const grid = document.createElement("div");
        grid.className = "extracted-frames-grid";
        for (let i = 0; i < st.extractedFrames.length; i += 1) {
          const fa = st.extractedFrames[i];
          const fSrc = `${fa.url}&_v=${encodeURIComponent(bust)}`;
          const tile = document.createElement("div");
          tile.className = "frame-tile";
          tile.title = `点击放大 ${fa.name}`;
          tile.innerHTML = `
            <div class="frame-tile-img checker-bg"><img src="${escapeHtml(fSrc)}" alt="${escapeHtml(fa.name)}" loading="lazy"></div>
            <div class="frame-tile-lbl">#${i + 1}</div>
          `;
          tile.addEventListener("click", () => openLightbox(fSrc, `${st.state} · ${fa.name}`));
          grid.appendChild(tile);
        }
        box.appendChild(grid);
      } else {
        const phRow = document.createElement("div");
        phRow.className = "placeholder-frames-row";
        for (let i = 0; i < Math.min(st.frames || 4, 12); i += 1) {
          const cell = document.createElement("div");
          cell.className = "placeholder-frame-cell checker-bg";
          cell.textContent = `帧 #${i + 1}`;
          phRow.appendChild(cell);
        }
        box.appendChild(phRow);
      }
      sec3.appendChild(box);
    }
  }
  container.appendChild(sec3);

  // ── Stage 4: 成品图集、实时动画渲染与直接导出 ──────────────────────
  const s4 = stepsById.atlas || { id: "atlas", title: "4. 成品图集、实时渲染与直接导出", subtitle: "", status: "pending" };
  const s4Actions = (!isExternalRO && s3.status === "done")
    ? [{ label: "重新合成图集", cls: "btn btn--sm", disabled: isRunning, onClick: () => handlers.onRunStep("atlas") }]
    : [];
  const sec4 = _createStageSection(4, s4, s4Actions);

  if (data.player) {
    const liveHost = document.createElement("div");
    sec4.appendChild(liveHost);
    renderLiveAtlasStudio(liveHost, projectId, data.player, {
      isExternalRO,
      cacheBust: bust,
    });
  } else {
    sec4.appendChild(_placeholder(
      s4.status === "running"
        ? "正在合成最终透明精灵图集并准备实时动画渲染…"
        : "切帧完成后将在此自动合成 sprite-sheet-alpha.png 并开启全动作实时动画渲染与一键导出。"
    ));
  }
  container.appendChild(sec4);
}

function _createStageSection(num, step, actions = []) {
  const sec = document.createElement("section");
  sec.id = `stage-${step.id}`;
  sec.className = `stage-section ${step.status === "running" ? "is-running" : (step.status === "waiting_handoff" ? "is-waiting" : "")}`;
  const head = document.createElement("div");
  head.className = "stage-section-head";
  head.innerHTML = `
    <div>
      <h2><span class="stage-num">${num}</span>${escapeHtml((step.title || "").replace(/^\d+\.\s*/, ""))}</h2>
      <p class="field-help">${escapeHtml(step.subtitle || "")}</p>
    </div>
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap" class="stage-head-right">
      ${renderStatusBadgeHtml(step.status)}
    </div>
  `;
  const right = head.querySelector(".stage-head-right");
  for (const act of actions) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = act.cls || "btn btn--sm";
    b.textContent = act.label;
    b.disabled = Boolean(act.disabled);
    b.addEventListener("click", act.onClick);
    right.appendChild(b);
  }
  sec.appendChild(head);
  return sec;
}

function _placeholder(text) {
  const el = document.createElement("div");
  el.className = "placeholder-box";
  el.textContent = text;
  return el;
}

function _bindImageUploadZone(scopeEl, dzSel, fileSel, nativeSel, browseSel, fbSel, onBase64) {
  const dz = scopeEl.querySelector(dzSel);
  const inp = scopeEl.querySelector(fileSel);
  const nativeBtn = scopeEl.querySelector(nativeSel);
  const browseBtn = scopeEl.querySelector(browseSel);
  const fb = scopeEl.querySelector(fbSel);
  if (!dz || !inp) return;

  const runUpload = async (b64) => {
    if (fb) fb.textContent = "正在上传并处理…";
    try {
      const msg = await onBase64(b64);
      if (fb) fb.textContent = msg || "上传完成 ✓";
    } catch (e) {
      if (fb) fb.textContent = `上传失败：${e.message}`;
    }
  };
  if (browseBtn) browseBtn.addEventListener("click", () => inp.click());
  inp.addEventListener("change", async () => {
    if (inp.files && inp.files[0]) await runUpload(await readFileAsBase64(inp.files[0]));
  });
  if (nativeBtn) {
    nativeBtn.addEventListener("click", async () => {
      try {
        const picked = await studioPost("/studio/pick", { kind: "image", multiple: false });
        if (!picked.cancelled && picked.base64) await runUpload(picked.base64);
      } catch (e) {
        if (e.code === "unsupported-platform") inp.click();
        else if (fb) fb.textContent = e.message;
      }
    });
  }
  dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("is-dragover"); });
  dz.addEventListener("dragleave", () => dz.classList.remove("is-dragover"));
  dz.addEventListener("drop", async (e) => {
    e.preventDefault();
    dz.classList.remove("is-dragover");
    const f = e.dataTransfer?.files?.[0];
    if (f) await runUpload(await readFileAsBase64(f));
  });
}

// Fallback Read-Only Inspector for external Route B / C / Logo / Scene directories
function renderLegacyReadonlyInspector(data, handlers) {
  const proj = data.project || {};
  const steps = data.steps || [];
  const vsPanel = document.getElementById("video-set-items");
  const vsGrid = document.getElementById("video-set-grid");
  if (Array.isArray(data.items) && data.items.length) {
    vsPanel.hidden = false;
    vsGrid.innerHTML = "";
    for (const item of data.items) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `item-chip ${item.name === data.selectedItem ? "is-active" : ""}`;
      btn.textContent = `${item.name} ${item.hasLoop ? "✓" : (item.hasClip ? "●" : "○")}`;
      btn.addEventListener("click", () => handlers.onSelectItem(item.name));
      vsGrid.appendChild(btn);
    }
  } else {
    vsPanel.hidden = true;
  }

  renderFlowStepper(document.getElementById("flow-stepper"), steps, steps[0]?.id, (sid) => {
    const el = document.getElementById(`legacy-step-${sid}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  document.getElementById("handoff-container").innerHTML = "";
  renderSpritePlayer(document.getElementById("sprite-player-container"), data.player);

  const detail = document.getElementById("step-detail-container");
  detail.innerHTML = "";
  for (const st of steps) {
    const sec = document.createElement("div");
    sec.id = `legacy-step-${st.id}`;
    sec.style.marginBottom = "18px";
    sec.innerHTML = `
      <div class="card-head-row">
        <div><strong>${escapeHtml(st.title)}</strong> <span class="field-help">${escapeHtml(st.subtitle || "")}</span></div>
        ${renderStatusBadgeHtml(st.status)}
      </div>
      <div class="artifact-grid"></div>
    `;
    const grid = sec.querySelector(".artifact-grid");
    for (const art of st.artifacts || []) {
      if (art.kind === "video") {
        const vbox = document.createElement("div");
        vbox.className = "video-player-box";
        vbox.innerHTML = `<video controls preload="metadata" src="${escapeHtml(art.url)}"></video>`;
        sec.insertBefore(vbox, grid);
      } else {
        grid.appendChild(renderArtifactCard(art, proj.id));
      }
    }
    if (!grid.children.length) grid.remove();
    detail.appendChild(sec);
  }
}
