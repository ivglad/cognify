FROM node:22-alpine AS node-builder

# Сборка фронтенда (артефакты: backend/public/dist)
WORKDIR /app

# Копируем только манифесты для лучшего кэширования
COPY ./backend/package.json ./

# Предсказуемая установка зависимостей фронтенда
RUN npm install

# Копируем необходимые исходники для сборки
COPY ./backend ./

# Сборка ассетов (Vite) в public/dist
RUN npm run build


FROM composer:2 AS composer-builder

# Установка PHP-зависимостей (prod)
WORKDIR /app

# Копируем только composer манифесты для кэш-хита
COPY ./backend/composer.json ./backend/composer.lock ./

# Используем кэш Composer (BuildKit монтирует автоматически, если включён)
RUN composer install \
    --no-dev \
    --prefer-dist \
    --no-scripts \
    --no-progress \
    --no-interaction \
    --classmap-authoritative \
    --ignore-platform-req=ext-intl \
    --ignore-platform-req=ext-exif


FROM php:8.4-fpm-alpine

# Аргументы для выравнивания UID/GID с хостом
ARG APP_UID=1000
ARG APP_GID=1000

# Создаем пользователя/группу с нужными UID/GID и настраиваем php-fpm
RUN addgroup -g ${APP_GID} -S app \
    && adduser -u ${APP_UID} -S -G app app \
    && sed -i "s/^user = .*/user = app/" /usr/local/etc/php-fpm.d/www.conf \
    && sed -i "s/^group = .*/group = app/" /usr/local/etc/php-fpm.d/www.conf

# Рантайм пакеты
RUN apk add --no-cache \
    unzip \
    git \
    curl \
    supervisor \
    bash \
    expect \
    su-exec \
    netcat-openbsd \
    postgresql-libs \
    libxml2 \
    libzip \
    icu-libs \
    libffi

# Сборочные зависимости и dev-библиотеки для сборки PHP-расширений/PECL
RUN set -eux; \
    apk add --no-cache --virtual .build-deps \
    $PHPIZE_DEPS \
    gcc \
    g++ \
    make \
    autoconf \
    postgresql-dev \
    libxml2-dev \
    libzip-dev \
    icu-dev \
    libffi-dev \
    && export CFLAGS="${CFLAGS:-} -I/usr/src/php" \
    && docker-php-ext-install \
    pdo_pgsql \
    pgsql \
    xml \
    dom \
    zip \
    opcache \
    intl \
    exif \
    ffi \
    && pecl install redis \
    && docker-php-ext-enable redis \
    && apk del .build-deps

# Устанавливаем Composer в финальном образе, чтобы entrypoint мог управлять автозагрузкой и кешем
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer

RUN mkdir -p /var/log/supervisor

WORKDIR /var/www/backend

# Копируем исходники приложения
COPY --chown=app:app ./backend .

# Копируем PHP-зависимости из composer-builder (после исходников, чтобы не перезаписать vendor)
COPY --chown=app:app --from=composer-builder /app/vendor ./vendor

# Копируем собранные фронтенд-артефакты (laravel-vite-plugin по умолчанию -> public/build)
COPY --chown=app:app --from=node-builder /app/public/build ./public/build

# Создаем необходимые директории с правильными правами
RUN mkdir -p storage/framework/{cache,sessions,views} \
             storage/logs \
             bootstrap/cache \
    && chown -R app:app storage bootstrap/cache \
    && chmod -R 775 storage bootstrap/cache

# Копируем конфигурационные файлы
COPY --chown=app:app docker/backend/supervisord.conf /etc/supervisor/conf.d/supervisord.conf
COPY docker/backend/entrypoint.sh /usr/local/bin/entrypoint.sh

# Делаем entrypoint исполняемым
RUN chmod +x /usr/local/bin/entrypoint.sh

EXPOSE 9000

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]