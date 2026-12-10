ARG BUILD_FROM=dock.mau.dev/mautrix/telegram:latest
FROM ${BUILD_FROM}

COPY bootstrap.py /usr/local/bin/confluo-bridge-bootstrap.py
RUN chmod +x /usr/local/bin/confluo-bridge-bootstrap.py

ENV CONFLUO_BRIDGE_SLUG="confluo_bridge_telegram"
ENV CONFLUO_BRIDGE_KIND="python"
ENV CONFLUO_BRIDGE_CMD="python3 -m mautrix_telegram"
ENV CONFLUO_BRIDGE_PORT="29317"

ENTRYPOINT ["python3", "/usr/local/bin/confluo-bridge-bootstrap.py"]
