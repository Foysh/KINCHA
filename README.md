# KINCHA — универсальный AI-ассистент

## Описание

KINCHA — веб-приложение с AI-ассистентом на базе GigaChat через Cloud.ru Foundation Models API. Агент использует архитектуру ReAct: анализирует запрос, при необходимости вызывает инструменты и формирует ответ.

Реализовано 10 инструментов:
- **countries.dev** — информация о странах, регионах, городах и географических объектах;
- **NASA** — фотография дня (APOD), околоземные астероиды (NeoWs) и природные события (EONET);
- **Валюты** — справочные курсы, история изменений и поиск валют.

## Технологии

- Frontend: React, Vite, JavaScript;
- Backend: Python, FastAPI;
- AI: GigaChat через Cloud.ru API;
- Агент: LangChain, LangGraph, ReAct;
- Визуализация: A2UI, Recharts.

## Требования

- Python 3.11 или новее;
- [uv](https://docs.astral.sh/uv/);
- Node.js 22 и npm.

## Настройка

В корневой папке проекта создай `.env` на основе `.env.example`:

```powershell
Copy-Item .env.example .env
```

Открой `.env` и укажи свой ключ Cloud.ru в `OPENAI_API_KEY`:

```dotenv
OPENAI_API_KEY=твой_api_ключ
```

**Для запуска AI-ассистента достаточно заполнить `OPENAI_API_KEY`.** Адрес API и модель уже указаны в `.env.example`.

### NASA API Key (необязательно)

Собственный ключ NASA нужен только для увеличения квоты запросов к NeoWs. Без него приложение использует `DEMO_KEY` с ограниченной квотой. APOD и EONET в текущей реализации не требуют NASA API key.

Чтобы получить ключ:
1. Открой [NASA Open APIs](https://api.nasa.gov/).
2. Заполни форму в разделе **Generate API Key**.
3. Добавь выданный ключ в `.env`:

```dotenv
NASA_API_KEY=твой_nasa_api_key
```

## Запуск

Открой первый терминал в корневой папке проекта и запусти Backend:

```powershell
uv sync
uv run uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

Проверка Backend: http://127.0.0.1:8000/api/health

Открой второй терминал и запусти Frontend:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Открой http://127.0.0.1:5173.

## Структура проекта

```text
KINCHA/
├── backend/                 # FastAPI, ReAct-агент и инструменты
├── data/                    # Справочник валют
├── frontend/                # React-приложение
├── .github/workflows/       # GitHub Actions для GitHub Pages
├── .env.example             # Шаблон переменных окружения
├── pyproject.toml           # Python-зависимости
└── uv.lock                  # Зафиксированные версии Python-зависимостей
```

## Публикация Frontend на GitHub Pages

GitHub Pages размещает только Frontend. Backend должен быть предварительно развёрнут отдельно на хостинге с поддержкой Python и FastAPI.

1. В настройках репозитория открой **Settings → Secrets and variables → Actions → Variables**.
2. Создай переменную `VITE_API_URL` со значением публичного HTTPS-адреса Backend, например `https://your-backend.example.com`.
3. На Backend установи `OPENAI_API_KEY` как переменную окружения хостинга. При необходимости также добавь `NASA_API_KEY`.
4. В `CORS_ORIGINS` на Backend укажи origin опубликованного сайта GitHub Pages, например `https://<username>.github.io` или `https://<username>.github.io/<repository>` — в зависимости от типа Pages URL.
5. В GitHub открой **Settings → Pages** и выбери **GitHub Actions** в качестве источника публикации.
6. Отправь изменения в ветку `main` или запусти workflow вручную через **Actions → Deploy KINCHA frontend to GitHub Pages → Run workflow**.

Workflow собирает Frontend и публикует каталог `frontend/dist`. Если `VITE_API_URL` не задан, сборка завершится с понятной ошибкой вместо публикации сайта, который обращается к localhost.

## Документация

- [Cloud.ru Foundation Models API](https://cloud.ru/docs/foundation-models/ug/topics/api-ref)
- [NASA Open APIs](https://api.nasa.gov/)
- [NASA EONET v3](https://eonet.gsfc.nasa.gov/docs/v3)
- [countries.dev](https://countries.dev/docs)
- [LangGraph](https://langchain-ai.github.io/langgraph/)
- [A2UI](https://github.com/a2ui-project/a2ui)
- [Frankfurter](https://frankfurter.dev/)
