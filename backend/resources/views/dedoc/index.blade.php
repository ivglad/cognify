<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>Тестирование Dedoc API</title>
    
    <!-- Bootstrap CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- Bootstrap Icons -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css" rel="stylesheet">
    <!-- Highlight.js для подсветки JSON -->
    <link href="https://cdn.jsdelivr.net/npm/highlight.js@11.8.0/styles/github.min.css" rel="stylesheet">
    
    <style>
        .drag-over {
            border-color: #007bff !important;
            background-color: #f8f9fa !important;
        }
        .file-preview {
            max-height: 200px;
            overflow-y: auto;
        }
        .result-json {
            font-family: 'Courier New', monospace;
            font-size: 0.875rem;
        }
        .loading-spinner {
            display: none;
        }
        .loading-spinner.show {
            display: inline-block;
        }
        .sidebar {
            min-height: calc(100vh - 76px);
            background-color: #f8f9fa;
        }
        .main-content {
            min-height: calc(100vh - 76px);
        }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="#">
                <i class="bi bi-file-earmark-text"></i> Dedoc Tester
            </a>
            <div class="navbar-nav ms-auto">
                <span class="navbar-text me-3" id="dedoc-info">
                    <i class="bi bi-info-circle"></i> Загрузка...
                </span>
            </div>
        </div>
    </nav>

    <div class="container-fluid">
        <div class="row">
            <!-- Боковая панель с настройками -->
            <div class="col-md-4 sidebar p-4">
                <h5 class="mb-4">
                    <i class="bi bi-gear"></i> Настройки обработки
                </h5>
                
                <form id="uploadForm">
                    @csrf
                    
                    <!-- Имя документа -->
                    <div class="mb-3">
                        <label for="documentName" class="form-label fw-bold">Имя документа</label>
                        <input type="text" class="form-control" id="documentName" name="document_name" 
                               placeholder="Введите имя документа" required>
                    </div>

                    <!-- Режим обработки -->
                    <div class="mb-3">
                        <label class="form-label fw-bold">Режим обработки</label>
                        <div class="form-check">
                            <input class="form-check-input" type="radio" name="processing_mode" id="syncMode" value="sync" checked>
                            <label class="form-check-label" for="syncMode">
                                Синхронная (ждать результат)
                            </label>
                        </div>
                        <div class="form-check">
                            <input class="form-check-input" type="radio" name="processing_mode" id="asyncMode" value="async">
                            <label class="form-check-label" for="asyncMode">
                                Асинхронная (в очереди)
                            </label>
                        </div>
                    </div>

                    <!-- Загрузка файла -->
                    <div class="mb-4">
                        <label class="form-label fw-bold">Файл для обработки</label>
                        <div class="border border-2 border-dashed rounded p-4 text-center" id="dropZone">
                            <i class="bi bi-cloud-upload fs-1 text-muted mb-3"></i>
                            <p class="mb-2">Перетащите файл сюда или нажмите для выбора</p>
                            <input type="file" class="d-none" id="fileInput" name="file" 
                                   accept=".pdf,.doc,.docx,.txt,.rtf,.odt,.xlsx,.xls,.pptx,.ppt">
                            <button type="button" class="btn btn-outline-primary btn-sm" onclick="document.getElementById('fileInput').click()">
                                Выбрать файл
                            </button>
                        </div>
                        <div id="filePreview" class="mt-2 file-preview d-none">
                            <div class="alert alert-info">
                                <strong>Выбран файл:</strong> <span id="fileName"></span>
                                (<span id="fileSize"></span>)
                            </div>
                        </div>
                    </div>

                    <!-- Параметры обработки -->
                    <div class="mb-3">
                        <label for="returnFormat" class="form-label">Формат вывода</label>
                        <select class="form-select" id="returnFormat" name="return_format">
                            <option value="json">JSON</option>
                            <option value="html">HTML</option>
                            <option value="plain_text">Простой текст</option>
                            <option value="tree">Дерево</option>
                            <option value="ujson">UJSON</option>
                            <option value="collapsed_tree">Свернутое дерево</option>
                            <option value="pretty_json">Форматированный JSON</option>
                        </select>
                    </div>

                    <div class="mb-3">
                        <label for="structureType" class="form-label">Тип структуры</label>
                        <input type="text" class="form-control" id="structureType" name="structure_type" 
                               placeholder="Например: linear">
                    </div>

                    <div class="mb-3">
                        <label for="language" class="form-label">Язык</label>
                        <input type="text" class="form-control" id="language" name="language" 
                               placeholder="Например: ru, en">
                    </div>

                    <div class="mb-3">
                        <label for="pages" class="form-label">Страницы</label>
                        <input type="text" class="form-control" id="pages" name="pages" 
                               placeholder="Например: 1:3,5 или :10">
                    </div>

                    <!-- Опции анализа -->
                    <div class="mb-3">
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="needHeaderFooter" name="need_header_footer_analysis">
                            <label class="form-check-label" for="needHeaderFooter">
                                Анализ колонтитулов
                            </label>
                        </div>
                    </div>

                    <div class="mb-3">
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="needPdfTable" name="need_pdf_table_analysis">
                            <label class="form-check-label" for="needPdfTable">
                                Анализ таблиц PDF
                            </label>
                        </div>
                    </div>

                    <div class="mb-3">
                        <div class="form-check">
                            <input class="form-check-input" type="checkbox" id="needBinarization" name="need_binarization">
                            <label class="form-check-label" for="needBinarization">
                                Бинаризация
                            </label>
                        </div>
                    </div>

                    <!-- Кнопки -->
                    <div class="d-grid gap-2">
                        <button type="submit" class="btn btn-primary" id="processBtn">
                            <span class="spinner-border spinner-border-sm loading-spinner" role="status"></span>
                            Обработать документ
                        </button>
                        <button type="button" class="btn btn-outline-secondary" onclick="clearAll()">
                            Очистить все
                        </button>
                    </div>
                </form>
            </div>

            <!-- Основная область с результатами -->
            <div class="col-md-8 main-content p-4">
                <h5 class="mb-4">
                    <i class="bi bi-file-earmark-check"></i> Результаты обработки
                </h5>

                <!-- Сообщения -->
                <div id="messages"></div>

                <!-- Список документов в очереди -->
                <div id="queuedDocuments" class="d-none">
                    <div class="card mb-4">
                        <div class="card-header d-flex justify-content-between align-items-center">
                            <h6 class="mb-0">
                                <i class="bi bi-clock-history"></i> Документы в обработке
                            </h6>
                            <button type="button" class="btn btn-outline-primary btn-sm" onclick="refreshQueue()">
                                <i class="bi bi-arrow-clockwise"></i> Обновить
                            </button>
                        </div>
                        <div class="card-body">
                            <div id="documentsList"></div>
                        </div>
                    </div>
                </div>

                <!-- Результаты -->
                <div id="results" class="d-none">
                    <!-- Информация о документе -->
                    <div class="card mb-4">
                        <div class="card-header">
                            <h6 class="mb-0">
                                <i class="bi bi-info-circle"></i> Время обработки: <span id="processTime"></span>
                            </h6>
                        </div>
                    </div>

                    <!-- Результаты парсинга -->
                    <div class="card">
                        <div class="card-header d-flex justify-content-between align-items-center">
                            <h6 class="mb-0">
                                <i class="bi bi-code-square"></i> Результаты парсинга
                            </h6>
                            <div class="btn-group btn-group-sm">
                                <button type="button" class="btn btn-outline-secondary" onclick="formatJson()">
                                    <i class="bi bi-braces"></i> Форматировать
                                </button>
                                <button type="button" class="btn btn-outline-secondary" onclick="copyToClipboard()">
                                    <i class="bi bi-clipboard"></i> Копировать
                                </button>
                                <button type="button" class="btn btn-outline-secondary" onclick="downloadJson()">
                                    <i class="bi bi-download"></i> Скачать
                                </button>
                            </div>
                        </div>
                        <div class="card-body p-0">
                            <pre id="parsedResult" class="result-json p-3 mb-0"></pre>
                        </div>
                    </div>
                </div>

                <!-- Пустое состояние -->
                <div id="emptyState" class="text-center text-muted">
                    <i class="bi bi-file-earmark-x fs-1 mb-3"></i>
                    <p>Загрузите файл и нажмите "Обработать документ" для просмотра результатов</p>
                </div>
            </div>
        </div>
    </div>

    <!-- Bootstrap JS -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <!-- Highlight.js -->
    <script src="https://cdn.jsdelivr.net/npm/highlight.js@11.8.0/lib/highlight.min.js"></script>
    
    <script>
        // CSRF токен для AJAX запросов
        const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
        
        // Элементы DOM
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        const filePreview = document.getElementById('filePreview');
        const fileName = document.getElementById('fileName');
        const fileSize = document.getElementById('fileSize');
        const uploadForm = document.getElementById('uploadForm');
        const processBtn = document.getElementById('processBtn');
        const loadingSpinner = processBtn.querySelector('.loading-spinner');
        const messages = document.getElementById('messages');
        const results = document.getElementById('results');
        const emptyState = document.getElementById('emptyState');
        const parsedResult = document.getElementById('parsedResult');
        
        // Инициализация при загрузке страницы
        document.addEventListener('DOMContentLoaded', function() {
            loadDedocInfo();
            setupDragAndDrop();
            setupFormSubmission();
        });
        
        // Загрузка информации о Dedoc
        function loadDedocInfo() {
            fetch('/api/dedoc/version', {
                headers: {
                    'X-CSRF-TOKEN': csrfToken,
                    'Accept': 'application/json'
                }
            })
            .then(response => response.json())
            .then(data => {
                const infoElement = document.getElementById('dedoc-info');
                if (data.version) {
                    infoElement.innerHTML = `<i class="bi bi-info-circle"></i> Dedoc ${data.version} (${data.dedoc_url})`;
                } else {
                    infoElement.innerHTML = `<i class="bi bi-exclamation-triangle text-warning"></i> Dedoc недоступен`;
                }
            })
            .catch(error => {
                console.error('Ошибка загрузки информации о Dedoc:', error);
                document.getElementById('dedoc-info').innerHTML = 
                    `<i class="bi bi-exclamation-triangle text-danger"></i> Ошибка подключения`;
            });
        }
        
        // Настройка drag & drop
        function setupDragAndDrop() {
            ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                dropZone.addEventListener(eventName, preventDefaults, false);
            });
            
            ['dragenter', 'dragover'].forEach(eventName => {
                dropZone.addEventListener(eventName, highlight, false);
            });
            
            ['dragleave', 'drop'].forEach(eventName => {
                dropZone.addEventListener(eventName, unhighlight, false);
            });
            
            dropZone.addEventListener('drop', handleDrop, false);
            fileInput.addEventListener('change', handleFileSelect, false);
        }
        
        function preventDefaults(e) {
            e.preventDefault();
            e.stopPropagation();
        }
        
        function highlight() {
            dropZone.classList.add('drag-over');
        }
        
        function unhighlight() {
            dropZone.classList.remove('drag-over');
        }
        
        function handleDrop(e) {
            const dt = e.dataTransfer;
            const files = dt.files;
            
            if (files.length > 0) {
                handleFile(files[0]);
            }
        }
        
        function handleFileSelect(e) {
            const files = e.target.files;
            
            if (files.length > 0) {
                handleFile(files[0]);
            }
        }
        
        function handleFile(file) {
            // Проверка типа файла
            const allowedTypes = ['application/pdf', 'application/msword', 
                                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                                'text/plain', 'application/rtf', 'application/vnd.oasis.opendocument.text',
                                'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                                'application/vnd.ms-powerpoint', 'application/vnd.openxmlformats-officedocument.presentationml.presentation'];
            
            const fileExtension = file.name.toLowerCase().split('.').pop();
            const allowedExtensions = ['pdf', 'doc', 'docx', 'txt', 'rtf', 'odt', 'xlsx', 'xls', 'pptx', 'ppt'];
            
            if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(fileExtension)) {
                showMessage('Неподдерживаемый тип файла. Разрешены: PDF, DOC, DOCX, TXT, RTF, ODT, XLSX, XLS, PPTX, PPT', 'danger');
                return;
            }
            
            // Проверка размера (50MB)
            if (file.size > 50 * 1024 * 1024) {
                showMessage('Файл слишком большой. Максимальный размер: 50MB', 'danger');
                return;
            }
            
            // Автозаполнение имени документа
            if (!document.getElementById('documentName').value) {
                const nameWithoutExt = file.name.replace(/\.[^/.]+$/, "");
                document.getElementById('documentName').value = nameWithoutExt;
            }
            
            // Обновляем превью
            fileInput.files = createFileList(file);
            updateFilePreview(file);
        }
        
        function createFileList(file) {
            const dt = new DataTransfer();
            dt.items.add(file);
            return dt.files;
        }
        
        function updateFilePreview(file) {
            fileName.textContent = file.name;
            fileSize.textContent = formatFileSize(file.size);
            filePreview.classList.remove('d-none');
        }
        
        function formatFileSize(bytes) {
            if (bytes === 0) return '0 Bytes';
            const k = 1024;
            const sizes = ['Bytes', 'KB', 'MB', 'GB'];
            const i = Math.floor(Math.log(bytes) / Math.log(k));
            return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
        }
        
        // Настройка отправки формы
        function setupFormSubmission() {
            uploadForm.addEventListener('submit', function(e) {
                e.preventDefault();
                
                if (!fileInput.files[0]) {
                    showMessage('Выберите файл для обработки', 'warning');
                    return;
                }
                
                if (!document.getElementById('documentName').value.trim()) {
                    showMessage('Введите имя документа', 'warning');
                    return;
                }
                
                const isAsync = document.getElementById('asyncMode').checked;
                if (isAsync) {
                    processDocumentAsync();
                } else {
                    processDocument();
                }
            });
        }
        
        // Обработка документа
        function processDocument() {
            const formData = new FormData(uploadForm);
            
            // Показываем загрузку
            setLoading(true);
            clearMessages();
            
            const startTime = Date.now();
            
            fetch('/api/dedoc/parse', {
                method: 'POST',
                headers: {
                    'X-CSRF-TOKEN': csrfToken,
                    'Accept': 'application/json'
                },
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                const processTime = Date.now() - startTime;
                
                if (data.success) {
                    showResults(data, processTime);
                    showMessage('Документ успешно обработан!', 'success');
                } else {
                    showMessage(data.message || 'Произошла ошибка при обработке документа', 'danger');
                    if (data.errors) {
                        Object.values(data.errors).forEach(error => {
                            showMessage(error.join(', '), 'warning');
                        });
                    }
                }
            })
            .catch(error => {
                console.error('Ошибка:', error);
                showMessage('Произошла ошибка при отправке запроса', 'danger');
            })
            .finally(() => {
                setLoading(false);
            });
        }
        
        function setLoading(loading) {
            processBtn.disabled = loading;
            if (loading) {
                loadingSpinner.classList.add('show');
                processBtn.innerHTML = '<span class="spinner-border spinner-border-sm loading-spinner show" role="status"></span> Обработка...';
            } else {
                loadingSpinner.classList.remove('show');
                processBtn.innerHTML = '<span class="spinner-border spinner-border-sm loading-spinner" role="status"></span> Обработать документ';
            }
        }
        
        function showResults(data, processTime) {
            // Заполняем информацию о документе
            document.getElementById('processTime').textContent = `${processTime}ms`;
            
            // Показываем результаты парсинга
            let displayResult;
            if (typeof data.parsed_result === 'string') {
                // Для HTML, plain_text и других текстовых форматов
                displayResult = data.parsed_result;
                parsedResult.style.whiteSpace = 'pre-wrap';
            } else {
                // Для JSON формата
                displayResult = JSON.stringify(data.parsed_result, null, 2);
                parsedResult.style.whiteSpace = 'pre';
            }
            parsedResult.textContent = displayResult;
            if (typeof hljs !== 'undefined' && typeof data.parsed_result !== 'string') {
                hljs.highlightElement(parsedResult);
            }
            
            // Переключаем видимость
            emptyState.classList.add('d-none');
            results.classList.remove('d-none');
            
            // Прокручиваем к результатам
            results.scrollIntoView({ behavior: 'smooth' });
        }
        
        function showMessage(text, type = 'info') {
            const alert = document.createElement('div');
            alert.className = `alert alert-${type} alert-dismissible fade show`;
            alert.innerHTML = `
                ${text}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            `;
            messages.appendChild(alert);
        }
        
        function clearMessages() {
            messages.innerHTML = '';
        }
        
        function formatJson() {
            try {
                const json = JSON.parse(parsedResult.textContent);
                parsedResult.textContent = JSON.stringify(json, null, 2);
                if (typeof hljs !== 'undefined') {
                    hljs.highlightElement(parsedResult);
                }
            } catch (e) {
                showMessage('Невозможно форматировать JSON', 'warning');
            }
        }
        
        function copyToClipboard() {
            navigator.clipboard.writeText(parsedResult.textContent)
                .then(() => showMessage('Результат скопирован в буфер обмена', 'success'))
                .catch(() => showMessage('Не удалось скопировать в буфер обмена', 'warning'));
        }
        
        function downloadJson() {
            const blob = new Blob([parsedResult.textContent], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'dedoc_result.json';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }
        
        // Асинхронная обработка документа
        function processDocumentAsync() {
            const formData = new FormData(uploadForm);
            
            // Показываем загрузку
            setLoading(true);
            clearMessages();
            
            fetch('/api/dedoc/parse-async', {
                method: 'POST',
                headers: {
                    'X-CSRF-TOKEN': csrfToken,
                    'Accept': 'application/json'
                },
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showMessage(data.message, 'success');
                    showQueuedDocuments();
                    startStatusPolling(data.document_id);
                } else {
                    showMessage(data.message || 'Произошла ошибка при добавлении документа в очередь', 'danger');
                }
            })
            .catch(error => {
                console.error('Ошибка:', error);
                showMessage('Произошла ошибка при отправке запроса', 'danger');
            })
            .finally(() => {
                setLoading(false);
            });
        }
        
        // Показать секцию с документами в очереди
        function showQueuedDocuments() {
            document.getElementById('queuedDocuments').classList.remove('d-none');
            document.getElementById('emptyState').classList.add('d-none');
            refreshQueue();
        }
        
        // Обновить список документов в очереди
        function refreshQueue() {
            // Здесь можно добавить запрос для получения списка всех документов пользователя
            // Пока что просто показываем сообщение
            const documentsList = document.getElementById('documentsList');
            documentsList.innerHTML = '<p class="text-muted">Обновите страницу для просмотра всех документов</p>';
        }
        
        // Опрос статуса документа
        function startStatusPolling(documentId) {
            const pollInterval = setInterval(() => {
                fetch(`/api/dedoc/status/${documentId}`, {
                    headers: {
                        'X-CSRF-TOKEN': csrfToken,
                        'Accept': 'application/json'
                    }
                })
                .then(response => response.json())
                .then(data => {
                    updateDocumentStatus(documentId, data);
                    
                    if (data.is_completed || data.has_error) {
                        clearInterval(pollInterval);
                        
                        if (data.is_completed) {
                            showMessage(`Документ "${data.document_id}" успешно обработан!`, 'success');
                            showAsyncResults(data);
                        } else if (data.has_error) {
                            showMessage(`Ошибка обработки документа "${data.document_id}": ${data.error_message}`, 'danger');
                        }
                    }
                })
                .catch(error => {
                    console.error('Ошибка проверки статуса:', error);
                    clearInterval(pollInterval);
                });
            }, 2000); // Проверяем каждые 2 секунды
        }
        
        // Обновить статус документа в интерфейсе
        function updateDocumentStatus(documentId, data) {
            const statusElement = document.getElementById(`status-${documentId}`);
            if (statusElement) {
                let statusText = '';
                let statusClass = '';
                
                switch (data.status) {
                    case 'pending':
                        statusText = 'В очереди';
                        statusClass = 'text-warning';
                        break;
                    case 'processing':
                        statusText = 'Обрабатывается...';
                        statusClass = 'text-info';
                        break;
                    case 'completed':
                        statusText = 'Завершено';
                        statusClass = 'text-success';
                        break;
                    case 'failed':
                        statusText = 'Ошибка';
                        statusClass = 'text-danger';
                        break;
                }
                
                statusElement.innerHTML = `<span class="${statusClass}">${statusText}</span>`;
            }
        }
        
        // Показать результаты асинхронной обработки
        function showAsyncResults(data) {
            if (data.parsed_content) {
                // Показываем результаты парсинга
                let displayResult;
                if (typeof data.parsed_content === 'string') {
                    displayResult = data.parsed_content;
                    parsedResult.style.whiteSpace = 'pre-wrap';
                } else {
                    displayResult = JSON.stringify(data.parsed_content, null, 2);
                    parsedResult.style.whiteSpace = 'pre';
                }
                parsedResult.textContent = displayResult;
                if (typeof hljs !== 'undefined' && typeof data.parsed_content !== 'string') {
                    hljs.highlightElement(parsedResult);
                }
                
                // Показываем время обработки
                if (data.processed_at) {
                    document.getElementById('processTime').textContent = new Date(data.processed_at).toLocaleString();
                }
                
                // Переключаем видимость
                document.getElementById('emptyState').classList.add('d-none');
                document.getElementById('results').classList.remove('d-none');
                
                // Прокручиваем к результатам
                document.getElementById('results').scrollIntoView({ behavior: 'smooth' });
            }
        }
        
        function clearAll() {
            uploadForm.reset();
            filePreview.classList.add('d-none');
            results.classList.add('d-none');
            document.getElementById('queuedDocuments').classList.add('d-none');
            emptyState.classList.remove('d-none');
            clearMessages();
            fileInput.value = '';
            document.getElementById('documentName').value = '';
        }
    </script>
</body>
</html>
