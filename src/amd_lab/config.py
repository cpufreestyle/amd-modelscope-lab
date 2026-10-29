"""Static endpoint configuration and token handling."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Raised when the local configuration cannot satisfy a command."""


@dataclass(frozen=True)
class Target:
    key: str
    label: str
    base_url: str
    model: str
    hardware: str
    identity_header: bool = False
    notes: str = ""


TARGETS: dict[str, Target] = {
    "glm": Target(
        key="glm",
        label="GLM-5.3-Flash",
        base_url="https://studio-amd-dev-model-api.api-inference.modelscope.net/v1",
        model="glm-5.3-flash",
        hardware="8 x AMD Instinct MI300X (191.7 GiB) / TP8 / ROCm 7.2",
        notes="262144-token context, OpenAI-compatible chat and vision blocks.",
    ),
    "deepseek": Target(
        key="deepseek",
        label="DeepSeek-V4-Flash-Vision-Exp",
        base_url="https://studio-amd-dev-model-api-2.api-inference.modelscope.net/v1",
        model="DeepSeek-V4-Flash-Vision-Exp",
        hardware="4 x AMD Instinct MI308X (191.7 GiB) / TP4 / ROCm 7.2",
        identity_header=True,
        notes="Vision and video input; copy the SDK token into X-ModelScope-Access-Token.",
    ),
}

TOKEN_ENV_NAMES = ("MODELSCOPE_SDK_TOKEN", "MODELSCOPE_API_TOKEN")


def get_token(required: bool = True) -> str:
    for name in TOKEN_ENV_NAMES:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    if required:
        joined = " or ".join(TOKEN_ENV_NAMES)
        raise ConfigError(f"Set {joined} in the current shell before running a live call.")
    return ""


def token_fingerprint(token: str) -> str:
    if not token:
        return "missing"
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()[:12]
    return f"sha256:{digest} len={len(token)}"


def select_targets(value: str | None) -> list[Target]:
    if not value or value.strip() in {"all", "*"}:
        return list(TARGETS.values())
    keys = [item.strip() for item in value.split(",") if item.strip()]
    unknown = [key for key in keys if key not in TARGETS]
    if unknown:
        raise ConfigError(f"Unknown target(s): {', '.join(unknown)}. Use: {', '.join(TARGETS)}")
    return [TARGETS[key] for key in keys]
