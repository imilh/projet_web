"""Vues communes à tout le site (qui n'appartiennent à aucune application)."""
from django.shortcuts import render

from accounts.models import User
from orchestras.models import Orchestra


def home(request):
    """Affiche la page d'accueil publique avec quelques chiffres du site.

    render() prend le template templates/home.html, le remplit avec le
    dictionnaire (le « contexte ») et renvoie la page HTML au navigateur.
    """
    context = {
        'musician_count': User.objects.filter(is_superuser=False).count(),
        'orchestra_count': Orchestra.objects.count(),
    }
    return render(request, 'home.html', context)
