from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from authentication.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ('username', 'email', 'role', 'phone_number', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'phone_number', 'first_name', 'last_name')
    ordering = ('username',)

    # AbstractUser fieldset'iga qo'shimcha maydonlarni qo'shamiz
    fieldsets = DjangoUserAdmin.fieldsets + (
        ('Qo\'shimcha ma\'lumotlar', {
            'fields': ('role', 'phone_number', 'google_id', 'avatar_url', 'terms_accepted_at'),
        }),
    )
