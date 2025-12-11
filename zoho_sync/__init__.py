# Handle optional Celery import for environments without it
try:
    from .celery import app as celery_app
    __all__ = ('celery_app',)
except ImportError:
    # Fallback if celery is not installed/configured
    pass
