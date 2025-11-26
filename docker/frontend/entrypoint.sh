#!/usr/bin/env sh
set -e

# Устанавливаем umask 0002 для корректных прав на создаваемые файлы (rw-rw-r--)
umask 0002

# Значения по умолчанию для UID/GID (1000 - стандарт для первого пользователя в Linux)
PUID=${PUID:-1000}
PGID=${PGID:-1000}

# Создаем node_modules, если папка отсутствует, чтобы корректно назначить права
mkdir -p node_modules

# Проверяем, запущен ли скрипт от root (ID 0)
if [ "$(id -u)" = "0" ]; then
    # --- Синхронизация UID/GID пользователя node с хостом ---
    # Используем флаг -o (non-unique), чтобы избежать ошибок при конфликте ID
    
    # Получаем текущий UID пользователя node
    CURRENT_UID=$(id -u node)
    
    # Если PUID отличается от текущего, обновляем UID пользователя node
    if [ "$PUID" != "$CURRENT_UID" ]; then
        # echo "Updating node user ID to $PUID..."
        usermod -o -u "$PUID" node
    fi

    # Аналогично проверяем и обновляем GID группы node
    CURRENT_GID=$(id -g node)
    if [ "$PGID" != "$CURRENT_GID" ]; then
        # echo "Updating node group ID to $PGID..."
        groupmod -o -g "$PGID" node
    fi
    
    # --- Исправление прав доступа ---
    
    # 1. Домашняя директория (/home/node)
    # Важно: при смене UID пользователь теряет доступ к своему home, если не сменить владельца.
    # echo "Fixing permissions for /home/node..."
    chown -R "$PUID:$PGID" /home/node

    # 2. Директория проекта и node_modules
    # Проверяем владельца директории node_modules для оптимизации (чтобы не запускать chown каждый раз)
    OWNER=$(stat -c '%u' node_modules)
    
    if [ "$OWNER" != "$PUID" ]; then
        echo "Fixing permissions for node_modules (owner: $OWNER -> $PUID)..."
        chown -R "$PUID:$PGID" node_modules
    fi
    
    # Переключаемся на пользователя node и выполняем команду
    # Используем exec для замещения текущего процесса (PID 1)
    exec su-exec node "$@"
else
    # Если контейнер уже запущен не от root, просто выполняем команду
    exec "$@"
fi
