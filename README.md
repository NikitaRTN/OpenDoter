# OpenDoter

Веб-интерфейс на чистом Python (только stdlib) для просмотра матчей и игроков Dota 2.

## Структура

```
app.py             # локальный HTTP-сервер и маршрутизация
api/index.py       # serverless-точка входа для Vercel
vercel.json        # конфигурация автодеплоя на Vercel
src/               # роутинг, API-клиент, хелперы, компоненты, views, клиентский JS
css/               # стили
assets/, vision/   # статика
parser-master/     # Python API-сервер и парсер реплеев на gem-dota (Git submodule)
```

Клонирование вместе с API-сервером:

```bash
git clone --recurse-submodules https://github.com/NikitaRTN/OpenDoter.git
```

## Запуск локально

Windows: `run-all.bat` (или отдельно `run-api.bat` и `run-site.bat`).  
Linux / macOS: `./run-all.sh` (или отдельно `./run-api.sh` и `./run-site.sh`).

Для API-сервера нужны зависимости из `parser-master/requirements.txt` (`gem-dota` и `zstandard`).  
Сайт работает только на стандартной библиотеке Python 3.10+ — Java, PHP и Node.js не нужны.

## Деплой на Vercel (бесплатный план Hobby)

1. В Vercel нажмите **Add New → Project** и импортируйте `NikitaRTN/OpenDoter` — каждый push в `main` будет деплоиться автоматически.
2. В **Settings → Environment Variables** укажите адрес вашего запущенного `OpenDoter-API`:
   - `OPENDOTER_API_BASE` — URL API-сервера (например, `https://api.example.com`).
   *(Сам API-сервер с разбором `.dem` через `gem-dota` должен работать на отдельном сервере/VPS, так как serverless-функции Vercel не хранят кэш реплеев и фоновые задачи между запросами.)*
