from django.contrib import admin

from .models import Author, Book, Category, Loan, Reader


class LibraryAdmin(admin.ModelAdmin):
    list_per_page = 25


@admin.register(Category)
class CategoryAdmin(LibraryAdmin):
    list_display = ('name', 'books_count')
    search_fields = ('name', 'description')

    def books_count(self, obj):
        return obj.books.count()
    books_count.short_description = 'Книг'


@admin.register(Author)
class AuthorAdmin(LibraryAdmin):
    list_display = ('name', 'birth_year', 'books_count')
    search_fields = ('name', 'biography')
    list_filter = ('birth_year',)

    def books_count(self, obj):
        return obj.books.count()
    books_count.short_description = 'Книг'


@admin.register(Book)
class BookAdmin(LibraryAdmin):
    list_display = ('title', 'author', 'category', 'year', 'available_copies')
    list_filter = ('category', 'year', 'author')
    search_fields = ('title', 'isbn', 'author__name')
    list_select_related = ('author', 'category')
    autocomplete_fields = ('author', 'category')


@admin.register(Reader)
class ReaderAdmin(LibraryAdmin):
    list_display = ('full_name', 'email', 'phone', 'registered_at')
    search_fields = ('last_name', 'first_name', 'middle_name', 'email')
    date_hierarchy = 'registered_at'
    readonly_fields = ('registered_at',)

    def full_name(self, obj):
        return str(obj)
    full_name.short_description = 'ФИО'


@admin.register(Loan)
class LoanAdmin(LibraryAdmin):
    list_display = ('book', 'reader', 'borrowed_at', 'due_date', 'returned_at')
    list_filter = ('returned_at',)
    search_fields = ('book__title', 'reader__last_name', 'reader__first_name')
    list_select_related = ('book', 'reader')
    date_hierarchy = 'borrowed_at'
    ordering = ('-borrowed_at',)
