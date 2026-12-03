# SPDX-License-Identifier: Apache-2.0
"""Offline unit & contract tests for the official Google Gemini API provider (`gemini`)."""
from __future__ import annotations

import base64
import io
import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from PIL import Image

from http_answer import Answer
from sprite_gen import gen
from sprite_gen.gen import gemini, gemini_provider, refusal, retry, video

KEY = "AIza-synthetic-secret-token"
MP4 = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 64


def _png_bytes(color: tuple[int, int, int] = (255, 0, 255)) -> bytes:
    img = Image.new("RGB", (12, 8), color)
    for x in range(4, 8):
        for y in range(2, 6):
            img.putpixel((x, y), (20, 90, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _png_b64(color: tuple[int, int, int] = (255, 0, 255)) -> str:
    return base64.b64encode(_png_bytes(color)).decode("ascii")


def _png_file(path: Path, color: tuple[int, int, int] = (20, 90, 200)) -> Path:
    path.write_bytes(_png_bytes(color))
    return path


@pytest.fixture
def gemini_http(monkeypatch):
    monkeypatch.setenv(gemini.AUTH_ENV, KEY)
    monkeypatch.delenv("SPRITE_GEN_GEMINI_BASE_URL", raising=False)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: pytest.fail("no CLI subprocess expected"))
    state = {
        "calls": [],
        "responses": [],
        "slept": [],
    }
    monkeypatch.setattr(retry, "_sleep", state["slept"].append)

    def fake_urlopen(request, *args, **kwargs):
        url = request if isinstance(request, str) else request.full_url
        headers = {k.lower(): v for k, v in request.header_items()} if not isinstance(request, str) else {}
        body = json.loads(request.data) if (not isinstance(request, str) and request.data) else None
        state["calls"].append((request.get_method() if not isinstance(request, str) else "GET", url, headers, body))
        status, payload = state["responses"].pop(0)
        if isinstance(payload, bytes):
            answer = Answer(payload, status=status, headers={"Content-Type": "video/mp4"})
        else:
            answer = Answer(payload, status=status, headers={"Content-Type": "application/json"})
        if 200 <= status < 300:
            return answer
        raise urllib.error.HTTPError(url, status, "error", {"Content-Type": "application/json"}, answer)

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return state


def test_native_gemini_image_generation_with_refs_and_aspect_ratio(tmp_path, gemini_http, capsys):
    ref = _png_file(tmp_path / "ref.png")
    gemini_http["responses"].append((
        200,
        {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": _png_b64()}}]}}]},
    ))
    result = gen.generate_image(
        "gemini",
        "pixel knight idle",
        tmp_path / "out.png",
        refs=[ref],
        aspect_ratio="16:9",
        transparent=True,
    )
    method, url, headers, body = gemini_http["calls"][0]
    assert method == "POST"
    assert url.endswith(f"/models/{gemini.DEFAULT_IMAGE_MODEL}:generateContent")
    assert headers.get("x-goog-api-key") == KEY
    assert "authorization" not in headers
    parts = body["contents"][0]["parts"]
    assert parts[0]["inlineData"]["mimeType"] == "image/png"
    assert parts[1]["text"].endswith("pixel knight idle") or "pixel knight idle" in parts[1]["text"]
    assert body["generationConfig"]["responseModalities"] == ["IMAGE", "TEXT"]
    assert body["generationConfig"]["imageConfig"] == {"aspectRatio": "16:9"}
    with Image.open(result.out) as img:
        assert img.mode == "RGBA"
    report = result.to_dict()
    assert report["provider"] == "gemini"
    assert report["alpha"]["strategy"] == "chroma"
    err = capsys.readouterr().err
    assert gemini.AUTH_ENV in err
    assert KEY not in err and KEY not in json.dumps(report)


def test_imagen_predict_generation_and_ref_refusal(tmp_path, gemini_http):
    gemini_http["responses"].append((
        200,
        {"predictions": [{"bytesBase64Encoded": _png_b64()}]},
    ))
    result = gen.generate_image(
        "gemini",
        "pixel mage",
        tmp_path / "imagen.png",
        model="imagen-3.0-generate-002",
        aspect_ratio="3:4",
    )
    method, url, headers, body = gemini_http["calls"][0]
    assert method == "POST"
    assert url.endswith("/models/imagen-3.0-generate-002:predict")
    assert headers.get("x-goog-api-key") == KEY
    assert body == {"instances": [{"prompt": "pixel mage"}], "parameters": {"sampleCount": 1, "aspectRatio": "3:4"}}
    assert result.out.is_file()

    ref = _png_file(tmp_path / "ref.png")
    with pytest.raises(SystemExit, match="does not accept --ref"):
        gen.generate_image("gemini", "pixel mage", tmp_path / "fail.png", model="imagen-3.0-generate-002", refs=[ref])


@pytest.mark.parametrize("kwargs,pattern", [
    ({"quality": "high"}, "--quality"),
    ({"resolution": "2k"}, "--resolution"),
    ({"transparent": True, "alpha_mode": "native"}, "chroma"),
    ({"aspect_ratio": "7:5"}, "aspect ratio"),
])
def test_unsupported_knobs_refused_before_any_call(tmp_path, gemini_http, kwargs, pattern):
    with pytest.raises(SystemExit, match=pattern):
        gen.generate_image("gemini", "hero", tmp_path / "x.png", **kwargs)
    assert gemini_http["calls"] == []


def test_missing_api_key_refused(monkeypatch, tmp_path):
    monkeypatch.delenv(gemini.AUTH_ENV, raising=False)
    with pytest.raises(SystemExit, match=gemini.AUTH_ENV):
        gen.generate_image("gemini", "hero", tmp_path / "x.png")


@pytest.mark.parametrize("reply", [
    {"promptFeedback": {"blockReason": "SAFETY"}},
    {"candidates": [{"finishReason": "SAFETY", "content": {"parts": []}}]},
])
def test_content_policy_refusals(tmp_path, gemini_http, reply):
    gemini_http["responses"].append((200, reply))
    with pytest.raises(SystemExit, match=refusal.CONTENT_POLICY):
        gen.generate_image("gemini", "unsafe", tmp_path / "x.png")
    assert not (tmp_path / "x.png").exists()


def test_secret_is_masked_in_http_errors(tmp_path, gemini_http):
    gemini_http["responses"].append((401, {"error": {"message": f"Invalid key {KEY}"}}))
    with pytest.raises(SystemExit) as exc:
        gen.generate_image("gemini", "hero", tmp_path / "x.png")
    assert KEY not in str(exc.value)
    assert gemini.AUTH_ENV in str(exc.value)


def test_vision_facing_check(tmp_path, gemini_http):
    still = _png_file(tmp_path / "still.png")
    gemini_http["responses"].append((
        200,
        {"candidates": [{"content": {"parts": [{"text": "right"}]}}], "usageMetadata": {"totalTokenCount": 42}},
    ))
    text, extra = gemini_provider.GeminiProvider().inspect_facing(still, tmp_path)
    assert text == "right"
    assert extra["auth_source"] == gemini.AUTH_SOURCE_API_KEY
    assert gemini_http["calls"][0][1].endswith(f"/models/{gemini.DEFAULT_VISION_MODEL}:generateContent")


def test_veo_video_submit_poll_download_and_relay(tmp_path, monkeypatch):
    still = _png_file(tmp_path / "still.png")
    end = _png_file(tmp_path / "end.png")
    monkeypatch.setenv(gemini.AUTH_ENV, KEY)
    monkeypatch.setenv("SPRITE_GEN_GEMINI_BASE_URL", "http://127.0.0.1:9999/gem")
    seen_calls = []
    seen_dl = []

    def fake_call(method, url, token, body=None, **_kwargs):
        seen_calls.append((method, url, body))
        if method == "POST":
            return 200, {"name": f"models/{gemini.DEFAULT_VIDEO_MODEL}/operations/op-123"}
        if len([c for c in seen_calls if c[0] == "GET"]) == 1:
            return 200, {"done": False}
        return 200, {
            "done": True,
            "response": {"generateVideoResponse": {"generatedSamples": [{"video": {"uri": "https://cdn.example/clip.mp4"}}]}},
        }

    def fake_download(url, api_key, **_kwargs):
        seen_dl.append((url, api_key))
        return MP4

    req = video.VideoRequest(
        image=still,
        last_frame=end,
        prompt="breathing idle",
        out=tmp_path / "clip.mp4",
        duration=6,
        resolution="720p",
        aspect_ratio="16:9",
        provider="gemini",
    )
    res = video.generate_video(req, call=fake_call, download=fake_download, sleep=lambda _s: None)
    assert res.provider == "gemini-veo"
    assert res.request_id == f"models/{gemini.DEFAULT_VIDEO_MODEL}/operations/op-123"
    assert (tmp_path / "clip.mp4").read_bytes() == MP4
    assert seen_calls[0][1] == f"http://127.0.0.1:9999/gem/models/{gemini.DEFAULT_VIDEO_MODEL}:predictLongRunning"
    assert seen_calls[1][1] == f"http://127.0.0.1:9999/gem/models/{gemini.DEFAULT_VIDEO_MODEL}/operations/op-123"
    assert seen_dl == [("https://cdn.example/clip.mp4", KEY)]


def test_veo_inline_bytes_and_resume_on_unfinished(tmp_path, monkeypatch):
    still = _png_file(tmp_path / "still.png")
    monkeypatch.setenv(gemini.AUTH_ENV, KEY)
    monkeypatch.delenv("SPRITE_GEN_GEMINI_BASE_URL", raising=False)

    def submit_only_then_timeout(method, url, token, body=None, **_kwargs):
        if method == "POST":
            return 200, {"name": "models/veo-2.0-generate-001/operations/op-resume"}
        return 200, {"done": False}

    req = video.VideoRequest(image=still, prompt="idle", out=tmp_path / "resume.mp4", provider="gemini")
    with pytest.raises(video.GenerationUnfinished) as exc:
        video.generate_video(req, call=submit_only_then_timeout, sleep=lambda _s: None, poll_timeout=0.0)
    assert exc.value.request_id == "models/veo-2.0-generate-001/operations/op-resume"
    assert "--provider gemini" in str(exc.value)

    def inline_poll(method, url, token, body=None, **_kwargs):
        return 200, {
            "done": True,
            "response": {"generateVideoResponse": {"generatedSamples": [
                {"video": {"bytesBase64Encoded": base64.b64encode(MP4).decode("ascii")}}
            ]}},
        }

    resumed = video.resume_video(
        video.ResumeRequest(
            request_id="models/veo-2.0-generate-001/operations/op-resume",
            out=tmp_path / "resume.mp4",
            provider="gemini",
        ),
        call=inline_poll,
        sleep=lambda _s: None,
    )
    assert resumed.mode == video.MODE_RESUME
    assert resumed.provider == "gemini-veo"
    assert (tmp_path / "resume.mp4").read_bytes() == MP4
