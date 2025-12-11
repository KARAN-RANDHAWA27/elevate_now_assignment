import requests
import os
from django.conf import settings

class ZohoCRMService:
    BASE_URL = "https://www.zohoapis.in/crm/v2" 
    AUTH_URL = "https://accounts.zoho.in/oauth/v2/token"

    _cached_access_token = None

    def __init__(self):
        self.client_id = os.getenv('ZOHO_CLIENT_ID')
        self.client_secret = os.getenv('ZOHO_CLIENT_SECRET')
        self.refresh_token = os.getenv('ZOHO_REFRESH_TOKEN')
        self.access_token = ZohoCRMService._cached_access_token

    def get_access_token(self):
        """
        Exchanges refresh token for a new access token.
        """
        # Return cached token if available
        if ZohoCRMService._cached_access_token:
            self.access_token = ZohoCRMService._cached_access_token
            return self.access_token

        if not self.refresh_token:
            print("No refresh token found.")
            return None
            
        url = f"{self.AUTH_URL}?refresh_token={self.refresh_token}&client_id={self.client_id}&client_secret={self.client_secret}&grant_type=refresh_token"
        try:
            response = requests.post(url)
            response.raise_for_status()
            data = response.json()
            if 'access_token' in data:
                self.access_token = data['access_token']
                # Update Cache
                ZohoCRMService._cached_access_token = self.access_token
                print(f"Token Refreshed Successfully. Access Token: {self.access_token[:10]}...") 
                return self.access_token
            else:
                print(f"Error refreshing token (Data): {data}")
                return None
        except Exception as e:
            print(f"Exception refreshing token: {e}")
            if 'response' in locals() and response is not None:
                # print(f"Response Body: {response.text}") # Removing verbose log to keep terminal clean
                # If rate limited, we shouldn't crash, but we can't proceed.
                pass
            return None

    def _get_headers(self):
        if not self.access_token:
            self.get_access_token()
        return {
            'Authorization': f'Zoho-oauthtoken {self.access_token}',
            'Content-Type': 'application/json'
        }

    def get_recent_leads(self):
        token = self.get_access_token()
        if not token:
            return None
        
        headers = {
            'Authorization': f'Zoho-oauthtoken {token}'
        }
        
        # Fetch last 100 leads
        response = requests.get(f"{self.BASE_URL}/Leads?per_page=100", headers=headers)
        
        if response.status_code == 200:
            return response.json()
        return None

    def create_lead(self, lead_data):
        """
        Creates a lead in Zoho CRM. 
        lead_data shoud be a dict: { 'Last_Name': '...', 'First_Name': '...', 'Email': '...', ... }
        """
        url = f"{self.BASE_URL}/Leads"
        payload = {"data": [lead_data]}
        try:
            response = requests.post(url, headers=self._get_headers(), json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error creating lead: {e}")
            # If 401, retry once after refreshing token? 
            # ideally implementation should handle token expiry retry
            return None

    def update_lead(self, zoho_id, lead_data):
        """
        Updates a lead in Zoho CRM.
        """
        url = f"{self.BASE_URL}/Leads/{zoho_id}"
        payload = {"data": [lead_data]}
        try:
            response = requests.put(url, headers=self._get_headers(), json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error updating lead: {e}")
            return None

def sync_lead(lead_instance):
    service = ZohoCRMService()
    lead_data = {
        "First_Name": lead_instance.first_name,
        "Last_Name": lead_instance.last_name,
        "Email": lead_instance.email,
        "Phone": lead_instance.phone,
        "Lead_Status": lead_instance.status,
    }
    
    if lead_instance.zoho_id:
        # Update existing
        response = service.update_lead(lead_instance.zoho_id, lead_data)
        return response
    else:
        # Create new
        response = service.create_lead(lead_data)
        if response and 'data' in response and len(response['data']) > 0:
            details = response['data'][0]
            if 'details' in details and 'id' in details['details']:
                 lead_instance.zoho_id = details['details']['id']
                 lead_instance.save()
            elif 'id' in details: # Check different API response structures
                 lead_instance.zoho_id = details['id']
                 lead_instance.save()
        return response
