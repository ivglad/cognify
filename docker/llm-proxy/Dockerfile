FROM eceasy/cli-proxy-api:latest

USER root

RUN apk add --no-cache wget ca-certificates

COPY docker/llm-proxy/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["./CLIProxyAPI"]
