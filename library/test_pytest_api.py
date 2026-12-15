"""pytest-тесты API (pytest-django). Дополняют unittest-тесты в tests.py."""

import pytest
from rest_framework.test import APIClient

from .models import Author, Book, Category, Reader


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def author(db):
    return Author.objects.create(name='Лев Толстой', birth_year=1828)


@pytest.fixture
def category(db):
    return Category.objects.create(name='Художественная литература')


@pytest.fixture
def book(db, author, category):
    return Book.objects.create(
        title='Война и мир', author=author, category=category,
        year=1869, isbn='9785170871407', available_copies=10,
    )


@pytest.mark.django_db
def test_books_list_is_paginated(api_client, book):
    response = api_client.get('/api/books/')
    assert response.status_code == 200
    assert response.data['count'] == 1
    assert len(response.data['results']) == 1
    assert response.data['results'][0]['title'] == 'Война и мир'


@pytest.mark.django_db
def test_search_cyrillic_case_insensitive(api_client, book):
    for query in ('война', 'ВОЙНА', 'Толстой', 'ТОЛСТОЙ'):
        response = api_client.get('/api/books/', {'search': query})
        assert response.status_code == 200
        titles = [b['title'] for b in response.data['results']]
        assert 'Война и мир' in titles


@pytest.mark.django_db
def test_author_duplicate_case_insensitive(api_client, author):
    response = api_client.post('/api/authors/', {'name': 'ЛЕВ ТОЛСТОЙ'}, format='json')
    assert response.status_code == 400
    assert 'уже существует' in str(response.data)


@pytest.mark.django_db
def test_book_isbn_normalized_and_validated(api_client, author, category):
    payload = {
        'title': 'Новая книга', 'author': author.pk, 'category': category.pk,
        'year': 2000, 'isbn': '978-5-17-08714-07', 'available_copies': 2,
    }
    response = api_client.post('/api/books/', payload, format='json')
    assert response.status_code == 201
    assert response.data['isbn'] == '9785170871407'

    bad = dict(payload, title='Плохая книга', isbn='9785170871404')
    response = api_client.post('/api/books/', bad, format='json')
    assert response.status_code == 400
