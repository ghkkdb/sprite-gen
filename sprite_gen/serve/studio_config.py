# SPDX-License-Identifier: Apache-2.0
"""Provider configuration store, CLI/credential probe, secret masking, and subprocess env builder."""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import time
import urllib.parse
from pathlib import Path
from typing import Any

from sprite_gen.gen import (
    address,
    anthropic_api,
    antigravity,
    claude_login,
    codex_provider,
    gemini,
    grok_provider,
    higgsfield,
    openai_provider,
    xai,
)
from sprite_gen.gen.base import LOGINS_ENV, provider_binary, provider_subprocess_env
from sprite_gen.spec.runio import atomic_write_text

CONFIG_ENV = "SPRITE_GEN_CONFIG_DIR"
CONFIG_FILENAME = "studio-providers.json"

PROVIDER_EXTERNAL = "external"
PROVIDER_CODEX = "codex"
PROVIDER_ANTIGRAVITY = "antigravity"
PROVIDER_GROK = "grok"
PROVIDER_GEMINI = "gemini"
PROVIDER_OPENAI = "openai"
PROVIDER_HIGGSFIELD = "higgsfield"
PROVIDER_CLAUDE = "claude"

STUDIO_PROVIDERS = (
    PROVIDER_EXTERNAL,
    PROVIDER_CODEX,
    PROVIDER_ANTIGRAVITY,
    PROVIDER_GROK,
    PROVIDER_GEMINI,
    PROVIDER_OPENAI,
    PROVIDER_HIGGSFIELD,
    PROVIDER_CLAUDE,
)

IMAGE_PROVIDERS = (
    PROVIDER_EXTERNAL,
    PROVIDER_CODEX,
    PROVIDER_ANTIGRAVITY,
    PROVIDER_GROK,
    PROVIDER_GEMINI,
    PROVIDER_OPENAI,
    PROVIDER_HIGGSFIELD,
)
VIDEO_PROVIDERS = (
    PROVIDER_EXTERNAL,
    PROVIDER_GROK,
    PROVIDER_GEMINI,
    PROVIDER_HIGGSFIELD,
)
PIXEL_DRAW_PROVIDERS = (
    PROVIDER_EXTERNAL,
    PROVIDER_CLAUDE,
)

AUTH_MODES = ("auto", "cli", "api")

DEFAULT_SETTINGS = {
    "imageProvider": PROVIDER_EXTERNAL,
    "videoProvider": PROVIDER_EXTERNAL,
    "pixelDrawProvider": PROVIDER_EXTERNAL,
}

# Mapping from studio provider id -> sprite_gen.gen.address provider key.
_ADDRESS_KEY = {
    PROVIDER_CODEX: address.OPENAI,
    PROVIDER_OPENAI: address.OPENAI,
    PROVIDER_GROK: address.XAI,
    PROVIDER_GEMINI: address.GEMINI,
    PROVIDER_HIGGSFIELD: address.HIGGSFIELD,
    PROVIDER_CLAUDE: address.ANTHROPIC,
}

_PROVIDER_META: dict[str, dict[str, Any]] = {
    PROVIDER_EXTERNAL: {
        "name": "外部生图（手动接力·Gemini App网页/ChatGPT/即梦等）",
        "short": "外部生图（手动接力）",
        "kind": "handoff",
        "routes": ["image", "video", "pixelDraw"],
        "supportsCli": False,
        "supportsApiKey": False,
        "supportsBaseUrl": False,
        "keyEnv": "",
        "imageModelKind": "none",
        "imageModelNote": "由工作台输出角色提示词、动作提示词与布局基准线，你在外部生图后上传回平台。",
        "imageModels": [],
        "description": "从角色基准图起由工作台提供标准提示词与布局基准线，你在外部工具生成后回传，后续切帧与图集合成全自动完成。",
    },
    PROVIDER_OPENAI: {
        "name": "OpenAI API（GPT 生图 · OPENAI_API_KEY）",
        "short": "OpenAI (GPT)",
        "kind": "api",
        "routes": ["image"],
        "supportsCli": False,
        "supportsApiKey": True,
        "keyEnv": openai_provider.AUTH_ENV,
        "supportsBaseUrl": True,
        "defaultImageModel": openai_provider.DEFAULT_MODEL,
        "imageModelKind": "image",
        "imageModelNote": "直接指定 OpenAI 真实生图模型（支持原生透明背景与自定义中转地址）。",
        "imageModels": [
            {"id": openai_provider.DEFAULT_MODEL, "label": f"{openai_provider.DEFAULT_MODEL}（默认）"},
            {"id": "gpt-image-1.5", "label": "gpt-image-1.5"},
            {"id": "gpt-image-1", "label": "gpt-image-1"},
            {"id": "gpt-image-1-mini", "label": "gpt-image-1-mini（更快更省）"},
        ],
        "description": "直接调用 OpenAI Images REST 接口生成原生长透明图像，可自由切换具体 GPT 生图模型，支持自定义中转地址。",
    },
    PROVIDER_GEMINI: {
        "name": "Google Gemini API（GEMINI_API_KEY）",
        "short": "Gemini API",
        "kind": "api",
        "routes": ["image", "video"],
        "supportsCli": False,
        "supportsApiKey": True,
        "keyEnv": gemini.AUTH_ENV,
        "supportsBaseUrl": True,
        "defaultImageModel": gemini.DEFAULT_IMAGE_MODEL,
        "defaultVideoModel": gemini.DEFAULT_VIDEO_MODEL,
        "imageModelKind": "image",
        "imageModelNote": "直接指定 Google 真实生图模型（gemini-* 与 imagen-* 协议自动识别）。",
        "imageModels": [
            {"id": gemini.DEFAULT_IMAGE_MODEL, "label": f"{gemini.DEFAULT_IMAGE_MODEL}（默认）"},
            {"id": "gemini-3-pro-image-preview", "label": "gemini-3-pro-image-preview"},
            {"id": "gemini-3.1-flash-image-preview", "label": "gemini-3.1-flash-image-preview"},
            {"id": "imagen-4.0-generate-001", "label": "imagen-4.0-generate-001"},
            {"id": "imagen-3.0-generate-002", "label": "imagen-3.0-generate-002"},
        ],
        "description": "Google 官方 Gemini / Imagen 生图与 Veo 视频生成接口，按调用计费，可自由切换具体生图模型与中转地址。",
    },
    PROVIDER_CODEX: {
        "name": "Codex CLI（ChatGPT 订阅或 API）",
        "short": "Codex CLI",
        "kind": "hybrid",
        "routes": ["image"],
        "supportsCli": True,
        "supportsApiKey": True,
        "keyEnv": openai_provider.AUTH_ENV,
        "supportsBaseUrl": True,
        "defaultImageModel": codex_provider.DRIVER_MODEL,
        "imageModelKind": "driver",
        "imageModelNote": "此处选择外层驱动会话模型；底层画图由 ChatGPT 内置 image_gen 引擎执行。",
        "imageModels": [
            {"id": codex_provider.DRIVER_MODEL, "label": f"{codex_provider.DRIVER_MODEL}（默认驱动）"},
            {"id": "gpt-5", "label": "gpt-5（驱动会话）"},
            {"id": "o3", "label": "o3（驱动会话）"},
        ],
        "description": "本机 codex CLI 登录 ChatGPT 账号生成透明背景图，也可通过 OPENAI_API_KEY 调用。",
    },
    PROVIDER_ANTIGRAVITY: {
        "name": "Antigravity CLI（本机 agy 登录）",
        "short": "Antigravity (agy)",
        "kind": "cli",
        "routes": ["image"],
        "supportsCli": True,
        "supportsApiKey": False,
        "keyEnv": "",
        "supportsBaseUrl": False,
        "defaultImageModel": antigravity.DRIVER_MODEL,
        "imageModelKind": "driver",
        "imageModelNote": "此处为 agy 会话驱动模型；实际画图由服务端 generate_image 路由（若遇 503 过载建议在抽卡栏切换其他提供方）。",
        "imageModels": [
            {"id": antigravity.DRIVER_MODEL, "label": f"{antigravity.DRIVER_MODEL}（默认驱动）"},
            {"id": "gemini-4-hydrogen-medium", "label": "gemini-4-hydrogen-medium"},
            {"id": "gemini-4-hydrogen-high", "label": "gemini-4-hydrogen-high"},
            {"id": "gemini-4-carbon-medium", "label": "gemini-4-carbon-medium"},
            {"id": "gemini-4-neon-medium", "label": "gemini-4-neon-medium"},
        ],
        "description": "使用本机已登录的 agy 命令行生图，按角色/动作条带生成并自动色键抠图。",
    },
    PROVIDER_GROK: {
        "name": "Grok（本机登录或 XAI_API_KEY）",
        "short": "Grok (xAI)",
        "kind": "hybrid",
        "routes": ["image", "video"],
        "supportsCli": True,
        "supportsApiKey": True,
        "keyEnv": xai.AUTH_ENV,
        "supportsBaseUrl": True,
        "defaultImageModel": grok_provider.DEFAULT_MODEL,
        "defaultVideoModel": "grok-imagine-video-1.5",
        "imageModelKind": "image",
        "imageModelNote": "直接指定 xAI Grok 真实生图模型。",
        "imageModels": [
            {"id": grok_provider.DEFAULT_MODEL, "label": f"{grok_provider.DEFAULT_MODEL}（默认）"},
            {"id": "grok-imagine-image", "label": "grok-imagine-image"},
        ],
        "description": "支持路线 A 动作条带生图及路线 B 视频生成（优先使用本机 grok 登录，或使用 XAI_API_KEY）。",
    },
    PROVIDER_HIGGSFIELD: {
        "name": "Higgsfield（CLI 登录或 API 密钥对）",
        "short": "Higgsfield",
        "kind": "hybrid",
        "routes": ["image", "video"],
        "supportsCli": True,
        "supportsApiKey": True,
        "keyEnv": higgsfield.CREDENTIALS_ENV,
        "keyPairEnv": [higgsfield.KEY_ID_ENV, higgsfield.KEY_SECRET_ENV],
        "supportsBaseUrl": True,
        "defaultImageModel": higgsfield.DEFAULT_IMAGE_MODEL,
        "defaultVideoModel": higgsfield.DEFAULT_VIDEO_MODEL,
        "imageModelKind": "image",
        "imageModelNote": "CLI 登录模式常用 gpt_image_2_6；API 密钥模式常用 xai/grok-imagine-image-2.0。",
        "imageModels": [
            {"id": higgsfield.DEFAULT_IMAGE_MODEL, "label": f"{higgsfield.DEFAULT_IMAGE_MODEL}（CLI 默认）"},
            {"id": higgsfield.API_DEFAULT_IMAGE_MODEL, "label": f"{higgsfield.API_DEFAULT_IMAGE_MODEL}（API 默认）"},
            {"id": "z-image-turbo", "label": "z-image-turbo"},
        ],
        "description": "支持生图与视频生成；优先使用本机 higgsfield 登录，也支持配置 HF_API_KEY_ID / HF_API_KEY_SECRET。",
    },
    PROVIDER_CLAUDE: {
        "name": "Claude（本机 CLI 登录或 ANTHROPIC_API_KEY）",
        "short": "Claude",
        "kind": "hybrid",
        "routes": ["pixelDraw"],
        "supportsCli": True,
        "supportsApiKey": True,
        "keyEnv": anthropic_api.AUTH_ENV,
        "supportsBaseUrl": True,
        "defaultImageModel": anthropic_api.MODEL,
        "imageModelKind": "image",
        "imageModelNote": "用于路线 C 像素网格文本直绘。",
        "imageModels": [{"id": anthropic_api.MODEL, "label": anthropic_api.MODEL}],
        "description": "用于路线 C 像素网格直绘（8–48px 文本网格生成与修复）。",
    },
}

_AGY_MODELS_CACHE: tuple[float, list[dict[str, str]]] | None = None
_AGY_CACHE_TTL_SECONDS = 300.0


def list_agy_models(*, force_refresh: bool = False) -> list[dict[str, str]]:
    """Query `agy models` with in-memory TTL cache; returns preset fallback if unavailable."""
    global _AGY_MODELS_CACHE
    now = time.monotonic()
    if not force_refresh and _AGY_MODELS_CACHE and (now - _AGY_MODELS_CACHE[0]) < _AGY_CACHE_TTL_SECONDS:
        return list(_AGY_MODELS_CACHE[1])
    binary = _binary_path(antigravity.BINARY)
    if not binary:
        return list(_PROVIDER_META[PROVIDER_ANTIGRAVITY]["imageModels"])
    try:
        done = subprocess.run(
            [binary, "models"],
            env=antigravity.child_env(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        parsed: list[dict[str, str]] = []
        if done.returncode == 0:
            for line in done.stdout.splitlines():
                if "\t" not in line:
                    continue
                mid, mlabel = line.split("\t", 1)
                mid, mlabel = mid.strip(), mlabel.strip()
                if mid:
                    suffix = "（默认驱动）" if mid == antigravity.DRIVER_MODEL else ""
                    parsed.append({"id": mid, "label": f"{mid} · {mlabel}{suffix}" if mlabel else f"{mid}{suffix}"})
        if parsed:
            _AGY_MODELS_CACHE = (now, parsed)
            return list(parsed)
    except (OSError, subprocess.SubprocessError):
        pass
    return list(_PROVIDER_META[PROVIDER_ANTIGRAVITY]["imageModels"])


def resolve_image_model(provider: str, explicit_model: str | None = None, cfg: dict[str, Any] | None = None) -> str:
    """Resolve effective image model: explicit request model -> saved provider config -> provider built-in default."""
    if provider == PROVIDER_EXTERNAL:
        return ""
    if explicit_model and explicit_model.strip():
        return explicit_model.strip()
    config = cfg or load_config()
    saved = (config["providers"].get(provider, {}).get("imageModel") or "").strip()
    if saved:
        return saved
    return str(_PROVIDER_META.get(provider, {}).get("defaultImageModel") or "").strip()


def config_path() -> Path:
    base_dir = os.environ.get(CONFIG_ENV, "").strip()
    if base_dir:
        return Path(base_dir).expanduser().resolve() / CONFIG_FILENAME
    return Path.home() / ".config" / "sprite-gen" / CONFIG_FILENAME


def _default_provider_entry() -> dict[str, str]:
    return {
        "authMode": "auto",
        "apiKey": "",
        "apiKeyId": "",
        "apiKeySecret": "",
        "baseUrl": "",
        "imageModel": "",
        "videoModel": "",
    }


def _default_config() -> dict[str, Any]:
    return {
        "version": 1,
        "defaults": dict(DEFAULT_SETTINGS),
        "providers": {p: _default_provider_entry() for p in STUDIO_PROVIDERS},
    }


def _validate_base_url(value: object, provider: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{provider}: 中转/接口地址必须是字符串。")
    cleaned = value.strip()
    if not cleaned:
        return ""
    split = urllib.parse.urlsplit(cleaned)
    if split.scheme not in ("http", "https") or not split.hostname or split.query or split.fragment:
        raise ValueError(f"{provider}: 接口地址格式无效（须为 http:// 或 https:// 根地址，不能含查询参数或 # 片段）。")
    return cleaned.rstrip("/")


def load_config() -> dict[str, Any]:
    cfg = _default_config()
    path = config_path()
    if not path.is_file():
        return cfg
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return cfg
    if not isinstance(raw, dict):
        return cfg
    defaults = raw.get("defaults")
    if isinstance(defaults, dict):
        if defaults.get("imageProvider") in IMAGE_PROVIDERS:
            cfg["defaults"]["imageProvider"] = defaults["imageProvider"]
        if defaults.get("videoProvider") in VIDEO_PROVIDERS:
            cfg["defaults"]["videoProvider"] = defaults["videoProvider"]
        if defaults.get("pixelDrawProvider") in PIXEL_DRAW_PROVIDERS:
            cfg["defaults"]["pixelDrawProvider"] = defaults["pixelDrawProvider"]
    raw_providers = raw.get("providers")
    if isinstance(raw_providers, dict):
        for p in STUDIO_PROVIDERS:
            src = raw_providers.get(p)
            if not isinstance(src, dict):
                continue
            dst = cfg["providers"][p]
            if src.get("authMode") in AUTH_MODES:
                dst["authMode"] = src["authMode"]
            for field_name in ("apiKey", "apiKeyId", "apiKeySecret", "imageModel", "videoModel"):
                val = src.get(field_name)
                if isinstance(val, str):
                    dst[field_name] = val.strip()
            base_url = src.get("baseUrl")
            if isinstance(base_url, str) and base_url.strip():
                try:
                    dst["baseUrl"] = _validate_base_url(base_url, p)
                except ValueError:
                    dst["baseUrl"] = ""
    return cfg


def save_config(patch: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(patch, dict):
        raise ValueError("配置参数必须是对象。")
    cfg = load_config()
    defaults = patch.get("defaults")
    if isinstance(defaults, dict):
        if "imageProvider" in defaults:
            val = defaults["imageProvider"]
            if val not in IMAGE_PROVIDERS:
                raise ValueError(f"不支持的生图提供方：{val}")
            cfg["defaults"]["imageProvider"] = val
        if "videoProvider" in defaults:
            val = defaults["videoProvider"]
            if val not in VIDEO_PROVIDERS:
                raise ValueError(f"不支持的生视频提供方：{val}")
            cfg["defaults"]["videoProvider"] = val
        if "pixelDrawProvider" in defaults:
            val = defaults["pixelDrawProvider"]
            if val not in PIXEL_DRAW_PROVIDERS:
                raise ValueError(f"不支持的像素网格提供方：{val}")
            cfg["defaults"]["pixelDrawProvider"] = val

    providers_patch = patch.get("providers")
    if isinstance(providers_patch, dict):
        for p, entry_patch in providers_patch.items():
            if p not in cfg["providers"]:
                raise ValueError(f"未知提供方：{p}")
            if not isinstance(entry_patch, dict):
                raise ValueError(f"{p} 配置必须是对象。")
            cur = cfg["providers"][p]
            if "authMode" in entry_patch:
                mode = entry_patch["authMode"]
                if mode not in AUTH_MODES:
                    raise ValueError(f"{p}: 无效的认证模式 {mode}")
                cur["authMode"] = mode
            if "baseUrl" in entry_patch:
                cur["baseUrl"] = _validate_base_url(entry_patch["baseUrl"], p)
            for model_key in ("imageModel", "videoModel"):
                if model_key in entry_patch:
                    val = entry_patch[model_key]
                    if val is None:
                        cur[model_key] = ""
                    elif isinstance(val, str):
                        cur[model_key] = val.strip()
                    else:
                        raise ValueError(f"{p}: {model_key} 必须是字符串。")
            clear_key = entry_patch.get("clearKey") is True
            for secret_key in ("apiKey", "apiKeyId", "apiKeySecret"):
                if clear_key:
                    cur[secret_key] = ""
                elif secret_key in entry_patch and entry_patch[secret_key] is not None:
                    val = entry_patch[secret_key]
                    if not isinstance(val, str):
                        raise ValueError(f"{p}: {secret_key} 必须是字符串。")
                    cur[secret_key] = val.strip()

    out_file = config_path()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(out_file, json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
    return public_config(cfg)


def mask_secret(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    if len(cleaned) <= 8:
        return "***"
    return f"{cleaned[:4]}…{cleaned[-4:]}"


def _binary_path(name: str) -> str | None:
    try:
        if name in (PROVIDER_CODEX, PROVIDER_ANTIGRAVITY, PROVIDER_GROK, PROVIDER_HIGGSFIELD, PROVIDER_CLAUDE):
            resolved = provider_binary(name)
            return shutil.which(resolved) or (resolved if Path(resolved).is_file() else None)
    except Exception:
        pass
    return shutil.which(name)


def detect_tools(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    config = cfg or load_config()
    p_cfg = config["providers"]

    # Local helper binaries
    binaries = {
        "codex": _binary_path(PROVIDER_CODEX),
        "agy": _binary_path(antigravity.BINARY),
        "grok": _binary_path(PROVIDER_GROK),
        "higgsfield": _binary_path(PROVIDER_HIGGSFIELD),
        "claude": _binary_path(PROVIDER_CLAUDE),
        "ffmpeg": shutil.which("ffmpeg"),
        "ffprobe": shutil.which("ffprobe"),
        "img2webp": shutil.which("img2webp"),
        "node": shutil.which("node"),
        "rife": shutil.which("rife-ncnn-vulkan"),
    }

    # Provider readiness probes (non-blocking local checks)
    codex_status = codex_provider.codex_login()
    codex_key = bool(p_cfg[PROVIDER_CODEX]["apiKey"] or os.environ.get(openai_provider.AUTH_ENV, "").strip())
    codex_ready = codex_status.source == codex_provider.AUTH_SOURCE_LOGIN or codex_key

    grok_auth_file = (xai.grok_home() / "auth.json").is_file()
    grok_key = bool(p_cfg[PROVIDER_GROK]["apiKey"] or os.environ.get(xai.AUTH_ENV, "").strip())

    gemini_key = bool(p_cfg[PROVIDER_GEMINI]["apiKey"] or os.environ.get(gemini.AUTH_ENV, "").strip())
    openai_key = bool(p_cfg[PROVIDER_OPENAI]["apiKey"] or os.environ.get(openai_provider.AUTH_ENV, "").strip())
    hf_key = bool(
        p_cfg[PROVIDER_HIGGSFIELD]["apiKey"]
        or (p_cfg[PROVIDER_HIGGSFIELD]["apiKeyId"] and p_cfg[PROVIDER_HIGGSFIELD]["apiKeySecret"])
        or os.environ.get(higgsfield.CREDENTIALS_ENV, "").strip()
        or (os.environ.get(higgsfield.KEY_ID_ENV, "").strip() and os.environ.get(higgsfield.KEY_SECRET_ENV, "").strip())
    )
    claude_key = bool(p_cfg[PROVIDER_CLAUDE]["apiKey"] or os.environ.get(anthropic_api.AUTH_ENV, "").strip())

    providers_status = {
        PROVIDER_EXTERNAL: {
            "ready": True,
            "mode": "handoff",
            "summary": "无需密钥即可使用，适合 Gemini App 网页版 / 可灵 / ChatGPT 等外部工具",
        },
        PROVIDER_CODEX: {
            "ready": codex_ready,
            "cliInstalled": bool(binaries["codex"]),
            "loginSource": codex_status.source,
            "summary": (
                "已检测到 ChatGPT 订阅登录"
                if codex_status.source == codex_provider.AUTH_SOURCE_LOGIN
                else ("已配置 OPENAI_API_KEY" if codex_key else (codex_status.reason or "尚未登录 Codex CLI"))
            ),
        },
        PROVIDER_ANTIGRAVITY: {
            "ready": bool(binaries["agy"]),
            "cliInstalled": bool(binaries["agy"]),
            "summary": f"已检测到本机 agy ({binaries['agy']})" if binaries["agy"] else "未在 PATH 中找到 agy 命令",
        },
        PROVIDER_GROK: {
            "ready": grok_auth_file or grok_key,
            "cliInstalled": bool(binaries["grok"]),
            "loginFile": grok_auth_file,
            "summary": (
                "已检测到 Grok 本机登录"
                if grok_auth_file
                else ("已配置 XAI_API_KEY" if grok_key else "尚未登录 Grok 或配置 XAI_API_KEY")
            ),
        },
        PROVIDER_GEMINI: {
            "ready": gemini_key,
            "cliInstalled": False,
            "summary": "已配置 GEMINI_API_KEY" if gemini_key else "未配置 GEMINI_API_KEY",
        },
        PROVIDER_OPENAI: {
            "ready": openai_key,
            "cliInstalled": False,
            "summary": "已配置 OPENAI_API_KEY" if openai_key else "未配置 OPENAI_API_KEY",
        },
        PROVIDER_HIGGSFIELD: {
            "ready": bool(binaries["higgsfield"]) or hf_key,
            "cliInstalled": bool(binaries["higgsfield"]),
            "summary": (
                "已检测到 higgsfield CLI 或 API 密钥"
                if (binaries["higgsfield"] or hf_key)
                else "未配置 higgsfield CLI 或 HF 密钥"
            ),
        },
        PROVIDER_CLAUDE: {
            "ready": bool(binaries["claude"]) or claude_key,
            "cliInstalled": bool(binaries["claude"]),
            "summary": (
                "已配置 ANTHROPIC_API_KEY"
                if claude_key
                else ("已检测到本机 claude CLI" if binaries["claude"] else "未检测到 claude CLI 或 ANTHROPIC_API_KEY")
            ),
        },
    }
    return {
        "binaries": {k: bool(v) for k, v in binaries.items()},
        "binaryPaths": binaries,
        "providers": providers_status,
    }


def public_config(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    config = copy.deepcopy(cfg or load_config())
    tools = detect_tools(config)
    public_providers: dict[str, Any] = {}
    for p in STUDIO_PROVIDERS:
        meta = _PROVIDER_META[p]
        entry = config["providers"][p]
        addr_key = _ADDRESS_KEY.get(p)
        addr_info = address.PROVIDERS.get(addr_key) if addr_key else None
        key_env = meta.get("keyEnv", "")
        env_key_set = bool(key_env and os.environ.get(key_env, "").strip())
        if p == PROVIDER_HIGGSFIELD and not env_key_set:
            env_key_set = bool(
                os.environ.get(higgsfield.KEY_ID_ENV, "").strip()
                and os.environ.get(higgsfield.KEY_SECRET_ENV, "").strip()
            )
        has_pair = bool(entry["apiKeyId"] and entry["apiKeySecret"])
        has_key = bool(entry["apiKey"]) or has_pair
        models_list = list(meta.get("imageModels") or [])
        if p == PROVIDER_ANTIGRAVITY and _AGY_MODELS_CACHE is not None:
            models_list = list(_AGY_MODELS_CACHE[1])
        effective_img_model = resolve_image_model(p, None, config)
        if effective_img_model and not any(m.get("id") == effective_img_model for m in models_list):
            models_list.insert(0, {"id": effective_img_model, "label": f"{effective_img_model}（当前配置）"})
        public_providers[p] = {
            **meta,
            "id": p,
            "authMode": entry["authMode"],
            "hasKey": has_key,
            "maskedKey": mask_secret(entry["apiKey"]) if entry["apiKey"] else (
                f"{mask_secret(entry['apiKeyId'])} : {mask_secret(entry['apiKeySecret'])}" if has_pair else ""
            ),
            "envKeySet": env_key_set,
            "baseUrl": entry["baseUrl"],
            "defaultBaseUrl": addr_info.default if addr_info else "",
            "baseUrlEnv": addr_info.env if addr_info else "",
            "imageModel": entry["imageModel"],
            "effectiveImageModel": effective_img_model,
            "imageModels": models_list,
            "videoModel": entry["videoModel"],
            "status": tools["providers"].get(p, {}),
        }
    return {
        "configPath": str(config_path()),
        "defaults": dict(config["defaults"]),
        "providers": public_providers,
        "tools": tools,
        "routeOptions": {
            "image": list(IMAGE_PROVIDERS),
            "video": list(VIDEO_PROVIDERS),
            "pixelDraw": list(PIXEL_DRAW_PROVIDERS),
        },
    }


def subprocess_env(provider: str, *, force_api: bool | None = None) -> dict[str, str]:
    """Build sanitized child process env with configured API keys, base URLs, and auth mode."""
    cfg = load_config()
    env = provider_subprocess_env(os.environ)
    entry = cfg["providers"].get(provider, {})

    addr_key = _ADDRESS_KEY.get(provider)
    if addr_key:
        addr_info = address.PROVIDERS[addr_key]
        if entry.get("baseUrl"):
            env[addr_info.env] = entry["baseUrl"]

    api_key = (entry.get("apiKey") or "").strip()
    if provider == PROVIDER_GEMINI and api_key:
        env[gemini.AUTH_ENV] = api_key
    elif provider in (PROVIDER_OPENAI, PROVIDER_CODEX) and api_key:
        env[openai_provider.AUTH_ENV] = api_key
    elif provider == PROVIDER_GROK and api_key:
        env[xai.AUTH_ENV] = api_key
    elif provider == PROVIDER_CLAUDE and api_key:
        env[anthropic_api.AUTH_ENV] = api_key
    elif provider == PROVIDER_HIGGSFIELD:
        if api_key:
            env[higgsfield.CREDENTIALS_ENV] = api_key
        if (entry.get("apiKeyId") or "").strip() and (entry.get("apiKeySecret") or "").strip():
            env[higgsfield.KEY_ID_ENV] = entry["apiKeyId"].strip()
            env[higgsfield.KEY_SECRET_ENV] = entry["apiKeySecret"].strip()

    use_api_only = force_api if force_api is not None else (entry.get("authMode") == "api")
    if use_api_only:
        env[LOGINS_ENV] = "off"
    return env


def redact_text(text: str) -> str:
    """Mask any stored or env API keys in error or log messages before surfacing them."""
    if not text:
        return text
    cfg = load_config()
    secrets: list[str] = []
    for entry in cfg["providers"].values():
        for k in ("apiKey", "apiKeyId", "apiKeySecret"):
            val = (entry.get(k) or "").strip()
            if val:
                secrets.append(val)
    for env_name in (
        gemini.AUTH_ENV,
        openai_provider.AUTH_ENV,
        xai.AUTH_ENV,
        anthropic_api.AUTH_ENV,
        higgsfield.CREDENTIALS_ENV,
        higgsfield.KEY_ID_ENV,
        higgsfield.KEY_SECRET_ENV,
    ):
        val = os.environ.get(env_name, "").strip()
        if val:
            secrets.append(val)
    result = text
    for secret in sorted(set(secrets), key=len, reverse=True):
        result = result.replace(secret, "***")
    return result
