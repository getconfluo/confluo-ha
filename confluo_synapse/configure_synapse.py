#!/usr/bin/env python3
"""Configure Synapse for Confluo inside a Home Assistant add-on container."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys

DATA_DIR = Path(os.environ.get("SYNAPSE_DATA_DIR", "/data"))
SHARE_DIR = Path(os.environ.get("CONFLUO_SHARE_DIR", "/share/confluo"))
OPTIONS_PATH = DATA_DIR / "options.json"
HOMESERVER_PATH = DATA_DIR / "homeserver.yaml"
APPSERVICES_DIR = SHARE_DIR / "appservices"
SYNAPSE_INFO_PATH = SHARE_DIR / "synapse.json"


def load_options(path: Path = OPTIONS_PATH) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def ensure_double_puppet(appservices_dir: Path, domain: str) -> tuple[str, str]:
    """Create doublepuppet.yaml in the shared appservices directory if missing."""
    appservices_dir.mkdir(parents=True, exist_ok=True)
    dp_path = appservices_dir / "doublepuppet.yaml"
    if dp_path.exists():
        content = dp_path.read_text(encoding="utf-8")
        match = re.search(r"^as_token:\s*(\S+)", content, re.MULTILINE)
        if match:
            return str(dp_path), match.group(1)

    as_tok = secrets.token_hex(32)
    hs_tok = secrets.token_hex(32)
    escaped_domain = re.escape(domain)
    dp_content = (
        "id: doublepuppet\n"
        "url: null\n"
        f"as_token: {as_tok}\n"
        f"hs_token: {hs_tok}\n"
        "sender_localpart: doublepuppet\n"
        "rate_limited: false\n"
        "namespaces:\n"
        "  users:\n"
        f"    - regex: '@.*:{escaped_domain}'\n"
        "      exclusive: false\n"
    )
    dp_path.write_text(dp_content, encoding="utf-8")
    return str(dp_path), as_tok


def patch_homeserver_yaml(
    content: str,
    *,
    enable_federation: bool,
    max_upload_size: str,
    database_type: str,
    postgres_host: str,
    postgres_port: int,
    postgres_user: str,
    postgres_password: str,
    postgres_db: str,
    appservice_files: list[str],
) -> str:
    """Idempotently apply Confluo defaults (MSC4186, privacy, DB, appservices)."""
    text = content

    if database_type == "postgres" and postgres_host:
        db_block = (
            "database:\n"
            "  name: psycopg2\n"
            "  args:\n"
            f"    user: {postgres_user}\n"
            f"    password: {json.dumps(postgres_password)}\n"
            f"    dbname: {postgres_db}\n"
            f"    host: {postgres_host}\n"
            f"    port: {postgres_port}\n"
            "    cp_min: 5\n"
            "    cp_max: 10"
        )
    else:
        db_block = "database:\n  name: sqlite3\n  args:\n    database: /data/homeserver.db"

    db_pattern = re.compile(r"^database:\s*\n(?:[ \t]+.*\n)*", re.MULTILINE)
    if db_pattern.search(text):
        text = db_pattern.sub(lambda _: db_block + "\n", text, count=1)
    else:
        text += f"\n{db_block}\n"

    if re.search(r"^enable_registration:\s*.*$", text, re.MULTILINE):
        text = re.sub(
            r"^enable_registration:\s*.*$",
            "enable_registration: false",
            text,
            flags=re.MULTILINE,
        )
    else:
        text += "\nenable_registration: false\n"

    if not enable_federation:
        if re.search(r"^federation_domain_whitelist:\s*.*$", text, re.MULTILINE):
            text = re.sub(
                r"^federation_domain_whitelist:\s*.*$",
                "federation_domain_whitelist: []",
                text,
                flags=re.MULTILINE,
            )
        else:
            text += "federation_domain_whitelist: []\n"
    else:
        text = re.sub(
            r"^federation_domain_whitelist:\s*\[\s*\]\s*\n?", "", text, flags=re.MULTILINE
        )

    if re.search(r"^#?\s*max_upload_size:\s*.*$", text, re.MULTILINE):
        text = re.sub(
            r"^#?\s*max_upload_size:\s*.*$",
            f"max_upload_size: {max_upload_size}",
            text,
            count=1,
            flags=re.MULTILINE,
        )
    else:
        text += f"max_upload_size: {max_upload_size}\n"

    if "msc4186_enabled" not in text:
        if re.search(r"^experimental_features:\s*$", text, re.MULTILINE):
            text = re.sub(
                r"^experimental_features:\s*$",
                "experimental_features:\n  msc4186_enabled: true",
                text,
                count=1,
                flags=re.MULTILINE,
            )
        else:
            text += "\nexperimental_features:\n  msc4186_enabled: true\n"

    for key, block in (
        (
            "rc_message",
            "rc_message:\n  per_second: 50\n  burst_count: 500\n",
        ),
        (
            "rc_joins",
            "rc_joins:\n  local:\n    per_second: 50\n    burst_count: 500\n"
            "  remote:\n    per_second: 5\n    burst_count: 50\n",
        ),
        (
            "rc_room_creation",
            "rc_room_creation:\n  per_second: 50\n  burst_count: 500\n",
        ),
        (
            "rc_presence",
            "rc_presence:\n  per_user:\n    per_second: 50\n    burst_count: 500\n",
        ),
    ):
        if not re.search(rf"^{key}:\s*", text, re.MULTILINE):
            text += "\n" + block

    if appservice_files:
        rendered_block = "app_service_config_files:\n" + "".join(
            f"  - {p}\n" for p in sorted(set(appservice_files))
        )
        as_block_pattern = re.compile(
            r"^app_service_config_files:\s*\n((?:[ \t]+-\s*.*\n)*)",
            re.MULTILINE,
        )
        if as_block_pattern.search(text):
            text = as_block_pattern.sub(rendered_block, text, count=1)
        elif re.search(r"^#?\s*app_service_config_files:\s*\[\s*\]\s*$", text, re.MULTILINE):
            text = re.sub(
                r"^#?\s*app_service_config_files:\s*\[\s*\]\s*$",
                rendered_block.rstrip(),
                text,
                count=1,
                flags=re.MULTILINE,
            )
        else:
            text += "\n" + rendered_block

    return text


def discover_appservices(appservices_dir: Path) -> list[str]:
    if not appservices_dir.exists():
        return []
    return [str(p) for p in sorted(appservices_dir.glob("*.yaml")) if p.is_file()]


def write_synapse_info(
    info_path: Path,
    *,
    domain: str,
    admin_user: str,
    double_puppet_token: str,
    hostname: str | None = None,
) -> None:
    host = hostname or socket.gethostname()
    info = {
        "homeserver_url": f"http://{host}:8008",
        "domain": domain,
        "admin_user": admin_user,
        "admin_mxid": f"@{admin_user}:{domain}",
        "double_puppet_token": double_puppet_token,
    }
    info_path.parent.mkdir(parents=True, exist_ok=True)
    info_path.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    opts = load_options()
    server_name = str(opts.get("server_name") or "confluo.local").strip()
    admin_user = str(opts.get("admin_user") or "admin").strip()
    enable_federation = bool(opts.get("enable_federation", False))
    max_upload_size = str(opts.get("max_upload_size") or "100M").strip()
    database_type = str(opts.get("database_type") or "sqlite").strip()
    postgres_host = str(opts.get("postgres_host") or "").strip()
    postgres_port = int(opts.get("postgres_port") or 5432)
    postgres_user = str(opts.get("postgres_user") or "synapse").strip()
    postgres_password = str(opts.get("postgres_password") or "")
    postgres_db = str(opts.get("postgres_db") or "synapse").strip()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not HOMESERVER_PATH.exists():
        env = dict(os.environ)
        env["SYNAPSE_SERVER_NAME"] = server_name
        env["SYNAPSE_REPORT_STATS"] = "no"
        env["SYNAPSE_CONFIG_DIR"] = str(DATA_DIR)
        env["SYNAPSE_DATA_DIR"] = str(DATA_DIR)
        subprocess.run(["/start.py", "generate"], check=True, env=env)

    _, dp_token = ensure_double_puppet(APPSERVICES_DIR, server_name)
    appservices = discover_appservices(APPSERVICES_DIR)

    patched = patch_homeserver_yaml(
        HOMESERVER_PATH.read_text(encoding="utf-8"),
        enable_federation=enable_federation,
        max_upload_size=max_upload_size,
        database_type=database_type,
        postgres_host=postgres_host,
        postgres_port=postgres_port,
        postgres_user=postgres_user,
        postgres_password=postgres_password,
        postgres_db=postgres_db,
        appservice_files=appservices,
    )
    HOMESERVER_PATH.write_text(patched, encoding="utf-8")

    write_synapse_info(
        SYNAPSE_INFO_PATH,
        domain=server_name,
        admin_user=admin_user,
        double_puppet_token=dp_token,
    )
    print(
        f"[confluo-synapse] Configured for {server_name} with "
        f"{len(appservices)} appservice(s) registered.",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
