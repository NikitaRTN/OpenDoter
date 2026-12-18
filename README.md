# OpenDoter

Единый проект на чистом Python (сайт + API-сервер + парсер реплеев на `gem-dota`) для просмотра матчей и игроков Dota 2.

## Структура

```
app.py             # HTTP-сервер сайта (только stdlib Python)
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

## Настройка адреса API

По умолчанию сайт обращается к `http://127.0.0.1:8080`. Для другого хоста/VPS задайте переменную окружения:

- `OPENDOTER_API_BASE` — URL запущенного API (`parser-master/`).
