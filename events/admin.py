from django.contrib import admin
from .models import Event, Session, Ticket

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'date', 'organizer', 'status', 'capacity')
    list_filter = ('status', 'category', 'date')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Informations Générales', {
            'fields': ('title', 'description', 'category', 'organizer')
        }),
        ('Détails', {
            'fields': ('date', 'location', 'address', 'capacity', 'image')
        }),
        ('Statut', {
            'fields': ('status',)
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('title', 'event', 'start_time', 'speaker')
    list_filter = ('event', 'start_time')
    search_fields = ('title', 'speaker')

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('category', 'event', 'price', 'quantity', 'sold_count', 'available_count')
    list_filter = ('event', 'category', 'created_at')
    search_fields = ('event__title', 'category')

