# SPDX-License-Identifier: Apache-2.0
"""Integration and security tests for multi-route Studio, external handoff, providers config, and native pickers."""
from __future__ import annotations

import base64
import io
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw

from sprite_gen.serve import native_picker, serve_compose, studio, studio_config


def _wait_idle(base_url: str, timeout: float = 30.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with urllib.request.urlopen(f"{base_url}/studio/status") as r:
            st = json.loads(r.read())
        job = st.get("job")
        if not job or job["status"] != "running":
            return st
        time.sleep(0.05)
    pytest.fail("studio job timed out")


def _http_req(url: str, method: str = "GET", body: bytes | dict | None = None, headers: dict | None = None):
    hdrs = dict(headers or {})
    data = None
    if isinstance(body, dict):
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    elif isinstance(body, bytes):
        data = body
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    return urllib.request.urlopen(req)


def _strip_b64(key: tuple[int, int, int] = (255, 0, 255), frames: int = 4) -> str:
    row = Image.new("RGB", (96 * frames, 120), key)
    colors = ((49, 38, 72), (205, 169, 112), (148, 51, 30), (76, 42, 37), (242, 195, 143))
    for frame in range(frames):
        sprite = Image.new("RGB", (32, 40), key)
        draw = ImageDraw.Draw(sprite)
        draw.ellipse((7, 3, 23, 19), fill=colors[4])
        draw.rectangle((5, 16, 26, 29), fill=colors[0])
        draw.rectangle((9, 28, 14, 36), fill=colors[3])
        draw.rectangle((17 + frame % 2, 28, 22, 36), fill=colors[3])
        row.paste(sprite.resize((96, 120), Image.Resampling.NEAREST), (frame * 96, 0))
    buf = io.BytesIO()
    row.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


@pytest.fixture
def studio_server(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("SPRITE_GEN_CONFIG_DIR", str(tmp_path / "cfg"))
    out_root = tmp_path / "outputs"
    out_root.mkdir()
    serve_compose.ComposeHandler.mount_root = None
    serve_compose.ComposeHandler.lang = "zh-CN"
    serve_compose.ComposeHandler.studio = studio.Studio(out_root)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(serve_compose.ComposeHandler))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", out_root
    finally:
        server.shutdown()
        server.server_close()


def test_studio_config_masking_redaction_and_env(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SPRITE_GEN_CONFIG_DIR", str(tmp_path / "cfg"))
    secret = "AIza-super-secret-value-9876"
    saved = studio_config.save_config({
        "defaults": {"imageProvider": "gemini", "videoProvider": "gemini"},
        "providers": {
            "gemini": {
                "apiKey": secret,
                "baseUrl": "https://relay.example.test/v1beta/",
            },
            "grok": {"authMode": "api"},
        },
    })
    assert saved["defaults"]["imageProvider"] == "gemini"
    gem = saved["providers"]["gemini"]
    assert gem["hasKey"] is True
    assert secret not in json.dumps(saved)
    assert gem["maskedKey"] == "AIza…9876"
    assert gem["baseUrl"] == "https://relay.example.test/v1beta"

    env = studio_config.subprocess_env("gemini", force_api=True)
    assert env["GEMINI_API_KEY"] == secret
    assert env["SPRITE_GEN_GEMINI_BASE_URL"] == "https://relay.example.test/v1beta"
    assert env["SPRITE_GEN_LOGINS"] == "off"
    assert secret not in studio_config.redact_text(f"failure with {secret}")

    with pytest.raises(ValueError, match="接口地址格式无效"):
        studio_config.save_config({"providers": {"gemini": {"baseUrl": "ftp://bad.host"}}})

    cleared = studio_config.save_config({"providers": {"gemini": {"clearKey": True}}})
    assert cleared["providers"]["gemini"]["hasKey"] is False


def test_native_picker_windows_dispatch_and_compose_wire(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(sys, "platform", "win32")

    def fake_run(cmd, **_kwargs):
        kind = cmd[3]
        if kind == native_picker.KIND_FOLDER:
            return SimpleNamespace(returncode=0, stdout=json.dumps({"dir": str(tmp_path)}), stderr="")
        if kind == native_picker.KIND_IMAGE:
            img = tmp_path / "hero.png"
            return SimpleNamespace(returncode=0, stdout=json.dumps({"dir": str(tmp_path), "files": [str(img)]}), stderr="")
        return SimpleNamespace(returncode=0, stdout=json.dumps({"cancelled": True}), stderr="")

    monkeypatch.setattr(native_picker.subprocess, "run", fake_run)
    assert native_picker.pick(native_picker.KIND_FOLDER) == {"dir": str(tmp_path)}
    assert native_picker.pick(native_picker.KIND_VIDEO) == {"cancelled": True}

    monkeypatch.setattr(serve_compose.sys, "platform", "win32")
    picked = serve_compose.native_pick(serve_compose.PICK_IMAGE)
    assert picked["dir"] == str(tmp_path)
    assert picked["files"] == [str(tmp_path / "hero.png")]


def test_route_a_external_handoff_and_deterministic_completion(studio_server) -> None:
    base_url, out_root = studio_server
    fixtures = Path(__file__).resolve().parents[1] / "fixtures"
    char_b64 = base64.b64encode((fixtures / "facing" / "right.png").read_bytes()).decode("ascii")

    res = json.loads(_http_req(
        f"{base_url}/studio/start",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={
            "id": "hero-ext",
            "provider": "external",
            "pixelUnfake": False,
            "image": char_b64,
            "states": {"idle": {"frames": 4, "fps": 6, "loop": True, "action": "轻微呼吸"}},
        },
    ).read())
    assert res["job"]["id"] == "hero-ext"
    st = _wait_idle(base_url)
    assert st["job"]["status"] == "waiting_handoff", st["job"].get("error")

    detail = json.loads(_http_req(f"{base_url}/studio/project?id=hero-ext").read())
    assert detail["project"]["route"] == "atlas"
    assert len(detail["handoffCards"]) == 1
    assert "idle" == detail["handoffCards"][0]["state"]
    assert detail["handoffCards"][0]["promptText"].strip()

    req_doc = json.loads((out_root / "hero-ext" / studio.REQUEST_FILENAME).read_text(encoding="utf-8"))
    key_rgb = tuple(req_doc["chroma_key"]["rgb"])
    up_res = json.loads(_http_req(
        f"{base_url}/studio/upload-raw",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={"id": "hero-ext", "state": "idle", "image": _strip_b64(key_rgb, 4)},
    ).read())
    assert up_res["ok"] is True

    for step in ("extract", "atlas"):
        _http_req(
            f"{base_url}/studio/run-step",
            method="POST",
            headers={"X-Sprite-Studio": "1"},
            body={"id": "hero-ext", "step": step},
        ).read()
        done_st = _wait_idle(base_url)
        assert done_st["job"]["status"] == "done", done_st["job"].get("error")

    final_detail = json.loads(_http_req(f"{base_url}/studio/project?id=hero-ext").read())
    assert final_detail["canCurate"] is True
    assert final_detail["player"]["kind"] == "atlas"
    assert (out_root / "hero-ext" / "sprite-sheet-alpha.png").is_file()


def test_route_b_external_handoff_and_range_streaming(studio_server) -> None:
    base_url, out_root = studio_server
    still_img = Image.new("RGB", (64, 64), (0, 255, 0))
    for x in range(20, 44):
        for y in range(16, 56):
            still_img.putpixel((x, y), (40, 90, 210))
    buf = io.BytesIO()
    still_img.save(buf, format="PNG")
    still_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    detail = json.loads(_http_req(
        f"{base_url}/studio/start-video",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={
            "id": "knight-vid",
            "videoProvider": "external",
            "still": still_b64,
            "state": "idle",
            "direction": "side",
            "facing": "right",
            "duration": 4,
        },
    ).read())
    assert detail["project"]["status"] == "waiting_handoff"
    assert (out_root / "knight-vid" / "canvas.png").is_file()
    assert len(detail["handoffCards"]) == 1
    assert detail["handoffCards"][0]["lastFrameRule"] == "canvas"

    mp4_payload = b"\x00\x00\x00\x18ftypisom" + bytes(range(64))
    up = json.loads(_http_req(
        f"{base_url}/studio/upload-video?id=knight-vid",
        method="POST",
        headers={"X-Sprite-Studio": "1", "Content-Type": "video/mp4"},
        body=mp4_payload,
    ).read())
    assert up["ok"] is True

    range_resp = _http_req(
        f"{base_url}/studio/artifact?id=knight-vid&path=clip.mp4",
        headers={"Range": "bytes=0-15"},
    )
    assert range_resp.status == 206
    assert range_resp.headers.get("Accept-Ranges") == "bytes"
    assert range_resp.headers.get("Content-Range") == f"bytes 0-15/{len(mp4_payload)}"
    assert range_resp.read() == mp4_payload[:16]


def test_route_c_pixel_draw_handoff_repair_and_gates(studio_server) -> None:
    base_url, out_root = studio_server
    detail = json.loads(_http_req(
        f"{base_url}/studio/start-pixel-draw",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={
            "id": "slime-px",
            "provider": "external",
            "subject": "tiny green slime",
            "kind": "sprite",
            "size": 8,
            "frames": "idle_1",
            "palette": "free:8",
            "answerFormat": "chargrid",
        },
    ).read())
    assert detail["project"]["route"] == "pixel-draw"
    assert (out_root / "slime-px" / "prompt.txt").is_file()

    bad_grid = """```pixels
PALETTE
. transparent
a #112233
FRAME idle_1
........
..aaaa..
..aaa
........
........
........
........
........
END
```"""
    bad_res = json.loads(_http_req(
        f"{base_url}/studio/submit-grid",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={"id": "slime-px", "text": bad_grid},
    ).read())
    assert bad_res["ok"] is False
    assert "repairPrompt" in bad_res and "Rows to write: idle_1 3" in bad_res["repairPrompt"]

    good_grid = """```pixels
PALETTE
. transparent
a #112233
b #33cc55
FRAME idle_1
........
..aaaa..
.abbbba.
.abbbba.
.abbbba.
..aaaa..
........
........
END
```"""
    ok_res = json.loads(_http_req(
        f"{base_url}/studio/submit-grid",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={"id": "slime-px", "text": good_grid},
    ).read())
    assert ok_res["ok"] is True
    assert ok_res["gatesPassed"] is True
    assert (out_root / "slime-px" / "frame-idle_1.png").is_file()


def test_external_readonly_inspection_and_security(studio_server, tmp_path: Path) -> None:
    base_url, _out_root = studio_server
    ext_dir = tmp_path / "outside-run"
    ext_dir.mkdir()
    Image.new("RGBA", (32, 32), (10, 200, 100, 255)).save(ext_dir / "character.png")
    (ext_dir / "studio-pixel-draw.json").write_text(json.dumps({
        "subject": "readonly-check", "size": 8, "kind": "sprite",
        "frames": ["idle"], "walk_cycle": False,
        "palette": {"name": "free", "limit": 8, "colors": []},
        "candidates": 1, "effort": "high", "answer_format": "chargrid",
        "batch": False, "max_tokens": 1024, "pick": "vision",
    }), encoding="utf-8")

    opened = json.loads(_http_req(
        f"{base_url}/studio/open-external",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={"dir": str(ext_dir)},
    ).read())
    ext_id = opened["project"]["id"]
    assert opened["project"]["external"] is True

    projects = json.loads(_http_req(f"{base_url}/studio/projects").read())["projects"]
    assert any(p["id"] == ext_id and p["external"] for p in projects)

    with pytest.raises(urllib.error.HTTPError) as mut_err:
        _http_req(
            f"{base_url}/studio/submit-grid",
            method="POST",
            headers={"X-Sprite-Studio": "1"},
            body={"id": ext_id, "text": "anything"},
        )
    assert mut_err.value.code == 403

    with pytest.raises(urllib.error.HTTPError) as trav_err:
        _http_req(f"{base_url}/studio/artifact?id={ext_id}&path=../outside-secret.txt")
    assert trav_err.value.code in (400, 403)

    # New gacha & FPS mutation endpoints must also enforce 403 on read-only external directories
    for ep, body in (
        ("/studio/roll-character", {"id": ext_id, "provider": "openai", "prompt": "x"}),
        ("/studio/adopt-character", {"id": ext_id, "rollId": "roll-00"}),
        ("/studio/roll-state", {"id": ext_id, "state": "idle", "provider": "openai"}),
        ("/studio/adopt-state", {"id": ext_id, "state": "idle", "rollId": "roll-00"}),
        ("/studio/update-fps", {"id": ext_id, "state": "idle", "fps": 12}),
    ):
        with pytest.raises(urllib.error.HTTPError) as ro_err:
            _http_req(f"{base_url}{ep}", method="POST", headers={"X-Sprite-Studio": "1"}, body=body)
        assert ro_err.value.code == 403


def test_ai_mode_model_binding_gacha_adopt_fps_and_gif_export(studio_server, monkeypatch) -> None:
    base_url, out_root = studio_server
    fixtures = Path(__file__).resolve().parents[1] / "fixtures"
    char_bytes = (fixtures / "facing" / "right.png").read_bytes()
    char_b64 = base64.b64encode(char_bytes).decode("ascii")
    recorded_calls: list[tuple[str, tuple[str, ...]]] = []
    real_cmd_env = studio._command_with_env

    def fake_cmd_env(command: str, *args: str, env=None):
        recorded_calls.append((command, args))
        if command == "gen":
            out_path = Path(args[args.index("--out") + 1])
            out_path.parent.mkdir(parents=True, exist_ok=True)
            if "--ref" in args:
                # Action strip gacha call: output a valid 4-frame strip matching chroma key
                req_path = out_root / "hero-ai" / studio.REQUEST_FILENAME
                req_doc = json.loads(req_path.read_text(encoding="utf-8"))
                key_rgb = tuple(req_doc["chroma_key"]["rgb"])
                out_path.write_bytes(base64.b64decode(_strip_b64(key_rgb, 4)))
            else:
                out_path.write_bytes(char_bytes)
            return
        if command == "gen-set":
            run_dir = Path(args[args.index("--run-dir") + 1])
            req_doc = json.loads((run_dir / studio.REQUEST_FILENAME).read_text(encoding="utf-8"))
            key_rgb = tuple(req_doc["chroma_key"]["rgb"])
            raw_dest = run_dir / "raw" / "idle.png"
            raw_dest.parent.mkdir(parents=True, exist_ok=True)
            raw_dest.write_bytes(base64.b64decode(_strip_b64(key_rgb, 4)))
            return
        return real_cmd_env(command, *args, env=env)

    monkeypatch.setattr(studio, "_command_with_env", fake_cmd_env)

    # 1. Start AI project bound to openai + gpt-image-1.5
    _http_req(
        f"{base_url}/studio/start",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={
            "id": "hero-ai",
            "provider": "openai",
            "model": "gpt-image-1.5",
            "pixelUnfake": False,
            "prompt": "pixel sword hero",
            "states": {"idle": {"frames": 4, "fps": 6, "loop": True, "action": "gentle breathing"}},
        },
    ).read()
    st = _wait_idle(base_url)
    assert st["job"]["status"] == "done", st["job"].get("error")

    # Verify both base gen and gen-set received the exact chosen provider & model
    gen_call = next(args for verb, args in recorded_calls if verb == "gen")
    genset_call = next(args for verb, args in recorded_calls if verb == "gen-set")
    assert "--provider" in gen_call and gen_call[gen_call.index("--provider") + 1] == "openai"
    assert "--model" in gen_call and gen_call[gen_call.index("--model") + 1] == "gpt-image-1.5"
    assert "--provider" in genset_call and genset_call[genset_call.index("--provider") + 1] == "openai"
    assert "--model" in genset_call and genset_call[genset_call.index("--model") + 1] == "gpt-image-1.5"

    # Verify AI mode hides external handoff cards and exposes 5 vertical stages (no curate step)
    detail = json.loads(_http_req(f"{base_url}/studio/project?id=hero-ai").read())
    assert detail["projectMeta"]["mode"] == "ai"
    assert detail["projectMeta"]["provider"] == "openai"
    assert detail["projectMeta"]["model"] == "gpt-image-1.5"
    assert detail["handoffCards"] == []
    assert [s["id"] for s in detail["steps"]] == ["character", "prepare", "generate", "extract", "atlas"]
    assert len(detail["baseRolls"]["rolls"]) == 1
    assert len(detail["atlasStates"][0]["rolls"]["rolls"]) == 1

    # 2. Character gacha with a DIFFERENT provider & model (gemini / gemini-3-pro-image-preview)
    recorded_calls.clear()
    _http_req(
        f"{base_url}/studio/roll-character",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={
            "id": "hero-ai",
            "provider": "gemini",
            "model": "gemini-3-pro-image-preview",
            "prompt": "pixel sword hero v2",
            "adopt": False,
        },
    ).read()
    st = _wait_idle(base_url)
    assert st["job"]["status"] == "done", st["job"].get("error")
    c_call = next(args for verb, args in recorded_calls if verb == "gen")
    assert c_call[c_call.index("--provider") + 1] == "gemini"
    assert c_call[c_call.index("--model") + 1] == "gemini-3-pro-image-preview"

    detail2 = json.loads(_http_req(f"{base_url}/studio/project?id=hero-ai").read())
    assert len(detail2["baseRolls"]["rolls"]) == 2
    roll_new = detail2["baseRolls"]["rolls"][-1]
    assert roll_new["provider"] == "gemini"
    assert roll_new["model"] == "gemini-3-pro-image-preview"

    # Adopt the new character roll
    adopt_char = json.loads(_http_req(
        f"{base_url}/studio/adopt-character",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={"id": "hero-ai", "rollId": roll_new["id"], "reprepare": True, "rerunActions": False},
    ).read())
    assert adopt_char["ok"] is True
    assert adopt_char["activeId"] == roll_new["id"]

    # 3. Action strip gacha with a DIFFERENT model (grok / grok-imagine-image)
    recorded_calls.clear()
    _http_req(
        f"{base_url}/studio/roll-state",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={
            "id": "hero-ai",
            "state": "idle",
            "provider": "grok",
            "model": "grok-imagine-image",
            "adopt": False,
        },
    ).read()
    st = _wait_idle(base_url)
    assert st["job"]["status"] == "done", st["job"].get("error")
    s_call = next(args for verb, args in recorded_calls if verb == "gen")
    assert s_call[s_call.index("--provider") + 1] == "grok"
    assert s_call[s_call.index("--model") + 1] == "grok-imagine-image"
    assert "--ref" in s_call

    detail3 = json.loads(_http_req(f"{base_url}/studio/project?id=hero-ai").read())
    state_rolls = detail3["atlasStates"][0]["rolls"]["rolls"]
    assert len(state_rolls) == 2
    assert state_rolls[-1]["provider"] == "grok"

    # Adopt rolled action strip -> auto rebuilds extract + compose-atlas
    _http_req(
        f"{base_url}/studio/adopt-state",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={"id": "hero-ai", "state": "idle", "rollId": state_rolls[-1]["id"], "rebuild": True},
    ).read()
    st = _wait_idle(base_url)
    assert st["job"]["status"] == "done", st["job"].get("error")

    # 4. Live FPS update + transparent GIF export
    fps_res = json.loads(_http_req(
        f"{base_url}/studio/update-fps",
        method="POST",
        headers={"X-Sprite-Studio": "1"},
        body={"id": "hero-ai", "state": "idle", "fps": 12},
    ).read())
    assert fps_res == {"ok": True, "state": "idle", "fps": 12}
    manifest = json.loads((out_root / "hero-ai" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["animation"]["rows"]["idle"]["fps"] == 12
    assert manifest["animation"]["rows"]["idle"]["durations_ms"] == [83, 83, 83, 83]

    gif_resp = _http_req(f"{base_url}/studio/export-gif?id=hero-ai&state=idle&scale=2")
    assert gif_resp.headers.get("Content-Type") == "image/gif"
    gif_bytes = gif_resp.read()
    assert gif_bytes.startswith(b"GIF8")


def test_friendly_503_error_and_provider_model_presets() -> None:
    msg = studio._format_friendly_error(
        "antigravity-gen: UNAVAILABLE (code 503): No capacity available for model gemini-3.1-flash-image"
    )
    assert "503" in msg and "过载" in msg and "gemini-3.1-flash-image" in msg
    plain = studio._format_friendly_error("not logged in")
    assert plain == "not logged in"

    pub = studio_config.public_config()
    assert len(pub["providers"]["openai"]["imageModels"]) >= 3
    assert len(pub["providers"]["gemini"]["imageModels"]) >= 3
    assert pub["providers"]["openai"]["imageModelKind"] == "image"
    assert pub["providers"]["antigravity"]["imageModelKind"] == "driver"
