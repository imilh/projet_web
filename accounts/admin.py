from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class MusicianAdmin(UserAdmin):
    list_display = ('username', 'email', 'city', 'main_instrument',
                    'musical_level', 'is_staff')
    search_fields = ('username', 'email', 'city')
    ordering = ('email',)

    fieldsets = UserAdmin.fieldsets + (
        ('Profil musical', {'fields': (
            'city', 'main_instrument', 'secondary_instruments',
            'musical_level', 'biography', 'profile_picture', 'theme')}),
    )
    add_fieldsets = (
        (None, {'fields': ('email', 'username', 'password1', 'password2')}),
        ('Profil musical', {'fields': (
            'city', 'main_instrument', 'musical_level')}),
    )
