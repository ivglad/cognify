#!/bin/sh
set -e

# Устанавливаем umask для разрешения группе на запись
umask 0002

# Обеспечиваем наличие критичных директорий
mkdir -p storage/framework/{cache,sessions,views} \
         storage/logs \
         bootstrap/cache

# Логи php-fpm в файлы внутри приложения
sed -i 's~^\s*error_log\s*=.*~error_log = /var/www/backend/storage/logs/php-fpm.log~' /usr/local/etc/php-fpm.d/docker.conf || true
sed -i 's~^\s*access\.log\s*=.*~access.log = /var/www/backend/storage/logs/php-fpm-access.log~' /usr/local/etc/php-fpm.d/docker.conf || true

# Обновляем autoload
composer dump-autoload --optimize --no-scripts
php artisan package:discover --ansi

# Запускаем переданную команду
exec "$@"