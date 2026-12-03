// SPDX-License-Identifier: Apache-2.0
// studio/media.js — 灯箱缩放、多动作实时渲染墙 + 单动作精细播放器与一键导出

let _activeTimers = [];

function stopSpritePlayer() {
  for (const t of _activeTimers) clearInterval(t);
  _activeTimers = [];
}

function openLightbox(src, title) {
  const modal = document.getElementById("lightbox-modal");
  const img = document.getElementById("lightbox-img");
  const ttl = document.getElementById("lightbox-title");
  if (!modal || !img) return;
  ttl.textContent = title || "图像预览";
  img.src = src;
  img.onload = () => {
    img.style.width = `${img.naturalWidth || "auto"}px`;
    img.style.height = "auto";
  };
  for (const b of modal.querySelectorAll(".lb-zoom")) {
    b.onclick = () => {
      const s = Number(b.dataset.scale || 1);
      if (img.naturalWidth) img.style.width = `${img.naturalWidth * s}px`;
    };
  }
  modal.showModal();
}

function renderArtifactCard(art, projectId) {
  const card = document.createElement("div");
  card.className = "artifact-card";

  if (art.kind === "image" || art.kind === "gif") {
    const box = document.createElement("div");
    box.className = "artifact-media checker-bg";
    const img = document.createElement("img");
    img.src = art.url;
    img.alt = art.label;
    img.loading = "lazy";
    box.appendChild(img);
    box.addEventListener("click", () => openLightbox(art.url, art.label));
    card.appendChild(box);
  } else {
    const box = document.createElement("div");
    box.className = "artifact-media";
    box.innerHTML = `<span class="badge">${escapeHtml(art.kind.toUpperCase())} · ${formatBytes(art.sizeBytes)}</span>`;
    card.appendChild(box);
  }

  const foot = document.createElement("div");
  foot.className = "artifact-foot";
  const dims = art.width && art.height ? `${art.width}×${art.height}` : "";
  foot.innerHTML = `
    <div class="lbl">${escapeHtml(art.label)}</div>
    <div class="sub">${escapeHtml(art.relPath)}${dims ? ` · ${dims}` : ""}</div>
    <div class="links">
      <a class="btn btn--sm btn--ghost" href="${escapeHtml(art.url)}" download="${escapeHtml(art.name)}">下载</a>
      <button type="button" class="btn btn--sm btn--ghost reveal-art-btn">定位</button>
    </div>
  `;
  foot.querySelector(".reveal-art-btn").addEventListener("click", async () => {
    try {
      await studioPost("/studio/reveal", { id: projectId, path: art.relPath });
    } catch (e) {
      alert(e.message);
    }
  });
  card.appendChild(foot);
  return card;
}

function _parsePlayerRows(player) {
  const rows = {};
  if (!player) return rows;
  if (player.kind === "atlas" && player.manifest) {
    const fl = player.manifest.frame_layout || {};
    const layoutRows = fl.rows || {};
    const stateMeta = (player.manifest.animation && player.manifest.animation.rows) || player.manifest.states || {};
    for (const [name, frames] of Object.entries(layoutRows)) {
      if (!Array.isArray(frames) || !frames.length) continue;
      const sm = stateMeta[name] || {};
      rows[name] = {
        fps: Number(sm.fps || 6),
        loop: sm.loop !== false,
        frames,
      };
    }
  } else if (player.kind === "strip" && player.strip) {
    const st = player.strip;
    const count = Number(st.frames || 1);
    const w = Number(st.w || 64);
    const h = Number(st.h || 64);
    const delay = Number(st.delay_ms || 100);
    const fps = Math.max(1, Math.round(1000 / Math.max(10, delay)));
    const frames = [];
    for (let i = 0; i < count; i += 1) frames.push({ x: i * w, y: 0, w, h });
    rows[st.state || "循环动画"] = { fps, loop: st.loop !== false, frames };
  }
  return rows;
}

function renderLiveAtlasStudio(container, projectId, player, { isExternalRO = false, onFpsSaved = null, cacheBust = "" } = {}) {
  stopSpritePlayer();
  container.innerHTML = "";
  const rows = _parsePlayerRows(player);
  const rowNames = Object.keys(rows);
  if (!rowNames.length) return;

  const sheetSrc = cacheBust ? `${player.sheetUrl}&_v=${encodeURIComponent(cacheBust)}` : player.sheetUrl;

  const root = document.createElement("div");
  root.innerHTML = `
    <div style="margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
      <strong>全动作实时渲染墙</strong>
      <span class="field-help">所有动作实时同步渲染；点击任意卡片可在下方放大精调帧率与导出 GIF</span>
    </div>
    <div class="live-wall-grid" id="live-wall-grid"></div>

    <div class="player-panel">
      <div class="player-canvas-wrap checker-bg" id="player-stage">
        <canvas id="sprite-player-canvas" width="260" height="260"></canvas>
      </div>
      <div>
        <div class="field-row">
          <div class="field-col">
            <label class="field-label" for="player-row-sel">当前动作</label>
            <select id="player-row-sel"></select>
          </div>
          <div class="field-col">
            <label class="field-label" for="player-fps-inp">播放帧率 (FPS)</label>
            <div class="inline-select-row">
              <input id="player-fps-inp" type="number" min="1" max="60" value="6">
              ${isExternalRO ? "" : `<button type="button" class="btn btn--sm btn--accent" id="player-save-fps">保存 FPS</button>`}
            </div>
          </div>
        </div>
        <div class="field-row" style="margin-top:8px">
          <div class="field-col">
            <label class="field-label" for="player-zoom-sel">像素无损缩放</label>
            <select id="player-zoom-sel">
              <option value="1">1×</option>
              <option value="2" selected>2×</option>
              <option value="3">3×</option>
              <option value="4">4×</option>
              <option value="6">6×</option>
            </select>
          </div>
          <div class="field-col">
            <label class="field-label" for="player-speed-sel">预览倍速</label>
            <select id="player-speed-sel">
              <option value="0.25">0.25×</option>
              <option value="0.5">0.5×</option>
              <option value="1" selected>1.0× (原速)</option>
              <option value="1.5">1.5×</option>
              <option value="2">2.0×</option>
            </select>
          </div>
        </div>
        <div class="field-row" style="margin-top:8px">
          <div class="field-col">
            <label class="field-label" for="player-bg-sel">画布背景</label>
            <select id="player-bg-sel">
              <option value="checker-bg">透明棋盘格</option>
              <option value="white-bg">纯白背景</option>
              <option value="dark-bg">纯黑背景</option>
              <option value="chroma-bg">绿幕对照 (#00FF00)</option>
            </select>
          </div>
          <div class="field-col" style="display:flex;align-items:flex-end;padding-bottom:4px">
            <label class="check-row" style="margin-top:0">
              <input type="checkbox" id="player-flip-x"> 水平镜像翻转预览
            </label>
          </div>
        </div>
        <div class="studio-buttons">
          <button type="button" class="btn btn--accent btn--sm" id="player-toggle">暂停</button>
          <button type="button" class="btn btn--sm" id="player-prev">◀ 上一帧</button>
          <button type="button" class="btn btn--sm" id="player-next">下一帧 ▶</button>
          <span class="field-help" id="player-frame-info"></span>
        </div>
        <div class="studio-buttons" style="margin-top:10px;padding-top:10px;border-top:1px solid var(--line)">
          <a class="btn btn--accent btn--sm" id="btn-export-state-gif" href="#" download>导出当前动作透明 GIF</a>
          <a class="btn btn--sm" href="${escapeHtml(sheetSrc)}" download="${escapeHtml(projectId)}-sprite-sheet-alpha.png">下载透明精灵图集 PNG</a>
          <a class="btn btn--sm btn--ghost" href="/studio/artifact?id=${encodeURIComponent(projectId)}&path=manifest.json" download="${escapeHtml(projectId)}-manifest.json">下载 manifest.json</a>
        </div>
        <div class="field-help" id="player-fps-msg"></div>
      </div>
    </div>

    <div class="atlas-sheet-preview">
      <div class="sheet-img-wrap checker-bg" id="atlas-sheet-wrap" title="点击灯箱放大查看">
        <img src="${escapeHtml(sheetSrc)}" alt="最终透明精灵图集">
      </div>
      <div class="export-bar">
        <strong>成品透明图集总览</strong>
        <span class="field-help">sprite-sheet-alpha.png · 共 ${rowNames.length} 个动作行</span>
        <button type="button" class="btn btn--sm btn--ghost" id="btn-zoom-atlas" style="margin-left:auto">灯箱放大检查</button>
      </div>
    </div>
  `;
  container.appendChild(root);

  root.querySelector("#atlas-sheet-wrap").addEventListener("click", () => openLightbox(sheetSrc, "最终透明精灵图集 (sprite-sheet-alpha.png)"));
  root.querySelector("#btn-zoom-atlas").addEventListener("click", () => openLightbox(sheetSrc, "最终透明精灵图集 (sprite-sheet-alpha.png)"));

  const wallGrid = root.querySelector("#live-wall-grid");
  const rowSel = root.querySelector("#player-row-sel");
  const fpsInp = root.querySelector("#player-fps-inp");
  const saveFpsBtn = root.querySelector("#player-save-fps");
  const fpsMsg = root.querySelector("#player-fps-msg");
  const canvas = root.querySelector("#sprite-player-canvas");
  const ctx = canvas.getContext("2d");
  const stage = root.querySelector("#player-stage");
  const infoEl = root.querySelector("#player-frame-info");
  const toggleBtn = root.querySelector("#player-toggle");
  const prevBtn = root.querySelector("#player-prev");
  const nextBtn = root.querySelector("#player-next");
  const speedSel = root.querySelector("#player-speed-sel");
  const zoomSel = root.querySelector("#player-zoom-sel");
  const bgSel = root.querySelector("#player-bg-sel");
  const flipChk = root.querySelector("#player-flip-x");
  const gifLink = root.querySelector("#btn-export-state-gif");

  const img = new Image();
  let curRow = rowNames[0];
  let idx = 0;
  let playing = true;
  let mainTimer = null;

  const tileRefs = {};
  for (const name of rowNames) {
    const r = rows[name];
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = `${name}（${r.frames.length} 帧 · ${r.fps} FPS）`;
    rowSel.appendChild(opt);

    const tile = document.createElement("div");
    tile.className = `live-tile ${name === curRow ? "is-selected" : ""}`;
    tile.innerHTML = `
      <div class="live-tile-stage checker-bg">
        <canvas width="120" height="120"></canvas>
      </div>
      <div class="live-tile-foot">
        <strong>${escapeHtml(name)}</strong>
        <span class="field-help">${r.frames.length}帧 · <span class="tile-fps">${r.fps}</span>FPS</span>
      </div>
    `;
    tile.addEventListener("click", () => selectRow(name));
    wallGrid.appendChild(tile);
    tileRefs[name] = { tile, canvas: tile.querySelector("canvas"), idx: 0 };
  }

  const updateGifHref = () => {
    gifLink.href = `/studio/export-gif?id=${encodeURIComponent(projectId)}&state=${encodeURIComponent(curRow)}&scale=4`;
    gifLink.download = `${projectId}-${curRow}.gif`;
    gifLink.textContent = `导出 ${curRow} 透明 GIF`;
  };

  const drawMainFrame = () => {
    const r = rows[curRow];
    if (!r || !r.frames.length || !img.complete || !img.naturalWidth) return;
    const f = r.frames[idx % r.frames.length];
    const zoom = Number(zoomSel.value || 2);
    const maxW = 264;
    const maxH = 264;
    const fitScale = Math.min(zoom, maxW / Math.max(1, f.w), maxH / Math.max(1, f.h));
    const dw = Math.max(1, Math.round(f.w * fitScale));
    const dh = Math.max(1, Math.round(f.h * fitScale));
    canvas.width = dw;
    canvas.height = dh;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, dw, dh);
    ctx.save();
    if (flipChk.checked) {
      ctx.translate(dw, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(img, f.x, f.y, f.w, f.h, 0, 0, dw, dh);
    ctx.restore();
    infoEl.textContent = `帧 ${(idx % r.frames.length) + 1} / ${r.frames.length} · ${f.w}×${f.h}px · ${r.fps} FPS`;
  };

  const restartMainLoop = () => {
    if (mainTimer) {
      clearInterval(mainTimer);
      _activeTimers = _activeTimers.filter((t) => t !== mainTimer);
      mainTimer = null;
    }
    drawMainFrame();
    if (!playing) return;
    const r = rows[curRow];
    const speed = Number(speedSel.value || 1);
    const effFps = Math.max(1, Number(fpsInp.value || r.fps || 6));
    const interval = Math.max(18, Math.round(1000 / Math.max(0.5, effFps * speed)));
    mainTimer = setInterval(() => {
      idx = (idx + 1) % r.frames.length;
      drawMainFrame();
    }, interval);
    _activeTimers.push(mainTimer);
  };

  const startWallLoops = () => {
    for (const name of rowNames) {
      const r = rows[name];
      const tr = tileRefs[name];
      const tctx = tr.canvas.getContext("2d");
      const drawTile = () => {
        if (!img.complete || !img.naturalWidth) return;
        const f = r.frames[tr.idx % r.frames.length];
        const scale = Math.min(2.5, 120 / Math.max(1, f.w), 120 / Math.max(1, f.h));
        const dw = Math.max(1, Math.round(f.w * scale));
        const dh = Math.max(1, Math.round(f.h * scale));
        tr.canvas.width = dw;
        tr.canvas.height = dh;
        tctx.imageSmoothingEnabled = false;
        tctx.clearRect(0, 0, dw, dh);
        tctx.drawImage(img, f.x, f.y, f.w, f.h, 0, 0, dw, dh);
      };
      drawTile();
      const iv = Math.max(30, Math.round(1000 / Math.max(1, r.fps)));
      const tm = setInterval(() => {
        tr.idx = (tr.idx + 1) % r.frames.length;
        drawTile();
      }, iv);
      _activeTimers.push(tm);
    }
  };

  const selectRow = (name) => {
    if (!rows[name]) return;
    curRow = name;
    idx = 0;
    rowSel.value = name;
    fpsInp.value = String(rows[name].fps);
    for (const [k, tr] of Object.entries(tileRefs)) {
      tr.tile.classList.toggle("is-selected", k === name);
    }
    updateGifHref();
    restartMainLoop();
  };

  rowSel.addEventListener("change", () => selectRow(rowSel.value));
  fpsInp.addEventListener("input", () => {
    const val = Math.max(1, Math.min(60, Number(fpsInp.value || 6)));
    rows[curRow].fps = val;
    restartMainLoop();
  });
  if (saveFpsBtn) {
    saveFpsBtn.addEventListener("click", async () => {
      const val = Math.max(1, Math.min(60, Math.round(Number(fpsInp.value || 6))));
      fpsInp.value = String(val);
      fpsMsg.textContent = "正在保存 FPS…";
      try {
        await studioPost("/studio/update-fps", { id: projectId, state: curRow, fps: val });
        rows[curRow].fps = val;
        const tileFps = tileRefs[curRow]?.tile.querySelector(".tile-fps");
        if (tileFps) tileFps.textContent = String(val);
        fpsMsg.textContent = `已将 ${curRow} 帧率保存为 ${val} FPS ✓`;
        if (onFpsSaved) onFpsSaved(curRow, val);
      } catch (e) {
        fpsMsg.textContent = `保存失败：${e.message}`;
      }
    });
  }
  speedSel.addEventListener("change", restartMainLoop);
  zoomSel.addEventListener("change", drawMainFrame);
  flipChk.addEventListener("change", drawMainFrame);
  bgSel.addEventListener("change", () => {
    stage.className = `player-canvas-wrap ${bgSel.value}`;
  });
  toggleBtn.addEventListener("click", () => {
    playing = !playing;
    toggleBtn.textContent = playing ? "暂停" : "播放";
    restartMainLoop();
  });
  prevBtn.addEventListener("click", () => {
    playing = false;
    toggleBtn.textContent = "播放";
    const r = rows[curRow];
    idx = (idx - 1 + r.frames.length) % r.frames.length;
    restartMainLoop();
  });
  nextBtn.addEventListener("click", () => {
    playing = false;
    toggleBtn.textContent = "播放";
    const r = rows[curRow];
    idx = (idx + 1) % r.frames.length;
    restartMainLoop();
  });

  fpsInp.value = String(rows[curRow].fps);
  updateGifHref();
  img.onload = () => {
    startWallLoops();
    restartMainLoop();
  };
  img.src = sheetSrc;
}

// Backwards-compatible legacy single-strip player for read-only Route B inspection
function renderSpritePlayer(container, player) {
  stopSpritePlayer();
  container.innerHTML = "";
  const rows = _parsePlayerRows(player);
  const rowNames = Object.keys(rows);
  if (!rowNames.length) return;
  const panel = document.createElement("section");
  panel.className = "studio-card";
  panel.innerHTML = `<div class="card-head-row"><h2>实时动画预览</h2></div><div id="legacy-live-host"></div>`;
  container.appendChild(panel);
  renderLiveAtlasStudio(panel.querySelector("#legacy-live-host"), "inspect", player, { isExternalRO: true });
}
