from django.contrib import admin
from .models import Profile

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'is_verified', 'created_at')
    list_filter = ('role', 'is_verified', 'created_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at', 'verification_token')
    fieldsets = (
        ('Utilisateur', {
            'fields': ('user', 'role')
        }),
        ('Informations Personnelles', {
            'fields': ('phone', 'bio', 'avatar', 'date_of_birth', 'company', 'country')
        }),
        ('Vérification', {
            'fields': ('is_verified', 'verification_token')
        }),
        ('Préférences', {
            'fields': ('newsletter_subscribed',)
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

