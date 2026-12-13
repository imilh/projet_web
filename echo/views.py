from django.shortcuts import render

from accounts.models import User
from orchestras.models import Orchestra


def home(request):
    """Page d'accueil publique avec quelques chiffres du site."""
    context = {
        'musician_count': User.objects.filter(is_superuser=False).count(),
        'orchestra_count': Orchestra.objects.count(),
    }
    return render(request, 'home.html', context)
