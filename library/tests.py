import datetime

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Author, Book, Category, Loan, Reader
from .validators import validate_isbn, validate_phone


def make_category(name='Детективы'):
    return Category.objects.create(name=name)


def make_author(name='Агата Кристи'):
    return Author.objects.create(name=name, birth_year=1890)


def make_book(**kwargs):
    import uuid
    if kwargs.get('author') is None:
        kwargs['author'] = make_author()
    if kwargs.get('category') is None:
        kwargs['category'] = make_category()
    defaults = dict(
        title='Убийство в Восточном экспрессе',
        year=1934,
        isbn='9785170' + uuid.uuid4().hex[:9],
        description='Классический детектив',
        available_copies=5,
    )
    defaults.update(kwargs)
    return Book.objects.create(**defaults)


def make_reader(**kwargs):
    defaults = dict(
        last_name='Иванов', first_name='Иван', middle_name='Иванович',
        email='ivanov@example.com', phone='+79001112233',
    )
    defaults.update(kwargs)
    return Reader.objects.create(**defaults)


class CRUDTestMixin:
    resource = None
    factory = None
    list_url = None
    detail_url = None
    valid_data = None
    invalid_data = None
    missing_data = None
    search_field = None
    search_value = None

    def setUp(self):
        self.instance = self.factory()

    def test_list_returns_200(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_returns_201(self):
        response = self.client.post(self.list_url, self.valid_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_retrieve_returns_200(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_returns_200(self):
        data = dict(self.valid_data)
        data[self.update_field] = self.update_value
        response = self.client.put(self.detail_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_partial_update_returns_200(self):
        response = self.client.patch(
            self.detail_url, {self.update_field: self.update_value}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_returns_204(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_not_found_returns_404(self):
        response = self.client.get(self.detail_url_base + '999999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_invalid_data_returns_400(self):
        response = self.client.post(self.list_url, self.invalid_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_required_fields_returns_400(self):
        response = self.client.post(self.list_url, self.missing_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_search_returns_filtered_result(self):
        if not self.search_field:
            self.skipTest('поиск не настроен')
        response = self.client.get(self.list_url, {'search': self.search_value})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results'] if isinstance(response.data, dict) else response.data
        self.assertTrue(any(self.search_value.lower() in str(r).lower() for r in results))


class CategoryAPITest(CRUDTestMixin, APITestCase):
    factory = staticmethod(lambda: make_category('Фантастика'))
    list_url = '/api/categories/'
    detail_url_base = '/api/categories/'
    update_field = 'name'
    update_value = 'Новая категория'
    valid_data = {'name': 'Детективы', 'description': 'Криминальные романы'}
    invalid_data = {'name': ''}
    missing_data = {}
    search_field = 'name'
    search_value = 'Фантастика'

    def setUp(self):
        super().setUp()
        self.detail_url = f'/api/categories/{self.instance.pk}/'


class AuthorAPITest(CRUDTestMixin, APITestCase):
    factory = staticmethod(lambda: make_author('Рэй Брэдбери'))
    list_url = '/api/authors/'
    detail_url_base = '/api/authors/'
    update_field = 'name'
    update_value = 'Новый Автор'
    valid_data = {'name': 'Урсула К. Ле Гуин', 'birth_year': 1929, 'biography': 'Писательница'}
    invalid_data = {'name': 'X', 'birth_year': 'abc'}
    missing_data = {'name': ''}
    search_field = 'name'
    search_value = 'Брэдбери'

    def setUp(self):
        super().setUp()
        self.detail_url = f'/api/authors/{self.instance.pk}/'


class BookAPITest(CRUDTestMixin, APITestCase):
    factory = staticmethod(make_book)
    list_url = '/api/books/'
    detail_url_base = '/api/books/'
    update_field = 'title'
    update_value = 'Новое название'
    valid_data = None
    invalid_data = None
    missing_data = None

    def setUp(self):
        super().setUp()
        self.detail_url = f'/api/books/{self.instance.pk}/'
        author = make_author('Тестовый Автор')
        category = make_category('Тестовая категория')
        self.valid_data = {
            'title': 'Новая книга', 'author': author.pk, 'category': category.pk,
            'year': 2000, 'isbn': '9785170871407', 'description': 'Описание',
            'available_copies': 3,
        }
        self.invalid_data = {
            'title': 'Новая книга', 'author': author.pk, 'category': category.pk,
            'year': 3000, 'isbn': '1', 'available_copies': -1,
        }
        self.missing_data = {
            'author': author.pk, 'category': category.pk,
            'year': 2000, 'isbn': '9785170871414',
        }

    def test_filter_by_author(self):
        response = self.client.get(
            self.list_url, {'author': self.instance.author_id}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']
        self.assertTrue(all(b['author'] == self.instance.author_id for b in results))

    def test_filter_by_category(self):
        response = self.client.get(
            self.list_url, {'category': self.instance.category_id}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']
        self.assertTrue(all(b['category'] == self.instance.category_id for b in results))

    def test_search_returns_filtered_result(self):
        response = self.client.get(self.list_url, {'search': 'Восточном экспрессе'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']
        self.assertTrue(any('Восточном' in r['title'] for r in results))


class ReaderAPITest(CRUDTestMixin, APITestCase):
    factory = staticmethod(lambda: make_reader(last_name='Петров', email='petrov@example.com'))
    list_url = '/api/readers/'
    detail_url_base = '/api/readers/'
    update_field = 'last_name'
    update_value = 'Сидоров'
    valid_data = {
        'last_name': 'Сидоров', 'first_name': 'Пётр', 'middle_name': 'Петрович',
        'email': 'sidorov@example.com', 'phone': '+79003334455',
    }
    invalid_data = {
        'last_name': 'Сидоров', 'first_name': 'Пётр', 'email': 'не-email',
    }
    missing_data = {'email': 'only@example.com'}
    search_field = 'last_name'
    search_value = 'Петров'

    def setUp(self):
        super().setUp()
        self.detail_url = f'/api/readers/{self.instance.pk}/'


class ProtectedDeleteTest(APITestCase):
    """Пункт 1: DELETE автора/категории со связями → 409."""

    def test_delete_author_with_books_returns_409(self):
        author = make_author('Защищённый Автор')
        make_book(author=author, isbn='9785170871407')
        response = self.client.delete(f'/api/authors/{author.pk}/')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('связанные книги', response.data['detail'])
        self.assertTrue(Author.objects.filter(pk=author.pk).exists())

    def test_delete_category_with_books_returns_409(self):
        category = make_category('Защищённая категория')
        make_book(category=category, isbn='9785170871407')
        response = self.client.delete(f'/api/categories/{category.pk}/')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('связанные книги', response.data['detail'])
        self.assertTrue(Category.objects.filter(pk=category.pk).exists())

    def test_delete_author_without_books_returns_204(self):
        author = make_author('Свободный Автор')
        response = self.client.delete(f'/api/authors/{author.pk}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_category_without_books_returns_204(self):
        category = make_category('Свободная категория')
        response = self.client.delete(f'/api/categories/{category.pk}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class CyrillicSearchTest(APITestCase):
    """Пункт 2: поиск без учёта регистра для кириллицы."""

    def setUp(self):
        self.author = make_author('Лев Толстой')
        self.category = make_category('Художественная литература')
        self.book = make_book(
            title='Война и мир', author=self.author, category=self.category,
            isbn='9785170871407',
        )

    def _titles(self, response):
        return [b['title'] for b in response.data['results']]

    def test_search_lowercase_cyrillic(self):
        response = self.client.get('/api/books/', {'search': 'толстой'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('Война и мир', self._titles(response))

    def test_search_uppercase_cyrillic(self):
        response = self.client.get('/api/books/', {'search': 'ТОЛСТОЙ'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('Война и мир', self._titles(response))

    def test_search_mixed_case_title(self):
        for q in ('война', 'ВОЙНА', 'Война'):
            with self.subTest(query=q):
                response = self.client.get('/api/books/', {'search': q})
                self.assertIn('Война и мир', self._titles(response))

    def test_search_authors_cyrillic(self):
        response = self.client.get('/api/authors/', {'search': 'ТОЛСТОЙ'})
        names = [a['name'] for a in response.data['results']]
        self.assertIn('Лев Толстой', names)


class ISBNValidationTest(APITestCase):
    """Пункт 3: нормализация и контрольная сумма ISBN."""

    def setUp(self):
        self.author = make_author('Автор ISBN')
        self.category = make_category('Категория ISBN')

    def _payload(self, **overrides):
        data = {
            'title': 'Книга с ISBN', 'author': self.author.pk,
            'category': self.category.pk, 'year': 2000,
            'isbn': '9785170871407', 'available_copies': 1,
        }
        data.update(overrides)
        return data

    def test_valid_isbn13_normalized(self):
        response = self.client.post(
            '/api/books/', self._payload(isbn='978-5-17-08714-07'), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['isbn'], '9785170871407')

    def test_valid_isbn10_accepted(self):
        response = self.client.post(
            '/api/books/', self._payload(isbn='0-306-40615-2', title='Книга ISBN-10'),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['isbn'], '0306406152')

    def test_invalid_checksum_returns_400(self):
        response = self.client.post(
            '/api/books/', self._payload(isbn='9785170871404'), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_isbn_length_not_10_or_13_rejected(self):
        for bad_isbn in ('123456789012', '1234567890X1'):
            with self.subTest(isbn=bad_isbn):
                response = self.client.post(
                    '/api/books/', self._payload(isbn=bad_isbn), format='json'
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_wrong_length_returns_400(self):
        response = self.client.post(
            '/api/books/', self._payload(isbn='12345'), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_isbn_with_dashes_returns_400(self):
        self.client.post('/api/books/', self._payload(), format='json')
        response = self.client.post(
            '/api/books/',
            self._payload(title='Дубликат', isbn='978-5-17-08714-07'),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('ISBN', str(response.data))


class CaseInsensitiveUniquenessTest(APITestCase):
    """Пункт 2: уникальность без учёта регистра."""

    def test_duplicate_author_different_case(self):
        make_author('Лев Толстой')
        response = self.client.post(
            '/api/authors/', {'name': 'лев толстой'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('уже существует', str(response.data))

    def test_duplicate_category_different_case(self):
        make_category('Художественная литература')
        response = self.client.post(
            '/api/categories/', {'name': 'художественная ЛИТЕРАТУРА'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('уже существует', str(response.data))

    def test_duplicate_reader_email_different_case(self):
        make_reader(email='ivanov@example.com')
        response = self.client.post(
            '/api/readers/',
            {'last_name': 'Петров', 'first_name': 'Пётр', 'email': 'IVANOV@EXAMPLE.COM'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('уже существует', str(response.data))

    def test_reader_email_normalized_to_lowercase(self):
        response = self.client.post(
            '/api/readers/',
            {'last_name': 'Петров', 'first_name': 'Пётр', 'email': 'NEW@Example.COM'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], 'new@example.com')

    def test_patch_same_name_different_case_is_allowed(self):
        author = make_author('Лев Толстой')
        response = self.client.patch(
            f'/api/authors/{author.pk}/', {'name': 'лев толстой'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class FieldValidationTest(APITestCase):
    """Пункты 3–4: граничные значения валидации."""

    def setUp(self):
        self.author = make_author('Автор Валидации')
        self.category = make_category('Категория Валидации')

    def _book_payload(self, **overrides):
        data = {
            'title': 'Книга', 'author': self.author.pk, 'category': self.category.pk,
            'year': 2000, 'isbn': '9785170871407', 'available_copies': 1,
        }
        data.update(overrides)
        return data

    def test_birth_year_2500_rejected(self):
        response = self.client.post(
            '/api/authors/', {'name': 'Новый Автор', 'birth_year': 2500}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_birth_year_999_rejected(self):
        response = self.client.post(
            '/api/authors/', {'name': 'Новый Автор', 'birth_year': 999}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_birth_year_future_rejected(self):
        future = datetime.date.today().year + 1
        response = self.client.post(
            '/api/authors/', {'name': 'Автор Будущего', 'birth_year': future},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_birth_year_valid_accepted(self):
        current = datetime.date.today().year
        response = self.client.post(
            '/api/authors/', {'name': 'Новый Автор', 'birth_year': current}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_book_year_too_far_future_rejected(self):
        response = self.client.post(
            '/api/books/', self._book_payload(year=3000), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_available_copies_over_limit_rejected(self):
        response = self.client.post(
            '/api/books/', self._book_payload(available_copies=10001), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_available_copies_boundary_accepted(self):
        response = self.client.post(
            '/api/books/', self._book_payload(available_copies=10000, isbn='9785170871414'),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_phone_invalid_rejected(self):
        response = self.client.post(
            '/api/readers/',
            {'last_name': 'Петров', 'first_name': 'Пётр', 'email': 'petrov@example.com',
             'phone': 'abc!!!'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_phone_valid_accepted(self):
        response = self.client.post(
            '/api/readers/',
            {'last_name': 'Петров', 'first_name': 'Пётр', 'email': 'petrov@example.com',
             'phone': '+7 (900) 123-45-67'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_whitespace_only_title_rejected(self):
        response = self.client.post(
            '/api/books/', self._book_payload(title='   '), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_single_char_author_name_rejected(self):
        response = self.client.post(
            '/api/authors/', {'name': 'Я'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class PaginationTest(APITestCase):
    """Пункт 5: пагинация списков."""

    def setUp(self):
        for i in range(12):
            make_category(f'Категория {i:02d}')

    def test_list_is_paginated(self):
        response = self.client.get('/api/categories/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('count', response.data)
        self.assertIn('next', response.data)
        self.assertIn('previous', response.data)
        self.assertIn('results', response.data)
        self.assertEqual(response.data['count'], 12)
        self.assertEqual(len(response.data['results']), 10)
        self.assertIsNotNone(response.data['next'])

    def test_second_page(self):
        response = self.client.get('/api/categories/', {'page': 2})
        self.assertEqual(len(response.data['results']), 2)
        self.assertIsNone(response.data['next'])

    def test_page_size_param(self):
        response = self.client.get('/api/categories/', {'page_size': 5})
        self.assertEqual(len(response.data['results']), 5)
        self.assertEqual(response.data['count'], 12)

    def test_page_size_over_max_capped(self):
        response = self.client.get('/api/categories/', {'page_size': 500})
        self.assertEqual(len(response.data['results']), 12)


class BookFilterTest(APITestCase):
    """Пункт 6: фильтры книг."""

    def setUp(self):
        self.author1 = make_author('Первый Автор')
        self.author2 = make_author('Второй Автор')
        self.cat1 = make_category('Категория Один')
        self.cat2 = make_category('Категория Два')
        make_book(title='Альфа', author=self.author1, category=self.cat1,
                  year=2000, isbn='9785170871407', available_copies=3)
        make_book(title='Бета', author=self.author2, category=self.cat2,
                  year=2010, isbn='9785170871414', available_copies=0)
        make_book(title='Гамма', author=self.author1, category=self.cat2,
                  year=2020, isbn='9785170871421', available_copies=7)

    def _titles(self, **params):
        response = self.client.get('/api/books/', params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return sorted(b['title'] for b in response.data['results'])

    def test_filter_year_min(self):
        self.assertEqual(self._titles(year_min=2010), ['Бета', 'Гамма'])

    def test_filter_year_max(self):
        self.assertEqual(self._titles(year_max=2010), ['Альфа', 'Бета'])

    def test_filter_year_range(self):
        self.assertEqual(self._titles(year_min=2005, year_max=2015), ['Бета'])

    def test_filter_in_stock_true(self):
        self.assertEqual(self._titles(in_stock='true'), ['Альфа', 'Гамма'])

    def test_filter_in_stock_false(self):
        self.assertEqual(self._titles(in_stock='false'), ['Бета'])

    def test_filter_title(self):
        self.assertEqual(self._titles(title='альфа'), ['Альфа'])

    def test_invalid_year_min_returns_400(self):
        response = self.client.get('/api/books/', {'year_min': 'не-число'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_in_stock_returns_400(self):
        response = self.client.get('/api/books/', {'in_stock': 'может быть'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AuthorFilterTest(APITestCase):
    def setUp(self):
        Author.objects.create(name='Старый Писатель', birth_year=1850)
        Author.objects.create(name='Современный Писатель', birth_year=1980)

    def _names(self, **params):
        response = self.client.get('/api/authors/', params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return sorted(a['name'] for a in response.data['results'])

    def test_filter_birth_year_min(self):
        self.assertEqual(self._names(birth_year_min=1900), ['Современный Писатель'])

    def test_filter_birth_year_max(self):
        self.assertEqual(self._names(birth_year_max=1900), ['Старый Писатель'])

    def test_filter_name(self):
        self.assertEqual(self._names(name='современный'), ['Современный Писатель'])

    def test_invalid_birth_year_returns_400(self):
        response = self.client.get('/api/authors/', {'birth_year': 'гггг'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CategoryFilterTest(APITestCase):
    def test_filter_name(self):
        make_category('Детективы')
        make_category('Фантастика')
        response = self.client.get('/api/categories/', {'name': 'детек'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [c['name'] for c in response.data['results']]
        self.assertIn('Детективы', names)
        self.assertNotIn('Фантастика', names)


class ReaderFilterTest(APITestCase):
    def setUp(self):
        make_reader(last_name='Иванов', first_name='Иван', email='ivanov@example.com')
        make_reader(last_name='Петрова', first_name='Анна', email='petrova@example.com')

    def _last_names(self, **params):
        response = self.client.get('/api/readers/', params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return sorted(r['last_name'] for r in response.data['results'])

    def test_filter_last_name(self):
        self.assertEqual(self._last_names(last_name='иван'), ['Иванов'])

    def test_filter_email(self):
        self.assertEqual(self._last_names(email='petrova@example.com'), ['Петрова'])

    def test_filter_registered_from_today(self):
        today = datetime.date.today().isoformat()
        self.assertEqual(len(self._last_names(registered_from=today)), 2)

    def test_filter_registered_to_yesterday(self):
        yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        self.assertEqual(self._last_names(registered_to=yesterday), [])

    def test_invalid_date_returns_400(self):
        response = self.client.get('/api/readers/', {'registered_from': 'вчера'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ISBNValidatorModelTest(TestCase):
    """Пункт 10: unit-тесты валидатора ISBN через subTest."""

    def test_isbn_checksum_cases(self):
        cases = [
            ('9785170871407', True),   # валидный ISBN-13
            ('9785170871404', False),  # неверная контрольная сумма
            ('0306406152', True),      # валидный ISBN-10
            ('0306406151', False),     # неверная контрольная сумма ISBN-10
            ('0-306-40615-2', True),   # ISBN-10 с дефисами
            ('12345', False),          # неверная длина
            ('abcdefghijklm', False),  # буквы
            ('', False),               # пусто
        ]
        for value, expected_valid in cases:
            with self.subTest(value=value):
                try:
                    result = validate_isbn(value)
                    self.assertTrue(expected_valid, f'{value!r} должен быть невалидным')
                    self.assertNotIn('-', result)
                except ValidationError:
                    self.assertFalse(expected_valid, f'{value!r} должен быть валидным')

    def test_model_rejects_invalid_year(self):
        book = Book(
            title='Тест', author=make_author('Модельный Автор'),
            category=make_category('Модельная категория'),
            year=2500, isbn='9785170871407',
        )
        with self.assertRaises(ValidationError):
            book.full_clean()

    def test_model_rejects_invalid_phone(self):
        reader = Reader(last_name='Тестов', first_name='Тест', phone='не телефон')
        with self.assertRaises(ValidationError):
            reader.full_clean()

    def test_phone_validator_cases(self):
        for value in ('+7 900 123-45-67', '89001234567', '', None):
            with self.subTest(value=value):
                validate_phone(value)  # не должно падать
        for value in ('abc', '++7900', '1'):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validate_phone(value)


class LoanAPITest(APITestCase):
    """Выдачи книг: остаток уменьшается/увеличивается автоматически."""

    def setUp(self):
        self.author = make_author('Автор Выдач')
        self.category = make_category('Категория Выдач')
        self.book = make_book(
            title='Книга для выдачи', author=self.author, category=self.category,
            available_copies=2, isbn='9785170871407',
        )
        self.reader = make_reader(last_name='Читателев', email='chit@example.com')
        self.list_url = '/api/loans/'
        self.due = (datetime.date.today() + datetime.timedelta(days=14)).isoformat()

    def _payload(self, **overrides):
        data = {'book': self.book.pk, 'reader': self.reader.pk, 'due_date': self.due}
        data.update(overrides)
        return data

    def test_create_loan_decrements_stock(self):
        response = self.client.post(self.list_url, self._payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 1)
        self.assertIsNone(response.data['returned_at'])

    def test_create_loan_zero_stock_returns_400(self):
        self.book.available_copies = 0
        self.book.save(update_fields=['available_copies'])
        response = self.client.post(self.list_url, self._payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('book', response.data)

    def test_due_date_in_past_returns_400(self):
        past = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        response = self.client.post(
            self.list_url, self._payload(due_date=past), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_return_book_increments_stock(self):
        create = self.client.post(self.list_url, self._payload(), format='json')
        self.assertEqual(create.status_code, status.HTTP_201_CREATED)
        loan_id = create.data['id']
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 1)

        today = datetime.date.today().isoformat()
        response = self.client.patch(
            f'{self.list_url}{loan_id}/', {'returned_at': today}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 2)

    def test_double_return_does_not_increment_twice(self):
        create = self.client.post(self.list_url, self._payload(), format='json')
        loan_id = create.data['id']
        today = datetime.date.today().isoformat()
        self.client.patch(f'{self.list_url}{loan_id}/', {'returned_at': today}, format='json')
        self.client.patch(f'{self.list_url}{loan_id}/', {'returned_at': today}, format='json')
        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 2)

    def test_loan_list_and_filters(self):
        self.client.post(self.list_url, self._payload(), format='json')
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

        response = self.client.get(self.list_url, {'returned': 'false'})
        self.assertEqual(len(response.data['results']), 1)
        response = self.client.get(self.list_url, {'returned': 'true'})
        self.assertEqual(len(response.data['results']), 0)
        response = self.client.get(self.list_url, {'book': self.book.pk})
        self.assertEqual(len(response.data['results']), 1)
        response = self.client.get(self.list_url, {'reader': self.reader.pk})
        self.assertEqual(len(response.data['results']), 1)

    def test_loan_search_by_book_and_reader(self):
        self.client.post(self.list_url, self._payload(), format='json')
        response = self.client.get(self.list_url, {'search': 'выдачи'})
        self.assertEqual(len(response.data['results']), 1)
        response = self.client.get(self.list_url, {'search': 'ЧИТАТЕЛЕВ'})
        self.assertEqual(len(response.data['results']), 1)

    def test_loan_not_found_404(self):
        response = self.client.get(f'{self.list_url}999999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_reader_with_loans_returns_409(self):
        self.client.post(self.list_url, self._payload(), format='json')
        response = self.client.delete(f'/api/readers/{self.reader.pk}/')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_delete_book_with_loans_returns_409(self):
        self.client.post(self.list_url, self._payload(), format='json')
        response = self.client.delete(f'/api/books/{self.book.pk}/')
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
