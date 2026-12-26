# Dynaamx build of Libredesk (built by .github/workflows/dynaamx-image.yml).
# Same as upstream's Dockerfile except that the workflow passes in the base image, pinned by
# digest. The binary is static (CGO off), so the base
# only supplies CA certificates, the time zone data and the shell the compose file runs.
ARG ALPINE
FROM ${ALPINE}

RUN apk --no-cache add ca-certificates tzdata

WORKDIR /libredesk

COPY libredesk .
COPY config.sample.toml config.toml

EXPOSE 9000

CMD ["./libredesk"]
