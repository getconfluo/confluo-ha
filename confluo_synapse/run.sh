#!/usr/bin/env bash
set -euo pipefail

export SYNAPSE_CONFIG_DIR=/data
export SYNAPSE_DATA_DIR=/data
export CONFLUO_SHARE_DIR=/share/confluo

python3 /usr/local/bin/configure_synapse.py

# Ensure the admin user is created once Synapse is up (if admin_password is set).
ADMIN_USER=$(python3 -c 'import json, pathlib; o=json.loads(pathlib.Path("/data/options.json").read_text()) if pathlib.Path("/data/options.json").exists() else {}; print(o.get("admin_user","admin"))')
ADMIN_PASSWORD=$(python3 -c 'import json, pathlib; o=json.loads(pathlib.Path("/data/options.json").read_text()) if pathlib.Path("/data/options.json").exists() else {}; print(o.get("admin_password",""))')

if [[ -n "${ADMIN_PASSWORD}" && ! -f /data/.admin_created ]]; then
  (
    for _ in $(seq 1 60); do
      if python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8008/_matrix/client/versions', timeout=2)" 2>/dev/null; then
        if register_new_matrix_user -c /data/homeserver.yaml -u "${ADMIN_USER}" -p "${ADMIN_PASSWORD}" -a http://127.0.0.1:8008; then
          touch /data/.admin_created
          echo "[confluo-synapse] Admin user '${ADMIN_USER}' created."
        else
          # If the user already exists, mark as done to avoid retrying forever.
          touch /data/.admin_created
          echo "[confluo-synapse] Admin user '${ADMIN_USER}' already exists or could not be created."
        fi
        exit 0
      fi
      sleep 2
    done
  ) &
fi

exec /start.py
