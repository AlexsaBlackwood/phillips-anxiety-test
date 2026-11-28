# Тест школьной тревожности Филлипса

Веб-приложение для проведения теста школьной тревожности Филлипса (58 вопросов, 8 факторов).

## Стек

Flask, Flask-SQLAlchemy (SQLite), Flask-Login, Flask-WTF, Flask-Mail, python-dotenv, openpyxl.
Фронтенд: Jinja2 + Bootstrap 5 и Chart.js (локально, `app/static/`).

## Установка

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (в Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env        # Linux/macOS: cp .env.example .env
```

## Настройка .env

```ini
SECRET_KEY=change-me          # замените на случайную строку
FLASK_APP=run.py
FLASK_DEBUG=1

# Почта для отправки результатов (опционально; без SMTP письмо выводится в консоль)
MAIL_SERVER=smtp.example.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=you@example.com
MAIL_PASSWORD=your-password
MAIL_DEFAULT_SENDER=noreply@example.com
```

## Создание психолога

Открытой регистрации для роли `psychologist` нет — только через CLI:

```bash
flask create-psychologist psych@example.com password123
```

## Тестовые данные

```bash
python seed.py
```

Создаёт 10 респондентов (`respondent1@example.com` … `respondent10@example.com`,
пароль `password123`) в классах 5А–9В со случайными ответами и посчитанными результатами.
Скрипт идемпотентен: существующих пользователей пропускает.

## Запуск

```bash
flask run
```

Откройте http://127.0.0.1:5000

## Роли и разделы

- `respondent` — регистрация (`/auth/register`), прохождение теста (`/test`),
  свои результаты (`/my/results`), отправка результата на почту.
- `psychologist` — кабинет `/psy`: таблица попыток с фильтрами (ФИО, класс, даты,
  сортировка), карточка респондента с диаграммой и ответами, сводная таблица по классу
  (экспорт в Excel/CSV), сравнение повторных замеров.

## Данные теста

- `data/questions.json` — 58 вопросов теста Филлипса (`no`, `text`).
- `data/key.json` — ключ `{"номер": "+"|"-"}`. Ответ «да» = «+», «нет» = «-»;
  несовпадение с ключом считается проявлением тревожности.
- `data/factors.json` — названия и описания 8 факторов.
- `app/scoring.py` — логика подсчёта: проценты и уровни по факторам и общий показатель
  (≤50% «норма», >50% «повышенная», >75% «высокая»).

Прохождение теста: `/test` — инструкция, `/test/run/<id>` — вопросы по 10 на странице
с прогресс-баром и возвратом назад, `/test/finish/<id>` — завершение и сохранение результатов.

## Тесты

```bash
pytest tests/
```
