# SPDX-License-Identifier: Apache-2.0
"""Read-only inspector for every sprite-gen pipeline route (Atlas, Video, Video-Set, Pixel-Draw, Logo, Scene)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import quote

from PIL import Image

from sprite_gen.curate.anchor import anchor_ref_rel, state_direction
from sprite_gen.gen.prepare import row_prompt
from sprite_gen.spec import layout
from sprite_gen.spec.runio import REQUEST_FILENAME

ROUTE_ATLAS = "atlas"
ROUTE_VIDEO = "video"
ROUTE_VIDEO_SET = "video-set"
ROUTE_PIXEL_DRAW = "pixel-draw"
ROUTE_LOGO = "logo"
ROUTE_SCENE = "scene"
ROUTE_CHARACTER = "character"
ROUTE_UNKNOWN = "unknown"

PROJECT_META_FILENAME = "studio-project.json"
ROLLS_DIRNAME = "studio-rolls"

ROUTE_LABELS = {
    ROUTE_ATLAS: "路线 A · 图集动作行",
    ROUTE_VIDEO: "路线 B · 视频转循环",
    ROUTE_VIDEO_SET: "路线 B · 多视角视频集",
    ROUTE_PIXEL_DRAW: "路线 C · 像素网格直绘",
    ROUTE_LOGO: "Logo 识别与抠图",
    ROUTE_SCENE: "场景合图导出",
    ROUTE_CHARACTER: "单张角色原图",
    ROUTE_UNKNOWN: "未识别目录",
}

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".webm", ".mov"}
TEXT_EXTS = {".txt", ".json", ".md", ".log"}

MAX_FRAMES_PER_GROUP = 24


def _read_json(path: Path) -> dict[str, Any] | list[Any] | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def _rel_posix(run_dir: Path, target: Path) -> str:
    return target.resolve().relative_to(run_dir.resolve()).as_posix()


def _artifact_url(project_id: str, rel: str) -> str:
    return f"/studio/artifact?id={quote(project_id, safe='')}&path={quote(rel, safe='')}"


def _text_url(project_id: str, rel: str) -> str:
    return f"/studio/text?id={quote(project_id, safe='')}&path={quote(rel, safe='')}"


def _image_dims(path: Path) -> tuple[int | None, int | None]:
    try:
        with Image.open(path) as img:
            return img.width, img.height
    except Exception:
        return None, None


def _artifact(run_dir: Path, project_id: str, path: Path, label: str, *, kind: str | None = None,
              meta: dict[str, Any] | None = None) -> dict[str, Any]:
    rel = _rel_posix(run_dir, path)
    suffix = path.suffix.lower()
    if kind is None:
        if suffix == ".gif":
            kind = "gif"
        elif suffix in VIDEO_EXTS:
            kind = "video"
        elif suffix in IMAGE_EXTS:
            kind = "image"
        elif suffix == ".json":
            kind = "json"
        else:
            kind = "text"
    stat = path.stat()
    item: dict[str, Any] = {
        "label": label,
        "name": path.name,
        "relPath": rel,
        "absPath": str(path.resolve()),
        "url": _artifact_url(project_id, rel),
        "kind": kind,
        "sizeBytes": stat.st_size,
    }
    if kind in ("image", "gif"):
        w, h = _image_dims(path)
        if w and h:
            item["width"] = w
            item["height"] = h
    if kind in ("json", "text"):
        item["textUrl"] = _text_url(project_id, rel)
    if meta:
        item["meta"] = meta
    return item


def _find_first_file(run_dir: Path, names: tuple[str, ...]) -> Path | None:
    for name in names:
        candidate = run_dir / name
        if candidate.is_file():
            return candidate
    return None


def _is_video_item_dir(path: Path) -> bool:
    if not path.is_dir():
        return False
    return any(
        (path / marker).exists()
        for marker in ("studio-video.json", "canvas.png", "canvas.report.json", "clip.mp4", "prompt.json", "loop")
    )


def read_project_meta(run_dir: Path) -> dict[str, Any]:
    """Read Studio project binding metadata (mode, provider, model, prompt, states) read-only."""
    meta_raw = _read_json(run_dir / PROJECT_META_FILENAME)
    handoff_raw = _read_json(run_dir / "studio-handoff.json")
    meta = meta_raw if isinstance(meta_raw, dict) else {}
    handoff = handoff_raw if isinstance(handoff_raw, dict) else {}

    provider = str(meta.get("provider") or handoff.get("provider") or "").strip()
    mode = str(meta.get("mode") or "").strip()
    if mode not in ("ai", "external"):
        mode = "external" if provider == "external" else "ai"
    model = str(meta.get("model") or "").strip()
    prompt = str(meta.get("prompt") or handoff.get("prompt") or "").strip()
    if not prompt and (run_dir / "character-prompt.txt").is_file():
        try:
            prompt = (run_dir / "character-prompt.txt").read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            prompt = ""
    raw_states = meta.get("states") if isinstance(meta.get("states"), dict) else (
        handoff.get("states") if isinstance(handoff.get("states"), dict) else {}
    )
    return {
        "mode": mode,
        "provider": provider or ("external" if mode == "external" else ""),
        "model": model,
        "prompt": prompt,
        "pixelUnfake": bool(meta.get("pixelUnfake", handoff.get("pixelUnfake", True))),
        "imageOnly": bool(meta.get("imageOnly", handoff.get("imageOnly", False))),
        "states": raw_states,
    }


def _inspect_rolls(run_dir: Path, project_id: str, roll_dir: Path) -> dict[str, Any]:
    """Read gacha candidate roll index read-only."""
    idx_data = _read_json(roll_dir / "index.json")
    if not isinstance(idx_data, dict):
        return {"activeId": None, "rolls": []}
    active_id = idx_data.get("activeId")
    items: list[dict[str, Any]] = []
    for entry in idx_data.get("rolls") or []:
        if not isinstance(entry, dict):
            continue
        fname = str(entry.get("file") or "").strip()
        if not fname:
            continue
        fpath = roll_dir / fname
        if not fpath.is_file():
            continue
        rel = _rel_posix(run_dir, fpath)
        w, h = _image_dims(fpath)
        rid = str(entry.get("id") or fpath.stem)
        items.append({
            "id": rid,
            "file": fname,
            "relPath": rel,
            "url": _artifact_url(project_id, rel),
            "provider": str(entry.get("provider") or ""),
            "model": str(entry.get("model") or ""),
            "prompt": str(entry.get("prompt") or ""),
            "source": str(entry.get("source") or "roll"),
            "createdAt": str(entry.get("createdAt") or ""),
            "width": w,
            "height": h,
            "active": rid == active_id,
        })
    return {"activeId": active_id, "rolls": items}


def detect_route(run_dir: Path) -> str:
    if not run_dir.is_dir():
        return ROUTE_UNKNOWN
    if (run_dir / REQUEST_FILENAME).is_file():
        return ROUTE_ATLAS
    proj_meta = _read_json(run_dir / PROJECT_META_FILENAME)
    if isinstance(proj_meta, dict) and not proj_meta.get("imageOnly"):
        return ROUTE_ATLAS
    handoff_meta = _read_json(run_dir / "studio-handoff.json")
    if isinstance(handoff_meta, dict) and not handoff_meta.get("imageOnly") and handoff_meta.get("states"):
        return ROUTE_ATLAS
    if (run_dir / "studio-video.json").is_file() or (run_dir / "canvas.report.json").is_file():
        return ROUTE_VIDEO
    if (run_dir / "set.report.json").is_file():
        return ROUTE_VIDEO_SET
    if (run_dir / "studio-pixel-draw.json").is_file():
        return ROUTE_PIXEL_DRAW
    report = _read_json(run_dir / "report.json")
    if isinstance(report, dict) and report.get("kind") == "sprite-gen-pixel-draw-report":
        return ROUTE_PIXEL_DRAW
    if (run_dir / "candidates").is_dir() and ((run_dir / "grid.txt").is_file() or (run_dir / "palette.json").is_file()):
        return ROUTE_PIXEL_DRAW
    if any((run_dir / p).is_file() for p in ("logo.report.json",)) or any(
        isinstance(_read_json(p), dict) and _read_json(p).get("kind") == "sprite-gen-logo-report"  # type: ignore[union-attr]
        for p in sorted(run_dir.glob("*.json"))[:6]
    ):
        return ROUTE_LOGO
    if (run_dir / "scene.json").is_file() or (run_dir / "scene.report.json").is_file():
        return ROUTE_SCENE
    # Check subdirectories for video-set items
    try:
        video_subdirs = [d for d in run_dir.iterdir() if d.is_dir() and not d.name.startswith(".") and _is_video_item_dir(d)]
    except OSError:
        video_subdirs = []
    if len(video_subdirs) > 1 or (video_subdirs and (run_dir / "table.md").is_file()):
        return ROUTE_VIDEO_SET
    if _is_video_item_dir(run_dir):
        return ROUTE_VIDEO
    if (run_dir / "character.png").is_file() or any(run_dir.glob("base-source.*")) or (run_dir / "character-prompt.txt").is_file():
        return ROUTE_CHARACTER
    return ROUTE_UNKNOWN


def _project_thumbnail(run_dir: Path, project_id: str, route: str) -> str | None:
    candidates: list[Path] = []
    if route == ROUTE_ATLAS:
        candidates.extend([
            run_dir / "sprite-sheet-alpha.png",
            run_dir / "character.png",
            *sorted(run_dir.glob("base-source.*")),
        ])
    elif route == ROUTE_VIDEO:
        candidates.extend([
            *sorted((run_dir / "loop").glob("*.gif")),
            *sorted((run_dir / "loop").glob("*.strip.png")),
            run_dir / "canvas.png",
            *sorted(run_dir.glob("still.*")),
        ])
    elif route == ROUTE_VIDEO_SET:
        candidates.extend([
            *sorted(run_dir.glob("aligned/*.gif")),
            *sorted(run_dir.glob("*/*.gif")),
            *sorted(run_dir.glob("*/loop/*.strip.png")),
            *sorted(run_dir.glob("*/canvas.png")),
        ])
    elif route == ROUTE_PIXEL_DRAW:
        candidates.extend([
            run_dir / "anim.gif",
            *sorted(run_dir.glob("preview*.png")),
            *sorted(run_dir.glob("frame-*.png")),
            *sorted(run_dir.glob("candidates/*/preview*.png")),
        ])
    else:
        candidates.extend([
            *sorted(run_dir.glob("*.png")),
            *sorted(run_dir.glob("*.gif")),
        ])
    for c in candidates:
        if c.is_file():
            return _artifact_url(project_id, _rel_posix(run_dir, c))
    return None


def _summarize_project(run_dir: Path, project_id: str, route: str, *, external: bool,
                       active_job: dict[str, Any] | None) -> dict[str, Any]:
    try:
        mtime = run_dir.stat().st_mtime
    except OSError:
        mtime = 0.0
    is_active = bool(
        active_job
        and Path(str(active_job.get("runDir", ""))).resolve() == run_dir.resolve()
    )
    status = active_job.get("status") if is_active else None
    summary = ROUTE_LABELS.get(route, ROUTE_UNKNOWN)
    can_curate = False

    proj_meta = read_project_meta(run_dir)
    if route == ROUTE_ATLAS:
        req = _read_json(run_dir / REQUEST_FILENAME)
        states = (req.get("states") if isinstance(req, dict) else None) or proj_meta.get("states") or {}
        if isinstance(states, dict) and states:
            total_frames = sum(int(v.get("frames", 0)) for v in states.values() if isinstance(v, dict))
            summary = f"{len(states)} 个动作 · {total_frames} 帧"
        can_curate = (run_dir / "frames" / "frames-manifest.json").is_file()
        if status is None:
            if (run_dir / "sprite-sheet-alpha.png").is_file():
                status = "done"
            elif proj_meta["mode"] == "external":
                status = "waiting_handoff"
            else:
                status = "partial"
    elif route == ROUTE_VIDEO:
        strips = list((run_dir / "loop").glob("*.strip.json"))
        if strips:
            meta = _read_json(strips[0])
            if isinstance(meta, dict):
                summary = f"循环 {meta.get('frames', '?')} 帧 · {meta.get('w', '?')}×{meta.get('h', '?')}"
        elif (run_dir / "clip.mp4").is_file():
            summary = "已上传/生成视频，等待抽帧与裁切"
        elif (run_dir / "canvas.png").is_file():
            summary = "画布与提示词已就绪，等待视频"
        if status is None:
            if strips or list((run_dir / "loop").glob("*.gif")):
                status = "done"
            elif (run_dir / "canvas.png").is_file() and not (run_dir / "clip.mp4").is_file():
                status = "waiting_handoff"
            else:
                status = "partial"
    elif route == ROUTE_VIDEO_SET:
        set_rep = _read_json(run_dir / "set.report.json")
        if isinstance(set_rep, dict):
            items = set_rep.get("items") or []
            failed = set_rep.get("failed") or []
            summary = f"{len(items)} 组动作 · 失败 {len(failed)} 项"
            status = status or ("done" if not failed else "partial")
        else:
            status = status or "partial"
    elif route == ROUTE_PIXEL_DRAW:
        rep = _read_json(run_dir / "report.json")
        meta = _read_json(run_dir / "studio-pixel-draw.json")
        if isinstance(rep, dict):
            req = rep.get("request") or {}
            summary = f"{req.get('size', '?')}×{req.get('size', '?')} · {len(req.get('frames') or [])} 帧"
            if status is None:
                st = rep.get("status")
                status = "done" if st == "ok" else ("failed" if st in ("failed", "refused") else "partial")
        elif isinstance(meta, dict):
            summary = f"{meta.get('size', 32)}×{meta.get('size', 32)} 像素网格（等待提交）"
            status = status or "waiting_handoff"
    elif route == ROUTE_CHARACTER:
        if (run_dir / "character.png").is_file():
            summary = "角色基准图已就绪"
            status = status or "done"
        else:
            summary = "等待生成或上传角色图"
            status = status or "waiting_handoff"
    else:
        status = status or "done"

    return {
        "id": project_id,
        "name": run_dir.name,
        "path": str(run_dir.resolve()),
        "route": route,
        "routeLabel": ROUTE_LABELS.get(route, ROUTE_UNKNOWN),
        "mode": proj_meta["mode"],
        "provider": proj_meta["provider"],
        "model": proj_meta["model"],
        "external": external,
        "updatedAt": mtime,
        "summary": summary,
        "status": status,
        "canCurate": can_curate,
        "thumbnailUrl": _project_thumbnail(run_dir, project_id, route),
    }


def list_projects(
    output_root: Path,
    external_roots: dict[str, Path],
    active_job: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    projects: list[dict[str, Any]] = []
    if output_root.is_dir():
        for entry in sorted(output_root.iterdir(), key=lambda p: p.stat().st_mtime if p.exists() else 0.0, reverse=True):
            if not entry.is_dir() or entry.name.startswith("."):
                continue
            route = detect_route(entry)
            projects.append(_summarize_project(entry, entry.name, route, external=False, active_job=active_job))
    for ext_id, ext_path in external_roots.items():
        if ext_path.is_dir():
            route = detect_route(ext_path)
            projects.append(_summarize_project(ext_path, ext_id, route, external=True, active_job=active_job))
    return projects


def _sample_paths(paths: list[Path], limit: int = MAX_FRAMES_PER_GROUP) -> list[Path]:
    if len(paths) <= limit:
        return paths
    step = (len(paths) - 1) / float(limit - 1)
    indices = sorted({round(i * step) for i in range(limit)})
    return [paths[i] for i in indices]


def _inspect_atlas(run_dir: Path, project_id: str, active_job: dict[str, Any] | None) -> dict[str, Any]:
    proj_meta = read_project_meta(run_dir)
    mode = proj_meta["mode"]  # "ai" or "external"
    request = _read_json(run_dir / REQUEST_FILENAME)
    req_dict = request if isinstance(request, dict) else {}
    req_states = req_dict.get("states") if isinstance(req_dict.get("states"), dict) else {}
    planned_states = proj_meta.get("states") if isinstance(proj_meta.get("states"), dict) else {}
    states_map = req_states or planned_states
    chroma = req_dict.get("chroma_key") or {}

    is_active = bool(
        active_job and Path(str(active_job.get("runDir", ""))).resolve() == run_dir.resolve()
        and active_job.get("status") == "running"
    )
    running_stage = str(active_job.get("stage") or "") if is_active else ""

    # Step 0: base character + gacha rolls
    step0_artifacts = []
    seen_base: set[str] = set()
    for cand in (run_dir / "character.png", *sorted(run_dir.glob("character.*")), *sorted(run_dir.glob("base-source.*"))):
        if cand.is_file() and cand.suffix.lower() in IMAGE_EXTS:
            key = str(cand.resolve())
            if key not in seen_base:
                seen_base.add(key)
                step0_artifacts.append(_artifact(run_dir, project_id, cand, f"角色基准图 ({cand.name})"))
    base_art = step0_artifacts[0] if step0_artifacts else None

    char_prompt_file = run_dir / "character-prompt.txt"
    char_prompt_text = ""
    if char_prompt_file.is_file():
        try:
            char_prompt_text = char_prompt_file.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            char_prompt_text = ""
    if not char_prompt_text:
        char_prompt_text = proj_meta.get("prompt") or ""

    base_rolls = _inspect_rolls(run_dir, project_id, run_dir / ROLLS_DIRNAME / "base")
    if not base_rolls["rolls"] and base_art is not None:
        base_rolls = {
            "activeId": "current",
            "rolls": [{
                "id": "current",
                "file": base_art["name"],
                "relPath": base_art["relPath"],
                "url": base_art["url"],
                "provider": proj_meta["provider"],
                "model": proj_meta["model"],
                "prompt": proj_meta["prompt"],
                "source": "initial",
                "createdAt": "",
                "width": base_art.get("width"),
                "height": base_art.get("height"),
                "active": True,
            }],
        }

    if running_stage in ("base", "roll_character", "auth"):
        step0_status = "running"
    elif base_art is not None:
        step0_status = "done"
    elif mode == "external":
        step0_status = "waiting_handoff"
    else:
        step0_status = "pending"

    step0 = {
        "id": "character",
        "title": "0. 角色基准图",
        "subtitle": "确立角色外观与比例基准；支持切换任意模型反复抽卡对比并采用",
        "status": step0_status,
        "artifacts": step0_artifacts,
        "metrics": {"chromaKey": chroma.get("hex") or chroma.get("kind") or "自动"},
    }

    # Step 1: prepare (request, layout guides, prompts)
    step1_artifacts = []
    req_file = run_dir / REQUEST_FILENAME
    if req_file.is_file():
        step1_artifacts.append(_artifact(run_dir, project_id, req_file, "动作规格配置 (sprite-request.json)"))
    gen_plan = run_dir / "references" / "generation-plan.json"
    if gen_plan.is_file():
        step1_artifacts.append(_artifact(run_dir, project_id, gen_plan, "生成顺序计划 (generation-plan.json)"))
    for p in sorted((run_dir / "references" / "anchors").glob("*.png")) if (run_dir / "references" / "anchors").is_dir() else []:
        step1_artifacts.append(_artifact(run_dir, project_id, p, f"朝向基准缓存 · {p.name}"))

    handoff_cards: list[dict[str, Any]] = []
    if mode == "external" and base_art is None and char_prompt_text:
        handoff_cards.append({
            "kind": "character-image",
            "promptText": char_prompt_text,
            "hasCharacter": False,
        })

    atlas_states: list[dict[str, Any]] = []
    step2_artifacts = []
    step3_artifacts = []
    frames_manifest_path = run_dir / "frames" / "frames-manifest.json"
    frames_manifest = _read_json(frames_manifest_path)
    if frames_manifest_path.is_file():
        step3_artifacts.append(_artifact(run_dir, project_id, frames_manifest_path, "提取清单 (frames-manifest.json)"))

    raw_count = 0
    extracted_frames = 0

    for state_name, spec in states_map.items():
        if not isinstance(spec, dict):
            continue
        guide_path = (run_dir / layout.guide_rel(req_dict, state_name)) if req_dict else None
        prompt_path = (run_dir / layout.prompt_rel(req_dict, state_name)) if req_dict else None
        raw_path = (run_dir / layout.raw_rel(req_dict, state_name)) if req_dict else None

        guide_art = None
        if guide_path and guide_path.is_file():
            guide_art = _artifact(run_dir, project_id, guide_path, f"布局基准线 · {state_name}")
            step1_artifacts.append(guide_art)

        prompt_text = ""
        prompt_rel = ""
        if prompt_path and prompt_path.is_file():
            prompt_rel = _rel_posix(run_dir, prompt_path)
            step1_artifacts.append(_artifact(run_dir, project_id, prompt_path, f"提示词 · {state_name}"))
            try:
                prompt_text = prompt_path.read_text(encoding="utf-8")
            except OSError:
                prompt_text = ""
        elif req_dict:
            prompt_text = row_prompt(req_dict, state_name, spec)

        refs = []
        direction = state_direction(req_dict, state_name) if req_dict else None
        anchor_used = None
        if direction:
            cand_anchor = run_dir / anchor_ref_rel(direction)
            if cand_anchor.is_file():
                anchor_used = _artifact(run_dir, project_id, cand_anchor, f"{direction} 朝向基准帧")
        if anchor_used:
            refs.append(anchor_used)
        elif base_art:
            refs.append({**base_art, "label": "角色基准图"})
        if guide_art:
            refs.append({**guide_art, "label": "布局基准线 (框格与地平线)"})

        raw_art = None
        if raw_path and raw_path.is_file():
            raw_count += 1
            raw_art = _artifact(run_dir, project_id, raw_path, f"动作原图 · {state_name}")
            step2_artifacts.append(raw_art)

        takes_list = []
        if raw_path:
            takes_dir = raw_path.parent / f"{raw_path.stem}.takes"
            if takes_dir.is_dir():
                for tp in sorted(takes_dir.glob("*.png")):
                    t_art = _artifact(run_dir, project_id, tp, f"附加 Take · {state_name}/{tp.name}")
                    takes_list.append(t_art)
                    step2_artifacts.append(t_art)

        state_rolls = _inspect_rolls(run_dir, project_id, run_dir / ROLLS_DIRNAME / "states" / state_name)
        if not state_rolls["rolls"] and raw_art is not None:
            state_rolls = {
                "activeId": "current",
                "rolls": [{
                    "id": "current",
                    "file": raw_art["name"],
                    "relPath": raw_art["relPath"],
                    "url": raw_art["url"],
                    "provider": proj_meta["provider"],
                    "model": proj_meta["model"],
                    "prompt": "",
                    "source": "initial",
                    "createdAt": "",
                    "width": raw_art.get("width"),
                    "height": raw_art.get("height"),
                    "active": True,
                }],
            }

        state_extracted: list[dict[str, Any]] = []
        if req_dict:
            fdir = run_dir / layout.frames_dir_rel(req_dict, state_name)
            if fdir.is_dir():
                pngs = [p for p in sorted(fdir.glob("*.png")) if not p.name.endswith(".plain.png")]
                extracted_frames += len(pngs)
                for p in _sample_paths(pngs, 16):
                    fa = _artifact(run_dir, project_id, p, f"{state_name} · {p.name}")
                    state_extracted.append(fa)
                    step3_artifacts.append(fa)

        state_entry = {
            "state": state_name,
            "frames": int(spec.get("frames", 4)),
            "fps": int(spec.get("fps", 6)),
            "loop": bool(spec.get("loop", True)),
            "action": str(spec.get("action") or ""),
            "chromaKey": chroma,
            "guide": guide_art,
            "promptText": prompt_text,
            "promptRelPath": prompt_rel,
            "refs": refs,
            "hasRaw": raw_art is not None,
            "raw": raw_art,
            "rolls": state_rolls,
            "takes": takes_list,
            "extractedFrames": state_extracted,
            "extractedCount": len(state_extracted),
        }
        atlas_states.append(state_entry)

        if mode == "external":
            handoff_cards.append({
                "kind": "atlas-state",
                "state": state_name,
                "frames": state_entry["frames"],
                "fps": state_entry["fps"],
                "loop": state_entry["loop"],
                "action": state_entry["action"],
                "chromaKey": chroma,
                "promptText": prompt_text,
                "promptRelPath": prompt_rel,
                "refs": refs,
                "hasRaw": state_entry["hasRaw"],
                "raw": raw_art,
                "takes": takes_list,
            })

    if running_stage == "prepare":
        step1_status = "running"
    elif req_file.is_file():
        step1_status = "done"
    else:
        step1_status = "pending"
    step1 = {
        "id": "prepare",
        "title": "1. 动作提示词与布局基准线",
        "subtitle": "自动计算单元格尺寸、生成各动作布局基准线与色键提示词",
        "status": step1_status,
        "artifacts": step1_artifacts,
        "metrics": {"states": list(states_map.keys()), "cell": req_dict.get("cell")},
    }

    gen_reports_dir = run_dir / "reports" / "gen-set"
    if gen_reports_dir.is_dir():
        for rp in sorted(gen_reports_dir.glob("*.json")):
            step2_artifacts.append(_artifact(run_dir, project_id, rp, f"生成报告 · {rp.stem}"))

    total_states = len(atlas_states)
    if running_stage in ("generate", "roll_state"):
        step2_status = "running"
    elif total_states and raw_count >= total_states:
        step2_status = "done"
    elif mode == "external" and req_file.is_file() and raw_count < total_states:
        step2_status = "waiting_handoff"
    elif raw_count > 0:
        step2_status = "partial"
    else:
        step2_status = "pending"
    step2 = {
        "id": "generate",
        "title": "2. 动作行条带原图",
        "subtitle": (
            "外部生图模式：使用上方提示词与基准线在外部工具生成后回传各动作条带"
            if mode == "external"
            else "由所选 AI 模型自动生成的动作条带；每个动作均支持独立切模型抽卡对比"
        ),
        "status": step2_status,
        "artifacts": step2_artifacts,
        "metrics": {"completedStates": raw_count, "totalStates": total_states},
    }

    if running_stage == "extract":
        step3_status = "running"
    elif isinstance(frames_manifest, dict) and extracted_frames > 0:
        step3_status = "done"
    elif extracted_frames > 0:
        step3_status = "partial"
    else:
        step3_status = "pending"
    step3 = {
        "id": "extract",
        "title": "3. 透明单帧切图与像素对齐",
        "subtitle": "自动扣除纯色底、按质心与脚底基准线对齐到统一透明帧格",
        "status": step3_status,
        "artifacts": step3_artifacts,
        "metrics": {"extractedFrames": extracted_frames},
    }

    # Step 4: final atlas + direct real-time rendering & export (no AI code-tweak step)
    step4_artifacts = []
    atlas_png = run_dir / "sprite-sheet-alpha.png"
    manifest_path = run_dir / "manifest.json"
    manifest_data = _read_json(manifest_path)
    atlas_report = run_dir / "sprite-sheet-alpha.report.json"
    if atlas_png.is_file():
        step4_artifacts.append(_artifact(run_dir, project_id, atlas_png, "最终透明图集 (sprite-sheet-alpha.png)"))
    if manifest_path.is_file():
        step4_artifacts.append(_artifact(run_dir, project_id, manifest_path, "运行时清单 (manifest.json)"))
    if atlas_report.is_file():
        step4_artifacts.append(_artifact(run_dir, project_id, atlas_report, "打包质量报告 (sprite-sheet-alpha.report.json)"))
    for gif_dir in (run_dir / "preview", run_dir):
        if gif_dir.is_dir():
            for g in sorted(gif_dir.glob("*.gif")):
                step4_artifacts.append(_artifact(run_dir, project_id, g, f"动图预览 · {g.name}"))

    player_data = None
    if atlas_png.is_file() and isinstance(manifest_data, dict):
        player_data = {
            "kind": "atlas",
            "sheetUrl": _artifact_url(project_id, "sprite-sheet-alpha.png"),
            "manifest": manifest_data,
        }

    if running_stage == "atlas":
        step4_status = "running"
    elif atlas_png.is_file() and manifest_path.is_file():
        step4_status = "done"
    else:
        step4_status = "pending"
    step4 = {
        "id": "atlas",
        "title": "4. 成品图集、实时渲染与直接导出",
        "subtitle": "直连 Canvas 实时动画渲染、即时调整帧率并一键导出透明图集与 GIF",
        "status": step4_status,
        "artifacts": step4_artifacts,
        "player": player_data,
    }

    can_curate = frames_manifest_path.is_file()
    steps = [step0, step1, step2, step3, step4]
    return {
        "steps": steps,
        "projectMeta": proj_meta,
        "characterPrompt": char_prompt_text,
        "baseImage": base_art,
        "baseRolls": base_rolls,
        "atlasStates": atlas_states,
        "handoffCards": handoff_cards,
        "canCurate": can_curate,
        "player": player_data,
    }


def _inspect_video_dir(run_dir: Path, project_id: str, item_dir: Path, prefix: str = "") -> dict[str, Any]:
    rel_prefix = f"{prefix}/" if prefix else ""

    def p(name: str) -> Path:
        return item_dir / name

    meta = _read_json(p("studio-video.json"))
    meta_dict = meta if isinstance(meta, dict) else {}
    prompt_info = _read_json(p("prompt.json"))
    prompt_txt_path = p("prompt.txt")
    prompt_text = ""
    if prompt_txt_path.is_file():
        prompt_text = prompt_txt_path.read_text(encoding="utf-8", errors="replace").strip()
    elif isinstance(prompt_info, dict):
        prompt_text = str(prompt_info.get("prompt", ""))

    # Step 0: still
    step0_arts = []
    for candidate in (*sorted(item_dir.glob("still.*")), p("walk-start.png"), p("facing.png")):
        if candidate.is_file():
            step0_arts.append(_artifact(run_dir, project_id, candidate, f"基准静帧 · {candidate.name}"))
    step0 = {
        "id": "still",
        "title": "0. 角色静帧",
        "subtitle": "用于视频动作扩展的起始静态角色图",
        "status": "done" if step0_arts else "pending",
        "artifacts": step0_arts,
    }

    # Step 1: canvas & prompt
    step1_arts = []
    for candidate, lbl in (
        (p("canvas.png"), "扩展画布 (canvas.png)"),
        (p("canvas.end.png"), "尾帧画布 (canvas.end.png)"),
        (p("canvas.report.json"), "画布规范报告"),
        (p("prompt.txt"), "视频提示词 (prompt.txt)"),
        (p("prompt.json"), "视频规格参数 (prompt.json)"),
    ):
        if candidate.is_file():
            step1_arts.append(_artifact(run_dir, project_id, candidate, lbl))
    step1 = {
        "id": "canvas",
        "title": "1. 画布规范与提示词",
        "subtitle": "根据动作类型自动留白头部/前冲空间，规范纯色背景并生成视频提示词",
        "status": "done" if p("canvas.png").is_file() else "pending",
        "artifacts": step1_arts,
    }

    # Step 2: clip generation
    step2_arts = []
    clip_path = p("clip.mp4")
    if clip_path.is_file():
        step2_arts.append(_artifact(run_dir, project_id, clip_path, "原始生成视频 (clip.mp4)", kind="video"))
    for rep_name in ("video.report.json", "clip.report.json", "video.unfinished.json"):
        rp = p(rep_name)
        if rp.is_file():
            step2_arts.append(_artifact(run_dir, project_id, rp, rep_name))
    video_rep = _read_json(p("video.report.json")) or _read_json(p("clip.report.json"))
    step2_status = "done" if clip_path.is_file() else (
        "waiting_handoff" if (p("canvas.png").is_file() and (meta_dict.get("videoProvider") == "external" or p("prompt.txt").is_file())) else "pending"
    )
    step2 = {
        "id": "clip",
        "title": "2. 视频片段生成",
        "subtitle": "由 Veo / Grok / Higgsfield 或外部网页生视频工具生成的原始 MP4 片段",
        "status": step2_status,
        "artifacts": step2_arts,
        "metrics": video_rep if isinstance(video_rep, dict) else {},
    }

    # Step 3: video-frames
    step3_arts = []
    frames_rep_path = p("frames") / "frames.report.json"
    if frames_rep_path.is_file():
        step3_arts.append(_artifact(run_dir, project_id, frames_rep_path, "抽帧与抠图报告 (frames.report.json)"))
    keyed_dir = p("frames") / "keyed"
    keyed_files = sorted(keyed_dir.glob("*.png")) if keyed_dir.is_dir() else []
    for kf in _sample_paths(keyed_files, MAX_FRAMES_PER_GROUP):
        step3_arts.append(_artifact(run_dir, project_id, kf, f"抠图帧 · {kf.name}"))
    raw_frames_dir = p("frames") / "raw"
    raw_count = len(list(raw_frames_dir.glob("*.png"))) if raw_frames_dir.is_dir() else 0
    step3 = {
        "id": "frames",
        "title": "3. 逐帧抽取与绿幕抠图",
        "subtitle": "FFmpeg 拆帧 + 色键透明化 + 溢出边缘去紫/去绿修复",
        "status": "done" if keyed_files else ("partial" if raw_count else "pending"),
        "artifacts": step3_arts,
        "metrics": {"rawFrames": raw_count, "keyedFrames": len(keyed_files)},
    }

    # Step 4: video-loop cut
    step4_arts = []
    loop_dir = p("loop")
    loop_reports = sorted(loop_dir.glob("*.loop.report.json")) if loop_dir.is_dir() else []
    loop_report_data = _read_json(loop_reports[0]) if loop_reports else None
    for lr in loop_reports:
        step4_arts.append(_artifact(run_dir, project_id, lr, f"循环检测报告 · {lr.name}"))
    cycle_dir = loop_dir / "cycle"
    cycle_files = sorted(cycle_dir.glob("*.png")) if cycle_dir.is_dir() else []
    for cf in _sample_paths(cycle_files, MAX_FRAMES_PER_GROUP):
        step4_arts.append(_artifact(run_dir, project_id, cf, f"周期帧 · {cf.name}"))
    loop_metrics: dict[str, Any] = {}
    if isinstance(loop_report_data, dict):
        cyc = loop_report_data.get("cycle") or {}
        loop_metrics = {
            "seamRatio": loop_report_data.get("resampled_seam_ratio") or cyc.get("ratio"),
            "cycleLength": cyc.get("length"),
            "periodGlobal": cyc.get("period_global"),
            "cycleKind": cyc.get("kind"),
            "nOut": loop_report_data.get("n_out"),
            "delayMs": loop_report_data.get("delay_ms"),
        }
    step4 = {
        "id": "loop",
        "title": "4. 周期检测与无缝闭环裁切",
        "subtitle": "分析帧间距离矩阵、挑选最小接缝周期并修正跳跃/持帧",
        "status": "done" if loop_reports or cycle_files else "pending",
        "artifacts": step4_arts,
        "metrics": loop_metrics,
    }

    # Step 5: strip / gif / webp deliverables
    step5_arts = []
    strip_pngs = sorted(loop_dir.glob("*.strip.png")) if loop_dir.is_dir() else []
    strip_jsons = sorted(loop_dir.glob("*.strip.json")) if loop_dir.is_dir() else []
    gifs = sorted(loop_dir.glob("*.gif")) if loop_dir.is_dir() else []
    webps = sorted(loop_dir.glob("*.webp")) if loop_dir.is_dir() else []
    for grp in (strip_pngs, strip_jsons, gifs, webps):
        for path in grp:
            step5_arts.append(_artifact(run_dir, project_id, path, f"交付产物 · {path.name}"))

    player_data = None
    if strip_pngs and strip_jsons:
        strip_meta = _read_json(strip_jsons[0])
        if isinstance(strip_meta, dict):
            player_data = {
                "kind": "strip",
                "sheetUrl": _artifact_url(project_id, _rel_posix(run_dir, strip_pngs[0])),
                "strip": strip_meta,
            }

    step5 = {
        "id": "deliver",
        "title": "5. 精灵条带与透明动图",
        "subtitle": "导出横向透明条带 PNG + 运行时元数据 JSON + 循环 GIF / WebP",
        "status": "done" if step5_arts else "pending",
        "artifacts": step5_arts,
        "player": player_data,
    }

    # Handoff card for Route B
    last_frame_rule = prompt_info.get("last_frame") if isinstance(prompt_info, dict) else None
    pin_ref = None
    if last_frame_rule == "canvas" and p("canvas.png").is_file():
        pin_ref = _artifact(run_dir, project_id, p("canvas.png"), "首尾同框锁定帧 (canvas.png)")
    elif last_frame_rule == "black" and p("canvas.end.png").is_file():
        pin_ref = _artifact(run_dir, project_id, p("canvas.end.png"), "纯黑结束锁定帧 (canvas.end.png)")
    refs = []
    if p("canvas.png").is_file():
        refs.append(_artifact(run_dir, project_id, p("canvas.png"), "起始画布 (canvas.png)"))
    if pin_ref and pin_ref["relPath"] != f"{rel_prefix}canvas.png":
        refs.append(pin_ref)

    handoff_card = {
        "kind": "video-clip",
        "item": prefix or ".",
        "state": meta_dict.get("state") or (prompt_info.get("state") if isinstance(prompt_info, dict) else ""),
        "direction": meta_dict.get("direction") or (prompt_info.get("direction") if isinstance(prompt_info, dict) else ""),
        "duration": meta_dict.get("duration") or (prompt_info.get("duration") if isinstance(prompt_info, dict) else 4),
        "lastFrameRule": last_frame_rule,
        "promptText": prompt_text,
        "refs": refs,
        "hasClip": clip_path.is_file(),
        "clip": _artifact(run_dir, project_id, clip_path, "已上传 clip.mp4", kind="video") if clip_path.is_file() else None,
        "warnings": (prompt_info.get("warnings") if isinstance(prompt_info, dict) else []) or [],
    }

    return {
        "steps": [step0, step1, step2, step3, step4, step5],
        "handoffCards": [handoff_card] if (p("canvas.png").is_file() or prompt_text) else [],
        "player": player_data,
    }


def _inspect_video_set(run_dir: Path, project_id: str, item_name: str | None) -> dict[str, Any]:
    set_rep = _read_json(run_dir / "set.report.json")
    subdirs = [d for d in sorted(run_dir.iterdir()) if d.is_dir() and not d.name.startswith(".") and _is_video_item_dir(d)]
    items_summary: list[dict[str, Any]] = []
    for d in subdirs:
        loop_strips = sorted((d / "loop").glob("*.strip.png"))
        done = bool(loop_strips)
        items_summary.append({
            "name": d.name,
            "hasCanvas": (d / "canvas.png").is_file(),
            "hasClip": (d / "clip.mp4").is_file(),
            "hasLoop": done,
            "stripUrl": _artifact_url(project_id, _rel_posix(run_dir, loop_strips[0])) if loop_strips else None,
        })
    selected_dir = next((d for d in subdirs if d.name == item_name), subdirs[0] if subdirs else None)
    detail = _inspect_video_dir(run_dir, project_id, selected_dir, prefix=selected_dir.name) if selected_dir else {
        "steps": [],
        "handoffCards": [],
        "player": None,
    }
    set_artifacts = []
    if (run_dir / "set.report.json").is_file():
        set_artifacts.append(_artifact(run_dir, project_id, run_dir / "set.report.json", "批量总结报告 (set.report.json)"))
    if (run_dir / "table.md").is_file():
        set_artifacts.append(_artifact(run_dir, project_id, run_dir / "table.md", "批量明细表 (table.md)"))
    for folder_name in ("aligned", "sheet", "sheets"):
        fdir = run_dir / folder_name
        if fdir.is_dir():
            for p in sorted(fdir.iterdir()):
                if p.is_file() and p.suffix.lower() in (IMAGE_EXTS | {".json", ".gif", ".webp"}):
                    set_artifacts.append(_artifact(run_dir, project_id, p, f"{folder_name}/{p.name}"))
    if set_artifacts and detail["steps"]:
        detail["steps"][-1]["artifacts"] = [*detail["steps"][-1]["artifacts"], *set_artifacts]
    return {
        **detail,
        "items": items_summary,
        "selectedItem": selected_dir.name if selected_dir else None,
        "setReport": set_rep if isinstance(set_rep, dict) else None,
    }


def _gate_status_badge(gates: dict[str, Any] | None, g1: dict[str, Any] | None) -> list[dict[str, Any]]:
    matrix: list[dict[str, Any]] = []
    if isinstance(g1, dict):
        ok = bool(g1.get("ok"))
        matrix.append({
            "gate": "G1 · 网格解析",
            "status": "pass" if ok else "fail",
            "detail": "网格尺寸与调色板格式完全匹配" if ok else f"{len(g1.get('issues') or [])} 个格式或行长错误",
        })
    if not isinstance(gates, dict):
        return matrix
    specs = (
        ("G2", "G2 · 调色板上限", False),
        ("G3", "G3 · 透明通道", False),
        ("G4", "G4 · 瓷砖接缝", True),
        ("G5", "G5 · 孤立杂点", True),
        ("G6", "G6 · 帧一致与脚底", False),
        ("G8", "G8 · 安全区域", True),
    )
    for key, label, warn_only in specs:
        entry = gates.get(key)
        if not isinstance(entry, dict):
            continue
        if warn_only:
            warn = bool(entry.get("warn"))
            matrix.append({
                "gate": label,
                "status": "warn" if warn else "pass",
                "detail": "存在需要注意的边缘/边距提示" if warn else "通过",
            })
        else:
            ok = bool(entry.get("ok"))
            matrix.append({
                "gate": label,
                "status": "pass" if ok else "fail",
                "detail": "通过" if ok else "未通过机械硬校验",
            })
    return matrix


def _inspect_pixel_draw(run_dir: Path, project_id: str) -> dict[str, Any]:
    meta = _read_json(run_dir / "studio-pixel-draw.json")
    meta_dict = meta if isinstance(meta, dict) else {}
    report = _read_json(run_dir / "report.json")
    report_dict = report if isinstance(report, dict) else {}

    prompt_txt = run_dir / "prompt.txt"
    system_txt = run_dir / "system.txt"
    prompt_text = prompt_txt.read_text(encoding="utf-8", errors="replace") if prompt_txt.is_file() else ""
    system_text = system_txt.read_text(encoding="utf-8", errors="replace") if system_txt.is_file() else ""

    step1_arts = []
    for p, lbl in (
        (run_dir / "studio-pixel-draw.json", "像素绘制参数 (studio-pixel-draw.json)"),
        (system_txt, "系统提示词 (system.txt)"),
        (prompt_txt, "绘制提示词 (prompt.txt)"),
    ):
        if p.is_file():
            step1_arts.append(_artifact(run_dir, project_id, p, lbl))
    step1 = {
        "id": "request",
        "title": "1. 网格规格与提示词",
        "subtitle": "定义画布像素尺寸 (8–48px)、帧列表、调色板约束与绘制提示词",
        "status": "done" if (prompt_txt.is_file() or report_dict) else "pending",
        "artifacts": step1_arts,
    }

    # Step 2: candidates
    step2_arts = []
    cand_root = run_dir / "candidates"
    if cand_root.is_dir():
        for cdir in sorted(cand_root.iterdir()):
            if not cdir.is_dir():
                continue
            for p in sorted(cdir.iterdir()):
                if p.is_file() and p.suffix.lower() in (IMAGE_EXTS | {".txt", ".json", ".gif"}):
                    step2_arts.append(_artifact(run_dir, project_id, p, f"候选 {cdir.name} · {p.name}"))
    step2_status = "done" if step2_arts else ("waiting_handoff" if prompt_txt.is_file() else "pending")
    step2 = {
        "id": "candidates",
        "title": "2. 候选文本网格与渲染",
        "subtitle": "LLM 输出的字符/JSON 像素矩阵及其 1:1 / 放大渲染图",
        "status": step2_status,
        "artifacts": step2_arts,
    }

    # Step 3: G1-G8 gates
    step3_arts = []
    if (run_dir / "report.json").is_file():
        step3_arts.append(_artifact(run_dir, project_id, run_dir / "report.json", "质检报告 (report.json)"))
    if (run_dir / "repair-prompt.txt").is_file():
        step3_arts.append(_artifact(run_dir, project_id, run_dir / "repair-prompt.txt", "断行修复提示词 (repair-prompt.txt)"))
    cands = report_dict.get("candidates") if isinstance(report_dict.get("candidates"), list) else []
    gate_matrix: list[dict[str, Any]] = []
    if cands and isinstance(cands[-1], dict):
        latest = cands[-1]
        gate_matrix = _gate_status_badge(latest.get("gates"), latest.get("G1"))
    gate_passed = any(isinstance(c, dict) and c.get("status") == "passed" for c in cands)
    step3 = {
        "id": "gates",
        "title": "3. G1–G8 机械质检门禁",
        "subtitle": "自动校验行列完整性、颜色数、透明四角、孤立杂点、脚底基准行与安全区",
        "status": "done" if gate_passed else ("partial" if cands else "pending"),
        "artifacts": step3_arts,
        "gates": gate_matrix,
        "warnings": report_dict.get("warnings") or [],
        "info": report_dict.get("info") or [],
    }

    # Step 4: deliverables
    step4_arts = []
    for pattern, prefix_label in (
        ("preview*.png", "放大预览条带"),
        ("anim.gif", "循环动图"),
        ("tiled-3x3.png", "3×3 平铺预览"),
        ("frame-*.png", "原生像素帧"),
        ("effect.strip.png", "特效条带"),
        ("effect.strip.json", "特效元数据"),
        ("grid.txt", "文本网格源码"),
        ("palette.json", "调色板文件"),
    ):
        for p in sorted(run_dir.glob(pattern)):
            if p.is_file():
                step4_arts.append(_artifact(run_dir, project_id, p, f"{prefix_label} · {p.name}"))
    step4 = {
        "id": "output",
        "title": "4. 最终像素成品",
        "subtitle": "无抗锯齿污染的真像素 PNG、放大预览条带与 GIF",
        "status": "done" if any(a["kind"] in ("image", "gif") for a in step4_arts) else "pending",
        "artifacts": step4_arts,
    }

    repair_text = ""
    if (run_dir / "repair-prompt.txt").is_file():
        repair_text = (run_dir / "repair-prompt.txt").read_text(encoding="utf-8", errors="replace")

    handoff_card = {
        "kind": "pixel-grid",
        "subject": meta_dict.get("subject") or (report_dict.get("request") or {}).get("subject", ""),
        "size": meta_dict.get("size") or (report_dict.get("request") or {}).get("size", 32),
        "answerFormat": meta_dict.get("answer_format") or (report_dict.get("request") or {}).get("answer_format", "chargrid"),
        "systemPrompt": system_text,
        "promptText": prompt_text,
        "repairPrompt": repair_text,
        "gateMatrix": gate_matrix,
    }
    return {
        "steps": [step1, step2, step3, step4],
        "handoffCards": [handoff_card] if (prompt_text or report_dict) else [],
        "player": None,
    }


def _inspect_simple_readonly(run_dir: Path, project_id: str, route: str) -> dict[str, Any]:
    artifacts = []
    for p in sorted(run_dir.rglob("*")):
        if not p.is_file() or p.name.startswith("."):
            continue
        if p.suffix.lower() in (IMAGE_EXTS | VIDEO_EXTS | TEXT_EXTS | {".gif", ".webp"}):
            artifacts.append(_artifact(run_dir, project_id, p, _rel_posix(run_dir, p)))
        if len(artifacts) >= 60:
            break
    step = {
        "id": "inspect",
        "title": f"{ROUTE_LABELS.get(route, '只读产物')} 巡检",
        "subtitle": "只读浏览目录内所有图像、视频、动图与 JSON/TXT 输出",
        "status": "done" if artifacts else "pending",
        "artifacts": artifacts,
    }
    return {"steps": [step], "handoffCards": [], "player": None}


def inspect_project(
    run_dir: Path,
    project_id: str,
    *,
    external: bool = False,
    item: str | None = None,
    active_job: dict[str, Any] | None = None,
) -> dict[str, Any]:
    route = detect_route(run_dir)
    summary = _summarize_project(run_dir, project_id, route, external=external, active_job=active_job)

    if route == ROUTE_ATLAS:
        body = _inspect_atlas(run_dir, project_id, active_job)
    elif route == ROUTE_VIDEO:
        body = _inspect_video_dir(run_dir, project_id, run_dir)
    elif route == ROUTE_VIDEO_SET:
        body = _inspect_video_set(run_dir, project_id, item)
    elif route == ROUTE_PIXEL_DRAW:
        body = _inspect_pixel_draw(run_dir, project_id)
    elif route == ROUTE_CHARACTER:
        char_prompt = ""
        if (run_dir / "character-prompt.txt").is_file():
            char_prompt = (run_dir / "character-prompt.txt").read_text(encoding="utf-8", errors="replace")
        body = _inspect_simple_readonly(run_dir, project_id, route)
        if char_prompt:
            body["handoffCards"] = [{
                "kind": "character-image",
                "promptText": char_prompt,
                "hasCharacter": (run_dir / "character.png").is_file(),
            }]
    else:
        body = _inspect_simple_readonly(run_dir, project_id, route)

    is_active = bool(
        active_job and Path(str(active_job.get("runDir", ""))).resolve() == run_dir.resolve()
    )
    return {
        "project": summary,
        "job": dict(active_job) if is_active else None,
        **body,
    }
