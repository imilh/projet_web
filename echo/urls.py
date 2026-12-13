from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from orchestras import views as orchestra_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', orchestra_views.dashboard, name='dashboard'),
    path('accounts/', include('accounts.urls')),
    path('orchestras/', include('orchestras.urls')),
    path('chat/', include('chat.urls')),
    path('admin/', admin.site.urls),
]

# En développement (DEBUG = True), Django sert lui-même les photos de profil
# envoyées par les utilisateurs. En production, c'est le serveur web qui
# s'en charge (sur Alwaysdata : « Chemins statiques », voir DEPLOIEMENT.md).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
