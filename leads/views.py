import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Lead
from .forms import LeadForm
from .services.zoho_service import sync_lead, ZohoCRMService

def lead_list(request):
    leads = Lead.objects.all().order_by('-created_at')
    return render(request, 'leads/lead_list.html', {'leads': leads})

def lead_create(request):
    if request.method == 'POST':
        form = LeadForm(request.POST)
        if form.is_valid():
            lead = form.save()
            messages.success(request, f"Lead '{lead.first_name}' created successfully.")
            return redirect('lead_list')
    else:
        form = LeadForm()
    
    return render(request, 'leads/lead_form.html', {'form': form})

def lead_update(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    if request.method == 'POST':
        form = LeadForm(request.POST, instance=lead)
        if form.is_valid():
            lead = form.save()
            messages.success(request, f"Lead '{lead.first_name}' updated successfully.")
            return redirect('lead_list')
    else:
        form = LeadForm(instance=lead)
    
    return render(request, 'leads/lead_form.html', {'form': form, 'lead': lead})

def sync_single_lead(request, pk):
    if request.method == 'POST':
        lead = get_object_or_404(Lead, pk=pk)
        result = sync_lead(lead)
        if result and 'data' in result and result['data'][0]['status'] == 'success':
            messages.success(request, f"Successfully synced {lead.first_name} to Zoho.")
        else:
            messages.error(request, "Failed to sync lead. Check credentials or logs.")
    return redirect('lead_list')

def sync_all_leads(request):
    """
    Bidirectional Sync:
    1. Pull latest from Zoho.
    2. Push all local to Zoho.
    """
    if request.method == 'POST':
        # Step 1: Pull
        service = ZohoCRMService()
        pull_response = service.get_recent_leads()
        pulled_count = 0
        
        if pull_response and 'data' in pull_response:
            for item in pull_response['data']:
                zoho_id = item.get('id') or item.get('LEADID')
                if not zoho_id: continue
                
                defaults = {
                    'first_name': item.get('First_Name', ''),
                    'last_name': item.get('Last_Name', 'Unknown'),
                    'email': item.get('Email', ''),
                    'phone': item.get('Phone') or '',
                    'company': item.get('Company') or 'Unknown',
                    'status': item.get('Lead_Status') or 'New'
                }
                
                # Smart Merge
                lead = Lead.objects.filter(zoho_id=zoho_id).first()
                if lead:
                    for key, value in defaults.items(): setattr(lead, key, value)
                    lead.save()
                    pulled_count += 1
                else:
                    Lead.objects.create(zoho_id=zoho_id, **defaults)
                    pulled_count += 1

        # Step 2: Push (Synchronous)
        leads = Lead.objects.all()
        pushed_count = 0
        for lead in leads:
            result = sync_lead(lead)
            if result and 'data' in result and result['data'][0]['status'] == 'success':
                pushed_count += 1

        messages.success(request, f"Sync Complete: Pulled {pulled_count} / Pushed {pushed_count} leads.")
    return redirect('lead_list')

@csrf_exempt
def webhook_receiver(request):
    if request.method == 'POST':
        try:
            print(f"WEBHOOK RAW: {request.body}") # DEBUG TRACE
            data = {}
            # Case 1: JSON Payload
            if request.content_type == 'application/json':
                try:
                    data = json.loads(request.body)
                except json.JSONDecodeError:
                    return HttpResponseBadRequest("Invalid JSON")
            
            # Case 2: Form Data (Zoho Default)
            else:
                 # Zoho sends flattened data like: First_Name=...&Last_Name=...
                 # We wrap it in a logic similar to JSON structure for consistent processing
                 data = {'data': [request.POST.dict()]}

            # Zoho might send a list or single object
            leads_data = data.get('data', [])
            
            # If request.POST was flat, we already wrapped it. 
            # If JSON was flat (rare but possible set), wrap it.
            if isinstance(data, dict) and 'data' not in data and not request.POST:
                 # It might be a direct JSON object of the lead
                 leads_data = [data]
            
            # Additional Safety: If leads_data is still empty, maybe it's the dict itself
            if not leads_data and isinstance(data, dict):
                 leads_data = [data]

            if isinstance(leads_data, dict):
                 leads_data = [leads_data]

            processed_count = 0
            
            for item in leads_data:
                # Standardize ID fetching (Zoho uses 'id' or 'LEADID')
                zoho_id = item.get('id') or item.get('LEADID')
                
                if not zoho_id:
                    print("SKIPPING: No Zoho ID found in item.")
                    continue
                
                # Check format of fields. Zoho keys are usually CamelCase or API names
                try:
                    lead = Lead.objects.get(zoho_id=zoho_id)
                    # Update local
                    if 'First_Name' in item: lead.first_name = item['First_Name']
                    if 'Last_Name' in item: lead.last_name = item['Last_Name']
                    if 'Email' in item: lead.email = item['Email']
                    if 'Phone' in item: lead.phone = item['Phone']
                    if 'Company' in item: lead.company = item['Company']
                    if 'Lead_Status' in item: lead.status = item['Lead_Status']
                    lead.save()
                    processed_count += 1
                except Lead.DoesNotExist:
                    # Create new lead from Zoho
                    Lead.objects.create(
                        zoho_id=zoho_id,
                        first_name=item.get('First_Name', ''),
                        last_name=item.get('Last_Name', 'Unknown'),
                        email=item.get('Email', ''),
                        phone=item.get('Phone', ''),
                        company=item.get('Company') or 'Unknown',
                        status=item.get('Lead_Status', 'New')
                    )
                    processed_count += 1 

            return JsonResponse({'status': 'success', 'processed': processed_count})
        except json.JSONDecodeError:
            return HttpResponseBadRequest("Invalid JSON")
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    
    return HttpResponseBadRequest("Method not allowed")
