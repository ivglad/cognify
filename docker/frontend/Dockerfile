# syntax=docker/dockerfile:1.7

# Этап сборки
FROM node:22-alpine AS builder

WORKDIR /build

COPY frontend/package*.json ./

RUN --mount=type=cache,target=/root/.npm \
    npm install --no-audit --no-fund \
    && npm cache clean --force

FROM node:22-alpine

# Аргументы для выравнивания UID/GID с хостом
ARG APP_UID=1000
ARG APP_GID=1000

RUN apk add --no-cache tini curl shadow \
    && usermod -u ${APP_UID} node \
    && groupmod -g ${APP_GID} node \
    && chown -R node:node /home/node

WORKDIR /var/www/frontend

COPY --from=builder --chown=node:node /build/node_modules ./node_modules
COPY --chown=node:node frontend/package*.json ./

# Entrypoint для установки umask
COPY docker/frontend/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

USER node

ENTRYPOINT ["/sbin/tini", "--", "/usr/local/bin/entrypoint.sh"]

CMD ["npm", "run", "dev"]