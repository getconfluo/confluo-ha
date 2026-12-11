# Changelog

## 0.1.1

- The double-puppet appservice registration now lives in the add-on's private `/data/appservices` (existing ones are moved from `/share/confluo/appservices`, keeping their token) with `0600` permissions.
- Registrations in `/share/confluo/appservices` are validated before Synapse loads them: entries whose user namespace covers regular users (or that reuse reserved IDs) are ignored and logged.

## 0.1.0

- Initial release with Synapse, native Sliding Sync (MSC4186), automatic admin provisioning, double-puppeting, and automatic bridge registration via `/share/confluo/appservices`.
