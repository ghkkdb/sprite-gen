// SPDX-License-Identifier: Apache-2.0
// studio/flow.js — 流程阶段状态标签与顶部锚点导航条

const STATUS_META = {
  done: { label: "已完成", cls: "badge--done" },
  ready: { label: "可操作", cls: "badge--done" },
  waiting_handoff: { label: "等待外部传图", cls: "badge--handoff" },
  running: { label: "执行中", cls: "badge--running" },
  partial: { label: "部分完成", cls: "badge--warn" },
  failed: { label: "失败", cls: "badge--failed" },
  pending: { label: "等待中", cls: "" },
};

const STAGE_LABELS = {
  auth: "检查认证状态",
  base: "生成角色基准图",
  prepare: "准备动作提示词与布局基准线",
  generate: "生成动作行条带原图",
  extract: "抠图切帧与像素对齐",
  atlas: "合成透明精灵图集与 manifest.json",
  extract_and_atlas: "切帧并合成透明图集",
  roll_character: "角色基准图抽卡中",
  roll_state: "动作条带抽卡中",
  character_handoff: "外部生图模式：等待上传角色基准图",
  generate_handoff: "外部生图模式：等待上传各动作条带",
  video_handoff: "画布与视频提示词已就绪，等待上传 clip.mp4",
  clip: "正在生成视频片段",
  frames: "正在 FFmpeg 拆帧与绿幕抠图",
  loop: "正在检测周期并裁切无缝循环",
  grid_handoff: "像素提示词已就绪，等待粘贴网格结果",
  pixel_draw: "正在生成像素网格并运行 G1–G8 质检",
  done: "全部步骤已完成",
};

function renderStatusBadgeHtml(status) {
  const m = STATUS_META[status] || { label: status || "未知", cls: "" };
  return `<span class="badge ${m.cls}">${escapeHtml(m.label)}</span>`;
}

function renderFlowStepper(container, steps, activeStepId, onSelect) {
  container.innerHTML = "";
  if (!Array.isArray(steps) || !steps.length) return;
  for (const step of steps) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `flow-step ${step.id === activeStepId ? "is-active" : ""}`;
    btn.dataset.stepId = step.id;
    const sub = step.status === "running"
      ? "正在执行…"
      : ((step.artifacts || []).length ? `${step.artifacts.length} 个产物` : (step.subtitle || ""));
    btn.innerHTML = `
      <div class="flow-step-top">
        <span>${escapeHtml(step.title)}</span>
        ${renderStatusBadgeHtml(step.status)}
      </div>
      <div class="flow-step-sub">${escapeHtml(sub)}</div>
    `;
    btn.addEventListener("click", () => onSelect(step.id));
    container.appendChild(btn);
  }
}
