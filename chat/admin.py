from django.contrib import admin

from .models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('orchestra', 'user', 'content', 'created_at')
    list_filter = ('orchestra',)
    search_fields = ('content',)
