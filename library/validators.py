import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def normalize_isbn(value):
    """Приводит ISBN к каноническому виду: только цифры и X, верхний регистр."""
    if value is None:
        return ''
    return re.sub(r'[^0-9Xx]', '', str(value)).upper()


def _isbn10_checksum_valid(digits):
    total = sum(int(d) * (10 - i) for i, d in enumerate(digits[:9]))
    check = (11 - total % 11) % 11
    expected = 'X' if check == 10 else str(check)
    return digits[9].upper() == expected


def _isbn13_checksum_valid(digits):
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits[:12]))
    check = (10 - total % 10) % 10
    return digits[12] == str(check)


def validate_isbn(value):
    """Проверяет ISBN-10/ISBN-13: длина и контрольная сумма.

    Возвращает нормализованное значение или выбрасывает ValidationError.
    """
    normalized = normalize_isbn(value)
    if not normalized:
        raise ValidationError(_('ISBN не может быть пустым.'))
    if len(normalized) == 10:
        if not re.fullmatch(r'[0-9]{9}[0-9X]', normalized):
            raise ValidationError(_('ISBN-10 должен содержать 9 цифр и последним — цифру или X.'))
        if not _isbn10_checksum_valid(normalized):
            raise ValidationError(_('ISBN-10: неверная контрольная сумма.'))
    elif len(normalized) == 13:
        if not normalized.isdigit():
            raise ValidationError(_('ISBN-13 должен содержать только цифры.'))
        if not _isbn13_checksum_valid(normalized):
            raise ValidationError(_('ISBN-13: неверная контрольная сумма.'))
    else:
        raise ValidationError(_('ISBN должен содержать 10 или 13 символов (без учёта дефисов).'))
    return normalized


def validate_year_min_1000(value):
    if value is not None and value < 1000:
        raise ValidationError(_('Год не может быть меньше 1000.'))


def validate_year_max_current(value):
    import datetime
    if value is not None and value > datetime.date.today().year:
        raise ValidationError(_('Год не может быть в будущем.'))


def validate_book_year(value):
    import datetime
    if value is None:
        return
    validate_year_min_1000(value)
    if value > datetime.date.today().year + 1:
        raise ValidationError(_('Год издания не может быть дальше следующего года.'))


def validate_available_copies(value):
    if value is None:
        return
    if value < 0 or value > 10000:
        raise ValidationError(_('Количество экземпляров должно быть от 0 до 10000.'))


def validate_birth_year(value):
    import datetime
    if value is None:
        return
    if value < 1000 or value > datetime.date.today().year:
        raise ValidationError(_('Год рождения должен быть в диапазоне 1000 — текущий год.'))


PHONE_RE = re.compile(r'^\+?[0-9\s\-()]{7,20}$')


def validate_phone(value):
    if value in (None, ''):
        return
    if not PHONE_RE.match(value):
        raise ValidationError(_('Телефон должен содержать 7–20 символов: цифры, пробелы, дефисы, скобки, в начале допустим +.'))


def strip_text(value):
    """Обрезает пробелы; отклоняет строки из одних пробелов."""
    if value is None:
        return value
    stripped = str(value).strip()
    if stripped == '':
        raise ValidationError(_('Поле не может состоять только из пробелов.'))
    return stripped
