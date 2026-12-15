from django.core.validators import MinLengthValidator
from django.db import models

from .validators import (
    strip_text,
    validate_available_copies,
    validate_birth_year,
    validate_book_year,
    validate_isbn,
    validate_phone,
)


class Category(models.Model):
    name = models.CharField('Название', max_length=100, unique=True, validators=[strip_text])
    description = models.TextField('Описание', blank=True, default='')

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['name']

    def __str__(self):
        return self.name


class Author(models.Model):
    name = models.CharField(
        'ФИО', max_length=150, unique=True,
        validators=[strip_text, MinLengthValidator(2, 'ФИО должно содержать не менее 2 символов.')],
    )
    birth_year = models.PositiveIntegerField('Год рождения', null=True, blank=True, validators=[validate_birth_year])
    biography = models.TextField('Биография', blank=True, default='')

    class Meta:
        verbose_name = 'Автор'
        verbose_name_plural = 'Авторы'
        ordering = ['name']

    def __str__(self):
        return self.name


class Book(models.Model):
    title = models.CharField('Название', max_length=200, validators=[strip_text])
    author = models.ForeignKey(
        Author, on_delete=models.PROTECT,
        related_name='books', verbose_name='Автор',
    )
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT,
        related_name='books', verbose_name='Категория',
    )
    year = models.PositiveIntegerField('Год издания', validators=[validate_book_year])
    isbn = models.CharField('ISBN', max_length=20, unique=True, validators=[validate_isbn])
    description = models.TextField('Аннотация', blank=True, default='')
    available_copies = models.PositiveIntegerField(
        'Доступных экземпляров', default=0, validators=[validate_available_copies],
    )

    class Meta:
        verbose_name = 'Книга'
        verbose_name_plural = 'Книги'
        ordering = ['title']

    def __str__(self):
        return self.title


class Reader(models.Model):
    last_name = models.CharField('Фамилия', max_length=100, validators=[strip_text])
    first_name = models.CharField('Имя', max_length=100, validators=[strip_text])
    middle_name = models.CharField('Отчество', max_length=100, blank=True, default='')
    email = models.EmailField('Email', unique=True)
    phone = models.CharField('Телефон', max_length=30, blank=True, default='', validators=[validate_phone])
    registered_at = models.DateField('Дата регистрации', auto_now_add=True)

    class Meta:
        verbose_name = 'Читатель'
        verbose_name_plural = 'Читатели'
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.last_name} {self.first_name}'


class Loan(models.Model):
    book = models.ForeignKey(
        Book, on_delete=models.PROTECT,
        related_name='loans', verbose_name='Книга',
    )
    reader = models.ForeignKey(
        Reader, on_delete=models.PROTECT,
        related_name='loans', verbose_name='Читатель',
    )
    borrowed_at = models.DateField('Дата выдачи', auto_now_add=True)
    due_date = models.DateField('Срок возврата')
    returned_at = models.DateField('Дата возврата', null=True, blank=True)

    class Meta:
        verbose_name = 'Выдача'
        verbose_name_plural = 'Выдачи'
        ordering = ['-borrowed_at']

    def __str__(self):
        return f'{self.book} → {self.reader} ({self.borrowed_at})'
