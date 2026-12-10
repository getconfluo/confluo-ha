ARG BUILD_FROM=dock.mau.dev/mautrix/meta:ig-latest
FROM ${BUILD_FROM}

RUN apk add --no-cache python3
COPY bootstrap.py /usr/local/bin/confluo-bridge-bootstrap.py
RUN chmod +x /usr/local/bin/confluo-bridge-bootstrap.py

ENV CONFLUO_BRIDGE_SLUG="confluo_bridge_instagram"
ENV CONFLUO_BRIDGE_KIND="go"
ENV CONFLUO_BRIDGE_CMD="/usr/bin/mautrix-meta"
ENV CONFLUO_BRIDGE_PORT="29320"

ENTRYPOINT ["python3", "/usr/local/bin/confluo-bridge-bootstrap.py"]
