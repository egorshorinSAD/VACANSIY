# Vacancy Risk Monitor — Автоматический мониторинг вакансий по управлению рискам

Бесплатный агент, который **каждый день** проверяет career-сайты 18 приоритетных работодателей, ищет вакансии по управлению рисками/комплаенс/антифрод/внутренний аудит, оценивает их соответствие вашему профилю через Gemini AI и сохраняет результаты в локальную SQLite базу.

## 🎯 Что делает

| Этап | Описание |
|------|----------|
| **Сбор** | Парсит 18+ career-сайтов (Avito, Яндекс, НЛМК, Магнит TECH, Ozon, X5, Северсталь, Касперский, Т2, Аэрофлот, VK, Positive Technologies, СИБУР, Лента, Магнит, НМГ, Okko, Контур) + fallback через hh.ru |
| **Фильтрация** | Rule-based pre-filter по ключевым словам (экономит токены AI) + исключение банков (дочерние — ок) |
| **AI-оценка** | Gemini 2.5 Flash батчами по 5 вакансий: скор 0-100, краткое резюме, заметки почему подходит/нет |
| **Хранение** | SQLite (`data/vacancies.db`) + CSV экспорт для Excel |
| **Обучение** | Запоминает ваши решения (Saved/Applied vs Skip/Rejected) и подстраивает скоринг |
| **Автозапуск** | GitHub Actions каждый день в 10:00 МСК |

## 🚀 Быстрый старт (5 минут)

### 1. Получите Gemini API Key (бесплатно)
1. Зайдите на https://aistudio.google.com/apikey
2. Создайте API Key
3. Лимиты бесплатного тарифа: **30 RPM, 1500 RPD** — достаточно для ежедневного запуска

### 2. Локальный запуск
```bash
# Клонируйте/скопируйте папку vacancy_monitor
cd vacancy_monitor

# Установите зависимости
pip install -r requirements.txt

# Настройте окружение
cp .env.example .env
# Отредактируйте .env — вставьте GEMINI_API_KEY

# Запустите
python -m scraper.main
```

### 3. Автозапуск на GitHub Actions (рекомендуется)
1. Создайте приватный репозиторий на GitHub
2. Загрузите туда содержимое папки `vacancy_monitor`
3. В настройках репозитория: **Settings → Secrets and variables → Actions → New repository secret**
   - Name: `GEMINI_API_KEY`
   - Value: ваш ключ
4. Включите Actions: **Actions → I understand my workflows, go ahead and enable them**
5. Готово! Будет запускаться каждый день в 10:00 МСК автоматически.

## 📊 Работа с результатами

После каждого запуска в папке `data/` появляются:
- `vacancies.db` — SQLite база со всеми вакансиями
- `vacancies_latest.csv` — свежий экспорт для открытия в Excel

### Открытие в Excel
1. Откройте `data/vacancies_latest.csv` в Excel (Data → From Text/CSV, кодировка UTF-8)
2. Включите автофильтр (Data → Filter)
3. Сортируйте по `ai_score` по убыванию

### Колонки в CSV
| Колонка | Описание |
|---------|----------|
| `url` | Прямая ссылка на вакансию на career-сайте |
| `name` | "Компания: Название позиции" |
| `company` | Работодатель |
| `title` | Название позиции |
| `location` | Город |
| `work_format` | Офис/Гибрид/Удаленно |
| `date_found` | Дата обнаружения |
| `ai_score` | **Балл 0-100** (чем выше, тем релевантнее) |
| `ai_summary` | 2-3 предложения почему подходит/не подходит |
| `ai_notes` | Ключевые совпадения/расхождения |
| `status` | New / Saved / Applied / Interview / Skip / Rejected / Closed |

### Обратная связь (обучение агента)
Откройте `data/vacancies.db` любым SQLite 뷰어 (DB Browser for SQLite, VS Code extension, DBeaver) и меняйте `status`:
- **Saved / Applied / Interview** → позитивный сигнал (агент будет искать похожие)
- **Skip / Rejected / Closed** → негативный сигнал (агент будет понижать похожие)

При следующем запуске агент автоматически подхватит эти метки и скорректирует скоринг.

## ⚙️ Настройка под себя

Все настройки в **`config.yaml`** — код менять не нужно:

```yaml
filters:
  required_keywords: [...]  # обязательные слова (хотя бы одно)
  blocked_keywords: [...]   # стоп-слова (стажировки, джуньоры)

priorities:                 # приоритеты для AI скоринга
  - "Руководитель отдела УР"
  - "Портфельный риск-менеджер"
  ...

exclusions:
  companies: ["Сбербанк", "Альфа-Банк", ...]  # исключаемые банки
  allow_subsidiaries: true  # дочерние компании — ок

priority_employers: [...]   # проверяются в первую очередь

ai:
  min_score: 60             # отсекать ниже этого балла
  batch_size: 5             # вакансий за один AI вызов
```

## 📁 Структура проекта

```
vacancy_monitor/
├── config.yaml              # ← ГЛАВНЫЙ ФАЙЛ НАСТРОЕК
├── .env                     # секреты (не в гит!)
├── requirements.txt
├── profile/
│   └── context.md           # ← ВАШ ПРОФИЛЬ (резюме, предпочтения)
├── data/
│   ├── vacancies.db         # SQLite база
│   ├── vacancies_latest.csv # экспорт для Excel
│   └── feedback.json        # история решений (авто)
├── scraper/
│   ├── main.py              # точка входа
│   ├── filters.py           # быстрые rule-based фильтры
│   └── sources/             # по файлу на работодателя
│       ├── avito.py
│       ├── yandex.py
│       ├── nlmk.py
│       ├── magnit.py
│       ├── ozon.py
│       ├── x5.py
│       ├── severstal.py
│       ├── kaspersky.py
│       ├── t2.py
│       ├── aeroflot.py
│       ├── vk.py
│       ├── ptsecurity.py
│       ├── sibur.py
│       ├── lenta.py
│       ├── magnit_retail.py
│       ├── nmg.py
│       ├── okko.py
│       ├── hh.py            # fallback через hh.ru
│       └── kontur.py
├── ai/
│   ├── client.py            # Gemini клиент с fallback
│   ├── pipeline.py          # батчевый анализ
│   └── memory.py            # обучение на feedback
├── storage/
│   └── sqlite_sync.py       # SQLite CRUD
└── .github/workflows/
    └── scraper.yml          # GitHub Actions
```

## 🔧 Добавление нового работодателя

1. Скопируйте `scraper/sources/template.py` → `scraper/sources/new_company.py`
2. Заполните `BASE_URL`, `VACANCIES_URL`, `KEYWORDS`, селекторы карточек
3. Добавьте импорт в `scraper/sources/__init__.py`:
   ```python
   from .new_company import fetch as fetch_new_company
   SOURCES.append(("New Company", fetch_new_company))
   ```
4. Добавьте ID в `scraper/sources/hh.py` для fallback

## 💰 Стоимость

| Ресурс | Стоимость |
|--------|-----------|
| GitHub Actions (public repo) | **Бесплатно** (2000 мин/мес) |
| Gemini Flash Lite | **Бесплатно** (1500 запросов/день) |
| SQLite / CSV | **Бесплатно** |
| **Итого** | **$0/мес** |

## 🐛 Troubleshooting

| Проблема | Решение |
|----------|---------|
| `GEMINI_API_KEY not set` | Проверьте `.env` локально или Secrets в GitHub |
| Парсер не находит вакансии | Сайт изменил верстку — обновите селекторы в соответствующем `sources/*.py` |
| Слишком много нерелевантных | Ужесточите `required_keywords` или повысьте `min_score` в `config.yaml` |
| Банки не исключаются | Проверьте `exclusions.companies` в `config.yaml` |
| Ошибка 429 от Gemini | Увеличьте `rate_limit_seconds` в `config.yaml` |

## 📈 Следующие шаги

- [ ] Добавить Telegram-бота для уведомлений о новых высокоскорных вакансиях
- [ ] Интеграция с Notion для удобного канбана
- [ ] Парсинг зарплат из вакансий (где указано)
- [ ] Авто-генерация сопроводительных писем через AI

---

**Готово к работе!** 🎯 Запустите `python -m scraper.main` или настройте GitHub Actions — и каждый день у вас будет свежий рейтинг вакансий в Excel.