from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ['email']
    list_display = ['email', 'first_name', 'last_name', 'role', 'is_active']
    list_filter = ['role', 'is_active']
    search_fields = ['email', 'first_name', 'last_name']
    fieldsets = [
        (None, {'fields': ['email', 'password']}),
        ('Identité', {'fields': ['first_name', 'last_name', 'role', 'specialite']}),
        ('Accès', {'fields': ['is_active', 'is_staff', 'is_superuser']}),
    ]
    add_fieldsets = [
        (None, {'fields': ['email', 'role', 'password1', 'password2']}),
    ]
