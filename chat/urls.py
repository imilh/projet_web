"""URL de l'application chat (toutes commencent par /chat/)."""
from django.urls import path

from . import views

app_name = 'chat'

urlpatterns = [
    # Page du salon
    path('<int:orchestra_id>/', views.room, name='room'),
    # Adresses appelées par chat.js (réponses en JSON)
    path('<int:orchestra_id>/messages/', views.get_messages, name='get_messages'),
    path('<int:orchestra_id>/send/', views.send_message, name='send_message'),
    path('<int:orchestra_id>/delete/', views.delete_message, name='delete_message'),
]
