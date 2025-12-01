#!/bin/sh
set -e

umask 0002

# Обеспечиваем наличие критичных директорий
mkdir -p \
  storage/framework/cache \
  storage/framework/sessions \
  storage/framework/views \
  storage/logs \
  bootstrap/cache \
  vendor

# Инициализируем public из встроенного шаблона, если volume пустой
if [ -d /opt/backend_public ] && [ ! -f public/index.php ]; then
  cp -a /opt/backend_public/. public/
fi

# Назначаем владельца app для рабочих директорий
chown -R app:app storage bootstrap/cache vendor || true

# Выставляем права для совместной разработки (групповая запись)
chmod -R ug+rwX storage bootstrap/cache vendor || true
# Флаг g+s на каталогах, чтобы новые файлы наследовали группу
find storage bootstrap/cache vendor -type d -exec chmod g+s {} + || true

# Обновляем autoload и пакет‑дискавери, только если vendor готов
if [ -d vendor/composer ]; then
  su-exec app:app composer dump-autoload --optimize --no-scripts || true
  su-exec app:app php artisan package:discover --ansi || true
else
  echo "[entrypoint] vendor/ отсутствует — пропускаю composer dump-autoload и artisan package:discover"
fi

# Запускаем переданную команду
exec "$@"