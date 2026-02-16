FROM nginx:1.25-alpine

# Окружение: dev или prod (определяет конфиги frontend и server)
ARG NGINX_ENV=dev

COPY docker/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY docker/nginx/default.prod.conf /etc/nginx/default.prod.conf
COPY docker/nginx/includes/ /etc/nginx/includes/

# Копируем актуальные конфиги в зависимости от окружения
RUN if [ "$NGINX_ENV" = "prod" ]; then \
        cp /etc/nginx/default.prod.conf /etc/nginx/conf.d/default.conf; \
        cp /etc/nginx/includes/frontend.prod.conf /etc/nginx/includes/frontend.conf; \
        cp /etc/nginx/includes/backend.prod.conf /etc/nginx/includes/backend.conf; \
        cp /etc/nginx/includes/admin.prod.conf /etc/nginx/includes/admin.conf; \
    fi

# Перенаправляем логи в stdout/stderr для совместимости с Docker
RUN ln -sf /dev/stdout /var/log/nginx/access.log && \
    ln -sf /dev/stderr /var/log/nginx/error.log

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:80 || exit 1

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
