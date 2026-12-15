import django_filters
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import EMPTY_VALUES
from django.utils.translation import gettext_lazy as _

from .models import Author, Book, Category, Loan, Reader


class StrictBooleanField(forms.Field):
    """Булево поле: принимает только true/false/1/0/on/off/yes/no."""

    TRUE_VALUES = {'true', '1', 'on', 'yes', 't', 'y'}
    FALSE_VALUES = {'false', '0', 'off', 'no', 'f', 'n'}

    def to_python(self, value):
        if value in EMPTY_VALUES:
            return None
        if value is True or (isinstance(value, str) and value.lower() in self.TRUE_VALUES):
            return True
        if value is False or (isinstance(value, str) and value.lower() in self.FALSE_VALUES):
            return False
        raise ValidationError(_('Значение должно быть true или false.'))

    def validate(self, value):
        pass


class StrictBooleanFilter(django_filters.BooleanFilter):
    field_class = StrictBooleanField


class BookFilter(django_filters.FilterSet):
    author = django_filters.NumberFilter(field_name='author_id')
    category = django_filters.NumberFilter(field_name='category_id')
    year = django_filters.NumberFilter(field_name='year')
    year_min = django_filters.NumberFilter(field_name='year', lookup_expr='gte')
    year_max = django_filters.NumberFilter(field_name='year', lookup_expr='lte')
    in_stock = StrictBooleanFilter(method='filter_in_stock')
    title = django_filters.CharFilter(field_name='title', lookup_expr='icontains')

    class Meta:
        model = Book
        fields = []

    def filter_in_stock(self, queryset, name, value):
        if value:
            return queryset.filter(available_copies__gt=0)
        return queryset.filter(available_copies=0)


class AuthorFilter(django_filters.FilterSet):
    birth_year = django_filters.NumberFilter(field_name='birth_year')
    birth_year_min = django_filters.NumberFilter(field_name='birth_year', lookup_expr='gte')
    birth_year_max = django_filters.NumberFilter(field_name='birth_year', lookup_expr='lte')
    name = django_filters.CharFilter(field_name='name', lookup_expr='icontains')

    class Meta:
        model = Author
        fields = []


class CategoryFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name='name', lookup_expr='icontains')

    class Meta:
        model = Category
        fields = []


class ReaderFilter(django_filters.FilterSet):
    last_name = django_filters.CharFilter(field_name='last_name', lookup_expr='icontains')
    email = django_filters.CharFilter(field_name='email', lookup_expr='iexact')
    registered_from = django_filters.DateFilter(field_name='registered_at', lookup_expr='gte')
    registered_to = django_filters.DateFilter(field_name='registered_at', lookup_expr='lte')
    registered_at = django_filters.DateFilter(field_name='registered_at')

    class Meta:
        model = Reader
        fields = []


class LoanFilter(django_filters.FilterSet):
    book = django_filters.NumberFilter(field_name='book_id')
    reader = django_filters.NumberFilter(field_name='reader_id')
    returned_at = django_filters.DateFilter(field_name='returned_at')
    returned = StrictBooleanFilter(method='filter_returned')

    class Meta:
        model = Loan
        fields = []

    def filter_returned(self, queryset, name, value):
        if value:
            return queryset.filter(returned_at__isnull=False)
        return queryset.filter(returned_at__isnull=True)
