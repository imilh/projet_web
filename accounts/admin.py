"""Affichage des utilisateurs dans l'interface /admin/ (compte admin du site)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class MusicianAdmin(UserAdmin):
    """On réutilise l'admin des utilisateurs de Django et on ajoute nos champs."""

    # Colonnes de la liste des utilisateurs
    list_display = ('username', 'email', 'city', 'main_instrument',
                    'musical_level', 'is_staff')
    search_fields = ('username', 'email', 'city')
    ordering = ('email',)

    # Page de modification d'un utilisateur : sections de Django + la nôtre
    fieldsets = UserAdmin.fieldsets + (
        ('Profil musical', {'fields': (
            'city', 'main_instrument', 'secondary_instruments',
            'musical_level', 'biography', 'profile_picture', 'theme')}),
    )
    # Page de création d'un utilisateur depuis l'admin
    add_fieldsets = (
        (None, {'fields': ('email', 'username', 'password1', 'password2')}),
        ('Profil musical', {'fields': (
            'city', 'main_instrument', 'musical_level')}),
    )
