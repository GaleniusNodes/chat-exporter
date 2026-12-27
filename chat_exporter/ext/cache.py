from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps

_internal_cache: dict = {}
_active_cache = ContextVar("chat_exporter_cache", default=_internal_cache)


@contextmanager
def cache_scope():
    """Give one transcript its own cache, including across awaits."""
    entries = {}
    token = _active_cache.set(entries)
    try:
        yield
    finally:
        _active_cache.reset(token)
        entries.clear()


def clear_cache():
    _active_cache.get().clear()


def _argument_key(value):
    # Share results across renderer instances with the default object repr.
    cls = type(value)
    return cls if cls.__repr__ is object.__repr__ else repr(value)


def cache():
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            entries = _active_cache.get()
            if len(args) == 1 and isinstance(args[0], str) and not kwargs:
                # The emoji URL is already a hashable, unambiguous key.
                key = (func, args[0])
            else:
                key = (
                    func,
                    tuple(map(_argument_key, args)),
                    tuple((k, _argument_key(v)) for k, v in kwargs.items()),
                )

            if key not in entries:
                entries[key] = await func(*args, **kwargs)
            return entries[key]

        wrapper.cache = _internal_cache
        wrapper.clear_cache = clear_cache
        return wrapper

    return decorator
