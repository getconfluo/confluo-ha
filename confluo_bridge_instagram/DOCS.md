# Confluo Bridge: Instagram Add-on

Connects your **Instagram** account to **Confluo** via Mautrix.

## Setup

1. Make sure **Confluo Synapse** is installed and has been started at least once (so `/share/confluo/synapse.json` exists).
2. Start this add-on. On first start it generates its Matrix registration file under `/share/confluo/appservices/confluo_bridge_instagram.yaml`.
3. **Restart Confluo Synapse** once so it loads the new bridge registration.
4. Open **Confluo → Add Account & Bridges**, start a chat with `@instagrambot:<your-domain>`, and follow the login prompt.

Leave `homeserver_url`, `domain`, and `admin_mxid` empty to auto-discover **Confluo Synapse**, or fill them in to connect to an external Synapse server.
