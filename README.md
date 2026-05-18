# CV Job Matcher Bot

Telegram-бот для пошуку роботи з AI: парсинг вакансій, match % із CV, покращення резюме під вакансію та аналітика ринку.

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-26A5E4?style=flat-square)](https://docs.aiogram.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)

---

## Можливості

| Модуль | Що робить |
|--------|-----------|
| **Job Scanner** | Парсинг Djinni, DOU, Work.ua, HH.ua та ін. |
| **Match Engine** | % збігу CV ↔ вакансія (Gemini + кеш Redis) |
| **CV Improver** | Rewrite CV, cover letter, ATS score, PDF/MD |
| **Analytics** | `/stats`, `/skills`, щотижневий дайджест |

- Повні **налаштування в боті** (профіль, фільтри, сповіщення, improver)
- **Celery** — фоновий парсинг і дайджест
- **Docker Compose** — Postgres, Redis, bot, worker, API

---

## Скріншоти

### 1. `/start` — головне меню

![Старт бота](docs/screenshots/01-start.png)

### 2. `/upload` — завантаження CV

![Завантаження CV](docs/screenshots/02-upload.png)

### 3. `/settings` — налаштування

![Налаштування](docs/screenshots/03-settings.png)

### 4. `/scan` — парсинг і match

![Сканування вакансій](docs/screenshots/04-scan.png)

### 5. Match-алерт

![Алерт про збіг](docs/screenshots/05-alert.png)

### 6. `/improve` — CV під вакансію

![Покращення CV](docs/screenshots/06-improve.png)

### 7. `/stats` — аналітика

![Статистика](docs/screenshots/07-stats.png)

> Оригінали також у папці [`photo/`](photo/) (`1.png` … `7.png`).

---

## Стек

```
Telegram → aiogram 3 → FastAPI
    → PostgreSQL · Redis
    → Celery (scrape / match / digest)
    → Google Gemini API (free tier)
    → pdfplumber · weasyprint (optional)
```

---

## Швидкий старт

### 1. Клонування та середовище

```bash
git clone https://github.com/YOUR_USERNAME/cv-job-matcher-bot.git
cd cv-job-matcher-bot

python -m venv .venv
# Windows
.\.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -e ".[dev]"
```

### 2. Конфігурація

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # Linux / macOS
```

Заповни в `.env`:

| Змінна | Опис |
|--------|------|
| `BOT_TOKEN` | Токен від [@BotFather](https://t.me/BotFather) |
| `GEMINI_API_KEY` | Ключ з [Google AI Studio](https://aistudio.google.com/apikey) |
| `DATABASE_URL` | PostgreSQL (див. docker-compose) |
| `REDIS_URL` | Redis |

### 3. Інфраструктура

```bash
docker compose up -d postgres redis
alembic upgrade head
```

### 4. Запуск бота

```bash
python -m bot.main
```

Опційно — API, worker, beat:

```bash
docker compose up -d
```

---

## Команди бота

| Команда | Опис |
|---------|------|
| `/start` | Вітання та інструкція |
| `/upload` | Завантажити CV (PDF / TXT / MD) |
| `/settings` | Налаштування |
| `/scan` | Парсинг + match + алерти |
| `/history` | Усі вакансії в базі |
| `/matches` | Топ за match % |
| `/saved` | Збережені вакансії |
| `/improve [URL]` | CV під вакансію |
| `/cover [URL]` | Cover letter |
| `/ats [URL]` | ATS score |
| `/review` | AI-огляд CV |
| `/versions` | Збережені версії CV |
| `/stats` | Статистика |
| `/skills` | Скіли ринку |
| `/pause` / `/resume` | Алерти вкл/викл |
| `/clear` | Видалити свої дані |

---

## Структура проєкту

```
cv-job-matcher-bot/
├── bot/              # Telegram handlers, FSM, keyboards
├── api/              # FastAPI (health, webhook, jobs)
├── services/         # match, scraper, cv_improver, analytics
├── parsers/          # Djinni, DOU, Work.ua, HH.ua
├── tasks/            # Celery workers
├── db/               # SQLAlchemy models + Alembic
├── tests/
├── docs/screenshots/ # Скріни для README (копії з photo/)
├── photo/            # Оригінальні скріни 1–7
└── docker-compose.yml
```

---

## Розробка

```bash
# Тести
pytest tests/ -q

# Лінтер
ruff check bot api db core parsers services tasks tests
```

CI: GitHub Actions (`.github/workflows/ci.yml`).

---

## Документація

Детальна специфікація: [`CV_Job_Matcher_Bot_v2.md`](CV_Job_Matcher_Bot_v2.md)

---

## Ліцензія

MIT — див. [LICENSE](LICENSE).

---

<p align="center">
  <sub>Personal project · Python · Gemini · Telegram</sub>
</p>
