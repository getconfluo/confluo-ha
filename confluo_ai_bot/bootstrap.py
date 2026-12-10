#!/usr/bin/env python3
"""Bootstrap and run the Confluo AI Assistants add-on."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

DATA_DIR = Path(os.environ.get("BOT_STATE_DIR", "/data"))
SHARE_DIR = Path(os.environ.get("CONFLUO_SHARE_DIR", "/share/confluo"))
OPTIONS_PATH = DATA_DIR / "options.json"
SYNAPSE_INFO_PATH = SHARE_DIR / "synapse.json"

OPTION_TO_ENV: dict[str, str] = {
    "bot_system_prompt": "BOT_SYSTEM_PROMPT",
    "bot_max_turns": "BOT_MAX_TURNS",
    "log_level": "LOG_LEVEL",
    "claude_bot_user": "CLAUDE_BOT_USER",
    "claude_bot_password": "CLAUDE_BOT_PASSWORD",
    "anthropic_api_key": "ANTHROPIC_API_KEY",
    "claude_model": "CLAUDE_MODEL",
    "chatgpt_bot_user": "CHATGPT_BOT_USER",
    "chatgpt_bot_password": "CHATGPT_BOT_PASSWORD",
    "openai_api_key": "OPENAI_API_KEY",
    "chatgpt_model": "CHATGPT_MODEL",
    "chatgpt_base_url": "CHATGPT_BASE_URL",
    "grok_bot_user": "GROK_BOT_USER",
    "grok_bot_password": "GROK_BOT_PASSWORD",
    "xai_api_key": "XAI_API_KEY",
    "grok_model": "GROK_MODEL",
    "muse_bot_user": "MUSE_BOT_USER",
    "muse_bot_password": "MUSE_BOT_PASSWORD",
    "muse_model": "MUSE_MODEL",
    "muse_base_url": "MUSE_BASE_URL",
    "muse_api_key": "MUSE_API_KEY",
}


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def build_env(
    opts: dict, synapse_info: dict, base_env: dict[str, str] | None = None
) -> dict[str, str]:
    """Build the environment dictionary expected by Confluo's ai-bot/bot.py."""
    env = dict(base_env if base_env is not None else os.environ)
    homeserver_url = str(
        opts.get("homeserver_url") or synapse_info.get("homeserver_url") or ""
    ).strip()
    allowed_users = str(opts.get("allowed_users") or synapse_info.get("admin_mxid") or "").strip()

    env["MATRIX_HOMESERVER"] = homeserver_url
    env["BOT_STATE_DIR"] = str(DATA_DIR)
    env["ALLOWED_USERS"] = allowed_users

    for opt_key, env_key in OPTION_TO_ENV.items():
        val = opts.get(opt_key)
        if val is not None and str(val) != "":
            env[env_key] = str(val)
    return env


def main() -> int:
    opts = load_json(OPTIONS_PATH)
    synapse_info = load_json(SYNAPSE_INFO_PATH)
    env = build_env(opts, synapse_info)

    if not env.get("MATRIX_HOMESERVER"):
        print(
            "[confluo_ai_bot] Waiting for Confluo Synapse: /share/confluo/synapse.json "
            "not found and homeserver_url option is empty.",
            file=sys.stderr,
            flush=True,
        )
        return 1

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir("/app")
    os.execvpe("python3", ["python3", "-u", "/app/bot.py"], env)
    return 0


if __name__ == "__main__":
    sys.exit(main())
