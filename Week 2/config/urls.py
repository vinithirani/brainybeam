from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

admin.site.site_header = 'ServiceHub Administration'
admin.site.site_title = 'ServiceHub Admin'
admin.site.index_title = 'Welcome to ServiceHub Management'

urlpatterns = [
    # Admin panel
    path('admin/', admin.site.urls),

    # Public website
    path('', include('content.urls')),

    # Customer app
    path('customers/', include('customers.urls')),

    # Order app
    path('orders/', include('orders.urls')),

    # Dashboard app
    path('dashboard/', include('dashboard.urls')),

    # Payment app
    path('payments/', include('payments.urls')),

    # Contact app
    path('contact/', include('contact.urls')),
]

# Media files configuration
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )