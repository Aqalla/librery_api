import re

from django.apps import AppConfig
from django.db.backends.signals import connection_created
from django.dispatch import receiver


def _sqlite_like(pattern, string, escape_char=None):
    """Unicode-aware замена SQLite like(): регистронезависимо для кириллицы."""
    if pattern is None or string is None:
        return None
    regex = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if escape_char and ch == escape_char and i + 1 < len(pattern):
            regex.append(re.escape(pattern[i + 1]))
            i += 2
            continue
        if ch == '%':
            regex.append('.*')
        elif ch == '_':
            regex.append('.')
        else:
            regex.append(re.escape(ch))
        i += 1
    return re.match(''.join(regex) + r'\Z', string, flags=re.IGNORECASE | re.DOTALL) is not None


@receiver(connection_created)
def register_sqlite_functions(sender, connection, **kwargs):
    if connection.vendor != 'sqlite':
        return
    # SQLite LIKE/UPPER учитывают регистр только для ASCII —
    # переопределяем like() версией с re.IGNORECASE (Unicode case folding).
    for n_params in (2, 3):
        connection.connection.create_function(
            'like', n_params, _sqlite_like, deterministic=True,
        )


class LibraryConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'library'
    verbose_name = 'Библиотека'

    def ready(self):
        pass
