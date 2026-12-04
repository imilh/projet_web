"""URL de l'application accounts (toutes commencent par /accounts/)."""
from django.urls import path

from . import views

# Espace de noms : dans les templates on écrit {% url 'accounts:login' %}
app_name = 'accounts'

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    # <int:user_id> : la partie de l'adresse est passée à la vue en paramètre
    path('profile/<int:user_id>/', views.profile, name='profile'),
    path('settings/', views.account_settings, name='settings'),
    # Appelée en AJAX par le bouton de thème (main.js)
    path('theme/', views.set_theme, name='set_theme'),
]
