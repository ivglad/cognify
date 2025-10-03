# syntax=docker/dockerfile:1.7

# Этап сборки
FROM node:22-alpine AS builder

WORKDIR /build

COPY frontend/package*.json ./

RUN --mount=type=cache,target=/root/.npm \
    npm install --no-audit --no-fund \
    && npm cache clean --force

FROM node:22-alpine

RUN apk add --no-cache tini curl shadow

WORKDIR /var/www/frontend

COPY --from=builder /build/node_modules ./node_modules
COPY frontend/package*.json ./

# Entrypoint для установки umask
COPY docker/frontend/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

USER node

ENTRYPOINT ["/sbin/tini", "--", "/usr/local/bin/entrypoint.sh"]

CMD ["npm", "run", "dev"]