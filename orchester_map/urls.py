"""Table des URL principale du site.

Django lit cette liste de haut en bas et appelle la vue de la première
URL qui correspond à l'adresse demandée par le navigateur.
include() délègue une partie des adresses au fichier urls.py d'une
application : par exemple tout ce qui commence par "orchestras/".
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from orchestras import views as orchestra_views
from . import views

urlpatterns = [
    # Page d'accueil publique : http://127.0.0.1:8000/
    path('', views.home, name='home'),
    # Tableau de bord personnel (vue de l'application orchestras)
    path('dashboard/', orchestra_views.dashboard, name='dashboard'),
    path('accounts/', include('accounts.urls')),
    path('orchestras/', include('orchestras.urls')),
    path('chat/', include('chat.urls')),
    # Interface d'administration de Django (compte admin du site)
    path('admin/', admin.site.urls),
]

# En développement (DEBUG = True), Django sert lui-même les photos de profil
# envoyées par les utilisateurs. En production, c'est le serveur web qui
# s'en charge (sur Alwaysdata : « Chemins statiques », voir DEPLOIEMENT.md).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
