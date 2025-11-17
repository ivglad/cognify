
<div align="center">
    <a href="https://analyticum.pro/">
        <img src="backend/public/images/logo-light.svg" width="320" alt="docwise logo">
    </a>
</div>

## О проекте
<div>
<p>
<b>Docwise — корпоративный AI.</b> 
👉 <a href="https://psv4.userapi.com/s/v1/d2/Y6jA4_yCKRNKHvmkqUthndG7bZb4PCvaMWzKap6Z1-SJigoPl0SKy2NvBsHNvr8j2QqMvuL-c9j7pyKFV5bw3saZ0gjR60WXOuFokFTJ2Qdlt9wcpft4rOR62-E8MD1Gl0DhZcs/Docwise.pdf">
    <b>Референс</b>
</a>
</p>
    
<p>
    Интеллектуальная платформа для управления документами и знаниями, которая превращает всю информацию компании из разных загруженных файлов — в один удобный чат с умным поиском и контролем доступа.
</p>


</div>

- [Accelerated Container Application Development.](https://www.docker.com/)
- [Python is a programming language.](https://www.python.org/)
- [The leading open source vector database and similarity search.](https://qdrant.tech/)
- [Dedoc the system for document structure extraction.](https://dedoc.readthedocs.io/en/latest/)
- [Fast, flexible and pragmatic, PHP powers everything. 8.2+](https://www.php.net/)
- [Laravel is a web application framework.](https://laravel.com/docs/12.x)
- [Filament is a Server-Driven UI (SDUI) framework for Laravel.](https://filamentphp.com/docs/4.x/)
- [Spatie is user permissions and roles in a database.](https://spatie.be/docs/laravel-permission/v6/)
- [Docling simplifies document processing, parsing diverse formats.](https://docling-project.github.io/docling/)
- [FastAPI framework, high performance, easy to learn, fast to code, ready for production.](https://fastapi.tiangolo.com/)
- [An extremely fast Python package and project manager, written in Rust..](https://docs.astral.sh/uv/guides/install-python/)

## Демо
👉 [Попробовать демо-версию. (v0.x)](https://docwise.analyticumplus.ru/)

## Установка и запуск

<details >
<summary><b>Linux/WSL</b></summary>

```bash
git clone https://github.com/void-environment/docwise.git --branch=1.x
```

```bash
cd backend
```

```bash
php artisan composer install
```

```bash
npm install && npm run build
```

```bash
cp .env.example .env
```

```bash
php artisan key:generate
```

```bash
composer run dev
```

```bash
php artisan serve
```

### Для разработки потребуется SQLite PHP extension, например: 

```bash
sudo apt-get install php-sqlite3
```

### Dedoc

```bash
cd services/rag/dedoc
```

```bash
docker compose up --build
```

### После установки будут доступны:
- http://127.0.0.1:8000/dedoc - тестирование парсера
- http://127.0.0.1:8000/admin - админ панель filament

</details>

<details >
<summary><b>Работа с форком docling</b></summary>

## Работа с форком `libs/docling/`

- **[добавить_remote]** Подключите удалённый репозиторий форка (делается один раз на локальной машине):
```bash
git remote add docling https://github.com/ivglad/docling.git
```

- **[обновить_форк]** Подтяните свежие изменения из форка и объедините их с рабочим деревом проекта:
```bash
git fetch docling
git subtree pull --prefix=libs/docling docling main --squash -m "chore(docling): pull updates from fork"
```

- **[отправить_изменения]** Чтобы передать свои правки обратно в форк:
```bash
git subtree push --prefix=libs/docling docling main
```
</details>

<details >
<summary><b>Docker</b></summary>

```bash
make init
```

### Dedoc

```bash
cd services/rag/dedoc
```

```bash
docker compose up --build
```
</details>

## Ресурсы

- [EmbeddingGemma is a 300M parameter, state-of-the-art for its size, open embedding model from Google](https://huggingface.co/google/embeddinggemma-300m/)
- [OpenAI’s open-weight models designed for powerful reasoning (20b)](https://ollama.com/library/gpt-oss)