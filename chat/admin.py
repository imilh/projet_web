"""Affichage des messages dans /admin/ : le superutilisateur peut y modérer
n'importe quel salon (supprimer un message)."""
from django.contrib import admin

from .models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('orchestra', 'user', 'content', 'created_at')
    list_filter = ('orchestra',)
    search_fields = ('content',)
