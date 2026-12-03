# SPDX-License-Identifier: Apache-2.0

import base64
import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw

from sprite_gen.serve import studio


def wait_for_job(workspace):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        job = workspace.status()["job"]
        if job["status"] != "running":
            return job
        time.sleep(0.03)
    pytest.fail(f"generation did not finish: {job}")


def write_fixture_row(path, key, frames=4):
    row = Image.new("RGB", (96 * frames, 120), key)
    colors = ((49, 38, 72), (205, 169, 112), (148, 51, 30), (76, 42, 37), (242, 195, 143))
    for frame in range(frames):
        sprite = Image.new("RGB", (32, 40), key)
        draw = ImageDraw.Draw(sprite)
        draw.ellipse((7, 3, 23, 19), fill=colors[4])
        draw.rectangle((5, 16, 26, 29), fill=colors[0])
        draw.rectangle((9, 28, 14, 36), fill=colors[3])
        draw.rectangle((17 + frame % 2, 28, 22, 36), fill=colors[3])
        for y in range(17, 28):
            for x in range(8, 24):
                if (x + y) % 3 == 0:
                    sprite.putpixel((x, y), colors[(x * y) % len(colors)])
        row.paste(sprite.resize((96, 120), Image.Resampling.NEAREST), (frame * 96, 0))
    row.save(path)


def test_studio_upload_generates_transparent_atlas_and_resumes(monkeypatch, tmp_path):
    fixtures = Path(__file__).resolve().parents[1] / "fixtures"
    real_command = studio._command
    raw_attempts = 0

    def command(verb, *args):
        if verb != "gen-set":
            return real_command(verb, *args)
        nonlocal raw_attempts
        raw_attempts += 1
        if raw_attempts == 1:
            raise RuntimeError("fixture generation interrupted")
        run_dir = Path(args[args.index("--run-dir") + 1])
        request = json.loads((run_dir / studio.REQUEST_FILENAME).read_text(encoding="utf-8"))
        assert request["states"]["idle"]["action"] == "轻微呼吸"
        write_fixture_row(run_dir / "raw" / "idle.png", tuple(request["chroma_key"]["rgb"]))

    monkeypatch.setattr(studio, "_command", command)
    monkeypatch.setattr(studio, "codex_login", lambda: SimpleNamespace(source=studio.AUTH_SOURCE_LOGIN))
    workspace = studio.Studio(tmp_path)
    workspace.start({
        "id": "hero",
        "pixelUnfake": False,
        "image": base64.b64encode((fixtures / "facing" / "right.png").read_bytes()).decode(),
        "states": {"idle": {"frames": 4, "fps": 6, "loop": True, "action": "轻微呼吸"}},
    })
    first = wait_for_job(workspace)
    assert first["status"] == "failed"
    assert first["stage"] == "generate"
    workspace.start({"id": "hero"}, resume=True)
    finished = wait_for_job(workspace)
    assert finished["status"] == "done", finished.get("error")
    run_dir = tmp_path / "hero"
    with Image.open(run_dir / "sprite-sheet-alpha.png") as atlas:
        assert atlas.mode == "RGBA"
        assert atlas.getchannel("A").getextrema() == (0, 255)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["frame_layout"]["rows"]["idle"]) == 4


def test_studio_checks_chatgpt_login_before_generation(monkeypatch, tmp_path):
    def unexpected_command(*_args):
        pytest.fail("starting a model without ChatGPT login")

    monkeypatch.setattr(studio, "_command", unexpected_command)
    monkeypatch.setattr(studio, "codex_login", lambda: SimpleNamespace(source=None, reason="not logged in"))
    workspace = studio.Studio(tmp_path)
    workspace.start({"id": "hero", "prompt": "角色描述", "imageOnly": True})
    job = wait_for_job(workspace)
    assert (job["status"], job["stage"], job["error"]) == ("failed", "auth", "not logged in")
    assert not (tmp_path / "hero").exists()
