# CV Job Matcher Bot — Ultimate Edition v2.0

> Telegram-бот: парсинг вакансій + AI match + покращення CV + повна система налаштувань

**Стек:** Python · FastAPI · aiogram 3 · OpenAI API · Playwright · Celery · Redis · PostgreSQL · Docker · pdfplumber · weasyprint

---

## Зміст

1. [Огляд](#1-огляд)
2. [Повна система /settings — всі блоки](#2-повна-система-settings--всі-блоки)
3. [FSM-флоу inline-клавіатур покроково](#3-fsm-флоу-inline-клавіатур-покроково)
4. [Модуль 1 — Job Scanner](#4-модуль-1--job-scanner)
5. [Модуль 2 — CV Improver](#5-модуль-2--cv-improver)
6. [Модуль 3 — Analytics](#6-модуль-3--analytics)
7. [Варіант А зараз / Варіант Г у майбутньому](#7-варіант-а-зараз--варіант-г-у-майбутньому)
8. [Всі команди бота](#8-всі-команди-бота)
9. [Парсери сайтів](#9-парсери-сайтів)
10. [Архітектура системи](#10-архітектура-системи)
11. [База даних](#11-база-даних)
12. [План розробки — 5 тижнів](#12-план-розробки--5-тижнів)
13. [Структура репозиторію](#13-структура-репозиторію)
14. [CV bullet-points](#14-cv-bullet-points)

---

## 1. Огляд

| Параметр | Значення |
|---|---|
| Тривалість розробки | 5 тижнів |
| Головних модулів | 3 |
| Job-сайтів | 8+ |
| Блоків налаштувань | 5 |
| Мова | Python 3.12 |
| Відгук на вакансію | Варіант А (посилання) → Варіант Г (автозаповнення) |

---

## 2. Повна система /settings — всі блоки

### Блок 1 — 👤 Профіль та CV

Автовитягується з CV через LLM при завантаженні, але можна змінити вручну.

| Поле | Тип | Приклад |
|---|---|---|
| Ім'я та прізвище | Текст | Volodya Khomut |
| Поточна роль | Текст | Middle Python Developer |
| Рівень досвіду | Вибір | Junior / Middle / Senior / Lead |
| Роки досвіду | Число | 3 |
| Мови + рівень | Список | UA — Native, EN — Intermediate |
| Локація | Текст | Тернопіль, Україна |
| Готовність до релокації | Вибір | Так / Ні / Обговорюється |
| Формат роботи | Вибір | Remote / Офіс / Гібрид / Будь-який |
| Часовий пояс | Вибір | UTC+2 (EET) |
| Primary стек | Список | Python, FastAPI, PostgreSQL, Docker |
| Secondary стек | Список | TypeScript, React, Kubernetes |
| Домени / індустрії | Мультивибір | FinTech, AI, SaaS, Defence |
| Тип проєктів | Мультивибір | B2B, Internal tools |

---

### Блок 2 — 🔍 Пошук вакансій

**Сайти для парсингу (мультивибір):**

| Сайт | Стратегія | Статус |
|---|---|---|
| Djinni | RSS feed | ✅ За замовчуванням |
| DOU | httpx + BS4 | ✅ За замовчуванням |
| Work.ua | httpx + BS4 | ✅ |
| HH.ua | REST API | ✅ |
| Robota.ua | Playwright | ✅ |
| LinkedIn | Playwright + auth | ⚠️ Потребує акаунт |
| Indeed | Playwright + proxy | ⚠️ Опціонально |
| Glassdoor | — | ❌ Вимкнено |

**Частота парсингу:**
- Щогодини
- Кожні 3 години
- Кожні 6 годин *(за замовчуванням)*
- Раз на добу
- Тільки вручну (/scan)

**Фільтри вакансій:**

| Фільтр | Тип | За замовчуванням |
|---|---|---|
| Цільові ролі | Список слів | Python Developer, AI Developer |
| Мінімальний % збігу | Слайдер 40–95 | 65% |
| Salary мінімум | Число + валюта | — |
| Salary максимум | Число + валюта | — |
| Валюта | USD / EUR / UAH | USD |
| Мінімальний досвід у вакансії | 1+ / 2+ / 3+ / 5+ | 2+ |
| Тип зайнятості | Full-time / Part-time / Contract | Full-time |
| Мова вакансії | UA / EN / Будь-яка | Будь-яка |
| Стоп-слова в назві | Список | Java, PHP, Ruby |
| Blacklist компаній | Список | — |
| Тільки з вказаною зарплатою | Так / Ні | Ні |
| Глибина парсингу | Нові / Тиждень / Місяць | Тільки нові |

---

### Блок 3 — ✨ CV Improver

| Налаштування | Варіанти | За замовчуванням |
|---|---|---|
| Тон переписування | Aggressive / Moderate / Light | Moderate |
| Що переписувати | Summary / Experience / Skills / Projects | Summary + Experience |
| Додавати метрики автоматично | Так / Ні | Так |
| Cover letter стиль | Formal / Friendly / Short | Friendly |
| Мова виводу | UA / EN / Як у вакансії | EN |
| Зберігати всі версії | Так / Ні | Так |
| Максимум збережених версій | 10 / 25 / 50 / Необмежено | 25 |
| ATS-оптимізація | Агресивна / Балансована / Вимкнено | Балансована |

---

### Блок 4 — 🔔 Сповіщення

| Налаштування | Варіанти | За замовчуванням |
|---|---|---|
| Тихий режим — початок | Час (HH:MM) | 23:00 |
| Тихий режим — кінець | Час (HH:MM) | 08:00 |
| Групувати алерти | Так / Ні | Ні |
| Інтервал групування | 1 год / 3 год / 6 год / Добу | 6 год |
| Максимум алертів на день | 5 / 10 / 20 / Необмежено | 10 |
| Пріоритетні алерти (90%+) | Одразу / З групою | Одразу |
| Щотижневий дайджест | Увімкнено / Вимкнено | Увімкнено |
| День дайджесту | Пн–Нд | Неділя |
| Час дайджесту | Час (HH:MM) | 10:00 |

---

### Блок 5 — 📊 Аналітика

| Налаштування | Варіанти | За замовчуванням |
|---|---|---|
| Відстежувати зарплатний тренд | Так / Ні | Так |
| Аналізувати missing skills | Так / Ні | Так |
| Звіт по missing skills | Щотижня / Щомісяця / Вимкнено | Щотижня |
| Порівняти зарплату з ринком | Так / Ні | Так |
| Показувати топ скіли ринку | Так / Ні | Так |
| Мова аналітики | UA / EN | UA |

---

## 3. FSM-флоу inline-клавіатур покроково

### Головне меню /settings

```
┌─────────────────────────────────────┐
│  ⚙️ Налаштування                    │
├─────────────────────────────────────┤
│  👤 Профіль та CV                   │
│  🔍 Пошук вакансій                  │
│  ✨ CV Improver                     │
│  🔔 Сповіщення                      │
│  📊 Аналітика                       │
│  🔐 Акаунт та приватність           │
│  ❌ Закрити                         │
└─────────────────────────────────────┘
```

---

### 👤 Блок Профіль — FSM флоу

```
/settings → [👤 Профіль та CV]
│
└── Показує поточні значення + кнопки:
    ┌─────────────────────────────────┐
    │  ✏️ Ім'я та роль               │
    │  📊 Рівень та досвід           │
    │  🌍 Мови спілкування           │
    │  📍 Локація та формат          │
    │  💻 Технічний стек             │
    │  🏭 Домени та типи проєктів    │
    │  🔄 Перечитати з CV            │  ← автоматично оновить всі поля
    │  ← Назад                       │
    └─────────────────────────────────┘

─── [✏️ Ім'я та роль] ───────────────────
→ Бот: "Поточне: Volodya Khomut / Middle Python Developer"
→ Бот: "Введи нове ім'я або натисни Пропустити"
→ User вводить текст
→ Бот: "Введи нову поточну роль або Пропустити"
→ Збережено ✅

─── [📊 Рівень та досвід] ──────────────
→ Inline кнопки рівня:
    [Junior] [Middle ✓] [Senior] [Lead]
→ User тапає → одразу зберігається
→ Бот: "Введи кількість років досвіду: (зараз: 3)"
→ User вводить число → збережено ✅

─── [🌍 Мови спілкування] ──────────────
→ Бот показує поточні мови
→ Inline кнопки:
    [+ Додати мову] [✏️ Редагувати] [🗑️ Видалити]
→ [+ Додати мову]:
    → Бот: "Введи мову (наприклад: Англійська)"
    → Бот: "Вибери рівень:"
      [A1] [A2] [B1] [B2] [C1] [C2] [Native]
    → Збережено ✅
→ Поточний список:
    🇺🇦 Українська — Native  [🗑️]
    🇬🇧 Англійська — B2     [✏️] [🗑️]

─── [💻 Технічний стек] ────────────────
→ Показує поточний primary/secondary стек
→ Кнопки:
    [✏️ Primary стек] [✏️ Secondary стек]
→ [✏️ Primary стек]:
    → Бот: "Поточний: Python, FastAPI, PostgreSQL, Docker"
    → Бот: "Введи через кому або редагуй список"
    → User вводить → збережено ✅

─── [🔄 Перечитати з CV] ───────────────
→ Бот: "⚠️ Це перезапише поточні налаштування профілю даними з CV. Продовжити?"
    [✅ Так, перечитати] [❌ Скасувати]
→ LLM аналізує CV → оновлює всі поля → "✅ Профіль оновлено з CV"
```

---

### 🔍 Блок Пошук — FSM флоу

```
/settings → [🔍 Пошук вакансій]
│
└── ┌─────────────────────────────────┐
    │  🌐 Сайти для парсингу         │
    │  🎯 Цільові ролі               │
    │  📊 Мінімальний % збігу        │
    │  💰 Зарплатна вилка            │
    │  🔧 Додаткові фільтри          │
    │  ⏰ Розклад парсингу           │
    │  🚫 Blacklist                  │
    │  ← Назад                       │
    └─────────────────────────────────┘

─── [🌐 Сайти для парсингу] ────────────
→ Inline кнопки з чекбоксами (✅/◻️):
    [✅ Djinni]    [✅ DOU]
    [✅ Work.ua]   [✅ HH.ua]
    [◻️ Robota.ua] [◻️ LinkedIn]
    [◻️ Indeed]    [◻️ Glassdoor]
    [💾 Зберегти]
→ Тап по кнопці — перемикає стан
→ [💾 Зберегти] → збережено ✅

─── [📊 Мінімальний % збігу] ──────────
→ Inline кнопки:
    [40%] [50%] [60%] [65% ✓] [70%] [80%] [90%]
→ Тап → одразу зберігається ✅

─── [💰 Зарплатна вилка] ──────────────
→ Бот: "Поточна: $2000 — $4000 (USD)"
→ Кнопки:
    [✏️ Змінити мінімум] [✏️ Змінити максимум]
    [💱 Змінити валюту]  [🗑️ Очистити]
→ [💱 Змінити валюту]:
    [USD ✓] [EUR] [UAH]
→ [✏️ Змінити мінімум]:
    → Бот: "Введи мінімальну зарплату (або 0 щоб вимкнути):"
    → User вводить число → збережено ✅

─── [🔧 Додаткові фільтри] ─────────────
→ ┌──────────────────────────────────┐
  │ Досвід у вакансії: [1+][2+✓][3+][5+]  │
  │ Зайнятість: [Full-time✓][Part][Contract]│
  │ Мова вакансії: [UA][EN][Будь-яка✓]    │
  │ З зарплатою: [Так][Ні✓]              │
  │ Глибина: [Нові✓][Тиждень][Місяць]    │
  │ ✏️ Стоп-слова                         │
  └──────────────────────────────────┘
→ [✏️ Стоп-слова]:
    → Бот: "Поточні: Java, PHP, Ruby"
    → Бот: "Введи стоп-слова через кому:"
    → User вводить → збережено ✅

─── [⏰ Розклад парсингу] ──────────────
→ Inline кнопки:
    [Щогодини] [Кожні 3 год]
    [Кожні 6 год ✓] [Раз на добу]
    [Тільки вручну]
→ Тап → збережено ✅

─── [🚫 Blacklist компаній] ────────────
→ Бот показує список (або "порожньо")
→ Кнопки:
    [+ Додати компанію] [🗑️ Очистити все]
→ [+ Додати]:
    → Бот: "Введи назву компанії:"
    → User вводить → додається до списку ✅
→ Кожна компанія у списку має кнопку [❌]
```

---

### ✨ Блок CV Improver — FSM флоу

```
/settings → [✨ CV Improver]
│
└── ┌─────────────────────────────────┐
    │  🎨 Тон переписування          │
    │  📝 Що переписувати            │
    │  📄 Cover letter стиль         │
    │  🌍 Мова виводу               │
    │  📁 Версії CV                  │
    │  🎯 ATS-оптимізація           │
    │  ← Назад                       │
    └─────────────────────────────────┘

─── [🎨 Тон переписування] ─────────────
→ [Aggressive] [Moderate ✓] [Light]
→ Тап → збережено ✅
→ Підказка під кнопками:
  • Aggressive — максимально переписати під JD
  • Moderate — підсилити релевантне
  • Light — лише додати keywords

─── [📝 Що переписувати] ──────────────
→ Мультивибір (✅/◻️):
    [✅ Summary]     [✅ Experience]
    [◻️ Skills]      [◻️ Projects]
    [💾 Зберегти]

─── [📁 Версії CV] ─────────────────────
→ Кнопки:
    [Зберігати: Так ✓] [Ні]
    [Ліміт: 10][25 ✓][50][∞]
    [🗑️ Видалити всі версії]
```

---

### 🔔 Блок Сповіщення — FSM флоу

```
/settings → [🔔 Сповіщення]
│
└── ┌─────────────────────────────────┐
    │  🌙 Тихий режим                │
    │  📦 Групування алертів         │
    │  🔢 Ліміт алертів на день      │
    │  ⚡ Пріоритетні алерти        │
    │  📅 Щотижневий дайджест        │
    │  ← Назад                       │
    └─────────────────────────────────┘

─── [🌙 Тихий режим] ───────────────────
→ [Увімкнути ✓] [Вимкнути]
→ Якщо увімкнено:
    → Бот: "З якого часу? (формат 23:00)"
    → User вводить → збережено
    → Бот: "До якого часу? (формат 08:00)"
    → User вводить → збережено ✅

─── [📦 Групування] ────────────────────
→ [Одразу ✓] [Кожну год] [Кожні 3 год]
  [Кожні 6 год] [Раз на добу]
→ Тап → збережено ✅

─── [🔢 Ліміт на день] ─────────────────
→ [5] [10 ✓] [20] [Необмежено]
→ Тап → збережено ✅

─── [📅 Щотижневий дайджест] ──────────
→ [Увімкнено ✓] [Вимкнено]
→ Якщо увімкнено:
    → День: [Пн][Вт][Ср][Чт][Пт][Сб][Нд ✓]
    → Час: Бот: "Введи час дайджесту (формат 10:00)"
    → User вводить → збережено ✅
```

---

### 📊 Блок Аналітика — FSM флоу

```
/settings → [📊 Аналітика]
│
└── Мультивибір (✅/◻️):
    [✅ Зарплатний тренд]
    [✅ Missing skills аналіз]
    [✅ Топ скіли ринку]
    [✅ Порівняння зарплати з ринком]

    Звіт по missing skills:
    [Щотижня ✓] [Щомісяця] [Вимкнено]

    Мова аналітики:
    [🇺🇦 UA ✓] [🇬🇧 EN]

    [💾 Зберегти]
```

---

### 🔐 Блок Акаунт — FSM флоу

```
/settings → [🔐 Акаунт та приватність]
│
└── ┌─────────────────────────────────┐
    │  📧 Підключити Gmail (OAuth)   │
    │  💼 LinkedIn акаунт            │
    │  📤 Експортувати мої дані      │
    │  🗑️ Видалити всі дані         │
    │  🔄 Скинути CV                 │
    │  ← Назад                       │
    └─────────────────────────────────┘

─── [🗑️ Видалити всі дані] ─────────────
→ Бот: "⚠️ Це видалить CV, налаштування та всю
  історію. Дію неможливо скасувати."
→ [✅ Видалити все] [❌ Скасувати]
→ Підтвердження: Бот просить написати ВИДАЛИТИ
→ Видалено ✅
```

---

## 4. Модуль 1 — Job Scanner

### Вигляд алерту в Telegram (Варіант А)

```
🟢 Match 84% — Python Backend Developer

🏢 Grammarly
💰 $3000–4500 / Remote
📍 Djinni · 2 хвилини тому

✅ Збігів: FastAPI, PostgreSQL, Docker, asyncio, Redis
❌ Бракує: Kubernetes (minor), Go (optional)
🔄 Transferable: "background workers" → "event-driven arch"

[🔗 Відкрити вакансію]
[💾 Зберегти]  [✨ Покращити CV]  [🙈 Сховати]
```

---

## 5. Модуль 2 — CV Improver

### Флоу

```
Тригер (кнопка або /improve [URL])
    ↓
JD Parser → required + nice-to-have + keywords
    ↓
Gap Analysis → matched / missing / transferable
    ↓
CV Rewrite → Summary + bullets + Skills (під JD)
    ↓
ATS Score → % keywords з JD в новому CV
    ↓
Cover Letter → 3 абзаци (хто / чому / приклад)
    ↓
Доставка → PDF + Markdown + Cover Letter + Diff
```

### Приклад Before / After

**До:**
```
Engineered high-performance async FastAPI services with background
workers for real-time crypto spread monitoring.
```

**Після (під "Python Dev / internal tools"):**
```
Built async FastAPI internal services with Celery workers and
WebSocket streaming — reduced monitoring latency to <200ms
for real-time financial data pipelines.
```

---

## 6. Модуль 3 — Analytics

Команди `/stats` та `/skills`:

- Вакансій знайдено — за тиждень / місяць / по кожному сайту
- Середній match % — динаміка по часу
- Топ-10 скілів у вакансіях твоєї ніші
- Твої missing skills — що варто підтягнути
- Salary trends — мін/макс/медіана по ринку
- Скільки версій CV створено і для яких компаній

---

## 7. Варіант А зараз / Варіант Г у майбутньому

### Варіант А (поточна реалізація)

- Бот надсилає картку вакансії з кнопкою **[🔗 Відкрити вакансію]**
- Користувач сам переходить на сайт і подає заявку
- Опціонально: кнопка копіює cover letter в буфер перед переходом

### Варіант Г (майбутня версія)

```
User: [✨ Автоподати заявку]
    ↓
Playwright відкриває сторінку вакансії
    ↓
Знаходить форму / кнопку Apply
    ↓
Заповнює поля: ім'я, email, телефон, cover letter
    ↓
Прикладає PDF версію покращеного CV
    ↓
Бот: "Перевір і підтверди відправку"
[📋 Переглянути] [✅ Відправити] [❌ Скасувати]
    ↓
Відправлено ✅ + запис у /history
```

---

## 8. Всі команди бота

### Основні

| Команда | Опис |
|---|---|
| `/start` | Вітання + інструкція |
| `/upload` | Завантажити або оновити CV |
| `/settings` | Головне меню налаштувань |
| `/scan` | Запустити парсинг зараз |
| `/pause` | Зупинити алерти |
| `/resume` | Відновити алерти |

### CV Improver

| Команда | Опис |
|---|---|
| `/improve [URL]` | Покращити CV під вакансію |
| `/cover [URL]` | Тільки cover letter |
| `/versions` | Всі збережені версії CV |
| `/review` | Загальний AI review CV |
| `/ats [URL]` | Тільки ATS score |

### Аналітика

| Команда | Опис |
|---|---|
| `/stats` | Загальна статистика |
| `/skills` | Топ скіли ринку + missing |
| `/history` | Останні 20 вакансій |
| `/saved` | Збережені вакансії |
| `/clear` | Очистити всі дані |

---

## 9. Парсери сайтів

| Сайт | Стратегія | Складність |
|---|---|---|
| Djinni | RSS feed | ✅ Легко |
| DOU | httpx + BeautifulSoup4 | ✅ Легко |
| Work.ua | httpx + BeautifulSoup4 | ✅ Легко |
| HH.ua | REST API (відкритий) | ✅ Легко |
| Robota.ua | Playwright headless | ⚠️ Середньо |
| LinkedIn | Playwright + акаунт | ⚠️ Складно |
| Indeed | Playwright + proxy | ⚠️ Складно |
| Glassdoor | — | ❌ Опціонально |

**Захист від банів:**
- `fake-useragent` — рандомний User-Agent
- Random delay 2–8 сек між запитами
- Redis rate limiter per сайт
- Дедуп по URL hash
- Proxy підтримка (httpx ProxyTransport)
- Retry з exponential backoff (tenacity)

---

## 10. Архітектура системи

```
Telegram User
      │
      ▼
aiogram 3 (Webhook / Polling)
      │
      ▼
FastAPI Backend
  ├── /webhook        ← Telegram events
  ├── /scan/trigger   ← manual scan
  ├── /jobs           ← jobs CRUD
  └── /settings       ← settings CRUD
      │
      ├── CV Parser ──────── pdfplumber → LLM → skills JSON
      │
      ├── Match Engine ────── CV JSON + JD → LLM → score
      │                       └── Redis cache (TTL 24h)
      │
      ├── CV Improver ─────── Gap → Rewrite → ATS → PDF
      │                       └── weasyprint PDF gen
      │                       └── cv_versions table
      │
      └── Celery Workers ──── Redis broker
           ├── ScrapeTask     Beat scheduler
           ├── MatchTask
           ├── AlertTask
           └── DigestTask     ← щотижневий дайджест
                │
           PostgreSQL ──────── всі дані
           Redis ───────────── broker + cache
```

---

## 11. База даних

```sql
users (id, telegram_id, created_at)

user_settings (
    user_id, sites[], roles[], min_match,
    salary_min, salary_max, currency,
    schedule, blacklist[], stop_words[],
    lang_filter, only_with_salary,
    quiet_from, quiet_to,
    alerts_per_day, group_alerts, group_interval,
    digest_enabled, digest_day, digest_time
)

cvs (id, user_id, raw_text, skills_json,
     name, role, level, years_exp,
     languages_json, location, relocation,
     work_format, timezone,
     primary_stack[], secondary_stack[],
     domains[], project_types[],
     updated_at)

cv_improver_settings (
    user_id, tone, rewrite_sections[],
    add_metrics, cover_style, output_lang,
    save_versions, max_versions, ats_mode
)

cv_versions (
    id, user_id, job_id,
    cv_pdf, cv_markdown, cover_letter,
    ats_score, match_score_before,
    match_score_after, created_at
)

jobs (
    id, site, url_hash, title, company,
    salary_text, salary_min, salary_max,
    currency, location, remote,
    description, parsed_at
)

matches (
    id, user_id, job_id, score,
    matched[], missing[], transferable[],
    notified_at
)

saved_jobs (user_id, job_id, saved_at)

analytics_events (
    user_id, event_type, payload_json, created_at
)
```

---

## 12. План розробки — 5 тижнів

### Тиждень 1 — Foundation + Settings core

| День | Задача |
|---|---|
| Д1 | Docker Compose (postgres, redis, playwright), Alembic всі моделі |
| Д2 | FastAPI skeleton + SQLAlchemy async + Pydantic схеми |
| Д3 | aiogram 3: /start, /upload, FSM, webhook |
| Д4 | CV Parser: pdfplumber → LLM → skills JSON + автозаповнення профілю |
| Д5 | /settings головне меню + Блок Профіль FSM повністю |

### Тиждень 2 — Settings + Parsers

| День | Задача |
|---|---|
| Д6 | Блок Пошук FSM: сайти чекбокси, фільтри, розклад, blacklist |
| Д7 | Celery + Beat + DjinniParser (RSS) + DouParser (httpx+BS4) |
| Д8 | Work.ua + HH.ua API + дедуп по URL hash |
| Д9 | Playwright pool + RobotaParser + rate limiting + retry |
| Д10 | LinkedIn parser + User-Agent rotation + Celery scrape task |

### Тиждень 3 — Match Engine + Alerts

| День | Задача |
|---|---|
| Д11 | Match Engine: промпт → JSON (score, matched, missing, transferable) |
| Д12 | Redis кеш match + batch обробка нових вакансій |
| Д13 | Telegram алерт (Варіант А): картка + inline кнопки |
| Д14 | /history, /saved, /pause, /resume, /scan |
| Д15 | Блок Сповіщення FSM: тихий режим, групування, ліміт, дайджест |

### Тиждень 4 — CV Improver

| День | Задача |
|---|---|
| Д16 | Gap analysis + transferable skills детектор |
| Д17 | CV Rewrite промпт (Summary + bullets + Skills) |
| Д18 | ATS Score engine + keyword density |
| Д19 | Cover Letter генератор + weasyprint PDF + версіонування |
| Д20 | Блок CV Improver FSM налаштування + /improve, /cover, /versions, /ats |

### Тиждень 5 — Analytics + Polish + Deploy

| День | Задача |
|---|---|
| Д21 | Блок Аналітика FSM + /stats, /skills + salary trends + missing report |
| Д22 | Щотижневий дайджест Celery task + форматування |
| Д23 | pytest: unit + integration тести всіх модулів |
| Д24 | structlog logging + GitHub Actions CI (ruff + mypy + pytest + Docker) |
| Д25 | README.md + architecture.md + demo + деплой VPS/Railway |

---

## 13. Структура репозиторію

```
cv-job-matcher-bot/
├── bot/
│   ├── handlers/
│   │   ├── start.py
│   │   ├── upload.py
│   │   ├── settings/
│   │   │   ├── main_menu.py
│   │   │   ├── profile.py       # Блок 1 — Профіль
│   │   │   ├── search.py        # Блок 2 — Пошук
│   │   │   ├── improver.py      # Блок 3 — CV Improver
│   │   │   ├── notifications.py # Блок 4 — Сповіщення
│   │   │   ├── analytics.py     # Блок 5 — Аналітика
│   │   │   └── account.py       # Блок 6 — Акаунт
│   │   ├── improve.py
│   │   ├── scan.py
│   │   └── stats.py
│   ├── keyboards/
│   │   ├── settings_kb.py
│   │   ├── alert_kb.py
│   │   └── confirm_kb.py
│   ├── states.py                # всі FSM state classes
│   └── main.py
│
├── api/
│   ├── routes/
│   │   ├── webhook.py
│   │   ├── jobs.py
│   │   └── settings.py
│   ├── schemas.py
│   └── main.py
│
├── parsers/
│   ├── base.py
│   ├── djinni.py
│   ├── dou.py
│   ├── workua.py
│   ├── hhru.py
│   ├── robota.py
│   └── linkedin.py
│
├── services/
│   ├── cv_parser.py
│   ├── match.py
│   ├── cv_improver.py
│   ├── pdf_gen.py
│   └── analytics.py
│
├── tasks/
│   ├── scrape.py
│   ├── match.py
│   ├── alert.py
│   └── digest.py
│
├── db/
│   ├── models.py
│   ├── session.py
│   └── migrations/
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── .github/workflows/ci.yml
├── README.md
└── architecture.md
```

---

## 14. CV bullet-points

```
CV Job Matcher Bot — AI-Powered Vacancy Scanner & CV Optimizer
Personal Project · 2025
Python · FastAPI · aiogram 3 · OpenAI API · Playwright · Celery · Redis · PostgreSQL · Docker
```

- Built a Telegram bot with 3 AI-powered modules: job scraping across 8+ sites with match scoring, automated CV rewriting per vacancy, and market analytics — fully configurable via inline keyboard FSM settings menu.

- Implemented 5-block settings system (Profile, Search, CV Improver, Notifications, Analytics) with aiogram FSM: checkbox site selection, match threshold slider, quiet hours, weekly digest, blacklist management.

- Designed LLM-based CV Improver: gap analysis between CV and JD, bullet-point rewriting, ATS keyword scoring, cover letter generation, PDF export via weasyprint, with full version history per company.

- Built plugin-style scraper architecture (BaseSiteParser) for RSS, httpx+BS4, REST API, and Playwright headless — with rate limiting, User-Agent rotation, Redis deduplication, and tenacity retry.

- Orchestrated Celery workers (scrape / match / alert / digest) with Redis broker and Beat scheduler; Redis caching layer for match results reduced LLM API calls by ~60%.

- Shipped with Docker Compose, GitHub Actions CI (ruff + mypy + pytest), structlog JSON logging with trace_id, and full architecture documentation.

---

*Solo розробка · 5 тижнів · ~1200–1500 рядків Python*
