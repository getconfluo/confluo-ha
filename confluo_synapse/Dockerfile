ARG BUILD_FROM=matrixdotorg/synapse:v1.132.0
FROM ${BUILD_FROM}

COPY configure_synapse.py /usr/local/bin/configure_synapse.py
COPY run.sh /usr/local/bin/confluo-synapse-run.sh
RUN chmod +x /usr/local/bin/configure_synapse.py /usr/local/bin/confluo-synapse-run.sh

ENTRYPOINT ["/usr/local/bin/confluo-synapse-run.sh"]
