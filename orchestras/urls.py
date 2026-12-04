"""URL de l'application orchestras (toutes commencent par /orchestras/)."""
from django.urls import path

from . import views

app_name = 'orchestras'

urlpatterns = [
    # Pages
    path('', views.discover, name='discover'),
    path('create/', views.create, name='create'),
    path('favorites/', views.favorites, name='favorites'),
    path('<int:orchestra_id>/', views.detail, name='detail'),
    path('<int:orchestra_id>/manage/', views.manage, name='manage'),
    # Actions (formulaires POST uniquement)
    path('<int:orchestra_id>/delete/', views.delete, name='delete'),
    path('<int:orchestra_id>/join/', views.request_join, name='join'),
    path('<int:orchestra_id>/leave/', views.leave, name='leave'),
    path('<int:orchestra_id>/favorite/', views.toggle_favorite,
         name='toggle_favorite'),
    path('<int:orchestra_id>/requests/<int:request_id>/answer/',
         views.answer_request, name='answer_request'),
    path('<int:orchestra_id>/members/<int:member_id>/remove/',
         views.remove_member, name='remove_member'),
]
