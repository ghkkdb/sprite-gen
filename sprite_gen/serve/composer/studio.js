// SPDX-License-Identifier: Apache-2.0
"use strict";

const byId = (id) => document.getElementById(id);
const generation = byId("generation");
const existing = byId("existing");
const character = byId("character");
const preview = byId("preview-image");
const errorBox = byId("job-error");
const phases = {
  auth: "检查 Codex 登录", base: "生成角色图", prepare: "准备动作和参考图",
  generate: "生成动作原图（逐组运行）", extract: "抠图并分离透明帧", atlas: "合成透明图集",
};
const names = { idle: "待机", attack: "攻击", jump: "跳跃", wave: "挥手" };
const examples = {
  idle: "例如：轻微呼吸、眨眼", attack: "例如：蓄力、挥击、收招",
  jump: "例如：下蹲、起跳、落地", wave: "例如：站在原地抬手挥动",
};
let latestJob = null;
let pending = false;
let previewUrl = "";
let displayedJob = "";

async function api(action, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Sprite-Studio": "1" },
    body: JSON.stringify(body),
  };
  const response = await fetch(`/studio/${action}`, { ...options, cache: "no-store" });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `请求失败（${response.status}）`);
  return data;
}

function setPreview(src) {
  preview.hidden = !src;
  byId("preview-empty").hidden = Boolean(src);
  if (src) preview.src = src;
  else preview.removeAttribute("src");
}

function explain(message) {
  if (message.includes("not found on PATH")) return "后台找不到 Codex CLI。请安装 Codex CLI 或从能运行 Codex 的 PowerShell 启动工作台。";
  if (message.includes("not logged in")) return "后台的 Codex 登录不可用。请在本机 PowerShell 用 codex login 完成 ChatGPT 登录后重试。";
  return message;
}

function showError(message) {
  errorBox.textContent = explain(message);
  errorBox.hidden = false;
}

function renderJob(job) {
  latestJob = job;
  const running = job?.status === "running";
  byId("job-progress").hidden = !running;
  generation.querySelectorAll("button[type=submit]").forEach((button) => { button.disabled = running || pending; });
  existing.querySelector('[value="resume"]').disabled = running || pending;
  if (!job) return;
  const signature = `${job.id}/${job.status}/${job.stage}`;
  if (signature === displayedJob) return;
  displayedJob = signature;
  byId("job-status").textContent = job.status === "done" ? `${job.id} · 生成完成`
    : job.status === "failed" ? `${job.id} · ${phases[job.stage]}失败`
    : `${job.id} · 正在${phases[job.stage]}…`;
  errorBox.hidden = true;
  if (job.status === "failed") {
    showError(job.error);
    if (!job.imageOnly) byId("existing-id").value = job.id;
  }
  const done = job.status === "done";
  byId("open-curation").hidden = !done || job.imageOnly;
  const download = byId("download-image");
  download.hidden = !done;
  if (done) {
    const query = new URLSearchParams({ id: job.id, updated: Date.now() });
    const path = `/studio/${job.imageOnly ? "character" : "atlas"}.png?${query}`;
    setPreview(path);
    download.href = path;
    download.download = job.imageOnly ? `${job.id}.png` : `${job.id}-atlas.png`;
    byId("existing-id").value = job.id;
  }
}

function renderActions(presets) {
  for (const [name, preset] of Object.entries(presets)) {
    const row = document.createElement("fieldset");
    row.className = "motion";
    row.dataset.name = name;
    row.innerHTML = `<legend><label><input data-enabled type="checkbox" checked> ${names[name]}</label></legend>
      <div class="motion-numbers">
        <label>帧数<input data-frames type="number" min="1" max="16" value="${preset.frames}" required></label>
        <label>帧率（FPS）<input data-fps type="number" min="1" max="60" value="${preset.fps}" required></label>
      </div>
      <label class="motion-loop"><input data-loop type="checkbox" ${preset.loop ? "checked" : ""}> 循环播放</label>
      <label class="field-label">动作描述（可选）<input data-action type="text" maxlength="500" placeholder="${examples[name]}"></label>`;
    row.querySelector("[data-enabled]").addEventListener("change", (event) => {
      row.querySelectorAll("input:not([data-enabled])").forEach((field) => { field.disabled = !event.target.checked; });
    });
    byId("actions-grid").append(row);
  }
}

function readImage(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",", 2)[1]);
    reader.onerror = () => reject(new Error("无法读取所选图片。"));
    reader.readAsDataURL(file);
  });
}

generation.addEventListener("change", (event) => {
  if (event.target.name !== "source") return;
  const upload = generation.elements.source.value === "upload";
  byId("upload-group").hidden = !upload;
  byId("prompt-group").hidden = upload;
  byId("image-only").hidden = upload;
  if (!latestJob || latestJob.status !== "done") setPreview(upload ? previewUrl : "");
});
character.addEventListener("change", () => {
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = character.files[0] ? URL.createObjectURL(character.files[0]) : "";
  setPreview(previewUrl);
});

async function submit(action, makePayload) {
  if (pending) return;
  pending = true;
  errorBox.hidden = true;
  renderJob(latestJob);
  try {
    const result = await api(action, await makePayload());
    if (result.url) location.href = result.url;
    else renderJob(result.job);
  } catch (error) {
    showError(error.message);
  } finally {
    pending = false;
    renderJob(latestJob);
  }
}

generation.addEventListener("submit", (event) => {
  event.preventDefault();
  submit("start", async () => {
    const upload = generation.elements.source.value === "upload";
    const file = upload ? character.files[0] : null;
    const prompt = upload ? "" : byId("character-prompt").value.trim();
    if (!file && !prompt) throw new Error("请上传角色图或输入角色描述。");
    if (file?.size > 16 * 1024 * 1024) throw new Error("图片不能超过 16 MiB。");
    const imageOnly = event.submitter?.value === "image";
    const states = {};
    for (const row of byId("actions-grid").children) {
      if (!row.querySelector("[data-enabled]").checked) continue;
      states[row.dataset.name] = {
        frames: row.querySelector("[data-frames]").valueAsNumber,
        fps: row.querySelector("[data-fps]").valueAsNumber,
        loop: row.querySelector("[data-loop]").checked,
        action: row.querySelector("[data-action]").value,
      };
    }
    if (!imageOnly && !Object.keys(states).length) throw new Error("请选择至少一个动作。");
    return { id: byId("project-id").value.trim(), imageOnly, prompt,
             pixelUnfake: byId("pixel-unfake").checked,
             image: file ? await readImage(file) : "", states };
  });
});
existing.addEventListener("submit", (event) => {
  event.preventDefault();
  submit(event.submitter?.value === "open" ? "curation" : "resume", () => ({ id: byId("existing-id").value.trim() }));
});
byId("open-curation").addEventListener("click", () => submit("curation", () => ({ id: latestJob.id })));
byId("check-auth").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  const status = byId("auth-status");
  button.disabled = true;
  status.hidden = false;
  status.textContent = "正在检查 Codex 登录…";
  try {
    const result = await api("auth", {});
    status.textContent = explain(result.message);
    byId("open-login").hidden = result.ready;
  } catch (error) {
    status.textContent = explain(error.message);
  } finally {
    button.disabled = false;
  }
});
byId("open-login").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  try {
    byId("auth-status").textContent = (await api("login", {})).message;
  } catch (error) {
    byId("auth-status").textContent = explain(error.message);
  } finally {
    button.disabled = false;
  }
});

async function poll() {
  try {
    if (!pending) {
      const data = await api("status");
      if (!byId("actions-grid").children.length) renderActions(data.presets);
      byId("output-root").textContent = `输出文件夹：${data.outputRoot}`;
      if (!pending) renderJob(data.job);
    }
  } catch (error) {
    showError(`无法读取工作台状态。${error.message}`);
  }
  setTimeout(poll, 1200);
}
poll();
