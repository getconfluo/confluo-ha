ARG BUILD_FROM=dock.mau.dev/mautrix/whatsapp:latest
FROM ${BUILD_FROM}

RUN apk add --no-cache python3
COPY bootstrap.py /usr/local/bin/confluo-bridge-bootstrap.py
RUN chmod +x /usr/local/bin/confluo-bridge-bootstrap.py

ENV CONFLUO_BRIDGE_SLUG="confluo_bridge_whatsapp"
ENV CONFLUO_BRIDGE_KIND="go"
ENV CONFLUO_BRIDGE_CMD="/usr/bin/mautrix-whatsapp"
ENV CONFLUO_BRIDGE_PORT="29318"

ENTRYPOINT ["python3", "/usr/local/bin/confluo-bridge-bootstrap.py"]
