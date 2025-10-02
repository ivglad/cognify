#!/bin/sh
set -e

# Устанавливаем umask для разрешения группе на запись
umask 0002

# Обеспечиваем наличие критичных директорий
mkdir -p storage/framework/{cache,sessions,views} \
         storage/logs \
         bootstrap/cache

# Обновляем autoload для корректной работы с классами
composer dump-autoload --optimize

# Запускаем переданную команду
exec "$@"