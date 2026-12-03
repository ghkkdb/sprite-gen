// SPDX-License-Identifier: Apache-2.0
// studio/runner.js — 路线 A 新建项目表单、二级模型提交与动作预设

const ROUTE_A_ACTION_CATALOG = [
  { key: "idle", label: "待机 idle", frames: 4, fps: 4, loop: true, checked: true, action: "subtle breathing and blinking" },
  { key: "attack", label: "攻击 attack", frames: 4, fps: 8, loop: false, checked: true, action: "simple windup, strike, recovery attack pose sequence with no detached effects" },
  { key: "jump", label: "跳跃 jump", frames: 4, fps: 8, loop: false, checked: true, action: "jump arc through body position only" },
  { key: "wave", label: "挥手 wave", frames: 4, fps: 6, loop: false, checked: true, action: "friendly hand wave gesture; arm changes clearly while feet stay planted" },
  { key: "walk", label: "行走 walk", frames: 6, fps: 8, loop: true, checked: false, action: "steady walking cycle matching the character proportions" },
  { key: "run", label: "奔跑 run", frames: 6, fps: 10, loop: true, checked: false, action: "energetic running stride matching the character proportions" },
  { key: "hurt", label: "受击 hurt", frames: 2, fps: 8, loop: false, checked: false, action: "brief recoil hit reaction pose and recovery" },
  { key: "death", label: "死亡 death", frames: 4, fps: 8, loop: false, checked: false, action: "collapse defeat pose staying clear inside the frame" },
];

function appendActionCard(grid, preset) {
  const box = document.createElement("div");
  box.className = "motion-box";
  box.dataset.stateKey = preset.key;
  box.innerHTML = `
    <div class="motion-box-head">
      <label class="check-row" style="margin-top:0">
        <input type="checkbox" class="act-enable" ${preset.checked ? "checked" : ""}>
        <span>${escapeHtml(preset.label || preset.key)}</span>
      </label>
      <label class="check-row" style="margin-top:0;font-size:12px">
        <input type="checkbox" class="act-loop" ${preset.loop ? "checked" : ""}> 循环
      </label>
    </div>
    <div class="motion-nums">
      <div><label>帧数 (1-16)<input type="number" class="act-frames" min="1" max="16" value="${preset.frames || 4}"></label></div>
      <div><label>帧率 FPS<input type="number" class="act-fps" min="1" max="60" value="${preset.fps || 6}"></label></div>
    </div>
    <input type="text" class="act-desc" maxlength="500" value="${escapeHtml(preset.action || preset.key)}" placeholder="动作描述（英文更佳）">
  `;
  grid.appendChild(box);
}

function setupImageDropzone({ dropzoneId, fileInputId, nativeBtnId, browserBtnId, previewImgId, placeholderId, fileNameId }) {
  const dz = document.getElementById(dropzoneId);
  const inp = document.getElementById(fileInputId);
  const nativeBtn = document.getElementById(nativeBtnId);
  const browserBtn = document.getElementById(browserBtnId);
  const prevImg = document.getElementById(previewImgId);
  const placeholder = document.getElementById(placeholderId);
  const nameEl = document.getElementById(fileNameId);
  const holder = { base64: "" };

  const setPicked = (b64, name, mime = "image/png") => {
    holder.base64 = b64;
    if (prevImg) {
      prevImg.src = `data:${mime};base64,${b64}`;
      prevImg.hidden = false;
    }
    if (placeholder) placeholder.hidden = true;
    if (nameEl) nameEl.textContent = name || "已选图片";
  };

  if (browserBtn && inp) browserBtn.addEventListener("click", () => inp.click());
  if (inp) {
    inp.addEventListener("change", async () => {
      const f = inp.files && inp.files[0];
      if (!f) return;
      setPicked(await readFileAsBase64(f), f.name, f.type || "image/png");
    });
  }
  if (nativeBtn) {
    nativeBtn.addEventListener("click", async () => {
      try {
        const picked = await studioPost("/studio/pick", { kind: "image", multiple: false });
        if (!picked.cancelled && picked.base64) {
          setPicked(picked.base64, picked.fileName || "已选图片", picked.mimeType || "image/png");
        }
      } catch (e) {
        if (e.code === "unsupported-platform" && inp) inp.click();
        else alert(e.message);
      }
    });
  }
  if (dz) {
    dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("is-dragover"); });
    dz.addEventListener("dragleave", () => dz.classList.remove("is-dragover"));
    dz.addEventListener("drop", async (e) => {
      e.preventDefault();
      dz.classList.remove("is-dragover");
      const f = e.dataTransfer?.files?.[0];
      if (f) setPicked(await readFileAsBase64(f), f.name, f.type || "image/png");
    });
  }
  return holder;
}

function initCreateForms({ onJobStarted, onRefreshAgy }) {
  const aGrid = document.getElementById("a-actions-grid");
  aGrid.innerHTML = "";
  for (const preset of ROUTE_A_ACTION_CATALOG) appendActionCard(aGrid, preset);

  const addCustomBtn = document.getElementById("a-add-custom-state");
  addCustomBtn.addEventListener("click", () => {
    let row = document.getElementById("custom-state-adder");
    if (row) { row.querySelector("input").focus(); return; }
    row = document.createElement("div");
    row.id = "custom-state-adder";
    row.className = "studio-buttons";
    row.style.marginBottom = "10px";
    row.innerHTML = `
      <input type="text" id="new-custom-state-name" style="width:170px" placeholder="英文动作名如 dash" pattern="[A-Za-z0-9][A-Za-z0-9_\\-]{0,31}">
      <button type="button" class="btn btn--sm btn--accent" id="confirm-custom-state">添加</button>
      <button type="button" class="btn btn--sm btn--ghost" id="cancel-custom-state">取消</button>
    `;
    aGrid.before(row);
    row.querySelector("#cancel-custom-state").addEventListener("click", () => row.remove());
    row.querySelector("#confirm-custom-state").addEventListener("click", () => {
      const val = row.querySelector("#new-custom-state-name").value.trim().toLowerCase();
      if (!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(val)) {
        alert("动作名称须为英文、数字、下划线或连字符。");
        return;
      }
      if (aGrid.querySelector(`[data-state-key="${val}"]`)) {
        alert("该动作名称已存在。");
        return;
      }
      appendActionCard(aGrid, { key: val, label: val, frames: 4, fps: 8, loop: true, checked: true, action: val });
      row.remove();
    });
  });

  const aUploadGrp = document.getElementById("a-upload-group");
  const aPromptGrp = document.getElementById("a-prompt-group");
  const aImageOnlyBtn = document.getElementById("a-submit-image");
  for (const r of document.querySelectorAll('input[name="a-source"]')) {
    r.addEventListener("change", () => {
      const byPrompt = r.value === "prompt" && r.checked;
      aUploadGrp.hidden = byPrompt;
      aPromptGrp.hidden = !byPrompt;
      aImageOnlyBtn.hidden = !byPrompt;
    });
  }

  const refreshAgyBtn = document.getElementById("a-refresh-agy");
  if (refreshAgyBtn && onRefreshAgy) {
    refreshAgyBtn.addEventListener("click", async () => {
      refreshAgyBtn.disabled = true;
      refreshAgyBtn.textContent = "读取中…";
      try {
        await onRefreshAgy();
      } finally {
        refreshAgyBtn.disabled = false;
        refreshAgyBtn.textContent = "刷新";
      }
    });
  }

  const aDrop = setupImageDropzone({
    dropzoneId: "a-dropzone",
    fileInputId: "a-character-file",
    nativeBtnId: "a-pick-native",
    browserBtnId: "a-pick-browser",
    previewImgId: "a-preview-img",
    placeholderId: "a-drop-placeholder",
    fileNameId: "a-file-name",
  });

  document.getElementById("form-atlas").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const imageOnly = ev.submitter && ev.submitter.value === "image";
    const source = document.querySelector('input[name="a-source"]:checked')?.value || "upload";
    const projectId = document.getElementById("a-project-id").value.trim();
    const provider = document.getElementById("a-provider").value;
    const model = readSelectedModel(
      document.getElementById("a-model-select"),
      document.getElementById("a-model-custom")
    );
    const prompt = source === "prompt" ? document.getElementById("a-prompt").value.trim() : "";
    const image = source === "upload" ? aDrop.base64 : "";
    const pixelUnfake = document.getElementById("a-pixel-unfake").checked;

    const states = {};
    if (!imageOnly) {
      for (const box of aGrid.querySelectorAll(".motion-box")) {
        if (!box.querySelector(".act-enable").checked) continue;
        const key = box.dataset.stateKey;
        states[key] = {
          frames: Number(box.querySelector(".act-frames").value || 4),
          fps: Number(box.querySelector(".act-fps").value || 6),
          loop: box.querySelector(".act-loop").checked,
          action: box.querySelector(".act-desc").value.trim(),
        };
      }
    }

    try {
      await studioPost("/studio/start", {
        id: projectId,
        provider,
        model,
        imageOnly,
        pixelUnfake,
        prompt,
        image,
        states,
      });
      await onJobStarted(projectId);
    } catch (e) {
      alert(e.message);
    }
  });
}
