ARG BUILD_FROM=binwiederhier/ntfy:v2.11.0
FROM ${BUILD_FROM}

RUN apk add --no-cache jq
COPY run.sh /usr/local/bin/confluo-ntfy-run.sh
RUN chmod +x /usr/local/bin/confluo-ntfy-run.sh

ENTRYPOINT ["/usr/local/bin/confluo-ntfy-run.sh"]
