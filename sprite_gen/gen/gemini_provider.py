# SPDX-License-Identifier: Apache-2.0
"""`sprite-gen gen --provider gemini`: Google Gemini API image generation and vision adapter."""
from __future__ import annotations

import time
from pathlib import Path

from . import gemini
from .base import (
    PROVIDER_GEMINI,
    TRANSPARENCY_CHROMA,
    GenRequest,
    ProviderRun,
    publish_png,
)
from .facing import INSPECTION_PROMPT


class GeminiProvider:
    name = PROVIDER_GEMINI
    transparency = TRANSPARENCY_CHROMA
    vision = True

    def inspect_facing(self, path: Path, workdir: Path) -> tuple[str, dict]:
        return gemini.inspect_image_text(path, INSPECTION_PROMPT, label="facing vision check")

    def inspect_image(self, path: Path, workdir: Path, prompt: str, *, label: str = "vision check") -> tuple[str, dict]:
        return gemini.inspect_image_text(path, prompt, label=label)

    def generate(self, request: GenRequest, workdir: Path) -> ProviderRun:
        if request.native_alpha:
            raise SystemExit(
                "gemini-gen: Gemini image models return opaque RGB; generate on a chroma key instead"
            )
        if request.quality is not None:
            raise SystemExit("gemini-gen: --quality is not supported by Gemini image models")
        if request.resolution is not None:
            raise SystemExit("gemini-gen: --resolution is not supported by Gemini image models")
        started = time.monotonic()
        data, model_used, extra = gemini.generate_image_bytes(
            request.prompt,
            refs=request.refs,
            model=request.model or gemini.DEFAULT_IMAGE_MODEL,
            aspect_ratio=request.aspect_ratio,
        )
        publish_png(data, request.raw, label="gemini-gen")
        return ProviderRun(
            provider=self.name,
            elapsed_seconds=time.monotonic() - started,
            model=model_used,
            extra=extra,
        )
