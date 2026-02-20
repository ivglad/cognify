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

# Синхронизируем public из встроенного шаблона только при явном флаге
# Нужен для prod с docker volume; в dev (bind mount) должен быть выключен.
if [ "${BACKEND_SYNC_PUBLIC_FROM_IMAGE:-0}" = "1" ] && [ -d /opt/backend_public ]; then
  cp -a -u /opt/backend_public/. public/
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

# Очистка кэша приложения для предотвращения проблем с маршрутизацией
su-exec app:app php artisan optimize:clear || true

# Туннельный режим SMTP: перенаправляем smtp.mail.ru на локальный socat-прокси
if [ "${SMTP_TUNNEL_ENABLED:-false}" = "true" ]; then
  # SSH-ключ для туннеля
  if [ -f /etc/smtp-tunnel/svd_tunnel ]; then
    mkdir -p /root/.ssh
    cp /etc/smtp-tunnel/svd_tunnel /root/.ssh/svd_tunnel
    chmod 600 /root/.ssh/svd_tunnel
  fi
  # Перенаправляем smtp.mail.ru → 127.0.0.1 (socat слушает на 127.0.0.1:465)
  if ! grep -q 'smtp.mail.ru' /etc/hosts; then
    echo '127.0.0.1 smtp.mail.ru' >> /etc/hosts
  fi
fi

# Запускаем переданную команду
exec "$@"
