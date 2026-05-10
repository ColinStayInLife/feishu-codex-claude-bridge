#!/usr/bin/env python3
"""Local Anthropic-compatible provider router for Claude Code.

Claude Code can switch models inside one session, but it has one base URL per
process. This gateway gives it a single local base URL and routes requests by
model name:

- deepseek-* -> DeepSeek Anthropic API
- claude-*   -> Claude/Anthropic API

Secrets are read from environment variables or Windows user environment values
and are never printed.
"""

from __future__ import annotations

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Iterable, Optional, Tuple
from urllib.parse import urlsplit

import requests

try:
    import winreg  # type: ignore
except Exception:  # pragma: no cover - non-Windows fallback
    winreg = None


DEFAULT_DEEPSEEK_BASE_URL = "https://api.deepseek.com/anthropic"
DEFAULT_CLAUDE_BASE_URL = "https://api.anthropic.com"
DEFAULT_ANTHROPIC_VERSION = "2023-06-01"
HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
    "content-length",
    "content-encoding",
}


def _registry_env(name: str) -> str:
    if os.name != "nt" or winreg is None:
        return ""
    locations = (
        (winreg.HKEY_CURRENT_USER, r"Environment"),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    )
    for hive, path in locations:
        try:
            with winreg.OpenKey(hive, path) as key:
                value, _ = winreg.QueryValueEx(key, name)
                if value:
                    return str(value)
        except OSError:
            continue
    return ""


def env(name: str, default: str = "") -> str:
    return os.environ.get(name) or _registry_env(name) or default


def secret_from(*names: str, include_process: bool = True) -> str:
    for name in names:
        if include_process:
            value = os.environ.get(name)
            if value:
                return value
        value = _registry_env(name)
        if value:
            return value
    return ""


def split_list(value: str) -> Tuple[str, ...]:
    return tuple(item.strip().lower() for item in value.split(",") if item.strip())


def strip_context_suffix(model: str) -> str:
    return model.replace("[1m]", "").strip()


def compact_json(data: Any) -> bytes:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def count_textish(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, str):
        return len(value)
    if isinstance(value, dict):
        return sum(count_textish(v) for v in value.values())
    if isinstance(value, list):
        return sum(count_textish(v) for v in value)
    return len(str(value))


class GatewayConfig:
    def __init__(self) -> None:
        self.host = env("CLAUDE_GATEWAY_HOST", "127.0.0.1")
        self.port = int(env("CLAUDE_GATEWAY_PORT", "18787"))
        self.deepseek_base_url = env("DEEPSEEK_ANTHROPIC_BASE_URL", DEFAULT_DEEPSEEK_BASE_URL).rstrip("/")
        self.claude_base_url = env("CLAUDE_UPSTREAM_BASE_URL", DEFAULT_CLAUDE_BASE_URL).rstrip("/")
        self.deepseek_default_model = env("DEEPSEEK_DEFAULT_MODEL", "deepseek-v4-pro")
        self.deepseek_fast_model = env("DEEPSEEK_FAST_MODEL", "deepseek-v4-flash")
        self.deepseek_prefixes = split_list(env("DEEPSEEK_MODEL_PREFIXES", "deepseek-"))
        self.claude_prefixes = split_list(env("CLAUDE_MODEL_PREFIXES", "claude-"))
        self.default_provider = env("CLAUDE_GATEWAY_DEFAULT_PROVIDER", "deepseek").lower()
        self.disable_claude = env("CLAUDE_GATEWAY_DISABLE_CLAUDE", "").lower() in {"1", "true", "yes", "on"}
        self.timeout_seconds = float(env("CLAUDE_GATEWAY_TIMEOUT", "600"))
        self.connect_timeout_seconds = float(env("CLAUDE_GATEWAY_CONNECT_TIMEOUT", "30"))
        self.deepseek_auth_mode = env("DEEPSEEK_AUTH_MODE", "x-api-key").lower()
        self.claude_auth_mode = env("CLAUDE_UPSTREAM_AUTH_MODE", "x-api-key").lower()

    def deepseek_key(self) -> str:
        # Do not read process ANTHROPIC_AUTH_TOKEN here: VS Code overrides it
        # with a local gateway token before spawning this process.
        return secret_from("DEEPSEEK_API_KEY", include_process=True) or secret_from(
            "ANTHROPIC_AUTH_TOKEN",
            "ANTHROPIC_API_KEY",
            include_process=False,
        )

    def claude_key(self) -> str:
        return secret_from(
            "CLAUDE_UPSTREAM_API_KEY",
            "ANTHROPIC_CLAUDE_API_KEY",
            include_process=True,
        )

    def route_for_model(self, model: str) -> str:
        if self.disable_claude:
            return "deepseek"
        normalized = strip_context_suffix(model).lower()
        if any(normalized.startswith(prefix) for prefix in self.claude_prefixes):
            return "claude"
        if any(normalized.startswith(prefix) for prefix in self.deepseek_prefixes):
            return "deepseek"
        if normalized in {"opus", "claude", "claude-opus"}:
            return "claude"
        if normalized in {"sonnet", "haiku", "deepseek"}:
            return "deepseek"
        return self.default_provider

    def model_for_provider(self, provider: str, requested_model: str) -> str:
        normalized = strip_context_suffix(requested_model)
        lowered = normalized.lower()
        if provider == "deepseek":
            if any(lowered.startswith(prefix) for prefix in self.deepseek_prefixes):
                return normalized
            if "haiku" in lowered or "flash" in lowered:
                return self.deepseek_fast_model
            return self.deepseek_default_model
        return normalized


CONFIG = GatewayConfig()


def provider_settings(provider: str) -> Tuple[str, str, str]:
    if provider == "claude":
        return CONFIG.claude_base_url, CONFIG.claude_key(), CONFIG.claude_auth_mode
    return CONFIG.deepseek_base_url, CONFIG.deepseek_key(), CONFIG.deepseek_auth_mode


def with_auth(headers: Dict[str, str], api_key: str, auth_mode: str) -> Dict[str, str]:
    if auth_mode == "bearer":
        headers["Authorization"] = f"Bearer {api_key}"
    else:
        headers["x-api-key"] = api_key
    return headers


def response_json(handler: BaseHTTPRequestHandler, status: int, payload: Dict[str, Any]) -> None:
    body = compact_json(payload)
    handler.send_response(status)
    handler.send_header("content-type", "application/json")
    handler.send_header("content-length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def model_listing() -> Dict[str, Any]:
    now = "2026-05-05T00:00:00Z"
    data = [
        {
            "type": "model",
            "id": "deepseek-v4-pro",
            "display_name": "DeepSeek V4 Pro",
            "created_at": now,
        },
        {
            "type": "model",
            "id": "deepseek-v4-flash",
            "display_name": "DeepSeek V4 Flash",
            "created_at": now,
        },
    ]
    if not CONFIG.disable_claude:
        data.extend(
            [
                {
                    "type": "model",
                    "id": "claude-opus-4-7",
                    "display_name": "Claude Opus 4.7",
                    "created_at": now,
                },
                {
                    "type": "model",
                    "id": "claude-sonnet-4-6",
                    "display_name": "Claude Sonnet 4.6",
                    "created_at": now,
                },
            ]
        )
    return {
        "object": "list",
        "data": data,
        "has_more": False,
        "first_id": data[0]["id"],
        "last_id": data[-1]["id"],
    }


def approximate_count_tokens(payload: Dict[str, Any]) -> Dict[str, int]:
    chars = count_textish(payload.get("system")) + count_textish(payload.get("messages")) + count_textish(payload.get("tools"))
    return {"input_tokens": max(1, chars // 4)}


class ClaudeGatewayHandler(BaseHTTPRequestHandler):
    server_version = "ClaudeProviderGateway/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write(
            "%s [%s] %s\n"
            % (
                time.strftime("%Y-%m-%d %H:%M:%S"),
                self.address_string(),
                fmt % args,
            )
        )

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler naming
        path = urlsplit(self.path).path.rstrip("/")
        if path in {"", "/", "/health"}:
            response_json(
                self,
                200,
                {
                    "ok": True,
                    "deepseek_key_configured": bool(CONFIG.deepseek_key()),
                    "claude_key_configured": bool(CONFIG.claude_key()),
                    "deepseek_base_url": CONFIG.deepseek_base_url,
                    "claude_base_url": CONFIG.claude_base_url,
                },
            )
            return
        if path == "/v1/models":
            response_json(self, 200, model_listing())
            return
        response_json(self, 404, {"error": {"type": "not_found_error", "message": "Unknown route"}})

    def do_HEAD(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler naming
        path = urlsplit(self.path).path.rstrip("/")
        if path in {"", "/", "/health", "/v1/models"}:
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.end_headers()
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler naming
        path = urlsplit(self.path).path
        if path not in {"/v1/messages", "/v1/messages/count_tokens"}:
            response_json(self, 404, {"error": {"type": "not_found_error", "message": "Unknown route"}})
            return

        length = int(self.headers.get("content-length") or "0")
        raw_body = self.rfile.read(length)
        try:
            payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except json.JSONDecodeError as exc:
            response_json(self, 400, {"error": {"type": "invalid_request_error", "message": str(exc)}})
            return

        model = str(payload.get("model") or env("ANTHROPIC_MODEL", "deepseek-v4-pro"))
        provider = CONFIG.route_for_model(model)
        base_url, api_key, auth_mode = provider_settings(provider)
        if not api_key:
            response_json(
                self,
                500,
                {
                    "error": {
                        "type": "configuration_error",
                        "message": f"Missing API key for {provider} upstream.",
                    }
                },
            )
            return

        payload = dict(payload)
        if "model" in payload:
            payload["model"] = CONFIG.model_for_provider(provider, str(payload["model"]))

        target_url = base_url + path
        headers = {
            "content-type": "application/json",
            "accept": "application/json",
            "accept-encoding": "identity",
            "anthropic-version": self.headers.get("anthropic-version", DEFAULT_ANTHROPIC_VERSION),
        }
        beta = self.headers.get("anthropic-beta")
        if beta:
            headers["anthropic-beta"] = beta
        with_auth(headers, api_key, auth_mode)

        try:
            upstream = requests.post(
                target_url,
                data=compact_json(payload),
                headers=headers,
                stream=True,
                timeout=(CONFIG.connect_timeout_seconds, CONFIG.timeout_seconds),
            )
        except requests.RequestException as exc:
            response_json(self, 502, {"error": {"type": "upstream_error", "message": str(exc)}})
            return

        if path.endswith("/count_tokens") and upstream.status_code in {404, 405}:
            response_json(self, 200, approximate_count_tokens(payload))
            upstream.close()
            return

        self.send_response(upstream.status_code)
        for key, value in upstream.headers.items():
            if key.lower() not in HOP_BY_HOP_HEADERS:
                self.send_header(key, value)
        self.end_headers()
        try:
            for chunk in upstream.iter_content(chunk_size=65536):
                if chunk:
                    self.wfile.write(chunk)
                    self.wfile.flush()
        finally:
            upstream.close()


def main() -> int:
    server = ThreadingHTTPServer((CONFIG.host, CONFIG.port), ClaudeGatewayHandler)
    print(
        f"Claude provider gateway listening on http://{CONFIG.host}:{CONFIG.port} "
        f"(deepseek={CONFIG.deepseek_base_url}, claude={CONFIG.claude_base_url})",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
