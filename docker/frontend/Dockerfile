# syntax=docker/dockerfile:1.7

# Этап сборки
FROM node:22-alpine AS builder

WORKDIR /build

COPY frontend/package*.json ./

RUN --mount=type=cache,target=/root/.npm \
    npm install --no-audit --no-fund \
    && npm cache clean --force

COPY frontend ./
RUN npm run build

# Этап Production (используется через target=production)
FROM nginx:1.25-alpine AS production

# Копируем собранные ассеты из этапа builder
COPY --from=builder /build/dist /usr/share/nginx/html

# Копируем конфиг nginx
COPY docker/frontend/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]

# Этап разработки (по умолчанию)
FROM node:22-alpine

RUN apk add --no-cache tini curl shadow su-exec

WORKDIR /var/www/frontend

COPY --from=builder /build/node_modules ./node_modules
COPY frontend/package*.json ./

# Entrypoint для установки umask
COPY docker/frontend/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

ENTRYPOINT ["/sbin/tini", "--", "/usr/local/bin/entrypoint.sh"]

CMD ["npm", "run", "dev"]