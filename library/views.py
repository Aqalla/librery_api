from django.db import transaction
from django.db.models import Count
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import viewsets
from rest_framework.exceptions import APIException
from rest_framework.filters import OrderingFilter, SearchFilter

from .filters import (
    AuthorFilter,
    BookFilter,
    CategoryFilter,
    LoanFilter,
    ReaderFilter,
)
from .models import Author, Book, Category, Loan, Reader
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    CategorySerializer,
    LoanSerializer,
    ReaderSerializer,
)


class Conflict(APIException):
    status_code = 409
    default_detail = 'Конфликт.'
    default_code = 'conflict'


RESPONSE_400 = OpenApiResponse(
    response=OpenApiTypes.OBJECT,
    description='Ошибка валидации (400).',
    examples=[OpenApiExample(
        name='Пример ошибки валидации',
        value={'isbn': ['ISBN-13: неверная контрольная сумма.']},
    )],
)
RESPONSE_404 = OpenApiResponse(
    response=OpenApiTypes.OBJECT,
    description='Объект не найден (404). Пример: {"detail": "Не найдено."}',
)
RESPONSE_409 = OpenApiResponse(
    response=OpenApiTypes.OBJECT,
    description='Нельзя удалить: есть связанные книги (409). Пример: {"detail": "Нельзя удалить: есть связанные книги (2)."}',
)


def _search_param(description):
    return OpenApiParameter(
        name='search', type=str, location=OpenApiParameter.QUERY,
        required=False, description=description,
    )


def _ordering_param(fields):
    return OpenApiParameter(
        name='ordering', type=str, location=OpenApiParameter.QUERY,
        required=False,
        description=f'Сортировка по полю (через запятую, префикс "-" — по убыванию). Допустимые поля: {fields}.',
    )


def _page_params():
    return [
        OpenApiParameter(
            name='page', type=int, location=OpenApiParameter.QUERY,
            required=False, description='Номер страницы.',
        ),
        OpenApiParameter(
            name='page_size', type=int, location=OpenApiParameter.QUERY,
            required=False, description='Размер страницы (по умолчанию 10, максимум 100).',
        ),
    ]


@extend_schema_view(
    list=extend_schema(
        summary='Список категорий',
        description='Возвращает страницу с категориями. Поддерживает поиск (?search=), фильтр ?name= и сортировку ?ordering=name.',
        tags=['Категории'],
        parameters=[
            _search_param('Поиск по названию и описанию (без учёта регистра).'),
            OpenApiParameter(name='name', type=str, location=OpenApiParameter.QUERY,
                             required=False, description='Фильтр по названию (частичное совпадение).'),
            _ordering_param('name, id'),
            *_page_params(),
        ],
        responses={200: CategorySerializer(many=True), 400: RESPONSE_400},
    ),
    create=extend_schema(
        summary='Создать категорию',
        description='Создаёт новую категорию. Название уникально без учёта регистра.',
        tags=['Категории'],
        request=CategorySerializer,
        responses={201: CategorySerializer, 400: RESPONSE_400},
        examples=[OpenApiExample(
            name='Валидная категория',
            value={'name': 'Поэзия', 'description': 'Стихи и поэмы'},
            request_only=True,
        )],
    ),
    retrieve=extend_schema(
        summary='Получить категорию', description='Возвращает категорию по ID.',
        tags=['Категории'], responses={200: CategorySerializer, 404: RESPONSE_404},
    ),
    update=extend_schema(
        summary='Полностью обновить категорию', description='PUT — обновляет все поля.',
        tags=['Категории'], request=CategorySerializer,
        responses={200: CategorySerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    partial_update=extend_schema(
        summary='Частично обновить категорию', description='PATCH — обновляет переданные поля.',
        tags=['Категории'], request=CategorySerializer,
        responses={200: CategorySerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    destroy=extend_schema(
        summary='Удалить категорию',
        description='Удаляет категорию. Если у категории есть книги — вернёт 409 Conflict.',
        tags=['Категории'],
        responses={204: None, 404: RESPONSE_404, 409: RESPONSE_409},
    ),
)
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.annotate(books_count=Count('books'))
    serializer_class = CategorySerializer
    filterset_class = CategoryFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'id']
    ordering = ['name']

    def perform_destroy(self, instance):
        count = instance.books.count()
        if count:
            raise Conflict(detail=f'Нельзя удалить: есть связанные книги ({count}).')
        instance.delete()


@extend_schema_view(
    list=extend_schema(
        summary='Список авторов',
        description='Возвращает страницу с авторами. Поиск (?search=), фильтры ?name=, ?birth_year=, ?birth_year_min=, ?birth_year_max=, сортировка ?ordering=name.',
        tags=['Авторы'],
        parameters=[
            _search_param('Поиск по ФИО и биографии (без учёта регистра).'),
            OpenApiParameter(name='name', type=str, location=OpenApiParameter.QUERY,
                             required=False, description='Фильтр по ФИО (частичное совпадение).'),
            OpenApiParameter(name='birth_year', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='Точный год рождения.'),
            OpenApiParameter(name='birth_year_min', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='Год рождения, не раньше (>=).'),
            OpenApiParameter(name='birth_year_max', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='Год рождения, не позже (<=).'),
            _ordering_param('name, birth_year, id'),
            *_page_params(),
        ],
        responses={200: AuthorSerializer(many=True), 400: RESPONSE_400},
    ),
    create=extend_schema(
        summary='Создать автора',
        description='Создаёт нового автора. ФИО уникально без учёта регистра, минимум 2 символа.',
        tags=['Авторы'],
        request=AuthorSerializer,
        responses={201: AuthorSerializer, 400: RESPONSE_400},
        examples=[OpenApiExample(
            name='Валидный автор',
            value={'name': 'Михаил Булгаков', 'birth_year': 1891, 'biography': 'Русский писатель, автор «Мастера и Маргариты».'},
            request_only=True,
        )],
    ),
    retrieve=extend_schema(
        summary='Получить автора', description='Возвращает автора по ID.',
        tags=['Авторы'], responses={200: AuthorSerializer, 404: RESPONSE_404},
    ),
    update=extend_schema(
        summary='Полностью обновить автора', description='PUT — обновляет все поля.',
        tags=['Авторы'], request=AuthorSerializer,
        responses={200: AuthorSerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    partial_update=extend_schema(
        summary='Частично обновить автора', description='PATCH — обновляет переданные поля.',
        tags=['Авторы'], request=AuthorSerializer,
        responses={200: AuthorSerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    destroy=extend_schema(
        summary='Удалить автора',
        description='Удаляет автора. Если у автора есть книги — вернёт 409 Conflict.',
        tags=['Авторы'],
        responses={204: None, 404: RESPONSE_404, 409: RESPONSE_409},
    ),
)
class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.annotate(books_count=Count('books'))
    serializer_class = AuthorSerializer
    filterset_class = AuthorFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['name', 'biography']
    ordering_fields = ['name', 'birth_year', 'id']
    ordering = ['name']

    def perform_destroy(self, instance):
        count = instance.books.count()
        if count:
            raise Conflict(detail=f'Нельзя удалить: есть связанные книги ({count}).')
        instance.delete()


@extend_schema_view(
    list=extend_schema(
        summary='Список книг',
        description='Возвращает страницу с книгами. Поиск (?search=) по названию, ISBN, автору и категории; фильтры: ?author=, ?category=, ?year=, ?year_min=, ?year_max=, ?in_stock=, ?title=; сортировка ?ordering=title.',
        tags=['Книги'],
        parameters=[
            _search_param('Поиск по названию, ISBN, автору и категории (без учёта регистра).'),
            OpenApiParameter(name='author', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='ID автора.'),
            OpenApiParameter(name='category', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='ID категории.'),
            OpenApiParameter(name='year', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='Точный год издания.'),
            OpenApiParameter(name='year_min', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='Год издания, не раньше (>=).'),
            OpenApiParameter(name='year_max', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='Год издания, не позже (<=).'),
            OpenApiParameter(name='in_stock', type=bool, location=OpenApiParameter.QUERY,
                             required=False, description='true — только книги в наличии (available_copies > 0), false — только отсутствующие.'),
            OpenApiParameter(name='title', type=str, location=OpenApiParameter.QUERY,
                             required=False, description='Фильтр по названию (частичное совпадение).'),
            _ordering_param('title, year, author__name, category__name, id'),
            *_page_params(),
        ],
        responses={200: BookSerializer(many=True), 400: RESPONSE_400},
    ),
    create=extend_schema(
        summary='Создать книгу',
        description='Создаёт книгу. ISBN принимается в виде ISBN-10 или ISBN-13 (с дефисами или без), проверяется контрольная сумма и нормализуется (только цифры/X). Уникальность ISBN — без учёта форматирования.',
        tags=['Книги'],
        request=BookSerializer,
        responses={201: BookSerializer, 400: RESPONSE_400},
        examples=[
            OpenApiExample(
                name='Валидная книга',
                value={
                    'title': 'Мастер и Маргарита',
                    'author': 1,
                    'category': 1,
                    'year': 1967,
                    'isbn': '978-5-17-08715-82',
                    'description': 'Роман Михаила Булгакова.',
                    'available_copies': 5,
                },
                request_only=True,
            ),
        ],
    ),
    retrieve=extend_schema(
        summary='Получить книгу', description='Возвращает книгу по ID.',
        tags=['Книги'], responses={200: BookSerializer, 404: RESPONSE_404},
    ),
    update=extend_schema(
        summary='Полностью обновить книгу', description='PUT — обновляет все поля.',
        tags=['Книги'], request=BookSerializer,
        responses={200: BookSerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    partial_update=extend_schema(
        summary='Частично обновить книгу', description='PATCH — обновляет переданные поля.',
        tags=['Книги'], request=BookSerializer,
        responses={200: BookSerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    destroy=extend_schema(
        summary='Удалить книгу',
        description='Удаляет книгу. Если по книге есть выдачи — вернёт 409 Conflict.',
        tags=['Книги'],
        responses={
            204: None, 404: RESPONSE_404,
            409: OpenApiResponse(
                response=OpenApiTypes.OBJECT,
                description='Нельзя удалить: есть связанные выдачи (409).',
            ),
        },
    ),
)
class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.select_related('author', 'category').all()
    serializer_class = BookSerializer
    filterset_class = BookFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['title', 'isbn', 'description', 'author__name', 'category__name']
    ordering_fields = ['title', 'year', 'author__name', 'category__name', 'id']
    ordering = ['title']

    def perform_destroy(self, instance):
        count = instance.loans.count()
        if count:
            raise Conflict(detail=f'Нельзя удалить: есть связанные выдачи ({count}).')
        instance.delete()


@extend_schema_view(
    list=extend_schema(
        summary='Список читателей',
        description='Возвращает страницу с читателями. Поиск (?search=), фильтры ?last_name=, ?email=, ?registered_from=, ?registered_to= (формат ГГГГ-ММ-ДД), сортировка ?ordering=last_name.',
        tags=['Читатели'],
        parameters=[
            _search_param('Поиск по ФИО, email и телефону (без учёта регистра).'),
            OpenApiParameter(name='last_name', type=str, location=OpenApiParameter.QUERY,
                             required=False, description='Фильтр по фамилии (частичное совпадение).'),
            OpenApiParameter(name='email', type=str, location=OpenApiParameter.QUERY,
                             required=False, description='Фильтр по email (точное совпадение).'),
            OpenApiParameter(name='registered_from', type=str, location=OpenApiParameter.QUERY,
                             required=False, description='Дата регистрации, не раньше (>=, ГГГГ-ММ-ДД).'),
            OpenApiParameter(name='registered_to', type=str, location=OpenApiParameter.QUERY,
                             required=False, description='Дата регистрации, не позже (<=, ГГГГ-ММ-ДД).'),
            _ordering_param('last_name, first_name, registered_at, id'),
            *_page_params(),
        ],
        responses={200: ReaderSerializer(many=True), 400: RESPONSE_400},
    ),
    create=extend_schema(
        summary='Зарегистрировать читателя',
        description='Создаёт читателя. Email уникален без учёта регистра и сохраняется в нижнем регистре.',
        tags=['Читатели'],
        request=ReaderSerializer,
        responses={201: ReaderSerializer, 400: RESPONSE_400},
        examples=[OpenApiExample(
            name='Валидный читатель',
            value={
                'last_name': 'Козлов', 'first_name': 'Андрей', 'middle_name': 'Павлович',
                'email': 'kozlov@example.com', 'phone': '+7 (900) 777-88-99',
            },
            request_only=True,
        )],
    ),
    retrieve=extend_schema(
        summary='Получить читателя', description='Возвращает читателя по ID.',
        tags=['Читатели'], responses={200: ReaderSerializer, 404: RESPONSE_404},
    ),
    update=extend_schema(
        summary='Полностью обновить читателя', description='PUT — обновляет все поля.',
        tags=['Читатели'], request=ReaderSerializer,
        responses={200: ReaderSerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    partial_update=extend_schema(
        summary='Частично обновить читателя', description='PATCH — обновляет переданные поля.',
        tags=['Читатели'], request=ReaderSerializer,
        responses={200: ReaderSerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    destroy=extend_schema(
        summary='Удалить читателя',
        description='Удаляет читателя. Если у читателя есть выдачи — вернёт 409 Conflict.',
        tags=['Читатели'],
        responses={
            204: None, 404: RESPONSE_404,
            409: OpenApiResponse(
                response=OpenApiTypes.OBJECT,
                description='Нельзя удалить: есть связанные выдачи (409).',
            ),
        },
    ),
)
class ReaderViewSet(viewsets.ModelViewSet):
    queryset = Reader.objects.all()
    serializer_class = ReaderSerializer
    filterset_class = ReaderFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['last_name', 'first_name', 'middle_name', 'email', 'phone']
    ordering_fields = ['last_name', 'first_name', 'registered_at', 'id']
    ordering = ['last_name']

    def perform_destroy(self, instance):
        count = instance.loans.count()
        if count:
            raise Conflict(detail=f'Нельзя удалить: есть связанные выдачи ({count}).')
        instance.delete()


RESPONSE_409_LOAN = OpenApiResponse(
    response=OpenApiTypes.OBJECT,
    description='Конфликт (409): недостаточно экземпляров или связанная запись.',
)


@extend_schema_view(
    list=extend_schema(
        summary='Список выдач',
        description='Возвращает страницу с выдачами книг. Поиск (?search=) по названию книги, фамилии и email читателя; фильтры: ?book=, ?reader=, ?returned_at= (ГГГГ-ММ-ДД), ?returned=true|false; сортировка ?ordering=borrowed_at.',
        tags=['Выдачи'],
        parameters=[
            _search_param('Поиск по книге, читателю (фамилия, email) — без учёта регистра.'),
            OpenApiParameter(name='book', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='ID книги.'),
            OpenApiParameter(name='reader', type=int, location=OpenApiParameter.QUERY,
                             required=False, description='ID читателя.'),
            OpenApiParameter(name='returned_at', type=str, location=OpenApiParameter.QUERY,
                             required=False, description='Дата возврата (ГГГГ-ММ-ДД).'),
            OpenApiParameter(name='returned', type=bool, location=OpenApiParameter.QUERY,
                             required=False, description='true — только возвращённые, false — только на руках.'),
            _ordering_param('borrowed_at, due_date, returned_at, id'),
            *_page_params(),
        ],
        responses={200: LoanSerializer(many=True), 400: RESPONSE_400},
    ),
    create=extend_schema(
        summary='Выдать книгу читателю',
        description='Создаёт выдачу: уменьшает available_copies книги на 1 (400, если экземпляров нет). Срок возврата не может быть раньше сегодняшней даты.',
        tags=['Выдачи'],
        request=LoanSerializer,
        responses={201: LoanSerializer, 400: RESPONSE_400},
        examples=[OpenApiExample(
            name='Валидная выдача',
            value={'book': 1, 'reader': 1, 'due_date': '2026-12-30'},
            request_only=True,
        )],
    ),
    retrieve=extend_schema(
        summary='Получить выдачу', description='Возвращает выдачу по ID.',
        tags=['Выдачи'], responses={200: LoanSerializer, 404: RESPONSE_404},
    ),
    update=extend_schema(
        summary='Полностью обновить выдачу', description='PUT — обновляет все поля. При первом указании returned_at остаток книги увеличивается на 1.',
        tags=['Выдачи'], request=LoanSerializer,
        responses={200: LoanSerializer, 400: RESPONSE_400, 404: RESPONSE_404},
    ),
    partial_update=extend_schema(
        summary='Частично обновить выдачу (возврат книги)',
        description='PATCH — обновляет переданные поля. Чтобы вернуть книгу, передайте {"returned_at": "ГГГГ-ММ-ДД"} — остаток книги увеличится на 1.',
        tags=['Выдачи'], request=LoanSerializer,
        responses={200: LoanSerializer, 400: RESPONSE_400, 404: RESPONSE_404},
        examples=[OpenApiExample(
            name='Возврат книги',
            value={'returned_at': '2026-12-20'},
            request_only=True,
        )],
    ),
    destroy=extend_schema(
        summary='Удалить выдачу', description='Удаляет запись о выдаче по ID.',
        tags=['Выдачи'],
        responses={204: None, 404: RESPONSE_404, 409: RESPONSE_409_LOAN},
    ),
)
class LoanViewSet(viewsets.ModelViewSet):
    queryset = Loan.objects.select_related('book', 'reader').all()
    serializer_class = LoanSerializer
    filterset_class = LoanFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['book__title', 'reader__last_name', 'reader__email']
    ordering_fields = ['borrowed_at', 'due_date', 'returned_at', 'id']
    ordering = ['-borrowed_at']

    def perform_create(self, serializer):
        with transaction.atomic():
            book = serializer.validated_data['book']
            book.available_copies -= 1
            book.save(update_fields=['available_copies'])
            serializer.save()

    def perform_update(self, serializer):
        instance = serializer.instance
        was_returned = instance.returned_at is not None
        with transaction.atomic():
            serializer.save()
            if not was_returned and instance.returned_at is not None:
                book = instance.book
                book.available_copies += 1
                book.save(update_fields=['available_copies'])
