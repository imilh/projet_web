"""Affichage des orchestres dans l'interface /admin/."""
from django.contrib import admin

from .models import Favorite, JoinRequest, Orchestra, OrchestraMember


@admin.register(Orchestra)
class OrchestraAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'musical_style', 'recruitment_open',
                    'creator', 'member_count', 'created_at')
    list_filter = ('musical_style', 'recruitment_open', 'city')
    search_fields = ('name', 'city', 'wanted_instruments')


@admin.register(OrchestraMember)
class OrchestraMemberAdmin(admin.ModelAdmin):
    list_display = ('user', 'orchestra', 'role', 'joined_at')
    list_filter = ('role', 'orchestra')


@admin.register(JoinRequest)
class JoinRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'orchestra', 'status', 'created_at')
    list_filter = ('status', 'orchestra')


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('user', 'orchestra')
