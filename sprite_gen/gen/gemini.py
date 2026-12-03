# SPDX-License-Identifier: Apache-2.0
"""Google Gemini REST API client for image generation, vision checks, and Veo video clips.

Uses raw stdlib HTTP via `xai.http_json` / `retry.ask` / `address` (GEMINI) — zero third-party SDKs.
Every call announces per-call API billing (`GEMINI_API_KEY`) before sending, redacts credentials
from error messages (`refusal.masked`), and respects `SPRITE_GEN_GEMINI_BASE_URL` for relays.
"""
from __future__ import annotations

import base64
import binascii
import io
import mimetypes
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from PIL import Image, UnidentifiedImageError

from . import address, refusal, retry, xai
from .base import (
    GEN_TIMEOUT_SECONDS,
    PROVIDER_GEMINI,
    announce_api_billing,
    env_api_key,
)

AUTH_ENV = "GEMINI_API_KEY"
AUTH_SOURCE_API_KEY = "gemini-api-key"

DEFAULT_IMAGE_MODEL = "gemini-2.5-flash-image"
DEFAULT_VIDEO_MODEL = "veo-2.0-generate-001"
DEFAULT_VISION_MODEL = "gemini-2.5-flash"

ASPECT_RATIOS = ("1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9")
MAX_REFS = 4
VIDEO_MAX_REFS = 3
VIDEO_POLL_INTERVAL = 4.0
DOWNLOAD_ATTEMPTS = 3

# Operation names look like `models/veo-2.0-generate-001/operations/xyz123`.
OPERATION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
_SAFETY_REASONS = frozenset({"SAFETY", "IMAGE_SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "RECITATION"})


def resolve_api_key(*, who: str = PROVIDER_GEMINI, env: Mapping[str, str] | None = None) -> str:
    """Resolve GEMINI_API_KEY or fail loudly before making any request."""
    key = env_api_key(AUTH_ENV, env, who=who)
    if key:
        return key
    raise SystemExit(
        f"{who}: no Gemini API key — set {AUTH_ENV}=<your Google AI Studio key>."
    )


def validate_operation_id(raw: str, *, verb: str = "video-resume") -> str:
    value = raw.strip().strip("/") if raw.strip().endswith("/") else raw.strip()
    if (
        not value
        or value.startswith("/")
        or ".." in value.split("/")
        or "//" in value
        or "?" in value
        or "#" in value
        or "%" in value
        or not OPERATION_ID.fullmatch(value)
    ):
        raise SystemExit(
            f"{verb}: invalid Gemini operation id {raw!r}; expected e.g. models/{DEFAULT_VIDEO_MODEL}/operations/<id>"
        )
    return value


def _http_call(
    method: str,
    url: str,
    token: str,
    body: dict | None = None,
    *,
    timeout: float = xai.HTTP_TIMEOUT_SECONDS,
    deadline: float | None = None,
) -> tuple[int, Any]:
    return xai.http_json(
        method,
        url,
        "",
        body,
        timeout=timeout,
        deadline=deadline,
        scheme="",
        headers={"x-goog-api-key": token},
    )


HttpCall = Callable[..., tuple[int, Any]]
Download = Callable[..., bytes]


def _post(
    call: HttpCall,
    url: str,
    api_key: str,
    body: dict[str, Any],
    *,
    label: str,
    deadline: float | None,
    sleep: Callable[[float], None] | None = None,
) -> tuple[int, Any, int]:
    status, reply, _headers, sends = retry.ask(
        lambda: (*call("POST", url, api_key, body, deadline=deadline), None),
        provider=address.GEMINI,
        who=PROVIDER_GEMINI,
        label=label,
        sleep=sleep,
        kind=refusal.provider_code,
        deadline=deadline,
    )
    return status, reply, sends


def _image_part(path: Path, *, label: str) -> dict[str, Any]:
    try:
        raw = path.read_bytes()
        with Image.open(io.BytesIO(raw)) as img:
            img.load()
            mime = Image.MIME.get(img.format)
        if mime not in ("image/png", "image/jpeg", "image/webp"):
            raise ValueError("image must be PNG, JPEG or WebP")
    except (OSError, ValueError, UnidentifiedImageError) as exc:
        raise SystemExit(f"{label}: invalid reference image {path}: {exc}") from exc
    return {"inlineData": {"mimeType": mime, "data": base64.b64encode(raw).decode("ascii")}}


def _error_detail(reply: Any, api_key: str) -> str:
    return refusal.said(reply, api_key)


def _check_http_error(status: int, reply: Any, api_key: str, *, label: str, sends: int = 1) -> None:
    if 200 <= status < 300:
        return
    refused = refusal.read(PROVIDER_GEMINI, reply)
    if status in (401, 403):
        raise SystemExit(
            f"{label}: {AUTH_ENV} rejected (HTTP {status}){refused.suffix()}; check your Gemini API key"
            f"{_error_detail(reply, api_key)}"
        )
    raise SystemExit(
        f"{label}: {refused.reason('request failed')} (HTTP {status}){refused.suffix()}; "
        f"{retry.tail(sends)}{_error_detail(reply, api_key)}"
    )


def generate_image_bytes(
    prompt: str,
    *,
    refs: list[Path] | tuple[Path, ...] = (),
    model: str = DEFAULT_IMAGE_MODEL,
    aspect_ratio: str | None = None,
    api_key: str | None = None,
    call: HttpCall | None = None,
    sleep: Callable[[float], None] | None = None,
    deadline: float | None = None,
) -> tuple[bytes, str, dict[str, Any]]:
    """Generate one image via Gemini native image model or Imagen :predict."""
    if not prompt.strip():
        raise SystemExit("gemini-gen: empty prompt")
    if aspect_ratio is not None and aspect_ratio not in ("auto", *ASPECT_RATIOS):
        raise SystemExit(
            f"gemini-gen: unsupported aspect ratio {aspect_ratio!r}; expected one of {', '.join(ASPECT_RATIOS)}"
        )
    if len(refs) > MAX_REFS:
        raise SystemExit(f"gemini-gen: at most {MAX_REFS} reference images are supported")

    key = api_key or resolve_api_key(who="gemini-gen")
    send = call or _http_call
    started = time.monotonic()
    call_deadline = deadline if deadline is not None else started + GEN_TIMEOUT_SECONDS
    model_name = (model or DEFAULT_IMAGE_MODEL).removeprefix("models/")

    announce_api_billing(PROVIDER_GEMINI, AUTH_ENV, f" (model={model_name})")

    if model_name.startswith("imagen-"):
        if refs:
            raise SystemExit(
                f"gemini-gen: model {model_name!r} does not accept --ref reference images; use {DEFAULT_IMAGE_MODEL}"
            )
        endpoint = f"/models/{model_name}:predict"
        parameters: dict[str, Any] = {"sampleCount": 1}
        if aspect_ratio and aspect_ratio != "auto":
            parameters["aspectRatio"] = aspect_ratio
        body: dict[str, Any] = {"instances": [{"prompt": prompt}], "parameters": parameters}
        status, reply, sends = _post(
            send, address.url(address.GEMINI, endpoint), key, body,
            label="gen", deadline=call_deadline, sleep=sleep,
        )
        _check_http_error(status, reply, key, label="gemini-gen", sends=sends)
        preds = reply.get("predictions") if isinstance(reply, dict) else None
        if not isinstance(preds, list) or not preds or not isinstance(preds[0], dict):
            raise SystemExit(
                f"gemini-gen: expected image prediction in response; nothing published{_error_detail(reply, key)}"
            )
        if preds[0].get("raiFilteredReason"):
            raise SystemExit(f"gemini-gen: {refusal.CONTENT_POLICY}{_error_detail(reply, key)}")
        encoded = preds[0].get("bytesBase64Encoded")
        if not isinstance(encoded, str) or not encoded:
            raise SystemExit("gemini-gen: response has no bytesBase64Encoded image; nothing published")
        try:
            data = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise SystemExit("gemini-gen: response image base64 is invalid; nothing published") from exc
        return data, model_name, {"endpoint": endpoint, "transport": "gemini-api", "auth_source": AUTH_SOURCE_API_KEY}

    endpoint = f"/models/{model_name}:generateContent"
    parts: list[dict[str, Any]] = [_image_part(Path(ref), label="gemini-gen") for ref in refs]
    parts.append({"text": prompt})
    gen_config: dict[str, Any] = {"responseModalities": ["IMAGE", "TEXT"]}
    if aspect_ratio and aspect_ratio != "auto":
        gen_config["imageConfig"] = {"aspectRatio": aspect_ratio}
    body = {"contents": [{"parts": parts}], "generationConfig": gen_config}

    status, reply, sends = _post(
        send, address.url(address.GEMINI, endpoint), key, body,
        label="gen", deadline=call_deadline, sleep=sleep,
    )
    _check_http_error(status, reply, key, label="gemini-gen", sends=sends)
    if not isinstance(reply, dict):
        raise SystemExit("gemini-gen: unexpected non-object JSON response; nothing published")
    prompt_fb = reply.get("promptFeedback")
    if isinstance(prompt_fb, dict) and prompt_fb.get("blockReason"):
        raise SystemExit(f"gemini-gen: {refusal.CONTENT_POLICY}{_error_detail(reply, key)}")
    candidates = reply.get("candidates")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        raise SystemExit(f"gemini-gen: response returned no image candidates{_error_detail(reply, key)}")
    cand = candidates[0]
    finish_reason = cand.get("finishReason")
    if isinstance(finish_reason, str) and finish_reason in _SAFETY_REASONS:
        raise SystemExit(f"gemini-gen: {refusal.CONTENT_POLICY} ({finish_reason}){_error_detail(reply, key)}")

    content = cand.get("content") or {}
    raw_parts = content.get("parts") if isinstance(content, dict) else None
    encoded = None
    if isinstance(raw_parts, list):
        for part in raw_parts:
            if not isinstance(part, dict):
                continue
            inline = part.get("inlineData") or part.get("inline_data")
            if isinstance(inline, dict) and isinstance(inline.get("data"), str) and inline["data"]:
                encoded = inline["data"]
                break
    if not encoded:
        raise SystemExit(f"gemini-gen: response contained no image data{_error_detail(reply, key)}")
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise SystemExit("gemini-gen: response image base64 is invalid; nothing published") from exc
    return data, model_name, {"endpoint": endpoint, "transport": "gemini-api", "auth_source": AUTH_SOURCE_API_KEY}


def inspect_image_text(
    path: Path,
    prompt: str,
    *,
    model: str = DEFAULT_VISION_MODEL,
    label: str = "facing vision check",
    api_key: str | None = None,
    call: HttpCall | None = None,
    deadline: float | None = None,
) -> tuple[str, dict[str, Any]]:
    """Run one vision check against Gemini generateContent."""
    key = api_key or resolve_api_key(who="gemini-vision")
    send = call or _http_call
    model_name = (model or DEFAULT_VISION_MODEL).removeprefix("models/")
    announce_api_billing(PROVIDER_GEMINI, AUTH_ENV, f" ({label})")
    call_deadline = deadline if deadline is not None else time.monotonic() + xai.HTTP_TIMEOUT_SECONDS
    body = {
        "contents": [{"parts": [_image_part(Path(path), label="gemini-vision"), {"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 256, "temperature": 0.0},
    }
    endpoint = f"/models/{model_name}:generateContent"
    status, reply, sends = _post(
        send, address.url(address.GEMINI, endpoint), key, body,
        label=label, deadline=call_deadline,
    )
    _check_http_error(status, reply, key, label="gemini-vision", sends=sends)
    candidates = reply.get("candidates") if isinstance(reply, dict) else None
    if not isinstance(candidates, list) or not candidates:
        raise SystemExit(f"gemini-vision: response returned no candidates{_error_detail(reply, key)}")
    parts = ((candidates[0].get("content") or {}).get("parts") or []) if isinstance(candidates[0], dict) else []
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and isinstance(p.get("text"), str))
    return text, {
        "model": model_name,
        "auth_source": AUTH_SOURCE_API_KEY,
        "transport": "gemini-api",
        "usage": reply.get("usageMetadata") if isinstance(reply, dict) else None,
    }


class JobUnfinished(Exception):
    """Raised when a Veo operation was submitted (and possibly billed) but did not finish downloading."""

    def __init__(
        self,
        said: str,
        *,
        job_id: str,
        model: str | None,
        polls: int,
        polls_refused: int = 0,
        polls_unanswered: int = 0,
        last_http: int | None = None,
        last_status: Any = None,
        last_error: str | None = None,
        elapsed_seconds: float = 0.0,
        downloads: int = 0,
        last_download: dict[str, Any] | None = None,
        made: bool = False,
    ) -> None:
        super().__init__(said)
        self.said = said
        self.job_id = job_id
        self.model = model
        self.polls = polls
        self.polls_refused = polls_refused
        self.polls_unanswered = polls_unanswered
        self.last_http = last_http
        self.last_status = last_status
        self.last_error = last_error
        self.elapsed_seconds = elapsed_seconds
        self.downloads = downloads
        self.last_download = last_download
        self.made = made


@dataclass(frozen=True)
class VideoJob:
    id: str
    data: bytes
    model: str | None
    polls: int
    polls_refused: int
    polls_unanswered: int
    downloads: int
    elapsed_seconds: float
    host: str | None = None


def http_download(url: str, api_key: str, *, deadline: float | None = None) -> bytes:
    """Download a finished Veo clip via `address.fetched(address.GEMINI, url)` with `x-goog-api-key`."""
    target = address.fetched(address.GEMINI, url)
    request = urllib.request.Request(target)
    if api_key:
        request.add_header("x-goog-api-key", api_key)
    try:
        with urllib.request.urlopen(request, timeout=xai.time_left(xai.HTTP_TIMEOUT_SECONDS, deadline)) as response:
            return xai.read_whole(response, xai.HTTP_TIMEOUT_SECONDS, deadline)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code}") from exc
    except xai.NO_ANSWER as exc:
        raise xai.no_answer(exc) from exc


def _veo_image_obj(path: Path, *, label: str) -> dict[str, str]:
    try:
        raw = path.read_bytes()
        with Image.open(io.BytesIO(raw)) as img:
            img.load()
            mime = Image.MIME.get(img.format) or mimetypes.guess_type(path.name)[0] or "image/png"
    except (OSError, ValueError, UnidentifiedImageError) as exc:
        raise SystemExit(f"{label}: invalid image {path}: {exc}") from exc
    return {"bytesBase64Encoded": base64.b64encode(raw).decode("ascii"), "mimeType": mime}


def submit_video(
    prompt: str,
    *,
    image: Path | None = None,
    last_frame: Path | None = None,
    reference_images: list[Path] | tuple[Path, ...] = (),
    model: str | None = None,
    aspect_ratio: str | None = None,
    duration: int | None = None,
    resolution: str | None = None,
    generate_audio: bool | None = None,
    verb: str = "video",
    api_key: str | None = None,
    call: HttpCall | None = None,
    sleep: Callable[[float], None] | None = None,
    poll_timeout: float = 600.0,
) -> tuple[str, str, float, str]:
    """Submit a Veo long-running generation job; returns `(operation_id, model_name, started, api_key)`."""
    if not prompt.strip():
        raise SystemExit(f"{verb}: empty prompt; pass --prompt or --prompt-file")
    if len(reference_images) > VIDEO_MAX_REFS:
        raise SystemExit(f"{verb}: Gemini Veo supports at most {VIDEO_MAX_REFS} --reference images")
    if aspect_ratio is not None and aspect_ratio not in ("16:9", "9:16"):
        raise SystemExit(f"{verb}: Gemini Veo --aspect-ratio must be 16:9 or 9:16, got {aspect_ratio!r}")
    if resolution is not None and resolution not in ("720p", "1080p"):
        raise SystemExit(f"{verb}: Gemini Veo --resolution must be 720p or 1080p, got {resolution!r}")
    if duration is not None and not (4 <= duration <= 8):
        raise SystemExit(f"{verb}: Gemini Veo --duration must be 4..8 seconds, got {duration}")

    key = api_key or resolve_api_key(who=verb)
    send = call or _http_call
    model_name = (model or DEFAULT_VIDEO_MODEL).removeprefix("models/")

    instance: dict[str, Any] = {"prompt": prompt}
    if image is not None:
        instance["image"] = _veo_image_obj(Path(image), label=verb)
    if last_frame is not None:
        instance["lastFrame"] = _veo_image_obj(Path(last_frame), label=verb)
    if reference_images:
        instance["referenceImages"] = [
            {"image": _veo_image_obj(Path(p), label=verb), "referenceType": "asset"}
            for p in reference_images
        ]

    parameters: dict[str, Any] = {}
    if aspect_ratio:
        parameters["aspectRatio"] = aspect_ratio
    if duration is not None:
        parameters["durationSeconds"] = duration
    if resolution is not None:
        parameters["resolution"] = resolution
    if generate_audio is not None:
        parameters["generateAudio"] = generate_audio

    body: dict[str, Any] = {"instances": [instance]}
    if parameters:
        body["parameters"] = parameters

    priced = ", ".join(
        f"{k}={v}{'s' if k == 'duration' else ''}"
        for k, v in (("duration", duration), ("resolution", resolution))
        if v is not None
    )
    announce_api_billing(verb, AUTH_ENV, f" (model={model_name}{', ' + priced if priced else ''})")

    started = time.monotonic()
    deadline = started + poll_timeout
    endpoint = f"/models/{model_name}:predictLongRunning"
    status, reply, sends = _post(
        send, address.url(address.GEMINI, endpoint), key, body,
        label=verb, deadline=deadline, sleep=sleep,
    )
    _check_http_error(status, reply, key, label=verb, sends=sends)
    op_name = reply.get("name") if isinstance(reply, dict) else None
    if not isinstance(op_name, str) or not op_name.strip():
        raise SystemExit(f"{verb}: Gemini Veo returned no operation name{_error_detail(reply, key)}")
    return validate_operation_id(op_name, verb=verb), model_name, started, key


def _extract_video_sample(reply: dict[str, Any]) -> tuple[bytes | None, str | None, list[str]]:
    resp = reply.get("response") or {}
    if not isinstance(resp, dict):
        return None, None, []
    gvr = resp.get("generateVideoResponse") or resp
    reasons = [str(r) for r in (gvr.get("raiMediaFilteredReasons") or []) if r]
    samples = gvr.get("generatedSamples") or gvr.get("videos") or gvr.get("generatedVideos") or []
    if not isinstance(samples, list) or not samples:
        return None, None, reasons
    first = samples[0]
    if not isinstance(first, dict):
        return None, None, reasons
    video_obj = first.get("video") if isinstance(first.get("video"), dict) else first
    encoded = video_obj.get("bytesBase64Encoded")
    if isinstance(encoded, str) and encoded:
        try:
            return base64.b64decode(encoded, validate=True), None, reasons
        except (ValueError, binascii.Error) as exc:
            raise SystemExit("gemini-video: inline base64 video payload is invalid") from exc
    uri = video_obj.get("uri")
    if isinstance(uri, str) and uri.strip():
        return None, uri.strip(), reasons
    return None, None, reasons


def poll_and_download_video(
    operation_id: str,
    *,
    model: str | None = None,
    verb: str = "video",
    api_key: str | None = None,
    call: HttpCall | None = None,
    download: Download | None = None,
    sleep: Callable[[float], None] | None = None,
    started: float | None = None,
    poll_timeout: float = 600.0,
) -> VideoJob:
    """Poll a Veo operation until done and fetch its MP4 bytes."""
    op_id = validate_operation_id(operation_id, verb=verb)
    key = api_key or resolve_api_key(who=verb)
    send = call or _http_call
    fetch = download or http_download
    wait_fn = sleep or time.sleep
    t0 = time.monotonic() if started is None else started
    deadline = t0 + poll_timeout

    polls = polls_refused = polls_unanswered = failed_in_a_row = downloads = 0
    final_reply: dict[str, Any] = {}
    last_http: int | None = None

    def unfinished(
        said: str,
        *,
        http_code: int | None = None,
        status_val: Any = None,
        err: str | None = None,
        last_dl: dict[str, Any] | None = None,
        made: bool = False,
    ) -> JobUnfinished:
        return JobUnfinished(
            said,
            job_id=op_id,
            model=model,
            polls=polls,
            polls_refused=polls_refused,
            polls_unanswered=polls_unanswered,
            last_http=http_code,
            last_status=status_val,
            last_error=err,
            elapsed_seconds=time.monotonic() - t0,
            downloads=downloads,
            last_download=last_dl,
            made=made,
        )

    if retry.too_late(deadline):
        raise unfinished(f"was accepted after the poll timeout ({poll_timeout:g}s) ran out")

    while True:
        polls += 1
        lost: str | None = None
        http: int | None = None
        reply: Any = None
        try:
            http, reply = send("GET", address.url(address.GEMINI, f"/{op_id}"), key, None, deadline=deadline)
        except xai.TransportError as exc:
            lost = exc.reason

        last_http = http
        if lost is not None:
            polls_unanswered += 1
            failed_in_a_row += 1
        elif http in retry.GET_AGAIN:
            polls_refused += 1
            failed_in_a_row += 1
        elif http in (401, 403):
            raise unfinished(
                f"was accepted, but {AUTH_ENV} rejected on poll {polls} (HTTP {http})",
                http_code=http,
            )
        elif http is not None and not (200 <= http < 300):
            refused = refusal.read(PROVIDER_GEMINI, reply)
            raise SystemExit(
                f"{verb}: generation {op_id} {refused.reason('poll failed')} (HTTP {http}){refused.suffix()}"
                f"{_error_detail(reply, key)}"
            )
        elif isinstance(reply, dict) and reply.get("done") is True:
            err = reply.get("error")
            if isinstance(err, dict) and err:
                refused = refusal.read(PROVIDER_GEMINI, {"error": err})
                raise SystemExit(
                    f"{verb}: generation {op_id} {refused.reason('failed')}{refused.suffix()}"
                    f"{_error_detail(reply, key)}"
                )
            final_reply = reply
            break
        else:
            failed_in_a_row = 0

        wait = retry.backoff(failed_in_a_row) if failed_in_a_row else VIDEO_POLL_INTERVAL
        if not retry.too_late(deadline, wait):
            wait_fn(wait)
            if not retry.too_late(deadline):
                continue
        if failed_in_a_row:
            detail = f"got no answer ({lost})" if lost else f"was refused ({last_http})"
            raise unfinished(f"polls {detail} until poll timeout ({poll_timeout:g}s)", http_code=last_http, err=lost)
        raise unfinished(f"still running after {polls} polls — poll timeout", http_code=last_http, status_val="running")

    inline_bytes, video_uri, reasons = _extract_video_sample(final_reply)
    if reasons and inline_bytes is None and video_uri is None:
        raise SystemExit(f"{verb}: generation {op_id} {refusal.CONTENT_POLICY}: {'; '.join(reasons)}")

    if inline_bytes is not None:
        return VideoJob(
            id=op_id,
            data=inline_bytes,
            model=model,
            polls=polls,
            polls_refused=polls_refused,
            polls_unanswered=polls_unanswered,
            downloads=0,
            elapsed_seconds=time.monotonic() - t0,
            host=None,
        )

    if not (isinstance(video_uri, str) and video_uri.lower().startswith(("http://", "https://"))):
        raise unfinished(
            "is done, but response named no video URI or inline bytes",
            http_code=last_http,
            status_val="done",
            made=True,
        )

    while True:
        downloads += 1
        said_err: str | None = None
        status_err: int | None = None
        try:
            data = fetch(video_uri, key, deadline=deadline)
            parts = video_uri.split("/")
            host = parts[2] if len(parts) > 2 else None
            return VideoJob(
                id=op_id,
                data=data,
                model=model,
                polls=polls,
                polls_refused=polls_refused,
                polls_unanswered=polls_unanswered,
                downloads=downloads,
                elapsed_seconds=time.monotonic() - t0,
                host=host,
            )
        except xai.TransportError as exc:
            said_err = exc.reason
        except RuntimeError as exc:
            said_err = str(exc)
            if said_err.startswith("HTTP "):
                try:
                    status_err = int(said_err.split()[1])
                except ValueError:
                    status_err = None
        again = status_err is None or status_err in retry.GET_AGAIN
        wait = retry.backoff(downloads)
        if again and downloads < DOWNLOAD_ATTEMPTS and not retry.too_late(deadline, wait):
            wait_fn(wait)
            if not retry.too_late(deadline):
                continue
        raise unfinished(
            f"is done, but its download failed ({said_err})",
            http_code=status_err,
            status_val="done",
            last_dl={"http": status_err, "error": said_err},
            made=True,
        )
