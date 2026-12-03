# SPDX-License-Identifier: Apache-2.0
"""Local browser entry point for the existing Codex sprite pipeline."""

from __future__ import annotations

import base64
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import parse_qs, urlsplit

from PIL import Image

from sprite_gen.gen.base import PROVIDER_CODEX, provider_binary, provider_subprocess_env
from sprite_gen.gen.codex_provider import AUTH_SOURCE_LOGIN, codex_login
from sprite_gen.gen.prepare import DEFAULT_STATES
from sprite_gen.spec.runio import REQUEST_FILENAME

MAX_UPLOAD = 16 * 1024 * 1024
MAX_BODY = MAX_UPLOAD * 4 // 3 + 16_384
PROJECT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}")
IMAGE_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}
STUDIO_PAGE = "/studio"
STUDIO_PREFIX = "/studio/"


def _command(command: str, *args: str) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "sprite_gen.cli", command, *args],
        capture_output=True, encoding="utf-8", errors="replace",
    )
    if result.returncode:
        lines = (result.stderr.strip() or result.stdout.strip()).splitlines()
        raise RuntimeError("\n".join(lines[-14:]) or f"{command} 退出码 {result.returncode}")


def _parse_states(raw: object) -> dict:
    if not isinstance(raw, dict) or not raw or raw.keys() - DEFAULT_STATES.keys():
        raise ValueError("请至少选择一个有效动作。")
    states = {}
    for name, defaults in DEFAULT_STATES.items():
        if name not in raw:
            continue
        entry = raw[name]
        if not isinstance(entry, dict):
            raise ValueError("动作参数无效。")
        frames, fps = entry.get("frames"), entry.get("fps")
        if type(frames) is not int or not 1 <= frames <= 16:
            raise ValueError("每个动作的帧数须为 1–16。")
        if type(fps) is not int or not 1 <= fps <= 60:
            raise ValueError("播放速度须为 1–60 FPS。")
        loop = entry.get("loop", defaults["loop"])
        action = entry.get("action", "")
        if type(loop) is not bool or not isinstance(action, str) or len(action) > 500:
            raise ValueError("循环选项或动作描述无效。")
        states[name] = {**defaults, "frames": frames, "fps": fps, "loop": loop,
                        "action": action.strip() or defaults["action"]}
    return states


class Studio:
    def __init__(self, output_root: Path) -> None:
        self.output_root = output_root.resolve()
        self._lock = Lock()
        self._job: dict | None = None
        self._login: subprocess.Popen | None = None

    def status(self) -> dict:
        with self._lock:
            return {"job": dict(self._job) if self._job else None,
                    "presets": DEFAULT_STATES, "outputRoot": str(self.output_root)}

    def _update(self, **values) -> None:
        with self._lock:
            self._job.update(values)

    def _run_dir(self, project_id: object) -> Path:
        if not isinstance(project_id, str) or not PROJECT_ID.fullmatch(project_id):
            raise ValueError("项目名称须为 1–48 个字母、数字、连字符或下划线。")
        path = self.output_root / project_id
        if path.resolve() != path:
            raise ValueError("请使用输出目录下的真实项目文件夹。")
        return path

    def open_login(self) -> None:
        with self._lock:
            if self._login and self._login.poll() is None:
                return
            if self._job and self._job["status"] == "running":
                raise RuntimeError("请等待当前生成任务结束后再登录。")
            try:
                self._login = subprocess.Popen(
                    [provider_binary(PROVIDER_CODEX), "login"],
                    env=provider_subprocess_env(), stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            except FileNotFoundError as exc:
                raise RuntimeError("未找到 Codex CLI。请先安装 Codex CLI。") from exc

    def start(self, payload: dict, *, resume: bool = False) -> None:
        run_dir = self._run_dir(payload.get("id"))
        image_only, prompt, upload, states = False, "", b"", {}
        pixel_unfake = True
        if not resume:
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
        with self._lock:
            if self._job and self._job["status"] == "running":
                raise FileExistsError("已有生成任务正在运行。")
            if resume:
                if not (run_dir / REQUEST_FILENAME).is_file():
                    raise ValueError("未找到该动作项目。")
            else:
                run_dir.mkdir(parents=True, exist_ok=False)
            self._job = {"id": run_dir.name, "status": "running", "stage": "auth",
                         "runDir": str(run_dir), "imageOnly": image_only}
        Thread(target=self._work, args=(run_dir, prompt.strip(), upload, states, image_only, pixel_unfake, resume),
               daemon=True).start()

    def _work(self, run_dir: Path, prompt: str, upload: bytes, states: dict,
              image_only: bool, pixel_unfake: bool, resume: bool) -> None:
        def run(stage: str, command: str, *args: str) -> None:
            self._update(stage=stage)
            _command(command, *args)

        try:
            login = codex_login()
            if login.source != AUTH_SOURCE_LOGIN:
                raise RuntimeError(login.reason or "当前 Codex 使用 API 密钥登录，请切换到 ChatGPT 账号。")
            if image_only:
                run("base", "gen", "--provider", "codex", "--prompt", prompt,
                    "--out", str(run_dir / "character.png"))
            else:
                if not resume:
                    with tempfile.TemporaryDirectory(dir=self.output_root, prefix=".studio-") as staging:
                        if upload:
                            with Image.open(io.BytesIO(upload)) as image:
                                suffix = IMAGE_FORMATS.get(image.format)
                                if not suffix:
                                    raise ValueError("请选择 PNG、JPEG 或 WebP 图片。")
                                image.verify()
                            base_image = Path(staging) / f"character{suffix}"
                            base_image.write_bytes(upload)
                        else:
                            base_image = Path(staging) / "character.png"
                            run("base", "gen", "--provider", "codex", "--prompt", prompt,
                                "--out", str(base_image))
                        run("prepare", "prepare", "--out-dir", str(run_dir), "--character-id", run_dir.name,
                            "--base-image", str(base_image),
                            "--fit-pixel-unfake" if pixel_unfake else "--no-fit-pixel-unfake",
                            "--request-json", json.dumps({"states": states}, ensure_ascii=False))
                for stage, command, args in (
                    ("generate", "gen-set", ("--provider", "codex", "--concurrency", "1")),
                    ("extract", "extract", ()),
                    ("atlas", "compose-atlas", ()),
                ):
                    run(stage, command, "--run-dir", str(run_dir), *args)
            self._update(status="done", stage="done")
        except (Exception, SystemExit) as exc:
            if not resume:
                try:
                    run_dir.rmdir()
                except OSError:
                    pass
            self._update(status="failed", error=str(exc))

    def handle(self, handler, path: str, *, post: bool = False) -> None:
        try:
            host = urlsplit("//" + handler.headers.get("Host", "")).hostname
        except ValueError:
            host = None
        local_hosts = ("127.0.0.1", "::1")
        if handler.client_address[0] not in local_hosts or host not in (*local_hosts, "localhost"):
            handler._send_json({"error": "生成工作台仅允许本机连接。"}, 403)
            return
        if not post:
            if path == STUDIO_PAGE:
                handler._serve_spa_asset("studio.html")
            elif path in ("/studio/studio.js", "/studio/studio.css"):
                handler._serve_spa_asset(path.removeprefix(STUDIO_PREFIX))
            elif path == "/studio/status":
                handler._send_json(self.status())
            elif path in ("/studio/character.png", "/studio/atlas.png"):
                query = parse_qs(urlsplit(handler.path).query)
                project_id = query.get("id", [""])[0]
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
                handler._send_json({"ready": ready, "message": login.reason or (
                    "已使用 ChatGPT 账号登录。" if ready else "当前 Codex 使用 API 密钥登录。"
                )})
            elif path == "/studio/login":
                self.open_login()
                handler._send_json({"message": "已启动 Codex 登录。请在浏览器完成登录，再点击「检查 Codex 登录」。"})
            elif path in ("/studio/start", "/studio/resume"):
                self.start(payload, resume=path == "/studio/resume")
                handler._send_json(self.status(), 202)
            elif path == "/studio/curation":
                run_dir = self._run_dir(payload.get("id"))
                if not (run_dir / "frames" / "frames-manifest.json").is_file():
                    raise ValueError("请先生成透明帧。")
                handler._send_json({"url": handler.open_curation(run_dir, "zh-CN")})
            else:
                handler._send_json({"error": "页面不存在。"}, 404)
        except FileExistsError:
            handler._send_json({"error": "已有生成任务或同名项目。请稍候、换一个名称，或继续已有项目。"}, 409)
        except (ValueError, TypeError) as exc:
            handler._send_json({"error": str(exc)}, 400)
        except (OSError, RuntimeError, SystemExit) as exc:
            handler._send_json({"error": str(exc)}, 500)
