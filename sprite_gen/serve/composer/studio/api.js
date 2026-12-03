// SPDX-License-Identifier: Apache-2.0
// studio/api.js — 服务端 HTTP 通信与通用辅助函数（经典脚本，全局共享）

function escapeHtml(text) {
  return String(text ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatBytes(bytes) {
  const n = Number(bytes || 0);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KiB`;
  return `${(n / (1024 * 1024)).toFixed(2)} MiB`;
}

async function studioGet(url) {
  const res = await fetch(url);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `请求失败 (${res.status})`);
  return data;
}

async function studioPost(url, payload = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Sprite-Studio": "1",
    },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    const err = new Error(data.error || `请求失败 (${res.status})`);
    err.code = data.code;
    throw err;
  }
  return data;
}

async function studioUploadVideoBinary(projectId, itemName, file) {
  const q = new URLSearchParams({ id: projectId });
  if (itemName && itemName !== ".") q.set("item", itemName);
  const res = await fetch(`/studio/upload-video?${q}`, {
    method: "POST",
    headers: {
      "X-Sprite-Studio": "1",
      "Content-Type": file.type || "application/octet-stream",
    },
    body: file,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `视频上传失败 (${res.status})`);
  return data;
}

async function studioUploadPickedVideo(projectId, itemName, pickedPath) {
  const q = new URLSearchParams({ id: projectId, pickedPath });
  if (itemName && itemName !== ".") q.set("item", itemName);
  const res = await fetch(`/studio/upload-video?${q}`, {
    method: "POST",
    headers: { "X-Sprite-Studio": "1" },
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `视频导入失败 (${res.status})`);
  return data;
}

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("无法读取所选文件"));
    reader.onload = () => {
      const str = String(reader.result || "");
      const idx = str.indexOf(",");
      resolve(idx >= 0 ? str.slice(idx + 1) : str);
    };
    reader.readAsDataURL(file);
  });
}

async function copyPromptText(text, btn) {
  const prev = btn ? btn.textContent : "";
  try {
    await navigator.clipboard.writeText(text);
    if (btn) {
      btn.textContent = "已复制 ✓";
      setTimeout(() => { btn.textContent = prev; }, 1400);
    }
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
    if (btn) {
      btn.textContent = "已复制 ✓";
      setTimeout(() => { btn.textContent = prev; }, 1400);
    }
  }
}
