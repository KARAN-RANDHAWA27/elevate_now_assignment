from django.urls import path
from . import views

urlpatterns = [
    path('', views.lead_list, name='lead_list'),
    path('create/', views.lead_create, name='lead_create'),
    path('update/<int:pk>/', views.lead_update, name='lead_update'),
    path('sync/<int:pk>/', views.sync_single_lead, name='sync_single_lead'),
    path('sync-all/', views.sync_all_leads, name='sync_all_leads'),
    path('webhook/', views.webhook_receiver, name='webhook_receiver'),
]
