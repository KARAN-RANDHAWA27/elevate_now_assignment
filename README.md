# Django Zoho Sync System

A robust Django application that synchronizes Lead data bi-directionally with Zoho CRM.

## Features
- **Two-Way Sync**: Push local leads to Zoho and Pull changes via Webhooks.
- **Background Tasks**: Celery/Redis integration for scalable sync (optional).
- **Dockerized**: Full `docker-compose` setup included.
- **Secure**: All credentials managed via environment variables.

## Setup Instructions

### 1. Installation
```bash
# Clone the repo
git clone <repo-url>
cd zoho_sync

# Create Virtual Environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Dependencies
pip install -r requirements.txt
```

### 2. Configuration (.env)
Create a `.env` file in the root directory:
```properties
DEBUG=True
SECRET_KEY=your-secure-key
ALLOWED_HOSTS=*

# Database (MySQL)
DB_NAME=zoho_sync
DB_USER=root
DB_PASSWORD=your_password
DB_HOST=127.0.0.1
DB_PORT=3306

# Zoho Credentials
ZOHO_CLIENT_ID=your_client_id
ZOHO_CLIENT_SECRET=your_client_secret
ZOHO_REFRESH_TOKEN=your_refresh_token
```

### 3. Run Locally
```bash
python manage.py migrate
python manage.py runserver
```

### 4. Run with Docker
```bash
docker-compose up --build
```
## Sync Strategy & Architecture

### 1. Separation of Concerns
The project follows a strict **Service-View** architecture:
*   **Views (`leads/views.py`)**: Handles HTTP requests, Form validation, and User Feedback. It *never* calls the API directly.
*   **Services (`leads/services/zoho_service.py`)**: Encapsulates all Zoho API logic (Auth, CRUD, Caching).
    *   `create_lead`: Handles POST to Zoho.
    *   `update_lead`: Handles PUT to Zoho (when ID exists).
    *   `get_recent_leads`: Handles GET for pulling data.

### 2. Synchronization Logic
**Push (Local → Zoho):**
*   **Trigger**: User clicks "Sync (Two-Way)" button.
*   **Logic**:
    1.  The system checks if the Local Lead has a `zoho_id`.
    2.  **IF ID Exists**: Calls `update_lead` (Updates the existing record in Zoho).
    3.  **IF ID Empty**: Calls `create_lead` (Creates new in Zoho) -> Saves the returned `zoho_id` to the local database.

**Pull (Zoho → Local):**
*   **Trigger**: Webhooks (Real-time) OR Manual Pull.
*   **Conflict Handling (Smart Merge)**:
    1.  **Match by ID**: If incoming data matches a local `zoho_id`, we update the local record (Zoho is source of truth).
    2.  **Match by Email**: If no ID match but `Email` exists locally, we *link* them to prevent duplicates.
    3.  **No Match**: We create a new local lead.

### 3. Rate Limit Protection
*   The `ZohoCRMService` implements **Token Caching**. It reuses the Access Token across multiple requests instead of generating a new one each time, preventing "Too Many Requests" errors.
