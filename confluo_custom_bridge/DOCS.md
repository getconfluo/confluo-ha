# Confluo Bridge: Custom Portals Add-on

Runs the Confluo Matrix Application Service for portals without official Mautrix bridges: **Subito.it**, **Vinted**, **eBay**, **Wallapop**, and **Airbnb**.

## Setup

1. Ensure **Confluo Synapse** is installed and started at least once.
2. Start this add-on. On first boot it writes `/share/confluo/appservices/confluo_custom_bridge.yaml`.
3. **Restart Confluo Synapse** once to register the new appservice.
4. In Confluo, start a chat with `@subitobot`, `@vintedbot`, `@ebaybot`, `@wallapopbot`, or `@airbnbbot` on your Matrix domain and follow the login instructions.
