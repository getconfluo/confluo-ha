"""Tests for Confluo Home Assistant add-on configuration scripts and manifests."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

ADDON_DIRS = [
    "confluo_synapse",
    "confluo_bridge_whatsapp",
    "confluo_bridge_telegram",
    "confluo_bridge_signal",
    "confluo_bridge_meta",
    "confluo_bridge_instagram",
    "confluo_bridge_discord",
    "confluo_custom_bridge",
    "confluo_ai_bot",
    "confluo_ntfy",
]


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_all_addons_have_valid_manifests() -> None:
    repo_yaml = yaml.safe_load((REPO_ROOT / "repository.yaml").read_text(encoding="utf-8"))
    assert repo_yaml["name"]
    assert repo_yaml["url"].startswith("https://github.com/")

    for slug in ADDON_DIRS:
        addon_dir = REPO_ROOT / slug
        cfg = yaml.safe_load((addon_dir / "config.yaml").read_text(encoding="utf-8"))
        assert cfg["slug"] == slug
        assert cfg["version"]
        assert "amd64" in cfg["arch"]
        assert "aarch64" in cfg["arch"]
        assert (addon_dir / "Dockerfile").is_file()
        assert (addon_dir / "build.yaml").is_file()
        assert (addon_dir / "DOCS.md").is_file()
        assert (addon_dir / "CHANGELOG.md").is_file()
        assert (addon_dir / "icon.png").is_file()
        assert (addon_dir / "logo.png").is_file()
        assert (addon_dir / "translations" / "en.yaml").is_file()


def test_synapse_configure_patches_homeserver_and_double_puppet(tmp_path: Path) -> None:
    mod = _load_module("configure_synapse", REPO_ROOT / "confluo_synapse" / "configure_synapse.py")
    appservices_dir = tmp_path / "appservices"
    dp_path, token = mod.ensure_double_puppet(appservices_dir, "confluo.local")
    assert Path(dp_path).exists()
    assert len(token) == 64

    # Idempotent second call returns the same token.
    _, token2 = mod.ensure_double_puppet(appservices_dir, "confluo.local")
    assert token2 == token

    sample_hs = (
        "server_name: confluo.local\n"
        "database:\n"
        "  name: sqlite3\n"
        "  args:\n"
        "    database: /old/path.db\n"
        "enable_registration: true\n"
        "# max_upload_size: 50M\n"
        "# app_service_config_files: []\n"
    )
    patched = mod.patch_homeserver_yaml(
        sample_hs,
        enable_federation=False,
        max_upload_size="100M",
        database_type="sqlite",
        postgres_host="",
        postgres_port=5432,
        postgres_user="synapse",
        postgres_password="",
        postgres_db="synapse",
        appservice_files=[dp_path, "/share/confluo/appservices/confluo_bridge_whatsapp.yaml"],
    )
    assert "enable_registration: false" in patched
    assert "federation_domain_whitelist: []" in patched
    assert "max_upload_size: 100M" in patched
    assert "msc4186_enabled: true" in patched
    assert "/share/confluo/appservices/confluo_bridge_whatsapp.yaml" in patched


def test_mautrix_bootstrap_patches_config(monkeypatch) -> None:
    monkeypatch.setenv("CONFLUO_BRIDGE_SLUG", "confluo_bridge_whatsapp")
    monkeypatch.setenv("CONFLUO_BRIDGE_CMD", "/usr/bin/mautrix-whatsapp")
    mod = _load_module(
        "bridge_bootstrap",
        REPO_ROOT / "confluo_bridge_whatsapp" / "bootstrap.py",
    )
    sample_cfg = (
        "homeserver:\n"
        "  address: http://localhost:8008\n"
        "  domain: example.com\n"
        "database:\n"
        "  type: postgres\n"
        "  uri: postgres://user:password@host/database?sslmode=disable\n"
        "appservice:\n"
        "  address: http://localhost:29318\n"
        "  hostname: 127.0.0.1\n"
        "  port: 29318\n"
        "bridge:\n"
        "  permissions:\n"
        '    "*": relay\n'
        '    "example.com": user\n'
        '    "@admin:example.com": admin\n'
        "backfill:\n"
        "  enabled: false\n"
        "double_puppet:\n"
        "  secrets: {}\n"
    )
    patched = mod.patch_mautrix_config(
        sample_cfg,
        homeserver_url="http://local-confluo-synapse:8008",
        domain="confluo.local",
        admin_mxid="@alice:confluo.local",
        bridge_hostname="local-confluo-bridge-whatsapp",
        bridge_port=29318,
        double_puppet_token="abc123",
    )
    assert "address: http://local-confluo-synapse:8008" in patched
    assert "domain: confluo.local" in patched
    assert "type: sqlite3-fk-wal" in patched
    assert "address: http://local-confluo-bridge-whatsapp:29318" in patched
    assert "hostname: 0.0.0.0" in patched
    assert '"@alice:confluo.local": admin' in patched
    assert '"confluo.local": user' in patched
    assert "enabled: true" in patched
    assert "confluo.local: as_token:abc123" in patched


def test_custom_bridge_and_ai_bot_bootstraps(tmp_path: Path) -> None:
    cb_mod = _load_module(
        "custom_bridge_bootstrap",
        REPO_ROOT / "confluo_custom_bridge" / "bootstrap.py",
    )
    reg_path = tmp_path / "registration.yaml"
    reg1 = cb_mod.ensure_registration(reg_path, "local-confluo-custom-bridge")
    assert "url: http://local-confluo-custom-bridge:29340" in reg1
    assert "@subitobot:.*" in reg1
    reg2 = cb_mod.ensure_registration(reg_path, "local-confluo-custom-bridge")
    assert reg2 == reg1

    ai_mod = _load_module("ai_bot_bootstrap", REPO_ROOT / "confluo_ai_bot" / "bootstrap.py")
    env = ai_mod.build_env(
        {"claude_bot_password": "pw", "anthropic_api_key": "sk-test"},
        {
            "homeserver_url": "http://local-confluo-synapse:8008",
            "admin_mxid": "@alice:confluo.local",
        },
        base_env={},
    )
    assert env["MATRIX_HOMESERVER"] == "http://local-confluo-synapse:8008"
    assert env["ALLOWED_USERS"] == "@alice:confluo.local"
    assert env["CLAUDE_BOT_PASSWORD"] == "pw"
    assert env["ANTHROPIC_API_KEY"] == "sk-test"
