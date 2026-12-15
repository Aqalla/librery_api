# Библиотека — REST API на Django + DRF

Учебный проект: REST API для системы управления библиотекой с документацией Swagger.

## Стек

- Python 3.13, Django 6.1, Django REST Framework 3.18
- drf-spectacular 0.30 (Swagger UI с тёплой темой)
- django-filter 26 (фильтрация)
- SQLite
- pytest + pytest-django (плюс классические `APITestCase` и `TestCase`)

## Структура

```
config/          — настройки и корневые URL проекта
library/         — приложение: модели, сериализаторы, viewsets, фильтры, валидаторы, тесты, seed
templates/       — кастомный шаблон swagger_ui.html (только подключение CSS)
static/          — swagger.css: тёплая тема для Swagger UI
db.sqlite3       — заполненная база данных SQLite
pytest.ini       — настройки pytest-django
```

## Модели

- **Category** — категории книг (название, описание)
- **Author** — авторы (ФИО, год рождения, биография)
- **Book** — книги (название, автор → Author, категория → Category, год, ISBN, аннотация, число экземпляров)
- **Reader** — читатели (ФИО, email, телефон, дата регистрации)
- **Loan** — выдачи книг (книга → Book, читатель → Reader, дата выдачи,
  срок возврата, дата возврата)

Связи `Book → Author` и `Book → Category` — `ForeignKey` с `PROTECT`:
удалить автора или категорию, у которых есть книги, нельзя — API вернёт **409 Conflict**
с текстом «Нельзя удалить: есть связанные книги (N).» Аналогично 409 возвращают
DELETE книги или читателя, у которых есть выдачи.

## API

| Метод | URL | Описание |
|---|---|---|
| GET/POST | `/api/books/` | список / создание книг |
| GET/PUT/PATCH/DELETE | `/api/books/{id}/` | операции с книгой |
| GET/POST | `/api/authors/` | авторы |
| GET/POST | `/api/categories/` | категории |
| GET/POST | `/api/readers/` | читатели |
| GET/POST | `/api/loans/` | выдачи книг |
| GET/PUT/PATCH/DELETE | `/api/loans/{id}/` | операции с выдачей; возврат — `PATCH {"returned_at": "ГГГГ-ММ-ДД"}` |

- Главная страница `/` перенаправляет на Swagger UI
- Swagger UI: http://127.0.0.1:8000/swagger/
- OpenAPI-схема: http://127.0.0.1:8000/api/schema/
- Админка: http://127.0.0.1:8000/admin/ (учебный вход: `admin` / `admin123`)

## Пагинация

Все списки возвращаются постранично:

```json
{"count": 21, "next": "...?page=2", "previous": null, "results": [...]}
```

По умолчанию 10 записей на страницу; `?page_size=` — до 100, `?page=` — номер страницы.

## Поиск и фильтры

- `?search=` — полнотекстовый поиск **без учёта регистра, включая кириллицу**
  (в SQLite переопределена функция `like` через сигнал `connection_created`,
  см. `library/apps.py`).
- Книги: `?author=`, `?category=`, `?year=`, `?year_min=`, `?year_max=`,
  `?in_stock=true|false`, `?title=` (частичное совпадение).
- Авторы: `?name=`, `?birth_year=`, `?birth_year_min=`, `?birth_year_max=`.
- Категории: `?name=`.
- Читатели: `?last_name=`, `?email=`, `?registered_from=`, `?registered_to=`, `?registered_at=` (ГГГГ-ММ-ДД).
- Выдачи: `?book=`, `?reader=`, `?returned_at=`, `?returned=true|false` (на руках).
- `?ordering=` — сортировка (допустимые поля перечислены в описании каждого
  endpoint в Swagger; неизвестное поле игнорируется — стандартное поведение DRF).
- Невалидное значение фильтра → **400 Bad Request**, а не 500 и не «молча».

## Валидация и нормализация

- **ISBN** (`library/validators.py`): принимаются ISBN-10 и ISBN-13, с дефисами
  или без; проверяются длина (ровно 10 или 13) и контрольная сумма
  (ISBN-10 — mod 11 с X, ISBN-13 — веса 1/3 mod 10). В БД хранится
  нормализованный вид (только цифры/X, верхний регистр), уникальность — по нему.
- **Уникальность без учёта регистра** (Unicode casefold): `Author.name`,
  `Category.name`, `Reader.email`, `Book.isbn`. Email читателя
  сохраняется в нижнем регистре.
- **Годы**: `birth_year` — 1000…текущий год; `Book.year` — 1000…текущий+1.
- **`available_copies`**: 0…10000.
- **Телефон**: пусто или `+?[0-9\s\-()]{7,20}`.
- Строковые поля обрезаются от пробелов; строка из одних пробелов → 400;
  имя автора — минимум 2 символа.
- Те же правила продублированы `validators=[...]` на уровне моделей,
  поэтому админка тоже не пропускает мусор.

## Выдачи книг (Loan)

- `POST /api/loans/` — выдача: `available_copies` книги уменьшается на 1
  в транзакции; при `available_copies = 0` → 400 «Нет доступных экземпляров».
- `PATCH /api/loans/{id}/` с `{"returned_at": "..."}` — возврат:
  остаток увеличивается на 1 (повторный PATCH не накручивает дважды).
- `due_date` не может быть раньше сегодняшней даты при создании.
- Seed создаёт 4 выдачи (2 возвращены, 2 на руках) и суперпользователя
  `admin` / `admin123`, если его ещё нет.

## Swagger / OpenAPI

- 4 тега: «Книги», «Авторы», «Категории», «Читатели» — у каждой операции
  русские `summary`/`description`, примеры валидных POST-запросов
  (`OpenApiExample`) и пример ошибки 400, ответы 400/404 документированы,
  у DELETE авторов и категорий — 409.
- `SPECTACULAR_SETTINGS`: подробное описание API, описания тегов,
  `SWAGGER_UI_SETTINGS` (`persistAuthorization`, `displayRequestDuration`, `filter`).
- Генерация схемы без предупреждений:
  `python manage.py spectacular --file s.yml`.

## Запуск

```bash
cd library_api

# 1. Виртуальное окружение и зависимости (версии зафиксированы)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Миграции и тестовые данные (команда идемпотентна)
python manage.py migrate
python manage.py seed

# 3. Суперпользователь для админки
python manage.py createsuperuser   # или используйте admin / admin123

# 4. Сервер
python manage.py runserver
```

Открыть http://127.0.0.1:8000/ — переход на Swagger UI.

## Тесты

Три подхода, все зелёные:

```bash
pytest                  # 112 тестов: APITestCase + TestCase + pytest-функции
python manage.py test   # 108 unittest-тестов (pytest-функции не собираются)
```

Покрытие: CRUD (200/201/200/200/204), 404, 400 на невалидные и отсутствующие
поля, 409 при удалении защищённых объектов, кириллический поиск в разных
регистрах, ISBN (валидный/невалидная сумма/дубль с дефисами), уникальность
без учёта регистра, граничные значения (годы, копии, телефон), пагинация,
все новые фильтры, 400 на мусорный фильтр, unit-тесты валидаторов
(`ISBNValidatorModelTest`, `subTest`).

## Примеры запросов (curl)

```bash
# Список книг (первая страница)
curl "http://127.0.0.1:8000/api/books/"

# Поиск по кириллице в любом регистре
curl "http://127.0.0.1:8000/api/books/?search=ТОЛСТОЙ"

# Фильтры: в наличии, диапазон лет, по автору
curl "http://127.0.0.1:8000/api/books/?in_stock=true&year_min=1900"
curl "http://127.0.0.1:8000/api/books/?author=1"

# Создание книги (ISBN можно писать с дефисами — сохранится нормализованным)
curl -X POST "http://127.0.0.1:8000/api/books/" \
  -H "Content-Type: application/json" \
  -d '{"title":"Новая книга","author":1,"category":1,"year":2020,"isbn":"978-5-99912-345-9","available_copies":3}'

# Удаление автора с книгами → 409
curl -X DELETE "http://127.0.0.1:8000/api/authors/1/"
```

## Как показать преподавателю

1. `python manage.py runserver` → http://127.0.0.1:8000/ открывает Swagger UI.
2. В Swagger: тег «Книги» → `GET /api/books/` → Try it out → видна пагинация
   (`count/next/previous/results`). Выполнить `?search=ТОЛСТОЙ` — книги находятся.
3. `POST /api/books/` с примером из запроса — книга создаётся, ISBN нормализуется.
4. Повторить POST с тем же ISBN в другом формате — 400 «уже существует».
5. `DELETE /api/authors/{id}` автора с книгами — 409 Conflict.
6. Показать фильтры: `?in_stock=false` — книги с нулевым остатком.
7. `/admin/` — все 4 модели, список по 25 записей, readonly «Дата регистрации».
8. `pytest` — 100 зелёных тестов; `python manage.py spectacular --file s.yml` — схема без предупреждений.
