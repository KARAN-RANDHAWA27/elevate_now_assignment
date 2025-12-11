from django.contrib import admin
from .models import Lead
from .services.zoho_service import sync_lead

@admin.action(description='Sync to Zoho CRM')
def sync_to_zoho(modeladmin, request, queryset):
    success_count = 0
    fail_count = 0
    for lead in queryset:
        result = sync_lead(lead)
        if result and 'data' in result and result['data'][0]['status'] == 'success':
            success_count += 1
        else:
            fail_count += 1
    
    modeladmin.message_user(request, f"Sync complete. Success: {success_count}, Failed: {fail_count}")

class LeadAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'status', 'zoho_id')
    actions = [sync_to_zoho]

admin.site.register(Lead, LeadAdmin)
