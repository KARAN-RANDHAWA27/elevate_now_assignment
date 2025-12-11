import os
from celery import Celery

# Set standard Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'zoho_sync.settings')

app = Celery('zoho_sync')

# Check correctly namespace settings with 'CELERY_' prefix
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load tasks from all registered apps
app.autodiscover_tasks()
