# Confluo Bridge: Telegram Add-on

Connects your **Telegram** account to **Confluo** via Mautrix.

## Telegram API credentials

Create an app at <https://my.telegram.org/apps> and enter `api_id` and `api_hash` in the add-on configuration before starting it.

## Setup

1. Make sure **Confluo Synapse** is installed and has been started at least once (so `/share/confluo/synapse.json` exists).
2. Start this add-on. On first start it generates its Matrix registration file under `/share/confluo/appservices/confluo_bridge_telegram.yaml`.
3. **Restart Confluo Synapse** once so it loads the new bridge registration.
4. Open **Confluo → Add Account & Bridges**, start a chat with `@telegrambot:<your-domain>`, and follow the login prompt.

Leave `homeserver_url`, `domain`, and `admin_mxid` empty to auto-discover **Confluo Synapse**, or fill them in to connect to an external Synapse server.
