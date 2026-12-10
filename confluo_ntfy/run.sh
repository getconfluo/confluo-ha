#!/bin/sh
set -eu

OPTIONS="/data/options.json"
if [ -f "$OPTIONS" ]; then
  NTFY_BASE_URL="$(jq -r '.base_url // "https://ntfy.example.com"' "$OPTIONS")"
  NTFY_BEHIND_PROXY="$(jq -r 'if .behind_proxy == null then true else .behind_proxy end' "$OPTIONS")"
  NTFY_CACHE_DURATION="$(jq -r '.cache_duration // "12h"' "$OPTIONS")"
else
  NTFY_BASE_URL="https://ntfy.example.com"
  NTFY_BEHIND_PROXY="true"
  NTFY_CACHE_DURATION="12h"
fi

mkdir -p /data/cache
export NTFY_BASE_URL
export NTFY_BEHIND_PROXY
export NTFY_CACHE_FILE="/data/cache/cache.db"
export NTFY_CACHE_DURATION
export NTFY_LISTEN_HTTP=":80"

exec ntfy serve
