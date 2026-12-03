// SPDX-License-Identifier: Apache-2.0
// studio/handoff.js — 外部手动接力工作台（Gemini App 网页版 / ChatGPT / 可灵 / 即梦）

function renderHandoffWorkbench(container, data, { onRefresh, onRunStep, onContinueVideo, onSwitchStep }) {
  container.innerHTML = "";
  const cards = data.handoffCards || [];
  if (!cards.length) return;
  const project = data.project || {};
  const isExternalRO = Boolean(project.external);
  const projectId = project.id;

  const wrap = document.createElement("section");
  wrap.className = "studio-card";
  const isWaiting = project.status === "waiting_handoff";
  wrap.innerHTML = `
    <div class="card-head-row">
      <div>
        <h2>${isWaiting ? "外部手动接力工作台（等待你拿着提示词去生成并回传）" : "提示词与外部接力材料"}</h2>
        <p class="field-help">你可以复制以下提示词并附上参考图，在 Gemini App 网页版 / ChatGPT / 可灵 / 即梦 / Claude 等工具中生成后上传回工作台，后续抠图与合成全自动完成。</p>
      </div>
    </div>
    <div class="handoff-list"></div>
  `;
  const list = wrap.querySelector(".handoff-list");

  for (const card of cards) {
    if (card.kind === "character-image") {
      list.appendChild(_buildCharacterHandoffCard(card, projectId, isExternalRO, onRefresh));
    } else if (card.kind === "atlas-state") {
      list.appendChild(_buildAtlasStateHandoffCard(card, projectId, isExternalRO, onRefresh));
    } else if (card.kind === "video-clip") {
      list.appendChild(_buildVideoHandoffCard(card, projectId, isExternalRO, onRefresh, onContinueVideo));
    } else if (card.kind === "pixel-grid") {
      list.appendChild(_buildPixelGridHandoffCard(card, projectId, isExternalRO, onRefresh, onSwitchStep));
    }
  }

  // Downstream trigger bar for Route A external mode when at least 1 raw strip exists
  if (!isExternalRO && project.route === "atlas") {
    const anyRaw = cards.some((c) => c.kind === "atlas-state" && c.hasRaw);
    if (anyRaw) {
      const bar = document.createElement("div");
      bar.className = "studio-buttons";
      bar.innerHTML = `
        <button type="button" class="btn btn--accent" id="handoff-run-extract">下一步：自动抠图切帧 (extract)</button>
        <button type="button" class="btn" id="handoff-run-atlas">直接合成最终图集 (compose-atlas)</button>
      `;
      bar.querySelector("#handoff-run-extract").addEventListener("click", () => onRunStep("extract"));
      bar.querySelector("#handoff-run-atlas").addEventListener("click", () => onRunStep("atlas"));
      wrap.appendChild(bar);
    }
  }

  container.appendChild(wrap);
}

function _buildCharacterHandoffCard(card, projectId, isExternalRO, onRefresh) {
  const el = document.createElement("div");
  el.className = "handoff-card";
  el.innerHTML = `
    <div class="card-head-row">
      <strong>步骤 0 · 角色基准图生成</strong>
      ${renderStatusBadgeHtml(card.hasCharacter ? "done" : "waiting_handoff")}
    </div>
    <p class="field-help">复制下面这段角色生成提示词到 Gemini App / ChatGPT，下载纯绿背景角色图后传回此处：</p>
    <pre class="prompt-box">${escapeHtml(card.promptText || "")}</pre>
    <div class="studio-buttons">
      <button type="button" class="btn btn--sm btn--accent copy-btn">一键复制角色提示词</button>
    </div>
    ${isExternalRO ? "" : `
      <div class="dropzone char-upload-zone" style="margin-top:12px">
        <input type="file" accept=".png,.jpg,.jpeg,.webp" class="char-file-inp" hidden>
        <p class="field-help">上传生成好的角色图后，将自动执行 <code>prepare</code> 准备全部动作行提示词。</p>
        <div class="studio-buttons" style="justify-content:center">
          <button type="button" class="btn btn--sm char-pick-native">系统弹窗选图</button>
          <button type="button" class="btn btn--sm btn--ghost char-pick-file">浏览文件…</button>
        </div>
        <div class="upload-feedback field-help"></div>
      </div>
    `}
  `;
  el.querySelector(".copy-btn").addEventListener("click", (ev) => copyPromptText(card.promptText || "", ev.currentTarget));
  if (!isExternalRO) {
    const inp = el.querySelector(".char-file-inp");
    const fb = el.querySelector(".upload-feedback");
    const uploadB64 = async (b64) => {
      fb.textContent = "正在上传并运行 prepare…";
      try {
        const res = await studioPost("/studio/upload-raw", { id: projectId, state: "__character__", image: b64 });
        fb.textContent = res.warning || "角色基准图上传完成！";
        await onRefresh();
      } catch (e) {
        fb.textContent = `上传失败：${e.message}`;
      }
    };
    el.querySelector(".char-pick-file").addEventListener("click", () => inp.click());
    inp.addEventListener("change", async () => {
      if (inp.files && inp.files[0]) uploadB64(await readFileAsBase64(inp.files[0]));
    });
    el.querySelector(".char-pick-native").addEventListener("click", async () => {
      try {
        const picked = await studioPost("/studio/pick", { kind: "image", multiple: false });
        if (!picked.cancelled && picked.base64) await uploadB64(picked.base64);
      } catch (e) {
        if (e.code === "unsupported-platform") inp.click();
        else fb.textContent = e.message;
      }
    });
  }
  return el;
}

function _buildAtlasStateHandoffCard(card, projectId, isExternalRO, onRefresh) {
  const el = document.createElement("div");
  el.className = "handoff-card";
  const keyText = (card.chromaKey && (card.chromaKey.hex || card.chromaKey.kind)) || "纯色底";
  const refsHtml = (card.refs || []).map((r) => `
    <div class="ref-pill">
      <div class="checker-bg"><img src="${escapeHtml(r.url)}" alt="${escapeHtml(r.label)}"></div>
      <div style="font-size:11.5px;font-weight:600">${escapeHtml(r.label)}</div>
      <div style="display:flex;gap:4px">
        <a class="btn btn--sm btn--ghost" href="${escapeHtml(r.url)}" download="${escapeHtml(r.name)}">下载</a>
        <button type="button" class="btn btn--sm btn--ghost reveal-ref-btn" data-rel="${escapeHtml(r.relPath)}">定位</button>
      </div>
    </div>
  `).join("");

  el.innerHTML = `
    <div class="card-head-row">
      <div>
        <strong>动作行：${escapeHtml(card.state)}</strong>
        <span class="field-help">${card.frames} 帧条带 · ${card.fps} FPS · 要求色键底色：${escapeHtml(keyText)}</span>
      </div>
      ${renderStatusBadgeHtml(card.hasRaw ? "done" : "waiting_handoff")}
    </div>
    ${refsHtml ? `<div class="ref-strip">${refsHtml}</div>` : ""}
    <pre class="prompt-box">${escapeHtml(card.promptText || "")}</pre>
    <div class="studio-buttons">
      <button type="button" class="btn btn--sm btn--accent copy-btn">一键复制提示词</button>
      ${card.raw ? `<a class="btn btn--sm" href="${escapeHtml(card.raw.url)}" download="${escapeHtml(card.raw.name)}">查看当前原图条带</a>` : ""}
    </div>
    ${isExternalRO ? "" : `
      <div class="dropzone state-dropzone" style="margin-top:10px">
        <input type="file" accept=".png,.jpg,.jpeg,.webp" class="state-file-inp" hidden>
        <div class="studio-buttons" style="justify-content:center;margin-top:0">
          <button type="button" class="btn btn--sm state-pick-native">弹窗选图上传条带</button>
          <button type="button" class="btn btn--sm btn--ghost state-pick-file">拖拽或浏览文件…</button>
          <label class="check-row" style="margin-top:0"><input type="checkbox" class="as-take-chk"> 作为额外候选 Take 保存（不覆盖主条带）</label>
        </div>
        <div class="upload-feedback field-help"></div>
        <div class="checker-warn warn-box" hidden></div>
      </div>
    `}
  `;
  el.querySelector(".copy-btn").addEventListener("click", (ev) => copyPromptText(card.promptText || "", ev.currentTarget));
  for (const b of el.querySelectorAll(".reveal-ref-btn")) {
    b.addEventListener("click", () => studioPost("/studio/reveal", { id: projectId, path: b.dataset.rel }).catch((e) => alert(e.message)));
  }

  if (!isExternalRO) {
    const dz = el.querySelector(".state-dropzone");
    const inp = el.querySelector(".state-file-inp");
    const takeChk = el.querySelector(".as-take-chk");
    const fb = el.querySelector(".upload-feedback");
    const warnBox = el.querySelector(".checker-warn");

    const handleUpload = async (fileOrB64, isB64 = false) => {
      fb.textContent = "正在上传动作条带…";
      warnBox.hidden = true;
      try {
        const b64 = isB64 ? fileOrB64 : await readFileAsBase64(fileOrB64);
        const res = await studioPost("/studio/upload-raw", {
          id: projectId,
          state: card.state,
          image: b64,
          asTake: Boolean(takeChk.checked),
        });
        fb.textContent = `已保存至 ${res.relPath}`;
        if (res.warning) {
          warnBox.textContent = res.warning;
          warnBox.hidden = false;
        }
        await onRefresh();
      } catch (e) {
        fb.textContent = `上传失败：${e.message}`;
      }
    };

    el.querySelector(".state-pick-file").addEventListener("click", () => inp.click());
    inp.addEventListener("change", () => { if (inp.files && inp.files[0]) handleUpload(inp.files[0]); });
    el.querySelector(".state-pick-native").addEventListener("click", async () => {
      try {
        const picked = await studioPost("/studio/pick", { kind: "image", multiple: false });
        if (!picked.cancelled && picked.base64) await handleUpload(picked.base64, true);
      } catch (e) {
        if (e.code === "unsupported-platform") inp.click();
        else fb.textContent = e.message;
      }
    });
    dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("is-dragover"); });
    dz.addEventListener("dragleave", () => dz.classList.remove("is-dragover"));
    dz.addEventListener("drop", (e) => {
      e.preventDefault();
      dz.classList.remove("is-dragover");
      const f = e.dataTransfer?.files?.[0];
      if (f) handleUpload(f);
    });
  }
  return el;
}

function _buildVideoHandoffCard(card, projectId, isExternalRO, onRefresh, onContinueVideo) {
  const el = document.createElement("div");
  el.className = "handoff-card";
  const pinHint = card.lastFrameRule === "canvas"
    ? "若外部视频工具支持指定尾帧（首尾帧图生视频），请将 canvas.png 同时设为首帧与尾帧以形成无缝闭环。"
    : (card.lastFrameRule === "black" ? "特效动作建议将 canvas.end.png（纯黑）设为尾帧。" : "自由动作只需将 canvas.png 作为首帧即可。");
  const refsHtml = (card.refs || []).map((r) => `
    <div class="ref-pill">
      <div class="checker-bg"><img src="${escapeHtml(r.url)}" alt="${escapeHtml(r.label)}"></div>
      <div style="font-size:11.5px;font-weight:600">${escapeHtml(r.label)}</div>
      <div style="display:flex;gap:4px">
        <a class="btn btn--sm btn--ghost" href="${escapeHtml(r.url)}" download="${escapeHtml(r.name)}">下载</a>
        <button type="button" class="btn btn--sm btn--ghost reveal-ref-btn" data-rel="${escapeHtml(r.relPath)}">定位</button>
      </div>
    </div>
  `).join("");

  el.innerHTML = `
    <div class="card-head-row">
      <div>
        <strong>视频外部接力 · ${escapeHtml(card.direction || "")} ${escapeHtml(card.state || "")}</strong>
        <span class="field-help">建议时长 ${card.duration || 4} 秒 · ${escapeHtml(pinHint)}</span>
      </div>
      ${renderStatusBadgeHtml(card.hasClip ? "done" : "waiting_handoff")}
    </div>
    ${refsHtml ? `<div class="ref-strip">${refsHtml}</div>` : ""}
    <pre class="prompt-box">${escapeHtml(card.promptText || "")}</pre>
    <div class="studio-buttons">
      <button type="button" class="btn btn--sm btn--accent copy-btn">一键复制视频提示词</button>
    </div>
    ${isExternalRO ? "" : `
      <div class="dropzone video-dropzone" style="margin-top:12px">
        <input type="file" accept=".mp4,.mov,.webm,video/*" class="vid-file-inp" hidden>
        <div class="studio-buttons" style="justify-content:center;margin-top:0">
          <button type="button" class="btn btn--sm vid-pick-native">系统弹窗选 MP4 视频</button>
          <button type="button" class="btn btn--sm btn--ghost vid-pick-file">拖拽或浏览视频文件…</button>
          ${card.hasClip ? `<button type="button" class="btn btn--sm btn--accent vid-continue-btn">下一步：自动抽帧抠图与循环裁切</button>` : ""}
        </div>
        <div class="upload-feedback field-help"></div>
      </div>
    `}
  `;
  el.querySelector(".copy-btn").addEventListener("click", (ev) => copyPromptText(card.promptText || "", ev.currentTarget));
  for (const b of el.querySelectorAll(".reveal-ref-btn")) {
    b.addEventListener("click", () => studioPost("/studio/reveal", { id: projectId, path: b.dataset.rel }).catch((e) => alert(e.message)));
  }

  if (!isExternalRO) {
    const dz = el.querySelector(".video-dropzone");
    const inp = el.querySelector(".vid-file-inp");
    const fb = el.querySelector(".upload-feedback");
    const contBtn = el.querySelector(".vid-continue-btn");
    if (contBtn) contBtn.addEventListener("click", () => onContinueVideo(card.item));

    const handleVideoFile = async (file) => {
      fb.textContent = `正在上传 ${file.name} (${formatBytes(file.size)})…`;
      try {
        await studioUploadVideoBinary(projectId, card.item, file);
        fb.textContent = "已上传 clip.mp4！点击「下一步：自动抽帧抠图与循环裁切」即可生成透明循环。";
        await onRefresh();
      } catch (e) {
        fb.textContent = `上传失败：${e.message}`;
      }
    };

    el.querySelector(".vid-pick-file").addEventListener("click", () => inp.click());
    inp.addEventListener("change", () => { if (inp.files && inp.files[0]) handleVideoFile(inp.files[0]); });
    el.querySelector(".vid-pick-native").addEventListener("click", async () => {
      try {
        const picked = await studioPost("/studio/pick", { kind: "video", multiple: false });
        if (!picked.cancelled && picked.files && picked.files[0]) {
          fb.textContent = "正在导入所选视频…";
          await studioUploadPickedVideo(projectId, card.item, picked.files[0]);
          fb.textContent = "已导入 clip.mp4！";
          await onRefresh();
        }
      } catch (e) {
        if (e.code === "unsupported-platform") inp.click();
        else fb.textContent = e.message;
      }
    });
    dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("is-dragover"); });
    dz.addEventListener("dragleave", () => dz.classList.remove("is-dragover"));
    dz.addEventListener("drop", (e) => {
      e.preventDefault();
      dz.classList.remove("is-dragover");
      const f = e.dataTransfer?.files?.[0];
      if (f) handleVideoFile(f);
    });
  }
  return el;
}

function _buildPixelGridHandoffCard(card, projectId, isExternalRO, onRefresh, onSwitchStep) {
  const el = document.createElement("div");
  el.className = "handoff-card";
  const fullPrompt = `${card.systemPrompt ? `[System Prompt]\n${card.systemPrompt}\n\n` : ""}${card.promptText || ""}`;
  el.innerHTML = `
    <div class="card-head-row">
      <div>
        <strong>像素网格外部接力 · ${card.size}×${card.size} (${escapeHtml(card.answerFormat)})</strong>
        <span class="field-help">复制提示词让 Claude / Gemini App / ChatGPT 生成 <code>pixels</code> 或 <code>json</code> 文本矩阵，然后粘贴回来。</span>
      </div>
    </div>
    <pre class="prompt-box">${escapeHtml(fullPrompt)}</pre>
    <div class="studio-buttons">
      <button type="button" class="btn btn--sm btn--accent copy-full-btn">一键复制完整提示词（含系统设定）</button>
      <button type="button" class="btn btn--sm copy-user-btn">仅复制绘制提示词</button>
    </div>
    ${card.repairPrompt ? `
      <div class="warn-box" style="margin-top:10px">
        <strong>检测到断行错误，可直接把下方修复提示词发给同一个对话修复：</strong>
        <pre class="prompt-box" style="margin-top:6px">${escapeHtml(card.repairPrompt)}</pre>
        <button type="button" class="btn btn--sm copy-repair-btn" style="margin-top:6px">复制断行修复提示词</button>
      </div>
    ` : ""}
    ${isExternalRO ? "" : `
      <div style="margin-top:12px">
        <label class="field-label">粘贴模型返回的像素网格文本</label>
        <textarea class="grid-paste-box" rows="6" placeholder="粘贴包含 PALETTE ... FRAME ... END 的代码块，或直接粘贴纯 chargrid/json 内容"></textarea>
        <div class="studio-buttons">
          <button type="button" class="btn btn--accent submit-grid-btn">解析渲染并运行 G1–G8 质检</button>
          <input type="file" accept=".txt,.md,.json" class="grid-file-inp" hidden>
          <button type="button" class="btn btn--sm btn--ghost load-grid-file-btn">从文本文件导入…</button>
        </div>
        <div class="grid-feedback field-help"></div>
      </div>
    `}
  `;
  el.querySelector(".copy-full-btn").addEventListener("click", (ev) => copyPromptText(fullPrompt, ev.currentTarget));
  el.querySelector(".copy-user-btn").addEventListener("click", (ev) => copyPromptText(card.promptText || "", ev.currentTarget));
  const repBtn = el.querySelector(".copy-repair-btn");
  if (repBtn) repBtn.addEventListener("click", (ev) => copyPromptText(card.repairPrompt || "", ev.currentTarget));

  if (!isExternalRO) {
    const ta = el.querySelector(".grid-paste-box");
    const fb = el.querySelector(".grid-feedback");
    const inp = el.querySelector(".grid-file-inp");
    el.querySelector(".load-grid-file-btn").addEventListener("click", () => inp.click());
    inp.addEventListener("change", async () => {
      if (inp.files && inp.files[0]) {
        ta.value = await inp.files[0].text();
      }
    });
    el.querySelector(".submit-grid-btn").addEventListener("click", async () => {
      const txt = ta.value.trim();
      if (!txt) { fb.textContent = "请先粘贴像素网格内容。"; return; }
      fb.textContent = "正在解析并执行 G1–G8 机械质检…";
      try {
        const res = await studioPost("/studio/submit-grid", { id: projectId, text: txt });
        if (!res.ok) {
          fb.textContent = "G1 解析失败：请查看下方修复提示词或检查行列长度。";
          await onRefresh("gates");
        } else {
          fb.textContent = res.gatesPassed
            ? "G1–G8 全部通过！已生成真像素 PNG 与动图。"
            : "网格已成功渲染！部分质检项未通过，请查看门禁详情。";
          await onRefresh("output");
        }
      } catch (e) {
        fb.textContent = `提交失败：${e.message}`;
      }
    });
  }
  return el;
}
