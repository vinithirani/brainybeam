from django.urls import path
from . import views

urlpatterns = [
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('services/', views.manage_services, name='manage_services'),
    path('services/add/', views.service_create, name='service_create'),
    path('services/<int:pk>/edit/', views.service_edit, name='service_edit'),
    path('services/<int:pk>/delete/', views.service_delete, name='service_delete'),
    path('bookings/', views.manage_bookings, name='manage_bookings'),
    path('bookings/<int:pk>/', views.booking_manage_detail, name='booking_manage_detail'),
    path('customers/', views.manage_customers, name='manage_customers'),
    path('customers/<int:pk>/', views.customer_manage_detail, name='customer_manage_detail'),
    path('customers/<int:pk>/toggle-active/', views.customer_toggle_active, name='customer_toggle_active'),
    path('payments/', views.manage_payments, name='manage_payments'),
    path('payments/<int:pk>/edit/', views.payment_update, name='payment_update'),
    path('payments/<int:pk>/refund/', views.payment_refund, name='payment_refund'),
    path('enquiries/', views.manage_enquiries, name='manage_enquiries'),
    path('enquiries/<int:pk>/status/', views.enquiry_update_status, name='enquiry_update_status'),
    path('enquiries/<int:pk>/delete/', views.enquiry_delete, name='enquiry_delete'),
]
