# Лабораторная работа № 6

REST API для текстовой RPG из четвёртой лабораторной. FastAPI предоставляет каталог классов, локаций, тактик и товаров, управление героями и снаряжением, экспедиции и журнал.

## Запуск

Выполните из корня репозитория в PowerShell с Python 3.12 или новее.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn labs.lab6.app:app
~~~

Откройте [Swagger UI](http://127.0.0.1:8000/docs). Схема OpenAPI доступна по адресу [/openapi](http://127.0.0.1:8000/openapi).

Для демонстрации создайте героя через `POST /api/v1/heroes` с телом `{"name":"Маг Артур","heroClassCode":"mage"}`. Откройте героя по адресу из заголовка `Location`, купите `chainmail` и экипируйте её по индексу `0`. Затем отправьтесь в `forest` с тактикой `cautious` и прочитайте журнал экспедиций.

Герои сохраняются в `saves/api-heroes.json` и доступны после перезапуска. Журнал хранится в памяти процесса. Запускайте один процесс Uvicorn на файл сохранения. Консольная игра запускается командой `python -m labs.lab4.main`.

Контроллеры используют типизированные запросы и ответы. Сервис преобразует игровые объекты в JSON-представления, а фасад делегирует бой, экипировку и торговлю существующим игровым классам. Ошибки API возвращают поля `code`, `message` и `fields`.

## Проверка

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m unittest labs.lab6.test_api -v
~~~

[Условия работы](https://github.com/tidbid-kt/tech-prog-2026/blob/main/labs/laba6/laba6.md) · [Практика на Python](https://github.com/tidbid-kt/tech-prog-2026/blob/main/labs/laba6/practice/python.md)
