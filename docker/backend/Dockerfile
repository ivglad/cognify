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


FROM php:8.4-cli-alpine AS composer-builder

# Установка Composer из официального образа
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer

RUN set -eux; \
    apk add --no-cache git unzip bash libzip; \
    apk add --no-cache --virtual .composer-build-deps $PHPIZE_DEPS libzip-dev zlib-dev; \
    docker-php-ext-configure zip; \
    docker-php-ext-install zip; \
    apk del .composer-build-deps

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
    socat \
    openssh-client \
    postgresql-libs \
    libxml2 \
    libzip \
    icu-libs \
    libffi \
    ffmpeg

# UID/GID для пользователя приложения (сопоставляется с UID/GID хоста)
ARG APP_UID=1000
ARG APP_GID=1000

# Создание системной группы/пользователя app с заданными UID/GID
RUN addgroup -g ${APP_GID} -S app \
    && adduser -u ${APP_UID} -S -G app -H -D app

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

# Конфигурация php-fpm: запуск под app и логирование в stdout/stderr
RUN set -eux; \
    { \
      echo 'catch_workers_output = yes'; \
      echo 'access.log = /proc/self/fd/2'; \
    } > /usr/local/etc/php-fpm.d/zz-docker-logging.conf; \
    sed -ri 's/^user = .*/user = app/' /usr/local/etc/php-fpm.d/www.conf; \
    sed -ri 's/^group = .*/group = app/' /usr/local/etc/php-fpm.d/www.conf; \
    sed -ri 's/^;?listen\.owner = .*/listen.owner = app/' /usr/local/etc/php-fpm.d/www.conf || true; \
    sed -ri 's/^;?listen\.group = .*/listen.group = app/' /usr/local/etc/php-fpm.d/www.conf || true

# Копируем php.ini конфигурацию
COPY docker/backend/php.ini /usr/local/etc/php/conf.d/app.ini

# Устанавливаем Composer в финальном образе, чтобы entrypoint мог управлять автозагрузкой и кешем
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer

RUN mkdir -p /var/log/supervisor

WORKDIR /var/www/backend

# Копируем исходники приложения
COPY ./backend .

# Копируем PHP-зависимости из composer-builder (после исходников, чтобы не перезаписать vendor)
COPY --from=composer-builder /app/vendor ./vendor

RUN composer dump-autoload \
    --no-dev \
    --classmap-authoritative \
    --optimize \
    --no-scripts

# Копируем собранные фронтенд-артефакты (laravel-vite-plugin по умолчанию -> public/build)
COPY --from=node-builder /app/public/build ./public/build

# Сохраняем копию public для инициализации volume и создаем необходимые директории
RUN mkdir -p /opt/backend_public \
    && cp -a public/. /opt/backend_public \
    && mkdir -p storage/framework/{cache,sessions,views} \
       storage/logs \
       bootstrap/cache

# Копируем конфигурационные файлы
COPY docker/backend/supervisord.conf /etc/supervisor/conf.d/supervisord.conf
COPY docker/backend/entrypoint.sh /usr/local/bin/entrypoint.sh

# Делаем entrypoint исполняемым
RUN chmod +x /usr/local/bin/entrypoint.sh

EXPOSE 9000

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]