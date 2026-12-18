# OpenDoter

Единый проект на чистом Python (сайт + API-сервер + парсер реплеев на `gem-dota`) для просмотра матчей и игроков Dota 2.

## Структура

```
app.py             # локальный HTTP-сервер сайта (только stdlib)
api/index.py       # serverless-точка входа для Vercel
vercel.json        # конфигурация автодеплоя сайта на Vercel
src/               # роутинг, API-клиент, хелперы, компоненты, views, клиентский JS
css/               # стили
assets/, vision/   # статика
parser-master/     # Python API-сервер и парсер реплеев на gem-dota
```

Клонирование (один репозиторий, без сабмодулей):

```bash
git clone https://github.com/NikitaRTN/OpenDoter.git
```

## Запуск локально

Установите зависимости API-сервера:

```bash
python -m pip install -r parser-master/requirements.txt
```

Затем запустите:
- Windows: `run-all.bat` (или отдельно `run-api.bat` и `run-site.bat`).
- Linux / macOS: `./run-all.sh` (или отдельно `./run-api.sh` и `./run-site.sh`).

Сайт работает только на стандартной библиотеке Python 3.10+ — Java, PHP и Node.js не нужны.

## Деплой на Vercel (бесплатный план Hobby)

1. В Vercel нажмите **Add New → Project** и импортируйте `NikitaRTN/OpenDoter` — каждый push в `main` будет деплоиться автоматически.
2. В **Settings → Environment Variables** укажите адрес вашего запущенного API (`parser-master/`):
   - `OPENDOTER_API_BASE` — URL API-сервера (например, `https://api.example.com`).
   *(Папка `parser-master/` исключена из serverless-бандла в `vercel.json`, поэтому сам сайт остаётся лёгким и быстро стартует на бесплатном Vercel Hobby.)*
