from django.contrib import admin
from .models import Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'is_available', 'created_at')
    list_filter = ('is_available',)
    list_editable = ('is_available',)
    search_fields = ('name', 'description')
    readonly_fields = ('created_at',)
    ordering = ('name',)
    list_per_page = 20
    date_hierarchy = 'created_at'
