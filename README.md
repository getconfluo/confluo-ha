# Confluo for Home Assistant

Run the [Confluo](https://github.com/baldarn/confluo) self-hosted Matrix backend directly on Home Assistant OS / Supervised, and connect Home Assistant automations to all your bridged chats (WhatsApp, Telegram, Signal, Messenger, Instagram, Discord, Matrix, and more).

| Component | What it does | Install |
| --- | --- | --- |
| **Confluo Add-ons** | Modular add-ons for Home Assistant OS / Supervised: **Confluo Synapse** (core Matrix homeserver with native Sliding Sync MSC4186), optional **Mautrix bridges** (WhatsApp, Telegram, Signal, Messenger, Instagram, Discord), and **ntfy** for UnifiedPush notifications. | Add this repository to the HA Add-on Store |
| **Confluo Integration** | Connects Home Assistant to any Confluo Matrix backend (the add-on or an external server). Exposes connectivity, unread counts by network, active rooms/bridges sensors, `confluo.send_message` & `confluo.list_rooms` actions, and `confluo_message_received` events. | HACS custom repository |

## Add-ons

[![Add repository](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbaldarn%2Fconfluo-ha)

1. In Home Assistant go to **Settings → Add-ons → Add-on store → ⋮ → Repositories** and add `https://github.com/baldarn/confluo-ha`.
2. Install and start **Confluo Synapse** first (set `server_name`, `admin_user`, and `admin_password`).
3. Install only the companion bridge add-ons you need:
   - **Confluo Bridge: WhatsApp** (`confluo_bridge_whatsapp`)
   - **Confluo Bridge: Telegram** (`confluo_bridge_telegram`)
   - **Confluo Bridge: Signal** (`confluo_bridge_signal`)
   - **Confluo Bridge: Messenger** (`confluo_bridge_meta`)
   - **Confluo Bridge: Instagram** (`confluo_bridge_instagram`)
   - **Confluo Bridge: Discord** (`confluo_bridge_discord`)
   - **Confluo ntfy Push** (`confluo_ntfy`) — optional UnifiedPush + Matrix push gateway
4. Start each bridge add-on once so it writes its Matrix registration into `/share/confluo/appservices/`, then **restart Confluo Synapse** to load the newly registered bridges.
5. Open the **Confluo** app, sign in to your homeserver, and pair each bridge from **Add Account & Bridges**.

## Integration (HACS)

1. In HACS, open **⋮ → Custom repositories**, add `https://github.com/baldarn/confluo-ha` as type **Integration**, download **Confluo**, and restart Home Assistant.
2. Go to **Settings → Devices & services → Add integration → Confluo**.
3. Enter your homeserver URL (for the local add-on, `http://local-confluo-synapse:8008`; for an external Confluo backend, its `https://...` URL) and sign in with either username + password or an existing Matrix access token.

### Entities

- `binary_sensor.<account>_backend_connected` — diagnostic connectivity sensor with `sliding_sync_supported` and `detected_bridges` attributes.
- `sensor.<account>_unread_messages` — total unread messages across all non-bot chats, with `by_network`, `highlights`, and `rooms_with_unread` attributes.
- `sensor.<account>_active_rooms` — count of joined chats (excluding bridge management bots).
- `sensor.<account>_active_bridges` — count of detected bridged networks (`bridges` attribute).

### Actions

Send a message to any Matrix or bridged chat (WhatsApp, Telegram, Signal, etc.):

```yaml
action: confluo.send_message
data:
  room_name: "Family Group"
  network: whatsapp
  message: "The front door has been open for 5 minutes."
```

You can also target a room directly with `room_id` or list available rooms with `confluo.list_rooms`:

```yaml
action: confluo.list_rooms
data:
  network: whatsapp
  only_unread: true
response_variable: confluo_rooms
```

### Events

When `emit_events` is enabled (default), incoming messages fire `confluo_message_received` on the Home Assistant event bus:

```yaml
trigger:
  - platform: event
    event_type: confluo_message_received
    event_data:
      network: whatsapp
```

Event payload includes `room_id`, `room_name`, `network`, `sender`, `body`, `msgtype`, `event_id`, and `origin_server_ts`.

## Development

```sh
uv venv -p 3.13 .venv
uv pip install -p .venv -r requirements_test.txt
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

## License

MIT — see [LICENSE](LICENSE).
