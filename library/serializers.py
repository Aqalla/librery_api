import datetime

from rest_framework import serializers

from .models import Author, Book, Category, Loan, Reader
from .validators import (
    validate_available_copies,
    validate_birth_year,
    validate_book_year,
    validate_isbn,
    validate_phone,
)


def _exists_casefold(queryset, field, value, exclude_pk=None):
    """Проверка уникальности без учёта регистра (Unicode casefold).

    SQLite iexact/UPPER учитывают регистр только для ASCII,
    поэтому сравниваем в Python.
    """
    folded = value.casefold()
    for obj in queryset.only('pk', field).iterator():
        if exclude_pk is not None and obj.pk == exclude_pk:
            continue
        if str(getattr(obj, field) or '').casefold() == folded:
            return True
    return False


class CategorySerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = '__all__'

    def validate_name(self, value):
        value = ' '.join(value.split())
        if len(value) < 2:
            raise serializers.ValidationError('Название должно быть не короче 2 символов.')
        if _exists_casefold(Category.objects.all(), 'name', value, self.instance.pk if self.instance else None):
            raise serializers.ValidationError('Категория с таким названием уже существует.')
        return value


class AuthorSerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Author
        fields = '__all__'

    def validate_name(self, value):
        value = ' '.join(value.split())
        if len(value) < 2:
            raise serializers.ValidationError('ФИО должно содержать не менее 2 символов.')
        if _exists_casefold(Author.objects.all(), 'name', value, self.instance.pk if self.instance else None):
            raise serializers.ValidationError('Автор с таким ФИО уже существует.')
        return value

    def validate_birth_year(self, value):
        validate_birth_year(value)
        return value


class BookSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Book
        fields = '__all__'

    def validate_isbn(self, value):
        return validate_isbn(value)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if 'isbn' in attrs:
            qs = Book.objects.filter(isbn=attrs['isbn'])
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {'isbn': 'Книга с таким ISBN уже существует.'}
                )
        for field in ('title',):
            if field in attrs and not str(attrs[field]).strip():
                raise serializers.ValidationError({field: 'Поле не может быть пустым.'})
        return attrs

    def validate_available_copies(self, value):
        validate_available_copies(value)
        return value

    def validate_year(self, value):
        validate_book_year(value)
        return value


class ReaderSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = Reader
        fields = '__all__'

    def get_full_name(self, obj) -> str:
        parts = [obj.last_name, obj.first_name, obj.middle_name]
        return ' '.join(p for p in parts if p)

    def validate_email(self, value):
        value = value.strip().lower()
        qs = Reader.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Читатель с таким email уже существует.')
        return value

    def validate_phone(self, value):
        validate_phone(value)
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        source = self.instance
        last = (attrs.get('last_name', getattr(source, 'last_name', '') if source else '') or '')
        first = (attrs.get('first_name', getattr(source, 'first_name', '') if source else '') or '')
        last = ' '.join(str(last).split())
        first = ' '.join(str(first).split())
        errors = {}
        if not last:
            errors['last_name'] = 'Обязательное поле.'
        if not first:
            errors['first_name'] = 'Обязательное поле.'
        if errors:
            raise serializers.ValidationError(errors)
        attrs['last_name'] = last
        attrs['first_name'] = first
        return attrs


class LoanSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)
    reader_name = serializers.SerializerMethodField()

    class Meta:
        model = Loan
        fields = [
            'id', 'book', 'reader', 'book_title', 'reader_name',
            'borrowed_at', 'due_date', 'returned_at',
        ]
        read_only_fields = ['borrowed_at']

    def get_reader_name(self, obj) -> str:
        return str(obj.reader)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if self.instance is None:
            book = attrs.get('book')
            if book is not None and book.available_copies <= 0:
                raise serializers.ValidationError(
                    {'book': 'Нет доступных экземпляров этой книги.'}
                )
            due = attrs.get('due_date')
            if due is not None and due < datetime.date.today():
                raise serializers.ValidationError(
                    {'due_date': 'Срок возврата не может быть раньше сегодняшней даты.'}
                )
        return attrs
