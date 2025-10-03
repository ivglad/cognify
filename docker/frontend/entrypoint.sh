#!/usr/bin/env sh
set -e

umask 0002

# Обеспечиваем наличие критичных директорий
mkdir -p node_modules

# Запускаем переданную команду
exec "$@"
