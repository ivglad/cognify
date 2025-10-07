# Используем образ Docling Serve; значение задаётся через build-аргумент.
ARG DOCLING_IMAGE=ghcr.io/docling-project/docling-serve-cpu:latest
FROM ${DOCLING_IMAGE}

# Переключаемся на root для установки пакетов
USER 0

# Устанавливаем Tesseract и языковые модели eng и rus (CentOS Stream 9)
RUN dnf -y install epel-release \
 && dnf -y install \
      tesseract \
      tesseract-langpack-eng \
      tesseract-langpack-rus \
 && dnf clean all

# Фиксируем путь к языковым моделям Tesseract для CentOS
ENV TESSDATA_PREFIX=/usr/share/tesseract/tessdata
