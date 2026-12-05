# LMS API

Учебный backend для LMS на Django и Django REST Framework. Пользователь входит по email; доступ к API открыт для проверки CRUD.

## Запуск

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## API

| Метод | URL | Действие |
|---|---|---|
| GET, POST | `/api/courses/` | список курсов, создание |
| GET, PUT, PATCH, DELETE | `/api/courses/{id}/` | просмотр, изменение, удаление курса |
| GET, POST | `/api/lessons/` | список уроков, создание |
| GET, PUT, PATCH, DELETE | `/api/lessons/{id}/` | просмотр, изменение, удаление урока |
| GET | `/api/payments/` | список платежей с фильтрами и сортировкой |

Урок связан с курсом через обязательное поле `course` (ID курса). Поля `preview` принимают загрузку файла; в Postman для них используйте `form-data`.

## Проверка в Postman

Импортируйте коллекцию `postman/LMS.postman_collection.json` в Postman, запустите сервер и выполните запросы по порядку. Коллекция проверяет создание, получение, изменение и удаление курсов и уроков.

Пример создания курса:

```json
{"title":"Django с нуля","description":"Основы разработки на Django"}
```

Пример создания урока:

```json
{"course":1,"title":"Первый урок","description":"Введение","video_url":"https://example.com/video"}
```

Для картинок отправляйте запрос как `multipart/form-data`. SQLite используется по умолчанию. Авторизация и права на изменение ресурсов не включены согласно условию задания.

## Платежи

Чтобы добавить в базу учебные примеры платежей, выполните:

```powershell
python manage.py create_sample_payments
```

Список платежей можно сортировать по дате параметром `ordering=payment_date` или `ordering=-payment_date`. Доступны фильтры `course` и `lesson` по ID, а также `payment_method` со значениями `cash` или `transfer`. Например: `/api/payments/?payment_method=transfer&ordering=-payment_date`.
