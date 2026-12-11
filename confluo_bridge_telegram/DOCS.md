# Confluo Bridge: Telegram Add-on

Connects your **Telegram** account to **Confluo** via Mautrix.

## Telegram API credentials (step by step)

Telegram requires each self-hosted bridge to use its own free API application (one-time setup, ~1 minute):

1. Open <https://my.telegram.org/apps> in a browser.
2. Enter your Telegram phone number with country code (e.g. `+39...`) and click **Next**.
3. Open the Telegram app on your phone or desktop, copy the confirmation code sent by **Telegram**, and paste it in the browser.
4. Click **API development tools**.
5. Fill in **Create new application**:
   - **App title**: any name (e.g. `Confluo`).
   - **Short name**: short alphanumeric name without spaces (e.g. `confluo`).
   - **URL**: leave blank.
   - **Platform**: select **Desktop**.
   - Click **Create application**. *(If Telegram returns a generic `ERROR`, temporarily disable any VPN or ad-blocker and try again.)*
6. Copy **App api_id** (a number) and **App api_hash** (a hex string) into this add-on's **Configuration** tab, save, and start the add-on.

## Setup

1. Make sure **Confluo Synapse** is installed and has been started at least once (so `/share/confluo/synapse.json` exists).
2. Start this add-on. On first start it generates its Matrix registration file under `/share/confluo/appservices/confluo_bridge_telegram.yaml`.
3. **Restart Confluo Synapse** once so it loads the new bridge registration.
4. Open **Confluo → Add Account & Bridges**, start a chat with `@telegrambot:<your-domain>`, and follow the login prompt.

Leave `homeserver_url`, `domain`, and `admin_mxid` empty to auto-discover **Confluo Synapse**, or fill them in to connect to an external Synapse server.
