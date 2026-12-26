# LMS API

Учебный backend для LMS на Django и Django REST Framework. Пользователь входит по email, а API использует JWT-токены.

Используется PostgreSQL. Настройки проекта читаются из файла `.env` или переменных окружения. Файл `.env` не добавляется в Git.

## Запуск

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py create_moderator_group
python manage.py runserver
```

Для документации откройте Swagger UI по адресу `/api/docs/` или ReDoc по адресу `/api/redoc/`. OpenAPI-схема доступна в JSON по адресу `/api/schema/`.

## Фоновые задачи

Скопируйте настройки Redis и почты из `.env.example` в `.env`. Запустите Redis по адресу из настроек и выполните `python manage.py migrate`. В двух отдельных терминалах с активным окружением запустите следующие команды.

```powershell
celery -A config worker -l INFO --pool=solo
```

```powershell
celery -A config beat -l INFO
```

После первой успешной правки курса через PUT или PATCH задача отправляет каждому активному подписчику отдельное письмо. Если с предыдущей правки прошло меньше четырёх часов, письмо пропускается. Отсчёт начинается заново при каждой правке.

По умолчанию письма видны в терминале worker. Для доставки укажите `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`, адрес SMTP, порт, TLS, учётные данные и отправителя в `.env`. Перезапустите worker.

Каждый день в 03:00 по Екатеринбургу Beat запускает подсчёт активных аккаунтов без входа более 30 дней. Для пользователей без входов учитывается дата регистрации. Результат доступен в журнале worker. Аккаунты остаются активными.

## API

| Метод | URL | Действие |
|---|---|---|
| GET, POST | `/api/courses/` | список курсов, создание |
| GET, PUT, PATCH, DELETE | `/api/courses/{id}/` | просмотр, изменение, удаление курса |
| GET, POST | `/api/lessons/` | список уроков, создание |
| GET, PUT, PATCH, DELETE | `/api/lessons/{id}/` | просмотр, изменение, удаление урока |
| POST | `/api/subscriptions/toggle/` | добавить или удалить подписку на курс |
| GET | `/api/payments/` | список платежей с фильтрами и сортировкой |
| POST | `/api/payments/stripe/checkout/` | создать Stripe Checkout для платного курса или урока |
| POST | `/api/token/` | получение пары JWT-токенов по email и паролю |
| POST | `/api/token/refresh/` | обновление access-токена по refresh-токену |
| GET | `/api/users/` | список пользователей (нужен токен) |
| POST | `/api/users/` | регистрация пользователя без токена |
| GET, PUT, PATCH, DELETE | `/api/users/{id}/` | просмотр и изменение пользователя (нужен токен) |

Урок связан с курсом через обязательное поле `course` (ID курса). Поля `preview` принимают загрузку файла; в Postman для них используйте `form-data`.

## Проверка в Postman

Импортируйте коллекцию `postman/LMS.postman_collection.json` в Postman, запустите сервер и выполните запросы по порядку. Сначала коллекция зарегистрирует пользователя и получит JWT, затем проверит запрет запроса без токена и CRUD курсов/уроков владельца.

Пример создания курса:

```json
{"title":"Django с нуля","description":"Основы разработки на Django","price":"1500.00"}
```

Пример создания урока:

```json
{"course":1,"title":"Первый урок","description":"Введение","video_url":"https://www.youtube.com/watch?v=example","price":"500.00"}
```

Для картинок отправляйте запрос как `multipart/form-data`.

## Ссылки, подписки и страницы

В названиях и описаниях курсов и уроков разрешены ссылки только на `youtube.com` и `www.youtube.com`. Поле `video_url` принимает адреса этих сайтов с HTTP или HTTPS.

Отправьте POST с JWT на `/api/subscriptions/toggle/` и телом `{"course": 1}`. Первый запрос добавит подписку, повторный удалит её. В ответе курса поле `is_subscribed` показывает состояние подписки текущего пользователя.

Списки курсов и уроков возвращают `count`, `next`, `previous` и `results`. По умолчанию на странице 5 элементов. Параметры `page` и `page_size` задают номер и размер страницы, максимум 50 элементов.

## Оплата через Stripe

Укажите в `.env` тестовый секретный ключ Stripe из раздела Developers → API keys. Значение начинается с `sk_test_`. Заполните `STRIPE_SUCCESS_URL` и `STRIPE_CANCEL_URL` адресами страниц, куда Stripe вернёт пользователя после оплаты или отмены. В адресе успешного возврата передайте `session_id={CHECKOUT_SESSION_ID}`. Учебная интеграция использует валюту `rub`.

Курс и урок получают поле `price` в рублях. Отправьте авторизованный запрос POST на `/api/payments/stripe/checkout/` с ID одного материала:

```json
{"course":1}
```

Для оплаты урока укажите `{"lesson": 1}`. Материал должен иметь положительную цену. Сервер создаёт продукт, цену и Checkout Session в Stripe. Цена передаётся в минимальных единицах валюты, поэтому сумма умножается на 100. В ответе сохраняются ID продукта, цены и сессии, сумма платежа и ссылка `payment_url`. При ошибке Stripe API возвращает понятное описание с кодом 502. Если ключ или URL возврата не настроены, вернётся 503.

Оплата тестовыми картами работает только с тестовым ключом Stripe. Статус платежа автоматически не обновляется, так как эта учебная интеграция не использует вебхуки. Реализация использует последовательность создания продукта, цены и Checkout Session из документации [Stripe Products](https://docs.stripe.com/api/products/create), [Stripe Prices](https://docs.stripe.com/api/prices/create) и [Stripe Checkout Sessions](https://docs.stripe.com/api/checkout/sessions/create). Суммы Stripe передаются в минимальных единицах валюты согласно [правилам валют](https://docs.stripe.com/currencies).

## Тесты

```powershell
python -m pip install -r requirements-dev.txt
python -m coverage run manage.py test --settings=config.test_settings
python -m coverage report
```

Для тестов используется отдельная база SQLite в памяти. Основные настройки проекта используют PostgreSQL. Отчёт о покрытии сохранён в `coverage.txt`.

Для регистрации отправьте POST на `/api/users/` с email, паролем и, при необходимости, полями профиля. Пароль сохраняется в хэшированном виде через `create_user`. Затем получите токен запросом POST на `/api/token/` с email и паролем. Передавайте access-токен в заголовке `Authorization: Bearer <токен>`. POST-регистрация и получение/обновление токена доступны без авторизации; остальные API-эндпоинты требуют токен.

Перед запуском скопируйте `.env.example` в `.env` и укажите пароль пользователя PostgreSQL в `DB_PASSWORD`. База `lms` должна быть создана в PostgreSQL. Можно также задавать эти переменные в системе без файла `.env`.

При создании курса или урока владельцем автоматически становится текущий пользователь. Обычный пользователь видит, меняет и удаляет только свои материалы. Модератор видит и меняет любые курсы и уроки, но не может создавать или удалять их. Чтобы назначить модератора, сначала выполните `python manage.py create_moderator_group`, затем добавьте пользователя в группу «Модераторы» через `/admin/`.

Проверка модератора в Postman: зарегистрируйте второго пользователя через POST `/api/users/`, назначьте ему группу через админку и получите его токен через `/api/token/`. В переменных коллекции укажите этот access-токен в `moderator_access_token`, затем выполните запросы из раздела проверки модератора: GET и PATCH чужого курса/урока должны пройти, POST и DELETE должны вернуть `403`. Чтобы проверить владельца, зарегистрируйте обычного второго пользователя, получите его токен и запросите объект, созданный первым: эндпоинт вернет `404`.

## Платежи

Чтобы добавить в базу учебные примеры платежей, выполните:

```powershell
python manage.py create_sample_payments
```

Список платежей можно сортировать по дате параметром `ordering=payment_date` или `ordering=-payment_date`. Доступны фильтры `course` и `lesson` по ID, а также `payment_method` со значениями `cash`, `transfer` и `stripe`. Например: `/api/payments/?payment_method=transfer&ordering=-payment_date` (также нужен JWT-токен).
