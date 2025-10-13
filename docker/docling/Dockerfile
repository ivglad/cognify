# Используем образ Docling Serve; значение задаётся через build-аргумент.
ARG DOCLING_IMAGE=ghcr.io/docling-project/docling-serve-cpu:latest
FROM ${DOCLING_IMAGE}

# Фиксируем каталог для артефактов Docling внутри образа
ENV DOCLING_HOME=/opt/docling \
    HOME=/opt/docling \
    DOCLING_SERVE_ARTIFACTS_PATH=/opt/docling/.cache/docling/models \
    DOCLING_ARTIFACTS_PATH=/opt/docling/.cache/docling/models \
    HF_HOME=/opt/docling/.cache/huggingface \
    TORCH_HOME=/opt/docling/.cache/torch \
    DOCLING_SERVE_LOAD_MODELS_AT_BOOT=true

# Переключаемся на root для установки пакетов и скачивания моделей
USER 0

# Предзагружаем артефакты Docling для офлайн-работы
RUN mkdir -p "$DOCLING_HOME" \
 && docling-tools models download

# Устанавливаем Tesseract и языковые модели eng и rus (CentOS Stream 9)
RUN dnf -y install epel-release \
 && dnf -y install \
      tesseract \
      tesseract-langpack-eng \
      tesseract-langpack-rus \
 && dnf clean all

# Фиксируем путь к языковым моделям Tesseract для CentOS
ENV TESSDATA_PREFIX=/usr/share/tesseract/tessdata
