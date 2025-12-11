from celery import shared_task
from .models import Lead
from .services.zoho_service import sync_lead

@shared_task
def sync_lead_task(lead_id):
    """
    Background task to sync a single lead to Zoho.
    """
    try:
        lead = Lead.objects.get(id=lead_id)
        sync_lead(lead)
        return f"Synced Lead {lead_id}"
    except Lead.DoesNotExist:
        return f"Lead {lead_id} does not exist"
    except Exception as e:
        return f"Failed to sync {lead_id}: {str(e)}"
