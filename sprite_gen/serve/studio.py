# SPDX-License-Identifier: Apache-2.0
"""Local browser Workbench backend for Atlas, Video->Loop, Pixel-Draw, and read-only folder inspection."""

from __future__ import annotations

import base64
from datetime import datetime
import hashlib
import io
import json
import mimetypes
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import Lock, Thread
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from PIL import Image

from sprite_gen.curate.anchor import identity_ref
from sprite_gen.gen import antigravity, claude_login, pixel_draw, pixel_gates, pixel_grid, xai
from sprite_gen.gen.base import (
    PROVIDER_ANTIGRAVITY,
    PROVIDER_CODEX,
    PROVIDER_GEMINI,
    PROVIDER_GROK,
    PROVIDER_HIGGSFIELD,
    PROVIDER_OPENAI,
    provider_binary,
    provider_subprocess_env,
)
from sprite_gen.gen.codex_provider import AUTH_SOURCE_LOGIN, codex_login
from sprite_gen.gen.prepare import DEFAULT_STATES, row_prompt
from sprite_gen.gen.video import GenerationUnfinished
from sprite_gen.serve import native_picker, studio_config, studio_inspect
from sprite_gen.spec import layout
from sprite_gen.spec.runio import REQUEST_FILENAME, atomic_write_text
from sprite_gen.video import canvas as video_canvas
from sprite_gen.video import clip_prompt as video_prompt

MAX_UPLOAD = 16 * 1024 * 1024
MAX_BODY = MAX_UPLOAD * 4 // 3 + 16_384
MAX_VIDEO_UPLOAD = 128 * 1024 * 1024
MAX_TEXT_PREVIEW = 512 * 1024

PROJECT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}")
STATE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}")
IMAGE_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}
STUDIO_PAGE = "/studio"
STUDIO_PREFIX = "/studio/"

ROUTE_A_PROVIDERS = {
    studio_config.PROVIDER_EXTERNAL,
    PROVIDER_CODEX,
    PROVIDER_ANTIGRAVITY,
    PROVIDER_GROK,
    PROVIDER_OPENAI,
    PROVIDER_HIGGSFIELD,
    PROVIDER_GEMINI,
}
ROUTE_B_PROVIDERS = {
    studio_config.PROVIDER_EXTERNAL,
    PROVIDER_GROK,
    PROVIDER_GEMINI,
    PROVIDER_HIGGSFIELD,
}
ROUTE_C_PROVIDERS = {
    studio_config.PROVIDER_EXTERNAL,
    studio_config.PROVIDER_CLAUDE,
}

EXTRA_STATE_DEFAULTS: dict[str, dict[str, Any]] = {
    "walk": {"frames": 6, "fps": 8, "loop": True, "action": "steady walking cycle matching the character proportions"},
    "run": {"frames": 6, "fps": 10, "loop": True, "action": "energetic running stride matching the character proportions"},
    "hurt": {"frames": 2, "fps": 8, "loop": False, "action": "brief recoil hit reaction pose and recovery"},
    "death": {"frames": 4, "fps": 8, "loop": False, "action": "collapse defeat pose staying clear inside the frame"},
    "cast": {"frames": 4, "fps": 8, "loop": False, "action": "raised-hand spellcasting pose with no detached effects"},
}


def _command(command: str, *args: str) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "sprite_gen.cli", command, *args],
        capture_output=True, encoding="utf-8", errors="replace",
    )
    if result.returncode:
        lines = (result.stderr.strip() or result.stdout.strip()).splitlines()
        raise RuntimeError("\n".join(lines[-14:]) or f"{command} 退出码 {result.returncode}")


def _command_with_env(command: str, *args: str, env: dict[str, str] | None = None) -> None:
    if env is None:
        _command(command, *args)
        return
    result = subprocess.run(
        [sys.executable, "-m", "sprite_gen.cli", command, *args],
        capture_output=True, encoding="utf-8", errors="replace", env=env,
    )
    if result.returncode:
        lines = (result.stderr.strip() or result.stdout.strip()).splitlines()
        msg = "\n".join(lines[-14:]) or f"{command} 退出码 {result.returncode}"
        raise RuntimeError(studio_config.redact_text(msg))


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (ValueError, OSError):
        return False


def _parse_states(raw: object) -> dict:
    if not isinstance(raw, dict) or not raw:
        raise ValueError("请至少选择一个有效动作。")
    known = {**DEFAULT_STATES, **EXTRA_STATE_DEFAULTS}
    states = {}
    for name, entry in raw.items():
        if not isinstance(name, str) or not STATE_NAME.fullmatch(name):
            raise ValueError(f"动作名称「{name}」无效（仅支持英文、数字、下划线或连字符）。")
        if not isinstance(entry, dict):
            raise ValueError("动作参数无效。")
        defaults = known.get(name, {"frames": 4, "fps": 6, "loop": True, "action": name})
        frames, fps = entry.get("frames"), entry.get("fps")
        if type(frames) is not int or not 1 <= frames <= 16:
            raise ValueError("每个动作的帧数须为 1–16。")
        if type(fps) is not int or not 1 <= fps <= 60:
            raise ValueError("播放速度须为 1–60 FPS。")
        loop = entry.get("loop", defaults["loop"])
        action = entry.get("action", "")
        if type(loop) is not bool or not isinstance(action, str) or len(action) > 500:
            raise ValueError("循环选项或动作描述无效。")
        states[name] = {
            **defaults,
            "frames": frames,
            "fps": fps,
            "loop": loop,
            "action": action.strip() or defaults["action"],
        }
    return states


def _decode_image_upload(encoded: object) -> tuple[bytes, str]:
    if not isinstance(encoded, str) or not encoded:
        raise ValueError("缺少图片数据。")
    if encoded.startswith("data:") and "," in encoded:
        encoded = encoded.split(",", 1)[1]
    data = base64.b64decode(encoded, validate=True)
    if len(data) > MAX_UPLOAD:
        raise ValueError("图片不能超过 16 MiB。")
    try:
        with Image.open(io.BytesIO(data)) as img:
            suffix = IMAGE_FORMATS.get(img.format)
            if not suffix:
                raise ValueError("请选择 PNG、JPEG 或 WebP 图片。")
            img.verify()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("图片文件损坏或格式不受支持。") from exc
    return data, suffix


def _detect_fake_checkerboard(data: bytes) -> str | None:
    """Detect if an uploaded strip/image likely baked a grey-white checkerboard background."""
    try:
        with Image.open(io.BytesIO(data)) as img:
            rgb = img.convert("RGB")
            w, h = rgb.size
            if w < 16 or h < 16:
                return None
            # Sample pixels across top border & corners; grey-white alternating neutral tones signal fake alpha
            samples = [rgb.getpixel((x, 2)) for x in range(0, min(w, 128), 4)]
            samples += [rgb.getpixel((2, y)) for y in range(0, min(h, 128), 4)]
    except Exception:
        return None
    neutral = [
        (r + g + b) // 3
        for r, g, b in samples
        if max(r, g, b) - min(r, g, b) <= 10 and (r + g + b) >= 480
    ]
    if len(neutral) < max(6, len(samples) * 2 // 3):
        return None
    hi = sum(1 for lum in neutral if lum >= 235)
    mid = sum(1 for lum in neutral if 170 <= lum <= 225)
    if hi >= 3 and mid >= 3:
        return "检测到图片边缘可能包含灰白棋盘格伪透明背景；建议使用纯绿(#00FF00)或纯洋红(#FF00FF)纯色底图以保证完整抠图。"
    return None


def _character_handoff_prompt(description: str) -> str:
    return (
        "Draw a full-body 2D RPG game character sprite standing on flat ground, clean solid bright green "
        "chroma background (#00FF00), facing right, crisp outline and pixel-art readability, zero text, "
        "zero UI, zero shadows, zero checkerboard pattern, whole character clearly inside frame:\n"
        f"{description.strip()}"
    )


def _uses_default_codex_command(provider: str) -> dict[str, str] | None:
    """Return None so test_studio.py monkeypatching studio._command intercepts default codex runs."""
    cfg = studio_config.load_config()["providers"].get(provider, {})
    if provider == PROVIDER_CODEX and not cfg.get("apiKey") and not cfg.get("baseUrl") and cfg.get("authMode") != "api":
        return None
    return studio_config.subprocess_env(provider)


def _format_friendly_error(raw: str) -> str:
    clean = studio_config.redact_text(str(raw or ""))
    lower = clean.lower()
    if "503" in lower or "no capacity available" in lower or "unavailable" in lower:
        return (
            "【服务端暂时过载 (503)】该提供方画图算力暂时紧张，请稍后重试，"
            "或在当前步骤的抽卡栏临时切换其他提供方（如 Gemini API / OpenAI API / Codex）继续生成。\n\n"
            f"原始错误：{clean}"
        )
    return clean


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _write_project_meta(run_dir: Path, meta: dict[str, Any]) -> None:
    atomic_write_text(
        run_dir / studio_inspect.PROJECT_META_FILENAME,
        json.dumps({"version": 1, **meta}, ensure_ascii=False, indent=2) + "\n",
    )


def _read_rolls_index(roll_dir: Path) -> dict[str, Any]:
    idx_path = roll_dir / "index.json"
    if idx_path.is_file():
        try:
            data = json.loads(idx_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("rolls"), list):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {"activeId": None, "rolls": []}


def _write_rolls_index(roll_dir: Path, index: dict[str, Any]) -> None:
    roll_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_text(roll_dir / "index.json", json.dumps(index, ensure_ascii=False, indent=2) + "\n")


def _next_roll_id(index: dict[str, Any]) -> str:
    used = {str(r.get("id") or "") for r in index.get("rolls") or []}
    n = len(used)
    while f"roll-{n:02d}" in used:
        n += 1
    return f"roll-{n:02d}"


def _save_roll_png(
    roll_dir: Path,
    image_bytes: bytes,
    *,
    provider: str,
    model: str,
    prompt: str = "",
    source: str = "roll",
    set_active: bool = False,
) -> dict[str, Any]:
    roll_dir.mkdir(parents=True, exist_ok=True)
    index = _read_rolls_index(roll_dir)
    rid = _next_roll_id(index)
    fname = f"{rid}.png"
    dest = roll_dir / fname
    with Image.open(io.BytesIO(image_bytes)) as im:
        im.save(dest, format="PNG")
    entry = {
        "id": rid,
        "file": fname,
        "provider": provider,
        "model": model,
        "prompt": prompt,
        "source": source,
        "createdAt": _now_iso(),
    }
    index["rolls"].append(entry)
    if set_active or not index.get("activeId"):
        index["activeId"] = rid
    _write_rolls_index(roll_dir, index)
    return entry


def _seed_initial_roll(
    roll_dir: Path,
    existing_path: Path,
    *,
    provider: str,
    model: str,
    prompt: str = "",
    source: str = "initial",
) -> None:
    if not existing_path.is_file():
        return
    index = _read_rolls_index(roll_dir)
    if index["rolls"]:
        return
    _save_roll_png(
        roll_dir,
        existing_path.read_bytes(),
        provider=provider,
        model=model,
        prompt=prompt,
        source=source,
        set_active=True,
    )


def _encode_transparent_gif(frames: list[Image.Image], *, fps: int, loop: bool, scale: int) -> bytes:
    """Encode a list of RGBA frames into a crisp nearest-neighbor animated transparent GIF."""
    if not frames:
        raise ValueError("没有可导出的帧。")
    scale = max(1, min(6, int(scale)))
    duration_ms = max(20, round(1000 / max(1, int(fps))))
    paletted: list[Image.Image] = []
    for raw in frames:
        rgba = raw.convert("RGBA")
        if scale > 1:
            rgba = rgba.resize((rgba.width * scale, rgba.height * scale), Image.Resampling.NEAREST)
        alpha = rgba.getchannel("A")
        # Quantize RGB into 255 colors, reserving index 255 for full transparency
        rgb_q = rgba.convert("RGB").quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        mask = alpha.point(lambda a: 255 if a < 128 else 0)
        rgb_q.paste(255, mask)
        rgb_q.info["transparency"] = 255
        paletted.append(rgb_q)
    buf = io.BytesIO()
    paletted[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=paletted[1:],
        duration=duration_ms,
        loop=0 if loop else 1,
        disposal=2,
        transparency=255,
        optimize=False,
    )
    return buf.getvalue()


class Studio:
    def __init__(self, output_root: Path) -> None:
        self.output_root = output_root.resolve()
        self._lock = Lock()
        self._job: dict[str, Any] | None = None
        self._login: subprocess.Popen | None = None
        self._external: dict[str, Path] = {}
        self._picked_files: set[Path] = set()

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "job": dict(self._job) if self._job else None,
                "presets": {**DEFAULT_STATES, **EXTRA_STATE_DEFAULTS},
                "outputRoot": str(self.output_root),
            }

    def _update(self, **values: Any) -> None:
        with self._lock:
            if self._job is not None:
                self._job.update(values)

    def _append_log(self, line: str) -> None:
        clean = studio_config.redact_text(line)
        with self._lock:
            if self._job is not None:
                logs = self._job.setdefault("logs", [])
                logs.append(clean)
                if len(logs) > 80:
                    del logs[: len(logs) - 80]

    def _run_dir(self, project_id: object) -> Path:
        if not isinstance(project_id, str) or not PROJECT_ID.fullmatch(project_id):
            raise ValueError("项目名称须为 1–48 个字母、数字、连字符或下划线。")
        path = self.output_root / project_id
        if path.resolve() != path:
            raise ValueError("请使用输出目录下的真实项目文件夹。")
        return path

    def _resolve_project(self, project_id: object) -> tuple[Path, bool]:
        if isinstance(project_id, str) and project_id in self._external:
            ext_path = self._external[project_id]
            if not ext_path.is_dir():
                raise ValueError("外部巡检目录已失效或被移除。")
            return ext_path, True
        return self._run_dir(project_id), False

    def register_external(self, directory: Path) -> tuple[str, Path]:
        resolved = directory.expanduser().resolve()
        if not resolved.is_dir():
            raise ValueError(f"目录不存在：{resolved}")
        with self._lock:
            for existing_id, existing_path in self._external.items():
                if existing_path == resolved:
                    return existing_id, resolved
            digest = hashlib.sha1(str(resolved).encode("utf-8")).hexdigest()[:8]
            ext_id = f"ext-{digest}"
            while ext_id in self._external and self._external[ext_id] != resolved:
                ext_id = f"{ext_id}-x"
            self._external[ext_id] = resolved
            return ext_id, resolved

    def open_login(self, provider: str = PROVIDER_CODEX) -> dict[str, str]:
        with self._lock:
            if self._login and self._login.poll() is None:
                return {"message": f"正在等待 {provider} 登录窗口完成…"}
            if self._job and self._job["status"] == "running":
                raise RuntimeError("请等待当前生成任务结束后再登录。")
            if provider == PROVIDER_CODEX:
                try:
                    self._login = subprocess.Popen(
                        [provider_binary(PROVIDER_CODEX), "login"],
                        env=provider_subprocess_env(),
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                except FileNotFoundError as exc:
                    raise RuntimeError("未找到 Codex CLI。请先安装 Codex CLI。") from exc
                return {"message": "已启动 Codex 登录。请在浏览器完成登录后再检查状态。"}
            if provider == PROVIDER_GROK:
                try:
                    self._login = subprocess.Popen(
                        [provider_binary(PROVIDER_GROK), "login"],
                        env=provider_subprocess_env(),
                    )
                except FileNotFoundError as exc:
                    raise RuntimeError("未找到 grok CLI。请先安装 grok 或改用 XAI_API_KEY。") from exc
                return {"message": "已启动 Grok 登录终端，请按提示完成登录后关闭窗口。"}
            if provider == PROVIDER_ANTIGRAVITY:
                return {"message": f"请在终端运行 `{antigravity.BINARY}` 完成 Antigravity 登录，然后点击刷新检测。"}
            if provider == studio_config.PROVIDER_CLAUDE:
                return {"message": "请在终端运行 `claude` 并输入 `/login` 完成 Claude 订阅登录。"}
            return {"message": f"{provider} 使用 API 密钥认证，请在配置中直接填写 API Key。"}

    def start(self, payload: dict, *, resume: bool = False) -> None:
        run_dir = self._run_dir(payload.get("id"))
        provider = str(payload.get("provider") or "").strip()
        model = str(payload.get("model") or "").strip()
        image_only, prompt, upload, states = False, "", b"", {}
        pixel_unfake = True
        if not resume:
            provider = provider or PROVIDER_CODEX
            if provider not in ROUTE_A_PROVIDERS:
                raise ValueError(f"路线 A 不支持该生图提供方：{provider}")
            image_only = payload.get("imageOnly") is True
            pixel_unfake = payload.get("pixelUnfake", True)
            if type(pixel_unfake) is not bool:
                raise ValueError("像素对齐选项无效。")
            prompt = payload.get("prompt", "")
            encoded = payload.get("image", "")
            if not isinstance(prompt, str) or len(prompt) > 4000 or not isinstance(encoded, str):
                raise ValueError("角色描述或图片格式无效。")
            upload = base64.b64decode(encoded, validate=True)
            if len(upload) > MAX_UPLOAD:
                raise ValueError("图片不能超过 16 MiB。")
            if image_only and (upload or not prompt.strip()):
                raise ValueError("仅生成角色图时，请输入描述并取消选择图片。")
            if not image_only and not (upload or prompt.strip()):
                raise ValueError("请上传角色图或输入角色描述。")
            if not image_only:
                states = _parse_states(payload.get("states"))
        else:
            req_path = run_dir / REQUEST_FILENAME
            if not req_path.is_file():
                raise ValueError("未找到该动作项目。")
            saved_meta = studio_inspect.read_project_meta(run_dir)
            if not provider:
                provider = saved_meta.get("provider") or PROVIDER_CODEX
            if provider not in ROUTE_A_PROVIDERS:
                raise ValueError(f"路线 A 不支持该生图提供方：{provider}")
            if not model:
                model = str(saved_meta.get("model") or "").strip()

        if provider != studio_config.PROVIDER_EXTERNAL and not model:
            cfg_entry = studio_config.load_config()["providers"].get(provider, {})
            model = (cfg_entry.get("imageModel") or "").strip()

        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有生成任务正在运行。")
            if resume:
                if not (run_dir / REQUEST_FILENAME).is_file():
                    raise ValueError("未找到该动作项目。")
            else:
                run_dir.mkdir(parents=True, exist_ok=False)
            self._job = {
                "id": run_dir.name,
                "status": "running",
                "stage": "auth",
                "runDir": str(run_dir),
                "imageOnly": image_only,
                "provider": provider,
                "model": model,
                "route": "atlas",
                "logs": [],
            }
        Thread(
            target=self._work,
            args=(run_dir, prompt.strip(), upload, states, image_only, pixel_unfake, resume, provider, model),
            daemon=True,
        ).start()

    def _seed_state_rolls_from_raw(self, run_dir: Path, provider: str, model: str, *, source: str = "initial") -> None:
        req_path = run_dir / REQUEST_FILENAME
        if not req_path.is_file():
            return
        try:
            request = json.loads(req_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        for state_name in (request.get("states") or {}):
            raw_path = run_dir / layout.raw_rel(request, state_name)
            if raw_path.is_file():
                _seed_initial_roll(
                    run_dir / studio_inspect.ROLLS_DIRNAME / "states" / state_name,
                    raw_path,
                    provider=provider,
                    model=model,
                    source=source,
                )

    def _work(
        self,
        run_dir: Path,
        prompt: str,
        upload: bytes,
        states: dict,
        image_only: bool,
        pixel_unfake: bool,
        resume: bool,
        provider: str,
        model: str,
    ) -> None:
        env = _uses_default_codex_command(provider)
        image_model = model.strip()
        mode = "external" if provider == studio_config.PROVIDER_EXTERNAL else "ai"

        def run(stage: str, command: str, *args: str, use_custom_env: bool = True) -> None:
            self._update(stage=stage)
            model_note = f" ({provider}/{image_model})" if (use_custom_env and image_model) else (f" ({provider})" if use_custom_env else "")
            self._append_log(f"开始步骤 [{stage}]{model_note} -> sprite-gen {command}")
            _command_with_env(command, *args, env=(env if use_custom_env else None))

        try:
            # Auth pre-check ONLY for default Codex subscription route (preserves test_studio invariant)
            if provider == PROVIDER_CODEX and env is None:
                login = codex_login()
                if login.source != AUTH_SOURCE_LOGIN:
                    raise RuntimeError(login.reason or "当前 Codex 使用 API 密钥登录，请切换到 ChatGPT 账号。")

            # Persist project binding right after auth succeeds so vertical placeholders & gacha inherit provider+model
            if not resume:
                _write_project_meta(run_dir, {
                    "mode": mode,
                    "provider": provider,
                    "model": image_model,
                    "prompt": prompt,
                    "pixelUnfake": pixel_unfake,
                    "imageOnly": image_only,
                    "states": states,
                })

            # External manual handoff mode for Route A (from Step 0 character onward)
            if provider == studio_config.PROVIDER_EXTERNAL and not resume:
                if not upload:
                    self._update(stage="character_handoff")
                    atomic_write_text(run_dir / "character-prompt.txt", _character_handoff_prompt(prompt) + "\n")
                    atomic_write_text(
                        run_dir / "studio-handoff.json",
                        json.dumps({
                            "provider": provider,
                            "imageOnly": image_only,
                            "pixelUnfake": pixel_unfake,
                            "states": states,
                            "prompt": prompt,
                        }, ensure_ascii=False, indent=2) + "\n",
                    )
                    self._update(status="waiting_handoff", stage="character_handoff")
                    self._append_log("已生成角色基准图提示词，请在外部工具生成后上传角色图。")
                    return

                with Image.open(io.BytesIO(upload)) as image:
                    suffix = IMAGE_FORMATS.get(image.format)
                    if not suffix:
                        raise ValueError("请选择 PNG、JPEG 或 WebP 图片。")
                    image.verify()
                base_path = run_dir / f"character{suffix}"
                base_path.write_bytes(upload)
                _seed_initial_roll(
                    run_dir / studio_inspect.ROLLS_DIRNAME / "base",
                    base_path,
                    provider=provider,
                    model="",
                    prompt=prompt,
                    source="upload",
                )
                run(
                    "prepare",
                    "prepare",
                    "--force",
                    "--out-dir", str(run_dir),
                    "--character-id", run_dir.name,
                    "--base-image", str(base_path),
                    "--fit-pixel-unfake" if pixel_unfake else "--no-fit-pixel-unfake",
                    "--request-json", json.dumps({"states": states}, ensure_ascii=False),
                    use_custom_env=False,
                )
                atomic_write_text(
                    run_dir / "studio-handoff.json",
                    json.dumps({
                        "provider": provider,
                        "pixelUnfake": pixel_unfake,
                        "states": list(states.keys()),
                    }, ensure_ascii=False, indent=2) + "\n",
                )
                self._update(status="waiting_handoff", stage="generate_handoff")
                self._append_log("已完成动作提示词与布局基准线准备，请在外部工具生成各动作条带并上传。")
                return

            if image_only:
                gen_args = ["--provider", provider, "--prompt", prompt, "--out", str(run_dir / "character.png")]
                if image_model:
                    gen_args.extend(["--model", image_model])
                run("base", "gen", *gen_args)
                _seed_initial_roll(
                    run_dir / studio_inspect.ROLLS_DIRNAME / "base",
                    run_dir / "character.png",
                    provider=provider,
                    model=image_model,
                    prompt=prompt,
                    source="initial",
                )
            else:
                if not resume:
                    if upload:
                        with Image.open(io.BytesIO(upload)) as image:
                            suffix = IMAGE_FORMATS.get(image.format)
                            if not suffix:
                                raise ValueError("请选择 PNG、JPEG 或 WebP 图片。")
                            image.verify()
                        base_image = run_dir / f"character{suffix}"
                        base_image.write_bytes(upload)
                        _seed_initial_roll(
                            run_dir / studio_inspect.ROLLS_DIRNAME / "base",
                            base_image,
                            provider="upload",
                            model="",
                            prompt=prompt,
                            source="upload",
                        )
                    else:
                        base_image = run_dir / "character.png"
                        gen_args = ["--provider", provider, "--prompt", prompt, "--out", str(base_image)]
                        if image_model:
                            gen_args.extend(["--model", image_model])
                        run("base", "gen", *gen_args)
                        _seed_initial_roll(
                            run_dir / studio_inspect.ROLLS_DIRNAME / "base",
                            base_image,
                            provider=provider,
                            model=image_model,
                            prompt=prompt,
                            source="initial",
                        )
                    run(
                        "prepare",
                        "prepare",
                        "--force",
                        "--out-dir", str(run_dir),
                        "--character-id", run_dir.name,
                        "--base-image", str(base_image),
                        "--fit-pixel-unfake" if pixel_unfake else "--no-fit-pixel-unfake",
                        "--request-json", json.dumps({"states": states}, ensure_ascii=False),
                        use_custom_env=False,
                    )
                if provider == studio_config.PROVIDER_EXTERNAL:
                    for stage, command, args in (
                        ("extract", "extract", ()),
                        ("atlas", "compose-atlas", ()),
                    ):
                        run(stage, command, "--run-dir", str(run_dir), *args, use_custom_env=False)
                else:
                    gen_set_args = ["--provider", provider, "--concurrency", "1"]
                    if image_model:
                        gen_set_args.extend(["--model", image_model])
                    run("generate", "gen-set", "--run-dir", str(run_dir), *gen_set_args)
                    self._seed_state_rolls_from_raw(run_dir, provider, image_model, source="initial")
                    run("extract", "extract", "--run-dir", str(run_dir), use_custom_env=False)
                    run("atlas", "compose-atlas", "--run-dir", str(run_dir), use_custom_env=False)
            self._update(status="done", stage="done")
            self._append_log("路线 A 全流程处理完成，已进入实时渲染预览。")
        except (Exception, SystemExit) as exc:
            if not resume:
                try:
                    run_dir.rmdir()
                except OSError:
                    pass
            msg = _format_friendly_error(str(exc))
            self._update(status="failed", error=msg)
            self._append_log(f"失败：{msg}")

    def upload_raw(self, payload: dict[str, Any]) -> dict[str, Any]:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许写入或修改。")
        state = str(payload.get("state") or "").strip()
        as_take = bool(payload.get("asTake", False))
        data, suffix = _decode_image_upload(payload.get("image"))
        warning = _detect_fake_checkerboard(data)

        if state == "__character__":
            char_path = run_dir / f"character{suffix}"
            char_path.write_bytes(data)
            _save_roll_png(
                run_dir / studio_inspect.ROLLS_DIRNAME / "base",
                data,
                provider="external",
                model="",
                source="upload",
                set_active=True,
            )
            proj_meta = studio_inspect.read_project_meta(run_dir)
            states = proj_meta.get("states")
            pixel_unfake = bool(proj_meta.get("pixelUnfake", True))
            prepared = False
            if isinstance(states, dict) and states and not (run_dir / REQUEST_FILENAME).is_file():
                _command_with_env(
                    "prepare",
                    "--force",
                    "--out-dir", str(run_dir),
                    "--character-id", run_dir.name,
                    "--base-image", str(char_path),
                    "--fit-pixel-unfake" if pixel_unfake else "--no-fit-pixel-unfake",
                    "--request-json", json.dumps({"states": states}, ensure_ascii=False),
                )
                prepared = True
            return {"ok": True, "prepared": prepared, "warning": warning}

        req_path = run_dir / REQUEST_FILENAME
        if not req_path.is_file():
            raise ValueError("尚未找到动作配置文件 sprite-request.json。")
        request = json.loads(req_path.read_text(encoding="utf-8"))
        states = request.get("states") or {}
        if state not in states:
            raise ValueError(f"动作状态「{state}」不存在于当前项目中。")

        roll_dir = run_dir / studio_inspect.ROLLS_DIRNAME / "states" / state
        raw_dest = run_dir / layout.raw_rel(request, state)
        if raw_dest.is_file():
            _seed_initial_roll(roll_dir, raw_dest, provider="external", model="", source="initial")

        if as_take:
            roll_entry = _save_roll_png(roll_dir, data, provider="external", model="", source="upload", set_active=False)
            takes = list(states[state].get("takes") or [])
            label = f"take-{len(takes) + 1}"
            dest = run_dir / layout.take_raw_rel(request, state, label)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(io.BytesIO(data)) as im:
                im.save(dest, format="PNG")
            takes.append({"label": label, "frames": int(states[state].get("frames", 4))})
            states[state]["takes"] = takes
            atomic_write_text(req_path, json.dumps(request, ensure_ascii=False, indent=2) + "\n")
        else:
            roll_entry = _save_roll_png(roll_dir, data, provider="external", model="", source="upload", set_active=True)
            dest = raw_dest
            dest.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(io.BytesIO(data)) as im:
                im.save(dest, format="PNG")
        return {
            "ok": True,
            "relPath": dest.resolve().relative_to(run_dir.resolve()).as_posix(),
            "roll": roll_entry,
            "warning": warning,
        }

    def run_step(self, payload: dict[str, Any]) -> None:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许写入或执行操作。")
        step = str(payload.get("step") or "").strip()
        if step not in ("generate", "extract", "atlas", "extract_and_atlas"):
            raise ValueError(f"未知步骤：{step}")
        saved_meta = studio_inspect.read_project_meta(run_dir)
        provider = str(payload.get("provider") or saved_meta.get("provider") or PROVIDER_CODEX).strip()
        if provider not in ROUTE_A_PROVIDERS:
            raise ValueError(f"不支持的生图提供方：{provider}")
        model = str(payload.get("model") if "model" in payload else saved_meta.get("model") or "").strip()
        state = str(payload.get("state") or "").strip()

        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            self._job = {
                "id": project_id,
                "status": "running",
                "stage": "extract" if step == "extract_and_atlas" else step,
                "runDir": str(run_dir),
                "route": "atlas",
                "provider": provider,
                "model": model,
                "logs": [],
            }

        def work() -> None:
            env = _uses_default_codex_command(provider) if step == "generate" else None
            try:
                if step == "generate":
                    args = ["--run-dir", str(run_dir), "--provider", provider, "--concurrency", "1", "--force"]
                    if model:
                        args.extend(["--model", model])
                    if state:
                        args.extend(["--states", state])
                    self._append_log(f"执行动作行生成：{state or '全部动作'} ({provider}{f'/{model}' if model else ''})")
                    _command_with_env("gen-set", *args, env=env)
                    self._seed_state_rolls_from_raw(run_dir, provider, model, source="roll")
                elif step == "extract":
                    self._append_log("开始切帧与透明通道提取…")
                    _command_with_env("extract", "--run-dir", str(run_dir))
                elif step == "atlas":
                    self._append_log("开始合成最终精灵图集与 manifest.json…")
                    _command_with_env("compose-atlas", "--run-dir", str(run_dir))
                elif step == "extract_and_atlas":
                    self._update(stage="extract")
                    self._append_log("开始切帧与透明通道提取…")
                    _command_with_env("extract", "--run-dir", str(run_dir))
                    self._update(stage="atlas")
                    self._append_log("开始合成最终精灵图集与 manifest.json…")
                    _command_with_env("compose-atlas", "--run-dir", str(run_dir))
                self._update(status="done", stage="done")
                self._append_log(f"步骤 [{step}] 已完成。")
            except (Exception, SystemExit) as exc:
                msg = _format_friendly_error(str(exc))
                self._update(status="failed", error=msg)
                self._append_log(f"失败：{msg}")

        Thread(target=work, daemon=True).start()

    # ── Gacha / Reroll for Character Base & Action Strips ────────────

    def roll_character(self, payload: dict[str, Any]) -> dict[str, Any]:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许写入或抽卡。")
        meta = studio_inspect.read_project_meta(run_dir)
        provider = str(payload.get("provider") or meta.get("provider") or PROVIDER_CODEX).strip()
        if provider not in ROUTE_A_PROVIDERS:
            raise ValueError(f"不支持的生图提供方：{provider}")
        model = str(payload.get("model") if "model" in payload else meta.get("model") or "").strip()
        prompt = str(payload.get("prompt") if "prompt" in payload else meta.get("prompt") or "").strip()
        adopt = bool(payload.get("adopt", False))

        # Seed existing base character into roll-00 so it is never lost
        roll_dir = run_dir / studio_inspect.ROLLS_DIRNAME / "base"
        for existing in (run_dir / "character.png", *sorted(run_dir.glob("base-source.*"))):
            if existing.is_file():
                _seed_initial_roll(
                    roll_dir,
                    existing,
                    provider=meta.get("provider") or "initial",
                    model=meta.get("model") or "",
                    prompt=meta.get("prompt") or "",
                    source="initial",
                )
                break

        if provider == studio_config.PROVIDER_EXTERNAL:
            if not payload.get("image"):
                raise ValueError("外部抽卡模式请先选择一张图片上传。")
            data, _suffix = _decode_image_upload(payload.get("image"))
            warning = _detect_fake_checkerboard(data)
            entry = _save_roll_png(roll_dir, data, provider="external", model="", prompt=prompt, source="upload", set_active=adopt)
            if adopt:
                self._apply_adopted_character(run_dir, roll_dir / entry["file"], reprepare=True)
            return {"ok": True, "roll": entry, "adopted": adopt, "warning": warning}

        if not prompt:
            raise ValueError("请先输入角色外观描述词后再抽卡。")

        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            self._job = {
                "id": str(project_id),
                "status": "running",
                "stage": "roll_character",
                "runDir": str(run_dir),
                "route": "atlas",
                "provider": provider,
                "model": model,
                "logs": [f"开始角色基准图抽卡：{provider}{f' / {model}' if model else ''}"],
            }

        def work() -> None:
            env = _uses_default_codex_command(provider)
            try:
                if provider == PROVIDER_CODEX and env is None:
                    login = codex_login()
                    if login.source != AUTH_SOURCE_LOGIN:
                        raise RuntimeError(login.reason or "当前 Codex 使用 API 密钥登录，请切换到 ChatGPT 账号。")
                roll_dir.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=roll_dir, prefix=".tmp-") as tmpd:
                    out_png = Path(tmpd) / "roll.png"
                    gen_args = ["--provider", provider, "--prompt", prompt, "--out", str(out_png)]
                    if model:
                        gen_args.extend(["--model", model])
                    _command_with_env("gen", *gen_args, env=env)
                    entry = _save_roll_png(
                        roll_dir,
                        out_png.read_bytes(),
                        provider=provider,
                        model=model,
                        prompt=prompt,
                        source="roll",
                        set_active=adopt,
                    )
                if adopt:
                    self._apply_adopted_character(run_dir, roll_dir / entry["file"], reprepare=True)
                self._update(status="done", stage="done")
                self._append_log(f"角色基准图抽卡完成（{entry['id']}）。")
            except (Exception, SystemExit) as exc:
                msg = _format_friendly_error(str(exc))
                self._update(status="failed", error=msg)
                self._append_log(f"抽卡失败：{msg}")

        Thread(target=work, daemon=True).start()
        return {"ok": True, "async": True}

    def _apply_adopted_character(self, run_dir: Path, roll_png: Path, *, reprepare: bool) -> None:
        dest = run_dir / "character.png"
        shutil.copy2(roll_png, dest)
        if not reprepare:
            return
        meta = studio_inspect.read_project_meta(run_dir)
        req_path = run_dir / REQUEST_FILENAME
        states = None
        if req_path.is_file():
            try:
                req = json.loads(req_path.read_text(encoding="utf-8"))
                if isinstance(req.get("states"), dict) and req["states"]:
                    states = req["states"]
            except (OSError, json.JSONDecodeError):
                states = None
        if not states and isinstance(meta.get("states"), dict) and meta["states"]:
            states = meta["states"]
        if states:
            _command_with_env(
                "prepare",
                "--force",
                "--out-dir", str(run_dir),
                "--character-id", run_dir.name,
                "--base-image", str(dest),
                "--fit-pixel-unfake" if meta.get("pixelUnfake", True) else "--no-fit-pixel-unfake",
                "--request-json", json.dumps({"states": states}, ensure_ascii=False),
            )

    def adopt_character(self, payload: dict[str, Any]) -> dict[str, Any]:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许修改。")
        roll_id = str(payload.get("rollId") or "").strip()
        reprepare = bool(payload.get("reprepare", True))
        rerun_actions = bool(payload.get("rerunActions", False))

        roll_dir = run_dir / studio_inspect.ROLLS_DIRNAME / "base"
        index = _read_rolls_index(roll_dir)
        chosen = next((r for r in index["rolls"] if r.get("id") == roll_id), None)
        if not chosen:
            raise ValueError(f"未找到角色候选卡：{roll_id}")
        roll_path = (roll_dir / chosen["file"]).resolve()
        if not _is_under(roll_path, roll_dir) or not roll_path.is_file():
            raise ValueError("候选卡文件不存在。")

        index["activeId"] = roll_id
        _write_rolls_index(roll_dir, index)
        meta = studio_inspect.read_project_meta(run_dir)

        if not rerun_actions:
            self._apply_adopted_character(run_dir, roll_path, reprepare=reprepare)
            return {"ok": True, "activeId": roll_id, "async": False}

        provider = str(meta.get("provider") or PROVIDER_CODEX).strip()
        model = str(meta.get("model") or "").strip()
        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            self._job = {
                "id": str(project_id),
                "status": "running",
                "stage": "prepare",
                "runDir": str(run_dir),
                "route": "atlas",
                "provider": provider,
                "model": model,
                "logs": [f"已采用角色候选卡 {roll_id}，开始重新准备并生成动作…"],
            }

        def work() -> None:
            env = _uses_default_codex_command(provider)
            try:
                self._apply_adopted_character(run_dir, roll_path, reprepare=True)
                if provider != studio_config.PROVIDER_EXTERNAL:
                    self._update(stage="generate")
                    gen_args = ["--run-dir", str(run_dir), "--provider", provider, "--concurrency", "1", "--force"]
                    if model:
                        gen_args.extend(["--model", model])
                    self._append_log(f"按新角色基准图重跑全部动作 ({provider}{f'/{model}' if model else ''})…")
                    _command_with_env("gen-set", *gen_args, env=env)
                    self._seed_state_rolls_from_raw(run_dir, provider, model, source="roll")
                    self._update(stage="extract")
                    _command_with_env("extract", "--run-dir", str(run_dir))
                    self._update(stage="atlas")
                    _command_with_env("compose-atlas", "--run-dir", str(run_dir))
                self._update(status="done", stage="done")
                self._append_log("已基于新角色基准图更新全部产物。")
            except (Exception, SystemExit) as exc:
                msg = _format_friendly_error(str(exc))
                self._update(status="failed", error=msg)
                self._append_log(f"失败：{msg}")

        Thread(target=work, daemon=True).start()
        return {"ok": True, "activeId": roll_id, "async": True}

    def roll_state(self, payload: dict[str, Any]) -> dict[str, Any]:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许写入或抽卡。")
        state = str(payload.get("state") or "").strip()
        req_path = run_dir / REQUEST_FILENAME
        if not req_path.is_file():
            raise ValueError("尚未准备动作规格文件 sprite-request.json，请先完成角色基准图准备。")
        request = json.loads(req_path.read_text(encoding="utf-8"))
        states = request.get("states") or {}
        if state not in states:
            raise ValueError(f"动作「{state}」不存在于当前项目中。")

        meta = studio_inspect.read_project_meta(run_dir)
        provider = str(payload.get("provider") or meta.get("provider") or PROVIDER_CODEX).strip()
        if provider not in ROUTE_A_PROVIDERS:
            raise ValueError(f"不支持的生图提供方：{provider}")
        model = str(payload.get("model") if "model" in payload else meta.get("model") or "").strip()
        prompt_override = str(payload.get("promptOverride") or "").strip()
        adopt = bool(payload.get("adopt", False))

        raw_dest = run_dir / layout.raw_rel(request, state)
        roll_dir = run_dir / studio_inspect.ROLLS_DIRNAME / "states" / state
        if raw_dest.is_file():
            _seed_initial_roll(
                roll_dir,
                raw_dest,
                provider=meta.get("provider") or "initial",
                model=meta.get("model") or "",
                source="initial",
            )

        if provider == studio_config.PROVIDER_EXTERNAL:
            if not payload.get("image"):
                raise ValueError("外部模式请先选择一张动作条带图片上传。")
            data, _suffix = _decode_image_upload(payload.get("image"))
            warning = _detect_fake_checkerboard(data)
            should_adopt = adopt or not raw_dest.is_file()
            entry = _save_roll_png(
                roll_dir,
                data,
                provider="external",
                model="",
                prompt=prompt_override,
                source="upload",
                set_active=should_adopt,
            )
            if should_adopt:
                raw_dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(roll_dir / entry["file"], raw_dest)
            return {"ok": True, "roll": entry, "adopted": should_adopt, "warning": warning}

        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            self._job = {
                "id": str(project_id),
                "status": "running",
                "stage": "roll_state",
                "state": state,
                "runDir": str(run_dir),
                "route": "atlas",
                "provider": provider,
                "model": model,
                "logs": [f"开始动作 [{state}] 抽卡：{provider}{f' / {model}' if model else ''}"],
            }

        def work() -> None:
            env = _uses_default_codex_command(provider)
            try:
                if provider == PROVIDER_CODEX and env is None:
                    login = codex_login()
                    if login.source != AUTH_SOURCE_LOGIN:
                        raise RuntimeError(login.reason or "当前 Codex 使用 API 密钥登录，请切换到 ChatGPT 账号。")
                roll_dir.mkdir(parents=True, exist_ok=True)
                prompt_path = run_dir / layout.prompt_rel(request, state)
                prompt_text = prompt_override or (
                    prompt_path.read_text(encoding="utf-8") if prompt_path.is_file() else row_prompt(request, state, states[state])
                )
                refs: list[Path] = []
                try:
                    id_ref = identity_ref(run_dir, state, request=request)
                    if id_ref.is_file():
                        refs.append(id_ref)
                except Exception:
                    for fallback_base in (*sorted(run_dir.glob("base-source.*")), run_dir / "character.png"):
                        if fallback_base.is_file():
                            refs.append(fallback_base)
                            break
                guide_path = run_dir / layout.guide_rel(request, state)
                if guide_path.is_file():
                    refs.append(guide_path)

                with tempfile.TemporaryDirectory(dir=roll_dir, prefix=".tmp-") as tmpd:
                    tmp_prompt = Path(tmpd) / "prompt.txt"
                    tmp_prompt.write_text(prompt_text, encoding="utf-8")
                    out_png = Path(tmpd) / "roll.png"
                    gen_args = ["--provider", provider, "--prompt-file", str(tmp_prompt), "--out", str(out_png)]
                    if model:
                        gen_args.extend(["--model", model])
                    for ref in refs:
                        gen_args.extend(["--ref", str(ref)])
                    _command_with_env("gen", *gen_args, env=env)
                    should_adopt = adopt or not raw_dest.is_file()
                    entry = _save_roll_png(
                        roll_dir,
                        out_png.read_bytes(),
                        provider=provider,
                        model=model,
                        prompt=prompt_override,
                        source="roll",
                        set_active=should_adopt,
                    )
                if should_adopt:
                    raw_dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(roll_dir / entry["file"], raw_dest)
                    self._update(stage="extract")
                    self._append_log("已自动采用抽卡结果，正在重新切帧与合成图集…")
                    _command_with_env("extract", "--run-dir", str(run_dir))
                    self._update(stage="atlas")
                    _command_with_env("compose-atlas", "--run-dir", str(run_dir))
                self._update(status="done", stage="done")
                self._append_log(f"动作 [{state}] 抽卡完成（{entry['id']}）。")
            except (Exception, SystemExit) as exc:
                msg = _format_friendly_error(str(exc))
                self._update(status="failed", error=msg)
                self._append_log(f"动作抽卡失败：{msg}")

        Thread(target=work, daemon=True).start()
        return {"ok": True, "async": True}

    def adopt_state(self, payload: dict[str, Any]) -> dict[str, Any]:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许修改。")
        state = str(payload.get("state") or "").strip()
        roll_id = str(payload.get("rollId") or "").strip()
        rebuild = bool(payload.get("rebuild", True))

        req_path = run_dir / REQUEST_FILENAME
        if not req_path.is_file():
            raise ValueError("尚未找到动作配置文件 sprite-request.json。")
        request = json.loads(req_path.read_text(encoding="utf-8"))
        if state not in (request.get("states") or {}):
            raise ValueError(f"动作「{state}」不存在。")

        roll_dir = run_dir / studio_inspect.ROLLS_DIRNAME / "states" / state
        index = _read_rolls_index(roll_dir)
        chosen = next((r for r in index["rolls"] if r.get("id") == roll_id), None)
        if not chosen:
            raise ValueError(f"未找到动作候选条带：{roll_id}")
        roll_path = (roll_dir / chosen["file"]).resolve()
        if not _is_under(roll_path, roll_dir) or not roll_path.is_file():
            raise ValueError("候选条带文件不存在。")

        raw_dest = run_dir / layout.raw_rel(request, state)
        raw_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(roll_path, raw_dest)
        index["activeId"] = roll_id
        _write_rolls_index(roll_dir, index)

        if not rebuild:
            return {"ok": True, "state": state, "activeId": roll_id, "async": False}

        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            self._job = {
                "id": str(project_id),
                "status": "running",
                "stage": "extract",
                "state": state,
                "runDir": str(run_dir),
                "route": "atlas",
                "logs": [f"已采用动作 [{state}] 候选条带 {roll_id}，正在自动重新切帧与更新实时渲染…"],
            }

        def work() -> None:
            try:
                _command_with_env("extract", "--run-dir", str(run_dir))
                self._update(stage="atlas")
                _command_with_env("compose-atlas", "--run-dir", str(run_dir))
                self._update(status="done", stage="done")
                self._append_log("图集与实时渲染已更新完成。")
            except (Exception, SystemExit) as exc:
                msg = _format_friendly_error(str(exc))
                self._update(status="failed", error=msg)
                self._append_log(f"重建失败：{msg}")

        Thread(target=work, daemon=True).start()
        return {"ok": True, "state": state, "activeId": roll_id, "async": True}

    def update_fps(self, payload: dict[str, Any]) -> dict[str, Any]:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许修改。")
        state = str(payload.get("state") or "").strip()
        fps = payload.get("fps")
        if type(fps) is not int or not 1 <= fps <= 60:
            raise ValueError("FPS 须为 1–60 的整数。")
        req_path = run_dir / REQUEST_FILENAME
        if not req_path.is_file():
            raise ValueError("尚未找到 sprite-request.json。")
        request = json.loads(req_path.read_text(encoding="utf-8"))
        states = request.get("states") or {}
        if state not in states:
            raise ValueError(f"动作「{state}」不存在。")
        states[state]["fps"] = fps
        atomic_write_text(req_path, json.dumps(request, ensure_ascii=False, indent=2) + "\n")

        manifest_path = run_dir / "manifest.json"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                anim_rows = (manifest.get("animation") or {}).get("rows")
                if isinstance(anim_rows, dict) and isinstance(anim_rows.get(state), dict):
                    row_meta = anim_rows[state]
                    row_meta["fps"] = fps
                    frame_n = int(row_meta.get("frames") or len(row_meta.get("durations_ms") or []))
                    if frame_n > 0:
                        row_meta["durations_ms"] = [max(1, round(1000.0 / float(fps)))] * frame_n
                    atomic_write_text(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
            except (OSError, json.JSONDecodeError):
                pass
        return {"ok": True, "state": state, "fps": fps}

    def _serve_export_gif(self, handler, query: dict[str, list[str]]) -> None:
        project_id = (query.get("id") or [""])[0]
        state = (query.get("state") or [""])[0].strip()
        scale_raw = (query.get("scale") or ["4"])[0]
        try:
            scale = max(1, min(6, int(scale_raw)))
        except ValueError:
            scale = 4
        try:
            run_dir, _ext = self._resolve_project(project_id)
        except (OSError, ValueError) as exc:
            handler._send_json({"error": str(exc)}, 404)
            return

        manifest_path = run_dir / "manifest.json"
        atlas_png = run_dir / "sprite-sheet-alpha.png"
        if not manifest_path.is_file() or not atlas_png.is_file():
            handler._send_json({"error": "尚未合成最终图集，无法导出 GIF。"}, 404)
            return
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            handler._send_json({"error": f"读取 manifest.json 失败：{exc}"}, 500)
            return
        rows = (manifest.get("frame_layout") or {}).get("rows") or {}
        if not state:
            state = next(iter(rows.keys()), "")
        rects = rows.get(state)
        if not isinstance(rects, list) or not rects:
            handler._send_json({"error": f"图集中未找到动作「{state}」。"}, 404)
            return
        anim_rows = (manifest.get("animation") or {}).get("rows") or {}
        sm = anim_rows.get(state) or (manifest.get("states") or {}).get(state) or {}
        fps = int(sm.get("fps") or 6)
        loop = sm.get("loop") is not False

        frames: list[Image.Image] = []
        with Image.open(atlas_png) as sheet:
            rgba_sheet = sheet.convert("RGBA")
            for r in rects:
                x, y, w, h = int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"])
                frames.append(rgba_sheet.crop((x, y, x + w, y + h)))
        gif_bytes = _encode_transparent_gif(frames, fps=fps, loop=loop, scale=scale)
        fname = f"{run_dir.name}-{state}.gif"
        handler.send_response(200)
        handler.send_header("Content-Type", "image/gif")
        handler.send_header("Content-Disposition", f'attachment; filename="{fname}"')
        handler.send_header("Content-Length", str(len(gif_bytes)))
        handler.end_headers()
        handler.wfile.write(gif_bytes)

    # ── Route B: Video -> Loop ───────────────────────────────────────

    def start_video(self, payload: dict[str, Any]) -> dict[str, Any]:
        run_dir = self._run_dir(payload.get("id"))
        state = str(payload.get("state") or "idle").strip().lower()
        if not state or not STATE_NAME.fullmatch(state):
            raise ValueError("动作名称须为英文、数字、下划线或连字符。")
        direction = str(payload.get("direction") or "side").strip()
        facing = str(payload.get("facing") or "right").strip()
        character = str(payload.get("character") or "").strip() or None
        motion = str(payload.get("motion") or "").strip() or None
        play = str(payload.get("play") or "").strip() or None
        duration = payload.get("duration")
        if duration is not None and (type(duration) is not int or not 1 <= duration <= 15):
            raise ValueError("视频时长须为 1–15 秒。")
        video_provider = str(payload.get("videoProvider") or studio_config.PROVIDER_EXTERNAL).strip()
        if video_provider not in ROUTE_B_PROVIDERS:
            raise ValueError(f"路线 B 不支持该视频提供方：{video_provider}")

        data, suffix = _decode_image_upload(payload.get("still"))
        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            run_dir.mkdir(parents=True, exist_ok=False)

        try:
            still_path = run_dir / f"still{suffix}"
            still_path.write_bytes(data)

            plan = video_prompt.plan_prompt(
                direction=direction,
                state=state,
                facing=facing,
                character=character,
                motion=motion,
                duration=duration,
                play=play,
                last_frame=True,
            )
            canvas_state = "effect" if plan.get("play") == "lifetime" else state
            canvas_facing = facing if direction in ("side", "front_diagonal", "back_diagonal") else "right"
            video_canvas.run_canvas(
                still_path,
                run_dir / "canvas.png",
                state=canvas_state,
                shape=None,
                facing=canvas_facing,
                headroom=None,
                lead=None,
                report_path=run_dir / "canvas.report.json",
                fit="state",
                view=direction,
            )
            atomic_write_text(run_dir / "prompt.json", json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
            atomic_write_text(run_dir / "prompt.txt", str(plan["prompt"]).strip() + "\n")
            meta = {
                "state": state,
                "direction": direction,
                "facing": facing,
                "character": character,
                "motion": motion,
                "play": plan.get("play"),
                "duration": plan.get("duration"),
                "cycle": plan.get("cycle"),
                "last_frame": plan.get("last_frame"),
                "videoProvider": video_provider,
            }
            atomic_write_text(run_dir / "studio-video.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
        except Exception:
            for item in sorted(run_dir.rglob("*"), reverse=True):
                try:
                    item.unlink() if item.is_file() else item.rmdir()
                except OSError:
                    pass
            try:
                run_dir.rmdir()
            except OSError:
                pass
            raise

        if video_provider == studio_config.PROVIDER_EXTERNAL:
            with self._lock:
                self._job = {
                    "id": run_dir.name,
                    "status": "waiting_handoff",
                    "stage": "video_handoff",
                    "runDir": str(run_dir),
                    "route": "video",
                    "provider": video_provider,
                    "logs": ["已生成扩展画布 (canvas.png) 与视频提示词，等待上传外部工具生成的 clip.mp4。"],
                }
            return studio_inspect.inspect_project(run_dir, run_dir.name, active_job=self._job)

        with self._lock:
            self._job = {
                "id": run_dir.name,
                "status": "running",
                "stage": "clip",
                "runDir": str(run_dir),
                "route": "video",
                "provider": video_provider,
                "logs": ["已生成扩展画布，准备调用视频模型…"],
            }
        Thread(target=self._work_video, args=(run_dir, meta, True), daemon=True).start()
        return studio_inspect.inspect_project(run_dir, run_dir.name, active_job=self._job)

    def _run_video_post(self, item_dir: Path, meta: dict[str, Any]) -> None:
        self._update(stage="frames")
        self._append_log("正在抽帧并执行绿幕色键抠图与溢色消除…")
        frames_dir = item_dir / "frames"
        _command_with_env(
            "video-frames",
            "--clip", str(item_dir / "clip.mp4"),
            "--out-dir", str(frames_dir),
            "--spill", "auto",
            "--reference", str(item_dir / "canvas.png"),
        )
        frames_rep = json.loads((frames_dir / "frames.report.json").read_text(encoding="utf-8"))
        fps = float(frames_rep.get("fps") or 24.0)
        state = str(meta.get("state") or "idle")
        direction = str(meta.get("direction") or "side")
        facing = str(meta.get("facing") or "right")
        cycle = str(meta.get("cycle") or "auto")
        loop_facing = facing if direction in ("side", "front_diagonal", "back_diagonal") else "right"

        self._update(stage="loop")
        self._append_log(f"正在以 {fps} FPS 检测无缝循环周期并裁切条带…")
        loop_dir = item_dir / "loop"
        name = f"{direction}-{state}"
        _command_with_env(
            "video-loop",
            "--frames-dir", str(frames_dir / "keyed"),
            "--out-dir", str(loop_dir),
            "--fps", str(fps),
            "--state", state,
            "--cycle", cycle,
            "--facing", loop_facing,
            "--name", name,
            "--report", str(loop_dir / f"{name}.loop.report.json"),
        )

    def _work_video(self, item_dir: Path, meta: dict[str, Any], generate_clip: bool) -> None:
        provider = str(meta.get("videoProvider") or PROVIDER_GROK)
        try:
            if generate_clip:
                env = studio_config.subprocess_env(provider)
                cfg_entry = studio_config.load_config()["providers"].get(provider, {})
                vmodel = (cfg_entry.get("videoModel") or "").strip()
                cmd_args = [
                    "--provider", provider,
                    "--image", str(item_dir / "canvas.png"),
                    "--prompt-file", str(item_dir / "prompt.txt"),
                    "--out", str(item_dir / "clip.mp4"),
                    "--report", str(item_dir / "video.report.json"),
                    "--no-audio",
                ]
                last_rule = meta.get("last_frame")
                if last_rule == "canvas" and (item_dir / "canvas.png").is_file():
                    cmd_args.extend(["--last-frame", str(item_dir / "canvas.png")])
                elif last_rule == "black" and (item_dir / "canvas.end.png").is_file():
                    cmd_args.extend(["--last-frame", str(item_dir / "canvas.end.png")])
                dur = meta.get("duration")
                if isinstance(dur, int):
                    cmd_args.extend(["--duration", str(dur)])
                if vmodel:
                    cmd_args.extend(["--model", vmodel])
                self._update(stage="clip")
                self._append_log(f"正在调用 {provider} 生成视频片段…")
                try:
                    _command_with_env("video", *cmd_args, env=env)
                except GenerationUnfinished as unfinished:
                    atomic_write_text(
                        item_dir / "video.unfinished.json",
                        json.dumps(unfinished.to_dict(), ensure_ascii=False, indent=2) + "\n",
                    )
                    raise RuntimeError(f"视频任务仍在服务端队列中，可使用恢复按钮继续查询：{unfinished}") from None

            self._run_video_post(item_dir, meta)
            self._update(status="done", stage="done")
            self._append_log("路线 B 视频转循环已完成。")
        except (Exception, SystemExit) as exc:
            msg = studio_config.redact_text(str(exc))
            self._update(status="failed", error=msg)
            self._append_log(f"失败：{msg}")

    def upload_video_bytes(self, project_id: str, item: str | None, data: bytes) -> dict[str, Any]:
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许写入。")
        if not data:
            raise ValueError("视频文件为空。")
        is_mp4 = b"ftyp" in data[:64]
        is_webm = data.startswith(b"\x1a\x45\xdf\xa3")
        if not (is_mp4 or is_webm):
            raise ValueError("请上传有效的 MP4 / MOV / WebM 视频文件。")
        target_dir = (run_dir / item).resolve() if item else run_dir.resolve()
        if not _is_under(target_dir, run_dir) or not target_dir.is_dir():
            raise ValueError("目标子目录无效。")
        dest = target_dir / "clip.mp4"
        tmp = dest.with_name(dest.name + ".part")
        tmp.write_bytes(data)
        tmp.replace(dest)
        return {"ok": True, "relPath": dest.resolve().relative_to(run_dir.resolve()).as_posix(), "sizeBytes": len(data)}

    def continue_video(self, payload: dict[str, Any]) -> None:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许写入。")
        item = str(payload.get("item") or "").strip() or None
        item_dir = (run_dir / item).resolve() if item else run_dir.resolve()
        if not _is_under(item_dir, run_dir) or not (item_dir / "clip.mp4").is_file():
            raise ValueError("请先上传或生成 clip.mp4。")
        meta: dict[str, Any] = {}
        for mf in ("studio-video.json", "prompt.json"):
            p = item_dir / mf
            if p.is_file():
                try:
                    loaded = json.loads(p.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict):
                        meta = {**loaded, **meta}
                except (OSError, json.JSONDecodeError):
                    pass
        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            self._job = {
                "id": str(project_id),
                "status": "running",
                "stage": "frames",
                "runDir": str(run_dir),
                "route": "video",
                "logs": [],
            }
        Thread(target=self._work_video, args=(item_dir, meta, False), daemon=True).start()

    def resume_video(self, payload: dict[str, Any]) -> None:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许写入。")
        item = str(payload.get("item") or "").strip() or None
        item_dir = (run_dir / item).resolve() if item else run_dir.resolve()
        if not _is_under(item_dir, run_dir) or not item_dir.is_dir():
            raise ValueError("项目目录无效。")
        unfinished_path = item_dir / "video.unfinished.json"
        meta: dict[str, Any] = {}
        if (item_dir / "studio-video.json").is_file():
            meta = json.loads((item_dir / "studio-video.json").read_text(encoding="utf-8"))
        req_id = str(payload.get("requestId") or "").strip()
        provider = str(payload.get("provider") or meta.get("videoProvider") or PROVIDER_GEMINI).strip()
        if not req_id and unfinished_path.is_file():
            unf = json.loads(unfinished_path.read_text(encoding="utf-8"))
            req_id = str(unf.get("request_id") or "").strip()
        if not req_id:
            raise ValueError("未找到可恢复的视频任务 request_id。")

        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            self._job = {
                "id": str(project_id),
                "status": "running",
                "stage": "clip",
                "runDir": str(run_dir),
                "route": "video",
                "provider": provider,
                "logs": [f"正在恢复视频任务 {req_id}…"],
            }

        def work() -> None:
            try:
                env = studio_config.subprocess_env(provider)
                _command_with_env(
                    "video-resume",
                    "--provider", provider,
                    "--request-id", req_id,
                    "--out", str(item_dir / "clip.mp4"),
                    env=env,
                )
                self._run_video_post(item_dir, meta)
                self._update(status="done", stage="done")
                self._append_log("视频恢复与循环裁切已完成。")
            except (Exception, SystemExit) as exc:
                msg = studio_config.redact_text(str(exc))
                self._update(status="failed", error=msg)
                self._append_log(f"失败：{msg}")

        Thread(target=work, daemon=True).start()

    # ── Route C: Pixel-Draw ──────────────────────────────────────────

    def _build_pixel_request(self, payload: dict[str, Any]) -> pixel_draw.PixelRequest:
        subject = str(payload.get("subject") or "").strip()
        if not subject:
            raise ValueError("请输入绘制主题描述。")
        size = int(payload.get("size") or pixel_draw.SIZE_DEFAULT)
        if not pixel_draw.SIZE_MIN <= size <= pixel_draw.SIZE_MAX:
            raise ValueError(f"像素边长须为 {pixel_draw.SIZE_MIN}–{pixel_draw.SIZE_MAX}。")
        kind = str(payload.get("kind") or pixel_gates.SPRITE).strip()
        if kind not in pixel_gates.KINDS:
            raise ValueError(f"无效的资产类型：{kind}")
        raw_frames = payload.get("frames") or ("birth,peak,decay,gone" if kind == pixel_gates.EFFECT else kind)
        frames, poses = pixel_draw._frames(raw_frames, kind)
        walk_cycle = bool(payload.get("walkCycle", False))
        if walk_cycle and (kind == pixel_gates.EFFECT or len(frames) != 4):
            raise ValueError("行走循环必须正好包含 4 帧（非特效类型）。")
        palette_str = str(payload.get("palette") or "free").strip() or "free"
        rule = pixel_grid.palette_rule(palette_str)
        style = str(payload.get("style") or "").strip() or None
        motion = str(payload.get("motion") or "").strip() or None
        if motion and kind == pixel_gates.EFFECT:
            raise ValueError("特效类型不需要连续动作描述。")
        if motion and len(frames) < 2:
            raise ValueError("连续动作至少需要 2 帧。")
        answer_format = str(payload.get("answerFormat") or "chargrid").strip()
        if answer_format not in pixel_grid.FORMATS:
            raise ValueError("网格输出格式仅支持 chargrid 或 json。")
        candidates = int(payload.get("candidates") or 1)
        effort = str(payload.get("effort") or pixel_draw.EFFORT_DEFAULT).strip()
        return pixel_draw.PixelRequest(
            subject=subject,
            size=size,
            kind=kind,
            frames=frames,
            walk_cycle=walk_cycle,
            palette=rule,
            candidates=max(1, min(6, candidates)),
            effort=effort if effort in pixel_draw.EFFORT_CHOICES else pixel_draw.EFFORT_DEFAULT,
            answer_format=answer_format,
            batch=False,
            max_tokens=pixel_draw.MAX_TOKENS_SINGLE if len(frames) == 1 else pixel_draw.MAX_TOKENS_MULTI,
            pick="vision",
            style=style,
            motion=motion,
            poses=poses,
            duration_ms=int(payload.get("durationMs") or pixel_draw.GIF_FRAME_MS),
        )

    def start_pixel_draw(self, payload: dict[str, Any]) -> dict[str, Any]:
        run_dir = self._run_dir(payload.get("id"))
        provider = str(payload.get("provider") or studio_config.PROVIDER_EXTERNAL).strip()
        if provider not in ROUTE_C_PROVIDERS:
            raise ValueError(f"路线 C 不支持该提供方：{provider}")
        req = self._build_pixel_request(payload)

        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有任务正在运行。")
            run_dir.mkdir(parents=True, exist_ok=False)

        parts = pixel_draw.call_parts(req)
        prompt_text = pixel_draw.generation_prompt(req, parts[0], None)
        atomic_write_text(run_dir / "system.txt", pixel_draw.SYSTEM + "\n")
        atomic_write_text(run_dir / "prompt.txt", prompt_text + "\n")
        atomic_write_text(
            run_dir / "studio-pixel-draw.json",
            json.dumps({**req.to_dict(), "provider": provider}, ensure_ascii=False, indent=2) + "\n",
        )

        if provider == studio_config.PROVIDER_EXTERNAL:
            with self._lock:
                self._job = {
                    "id": run_dir.name,
                    "status": "waiting_handoff",
                    "stage": "grid_handoff",
                    "runDir": str(run_dir),
                    "route": "pixel-draw",
                    "provider": provider,
                    "logs": ["已生成像素网格提示词，请复制到 Gemini App / Claude 网页版并将结果粘贴回工作台。"],
                }
            return studio_inspect.inspect_project(run_dir, run_dir.name, active_job=self._job)

        with self._lock:
            self._job = {
                "id": run_dir.name,
                "status": "running",
                "stage": "pixel_draw",
                "runDir": str(run_dir),
                "route": "pixel-draw",
                "provider": provider,
                "logs": ["正在调用 Claude 生成像素网格…"],
            }

        def work() -> None:
            try:
                spec_path = run_dir / "spec.json"
                spec_payload = {
                    "subject": req.subject,
                    "size": req.size,
                    "kind": req.kind,
                    "frames": [{"name": f, "pose": req.poses[f]} if f in req.poses else f for f in req.frames],
                    "walk_cycle": req.walk_cycle,
                    "palette": req.palette.name if req.palette.name != "custom" else list(req.palette.colors),
                    **({"style": req.style} if req.style else {}),
                    **({"motion": req.motion} if req.motion else {}),
                    "duration_ms": req.duration_ms,
                }
                atomic_write_text(spec_path, json.dumps(spec_payload, ensure_ascii=False, indent=2) + "\n")
                out_sub = run_dir / "cli-out"
                env = studio_config.subprocess_env(provider)
                _command_with_env(
                    "pixel-draw",
                    "--spec", str(spec_path),
                    "--candidates", str(req.candidates),
                    "--effort", req.effort,
                    "--out-dir", str(out_sub),
                    env=env,
                )
                # Mirror CLI output files back to run_dir root so inspector shows them directly
                if out_sub.is_dir():
                    for p in out_sub.iterdir():
                        target = run_dir / p.name
                        if p.is_dir() and not target.exists():
                            import shutil
                            shutil.copytree(p, target)
                        elif p.is_file() and p.name != "spec.json":
                            import shutil
                            shutil.copy2(p, target)
                self._update(status="done", stage="done")
                self._append_log("像素网格直绘与质检已完成。")
            except (Exception, SystemExit) as exc:
                msg = studio_config.redact_text(str(exc))
                self._update(status="failed", error=msg)
                self._append_log(f"失败：{msg}")

        Thread(target=work, daemon=True).start()
        return studio_inspect.inspect_project(run_dir, run_dir.name, active_job=self._job)

    def submit_pixel_grid(self, payload: dict[str, Any]) -> dict[str, Any]:
        project_id = payload.get("id")
        run_dir, is_ext = self._resolve_project(project_id)
        if is_ext:
            raise PermissionError("巡检目录为只读模式，不允许写入。")
        text = payload.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("请先粘贴或上传模型生成的像素网格内容。")
        meta_path = run_dir / "studio-pixel-draw.json"
        if not meta_path.is_file():
            raise ValueError("未找到像素网格配置文件 studio-pixel-draw.json。")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        req = pixel_draw.PixelRequest.from_dict({k: v for k, v in meta.items() if k != "provider"})

        cand_label = str(payload.get("candidateLabel") or "c1").strip() or "c1"
        cand_dir = run_dir / "candidates" / cand_label
        cand_dir.mkdir(parents=True, exist_ok=True)
        (cand_dir / "raw.txt").write_text(text, encoding="utf-8")

        grid, issues = pixel_grid.parse_answer(text, req.answer_format, req.size, req.size, req.frames)
        g1 = pixel_draw._g1(issues)
        repair_path = run_dir / "repair-prompt.txt"
        if not g1["ok"]:
            repair_text = ""
            if grid is not None and not pixel_grid.structural(issues):
                broken = pixel_grid.row_issues(issues)
                if broken:
                    repair_text, _wanted = pixel_draw.repair_prompt(req, grid, broken)
                    atomic_write_text(repair_path, repair_text + "\n")
            report = {
                "kind": pixel_draw.REPORT_KIND,
                "status": "failed",
                "out_dir": str(run_dir),
                "source": "external-handoff",
                "request": req.to_dict(),
                "chosen": None,
                "candidates": [{
                    "id": cand_label,
                    "status": "failed",
                    "reason": "G1 网格格式或行宽校验未通过",
                    "G1": g1,
                    "gates": None,
                    "warnings": [],
                    "info": [],
                    "files": {},
                }],
            }
            atomic_write_text(run_dir / "report.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
            return {
                "ok": False,
                "g1": g1,
                "repairPrompt": repair_text,
                "project": studio_inspect.inspect_project(run_dir, str(project_id), active_job=self._job),
            }

        assert grid is not None
        repair_path.unlink(missing_ok=True)
        pixels = {name: pixel_grid.frame_pixels(grid, name) for name in req.frames}
        gates = pixel_gates.evaluate(
            pixels,
            kind=req.kind,
            rule=req.palette,
            walk_cycle=req.walk_cycle,
            motion=bool(req.motion),
        )
        files = pixel_draw.write_files(
            cand_dir,
            grid,
            req.frames,
            req.kind,
            req.palette,
            pixel_gates.colors_used(pixels),
            req.duration_ms,
        )
        # Also write rendered artifacts at top level so user can inspect immediately
        pixel_draw.write_files(
            run_dir,
            grid,
            req.frames,
            req.kind,
            req.palette,
            pixel_gates.colors_used(pixels),
            req.duration_ms,
        )
        cand_status = "passed" if gates["ok"] else "failed"
        report = {
            "kind": pixel_draw.REPORT_KIND,
            "status": "ok" if gates["ok"] else "failed",
            "out_dir": str(run_dir),
            "source": "external-handoff",
            "request": req.to_dict(),
            "chosen": cand_label if gates["ok"] else None,
            "files": files,
            "warnings": gates["warnings"],
            "info": gates["info"],
            "candidates": [{
                "id": cand_label,
                "status": cand_status,
                "reason": None if gates["ok"] else f"未通过门禁：{', '.join(gates['failed'])}",
                "G1": g1,
                "gates": gates,
                "warnings": gates["warnings"],
                "info": gates["info"],
                "files": pixel_draw._prefixed(files, f"candidates/{cand_label}"),
            }],
        }
        atomic_write_text(run_dir / "report.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        if self._job and Path(str(self._job.get("runDir", ""))).resolve() == run_dir.resolve():
            self._update(status="done" if gates["ok"] else "failed", stage="done")
        return {
            "ok": True,
            "gatesPassed": bool(gates["ok"]),
            "gates": gates,
            "project": studio_inspect.inspect_project(run_dir, str(project_id), active_job=self._job),
        }

    # ── HTTP artifact / Range streaming ──────────────────────────────

    def _serve_artifact(self, handler, query: dict[str, list[str]]) -> None:
        project_id = (query.get("id") or [""])[0]
        rel = unquote((query.get("path") or [""])[0]).lstrip("/")
        if not rel:
            handler._send_json({"error": "缺少文件路径参数。"}, 400)
            return
        try:
            run_dir, _ext = self._resolve_project(project_id)
        except (OSError, ValueError) as exc:
            handler._send_json({"error": str(exc)}, 404)
            return
        target = (run_dir / rel).resolve()
        if not _is_under(target, run_dir):
            handler._send_json({"error": "非法路径访问。"}, 403)
            return
        if not target.is_file():
            handler._send_json({"error": "文件不存在。"}, 404)
            return

        total = target.stat().st_size
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if target.suffix.lower() in (".json", ".txt", ".md", ".log") and not ctype.endswith("charset=utf-8"):
            ctype = f"{ctype}; charset=utf-8"

        range_hdr = handler.headers.get("Range")
        if range_hdr:
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", range_hdr.strip())
            if not m:
                handler.send_response(416)
                handler.send_header("Content-Range", f"bytes */{total}")
                handler.end_headers()
                return
            start_s, end_s = m.groups()
            if not start_s and not end_s:
                handler.send_response(416)
                handler.send_header("Content-Range", f"bytes */{total}")
                handler.end_headers()
                return
            if start_s:
                start = int(start_s)
                end = int(end_s) if end_s else total - 1
            else:
                suffix_len = int(end_s)
                start = max(0, total - suffix_len)
                end = total - 1
            if total == 0 or start >= total or end < start:
                handler.send_response(416)
                handler.send_header("Content-Range", f"bytes */{total}")
                handler.end_headers()
                return
            end = min(end, total - 1)
            length = end - start + 1
            handler.send_response(206)
            handler.send_header("Content-Type", ctype)
            handler.send_header("Accept-Ranges", "bytes")
            handler.send_header("Content-Range", f"bytes {start}-{end}/{total}")
            handler.send_header("Content-Length", str(length))
            handler.end_headers()
            with target.open("rb") as fh:
                fh.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = fh.read(min(65536, remaining))
                    if not chunk:
                        break
                    handler.wfile.write(chunk)
                    remaining -= len(chunk)
            return

        handler.send_response(200)
        handler.send_header("Content-Type", ctype)
        handler.send_header("Accept-Ranges", "bytes")
        handler.send_header("Content-Length", str(total))
        handler.end_headers()
        with target.open("rb") as fh:
            while True:
                chunk = fh.read(65536)
                if not chunk:
                    break
                handler.wfile.write(chunk)

    def _serve_text(self, handler, query: dict[str, list[str]]) -> None:
        project_id = (query.get("id") or [""])[0]
        rel = unquote((query.get("path") or [""])[0]).lstrip("/")
        if not rel:
            handler._send_json({"error": "缺少文件路径参数。"}, 400)
            return
        try:
            run_dir, _ext = self._resolve_project(project_id)
        except (OSError, ValueError) as exc:
            handler._send_json({"error": str(exc)}, 404)
            return
        target = (run_dir / rel).resolve()
        if not _is_under(target, run_dir):
            handler._send_json({"error": "非法路径访问。"}, 403)
            return
        if not target.is_file():
            handler._send_json({"error": "文件不存在。"}, 404)
            return
        size = target.stat().st_size
        raw = target.read_bytes()[:MAX_TEXT_PREVIEW]
        content = studio_config.redact_text(raw.decode("utf-8", errors="replace"))
        handler._send_json({
            "relPath": rel,
            "content": content,
            "sizeBytes": size,
            "truncated": size > MAX_TEXT_PREVIEW,
        })

    # ── HTTP dispatcher ──────────────────────────────────────────────

    def handle(self, handler, path: str, *, post: bool = False) -> None:
        try:
            host = urlsplit("//" + handler.headers.get("Host", "")).hostname
        except ValueError:
            host = None
        local_hosts = ("127.0.0.1", "::1")
        if handler.client_address[0] not in local_hosts or host not in (*local_hosts, "localhost"):
            handler._send_json({"error": "生成工作台仅允许本机连接。"}, 403)
            return

        query = parse_qs(urlsplit(handler.path).query)

        if not post:
            if path == STUDIO_PAGE:
                handler._serve_spa_asset("studio.html")
            elif path in ("/studio/studio.js", "/studio/studio.css") or path.startswith("/studio/studio/"):
                rel = path.removeprefix(STUDIO_PREFIX)
                handler._serve_spa_asset(rel)
            elif path == "/studio/status":
                handler._send_json(self.status())
            elif path == "/studio/projects":
                with self._lock:
                    job = dict(self._job) if self._job else None
                    ext = dict(self._external)
                handler._send_json({
                    "outputRoot": str(self.output_root),
                    "projects": studio_inspect.list_projects(self.output_root, ext, job),
                })
            elif path == "/studio/project":
                project_id = (query.get("id") or [""])[0]
                item = (query.get("item") or [""])[0] or None
                try:
                    run_dir, is_ext = self._resolve_project(project_id)
                except ValueError as exc:
                    handler._send_json({"error": str(exc)}, 404)
                    return
                with self._lock:
                    job = dict(self._job) if self._job else None
                handler._send_json(studio_inspect.inspect_project(run_dir, project_id, external=is_ext, item=item, active_job=job))
            elif path == "/studio/artifact":
                self._serve_artifact(handler, query)
            elif path == "/studio/text":
                self._serve_text(handler, query)
            elif path == "/studio/providers":
                handler._send_json(studio_config.public_config())
            elif path == "/studio/agy-models":
                force = (query.get("refresh") or [""])[0] in ("1", "true", "yes")
                handler._send_json({"models": studio_config.list_agy_models(force_refresh=force)})
            elif path == "/studio/export-gif":
                self._serve_export_gif(handler, query)
            elif path in ("/studio/character.png", "/studio/atlas.png"):
                project_id = (query.get("id") or [""])[0]
                filename = "character.png" if path.endswith("/character.png") else "sprite-sheet-alpha.png"
                try:
                    image = self._run_dir(project_id) / filename
                except (OSError, ValueError):
                    image = None
                if image is not None and image.is_file() and image.resolve() == image:
                    handler._send_file(image)
                    return
                handler._send_json({"error": "图片尚未生成。"}, 404)
            else:
                handler._send_json({"error": "页面不存在。"}, 404)
            return

        if handler.headers.get("X-Sprite-Studio") != "1":
            handler._send_json({"error": "请从生成工作台提交请求。"}, 403)
            return

        # Raw binary or whitelisted picked-file video upload (up to 128 MiB)
        if path == "/studio/upload-video":
            try:
                picked_raw = (query.get("pickedPath") or [""])[0]
                if picked_raw:
                    cand = Path(unquote(picked_raw)).resolve()
                    with self._lock:
                        allowed = cand in self._picked_files
                    if not allowed or not cand.is_file():
                        handler._send_json({"error": "请先通过系统弹窗选择有效视频文件。"}, 403)
                        return
                    if cand.stat().st_size > MAX_VIDEO_UPLOAD:
                        handler._send_json({"error": "视频文件超过 128 MiB 上限。"}, 413)
                        return
                    raw_bytes = cand.read_bytes()
                else:
                    length = int(handler.headers.get("Content-Length", 0))
                    if not 0 < length <= MAX_VIDEO_UPLOAD:
                        handler._send_json({"error": "视频文件大小无效或超过 128 MiB 上限。"}, 413)
                        return
                    raw_bytes = handler.rfile.read(length)
                project_id = (query.get("id") or [""])[0]
                item = (query.get("item") or [""])[0] or None
                handler._send_json(self.upload_video_bytes(project_id, item, raw_bytes))
            except PermissionError as exc:
                handler._send_json({"error": str(exc)}, 403)
            except (ValueError, TypeError) as exc:
                handler._send_json({"error": str(exc)}, 400)
            except (OSError, RuntimeError) as exc:
                handler._send_json({"error": str(exc)}, 500)
            return

        try:
            length = int(handler.headers.get("Content-Length", 0))
            if not 0 <= length <= MAX_BODY:
                handler._send_json({"error": "请求过大。"}, 413)
                return
            payload = json.loads(handler.rfile.read(length) or b"{}")
            if not isinstance(payload, dict):
                raise ValueError("请求格式无效。")

            if path == "/studio/auth":
                login = codex_login()
                ready = login.source == AUTH_SOURCE_LOGIN
                handler._send_json({
                    "ready": ready,
                    "message": login.reason or ("已使用 ChatGPT 账号登录。" if ready else "当前 Codex 使用 API 密钥登录。"),
                })
            elif path == "/studio/login":
                res = self.open_login(PROVIDER_CODEX)
                handler._send_json({"message": res["message"]})
            elif path == "/studio/provider-login":
                provider = str(payload.get("provider") or PROVIDER_CODEX)
                handler._send_json(self.open_login(provider))
            elif path == "/studio/providers":
                handler._send_json(studio_config.save_config(payload))
            elif path == "/studio/pick":
                kind = str(payload.get("kind") or (query.get("kind") or [native_picker.KIND_FOLDER])[0])
                multiple = bool(payload.get("multiple", False))
                title = payload.get("title") if isinstance(payload.get("title"), str) else None
                try:
                    picked = native_picker.pick(kind, title=title, multiple=multiple)
                    files = picked.get("files") or []
                    if files:
                        with self._lock:
                            if len(self._picked_files) > 100:
                                self._picked_files.clear()
                            for f in files:
                                self._picked_files.add(Path(f).resolve())
                        if kind == native_picker.KIND_IMAGE and len(files) == 1:
                            img_path = Path(files[0]).resolve()
                            if img_path.is_file() and img_path.stat().st_size <= MAX_UPLOAD:
                                raw = img_path.read_bytes()
                                mime = mimetypes.guess_type(img_path.name)[0] or "image/png"
                                picked["fileName"] = img_path.name
                                picked["mimeType"] = mime
                                picked["base64"] = base64.b64encode(raw).decode("ascii")
                    handler._send_json(picked)
                except NotImplementedError as exc:
                    handler._send_json({"error": str(exc), "code": "unsupported-platform"}, 501)
            elif path == "/studio/open-external":
                raw_dir = str(payload.get("dir") or "").strip()
                if not raw_dir:
                    picked = native_picker.pick(native_picker.KIND_FOLDER, title="选择要巡检的 sprite-gen 输出目录")
                    if picked.get("cancelled"):
                        handler._send_json({"cancelled": True})
                        return
                    raw_dir = str(picked.get("dir") or "")
                ext_id, resolved = self.register_external(Path(raw_dir))
                with self._lock:
                    job = dict(self._job) if self._job else None
                handler._send_json(studio_inspect.inspect_project(resolved, ext_id, external=True, active_job=job))
            elif path == "/studio/reveal":
                project_id = payload.get("id")
                run_dir, _ext = self._resolve_project(project_id)
                rel = str(payload.get("path") or "").strip().lstrip("/")
                target = (run_dir / rel).resolve() if rel else run_dir.resolve()
                if not _is_under(target, run_dir):
                    handler._send_json({"error": "非法路径访问。"}, 403)
                    return
                native_picker.reveal_in_explorer(target)
                handler._send_json({"ok": True, "path": str(target)})
            elif path in ("/studio/start", "/studio/resume"):
                self.start(payload, resume=path == "/studio/resume")
                handler._send_json(self.status(), 202)
            elif path == "/studio/upload-raw":
                handler._send_json(self.upload_raw(payload))
            elif path == "/studio/run-step":
                self.run_step(payload)
                handler._send_json(self.status(), 202)
            elif path == "/studio/roll-character":
                res = self.roll_character(payload)
                handler._send_json(res, 202 if res.get("async") else 200)
            elif path == "/studio/adopt-character":
                res = self.adopt_character(payload)
                handler._send_json(res, 202 if res.get("async") else 200)
            elif path == "/studio/roll-state":
                res = self.roll_state(payload)
                handler._send_json(res, 202 if res.get("async") else 200)
            elif path == "/studio/adopt-state":
                res = self.adopt_state(payload)
                handler._send_json(res, 202 if res.get("async") else 200)
            elif path == "/studio/update-fps":
                handler._send_json(self.update_fps(payload))
            elif path == "/studio/start-video":
                handler._send_json(self.start_video(payload), 202)
            elif path == "/studio/continue-video":
                self.continue_video(payload)
                handler._send_json(self.status(), 202)
            elif path == "/studio/resume-video":
                self.resume_video(payload)
                handler._send_json(self.status(), 202)
            elif path == "/studio/start-pixel-draw":
                handler._send_json(self.start_pixel_draw(payload), 202)
            elif path == "/studio/submit-grid":
                handler._send_json(self.submit_pixel_grid(payload))
            elif path == "/studio/curation":
                run_dir, _ext = self._resolve_project(payload.get("id"))
                if not (run_dir / "frames" / "frames-manifest.json").is_file():
                    raise ValueError("请先生成透明帧（需包含 frames/frames-manifest.json）。")
                handler._send_json({"url": handler.open_curation(run_dir, "zh-CN")})
            else:
                handler._send_json({"error": "页面不存在。"}, 404)
        except PermissionError as exc:
            handler._send_json({"error": str(exc)}, 403)
        except FileExistsError:
            handler._send_json({"error": "已有生成任务或同名项目。请稍候、换一个名称，或继续已有项目。"}, 409)
        except (ValueError, TypeError, FileNotFoundError) as exc:
            handler._send_json({"error": str(exc)}, 400)
        except (OSError, RuntimeError, SystemExit) as exc:
            handler._send_json({"error": studio_config.redact_text(str(exc))}, 500)
