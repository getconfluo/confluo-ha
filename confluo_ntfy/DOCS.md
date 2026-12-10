# Confluo ntfy Push Add-on

Runs [ntfy](https://ntfy.sh) as both your UnifiedPush distributor and your Matrix push gateway (`<base_url>/_matrix/push/v1/notify`) for Confluo instant notifications without Firebase.

## Setup

1. Expose port `8090` over HTTPS (for example via Tailscale Serve or a reverse proxy) and set `base_url` to that public HTTPS URL.
2. Start the add-on.
3. On your Android device, install **ntfy**, set its default server to your `base_url`, and enable **Background notifications** in Confluo Settings.
