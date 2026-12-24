from django.urls import path
from . import views

urlpatterns = [
    path('', views.payment_history, name='payment_history'),
    path('booking/<int:booking_id>/pay/', views.booking_pay, name='booking_pay'),
    path('<int:pk>/', views.payment_detail, name='payment_detail'),
    path('<int:pk>/checkout/', views.razorpay_checkout, name='razorpay_checkout'),
    path('<int:pk>/pay/', views.razorpay_checkout, name='payment_checkout'),
    path('<int:pk>/qr-image/', views.upi_qr_image, name='upi_qr_image'),
    path('<int:pk>/submit-upi/', views.submit_upi_reference, name='submit_upi_reference'),
    path('<int:pk>/cash/', views.select_cash_on_service, name='select_cash_on_service'),
    path('<int:pk>/status/', views.check_payment_status, name='check_payment_status'),
]
