"""Vues des comptes : inscription, connexion, déconnexion, profil,
paramètres.

Rappel sur les sessions : après login(), Django enregistre l'id de
l'utilisateur dans la table django_session et envoie au navigateur un
cookie "sessionid". À chaque requête suivante, le navigateur renvoie ce
cookie et Django remplit automatiquement request.user.
"""
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (DeleteAccountForm, LoginForm, PasswordForm, ProfileForm,
                    RegisterForm, ThemeForm)
from .models import User


def get_next_url(request):
    """Renvoie l'adresse où aller après la connexion.

    Quand @login_required renvoie un visiteur vers la connexion, il ajoute
    ?next=/la/page/demandée/. On y retourne après la connexion, mais
    seulement si c'est une adresse de notre site : sinon un lien piégé
    pourrait envoyer l'utilisateur vers un faux site.
    """
    next_url = request.POST.get('next') or request.GET.get('next', '')
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return next_url
    return 'dashboard'


def register(request):
    """Page d'inscription.

    Schéma classique d'une vue avec formulaire :
      - GET  : on affiche le formulaire vide ;
      - POST : on le remplit avec request.POST et on le valide.
        Valide   -> on enregistre puis on REDIRIGE (pour qu'un F5
                    ne renvoie pas le formulaire une 2e fois) ;
        Invalide -> on réaffiche le formulaire avec les erreurs.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # connecté directement après l'inscription
            messages.success(request, f'Bienvenue {user.username}, votre compte est créé !')
            return redirect('dashboard')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    """Page de connexion.

    Nommée login_view et pas login pour ne pas cacher la fonction login()
    de Django importée plus haut.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.user)  # crée la session
            messages.success(request, f'Bonjour {form.user.username} !')
            return redirect(get_next_url(request))
    else:
        form = LoginForm(request)

    return render(request, 'accounts/login.html', {
        'form': form,
        'next': request.POST.get('next') or request.GET.get('next', ''),
    })


@require_POST
def logout_view(request):
    """Déconnexion.

    @require_POST : uniquement par un formulaire (avec jeton CSRF). Avec un
    simple lien, une image piégée sur un autre site pourrait déconnecter
    l'utilisateur à son insu.
    """
    logout(request)  # supprime la session
    messages.info(request, 'Vous êtes déconnecté. À bientôt !')
    return redirect('home')


# @login_required : si personne n'est connecté, Django redirige vers
# settings.LOGIN_URL (la page de connexion) au lieu d'exécuter la vue.
@login_required
def profile(request, user_id):
    """Profil public d'un musicien.

    La variable s'appelle musician et pas user : dans les templates,
    « user » désigne déjà l'utilisateur connecté.
    get_object_or_404 renvoie une page 404 si l'id n'existe pas.
    """
    musician = get_object_or_404(User, id=user_id)
    memberships = musician.memberships.select_related('orchestra')
    return render(request, 'accounts/profile.html', {
        'musician': musician,
        'memberships': memberships,
    })


@login_required
def account_settings(request):
    """Page des paramètres : profil, mot de passe, thème, suppression.

    La page contient 4 formulaires. Chacun envoie un champ caché "action"
    qui dit lequel a été validé.

    Sécurité : on modifie TOUJOURS request.user, l'utilisateur connecté.
    Aucun id n'est lu dans l'adresse ou le formulaire, donc impossible de
    modifier le compte de quelqu'un d'autre.
    """
    user = request.user
    # Copie fraîche de l'utilisateur pour le formulaire de profil : un
    # ModelForm invalide modifie quand même l'objet qu'on lui donne. Avec
    # request.user, la barre latérale afficherait alors un pseudo refusé.
    profile_form = ProfileForm(instance=User.objects.get(id=user.id))
    password_form = PasswordForm(user)
    theme_form = ThemeForm(instance=user)
    delete_form = DeleteAccountForm(user)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'profile':
            # request.FILES contient les fichiers envoyés (la photo)
            profile_form = ProfileForm(request.POST, request.FILES,
                                       instance=User.objects.get(id=user.id))
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Votre profil a été mis à jour.')
                return redirect('accounts:settings')

        elif action == 'password':
            password_form = PasswordForm(user, request.POST)
            if password_form.is_valid():
                password_form.save()
                # Changer le mot de passe invalide la session : cette ligne
                # la met à jour pour ne pas déconnecter l'utilisateur.
                update_session_auth_hash(request, password_form.user)
                messages.success(request, 'Votre mot de passe a été changé.')
                return redirect('accounts:settings')

        elif action == 'theme':
            theme_form = ThemeForm(request.POST, instance=user)
            if theme_form.is_valid():
                theme_form.save()
                messages.success(request, 'Thème enregistré.')
                return redirect('accounts:settings')

        elif action == 'delete':
            delete_form = DeleteAccountForm(user, request.POST)
            if delete_form.is_valid():
                logout(request)
                # Le fichier de la photo n'est pas supprimé automatiquement
                user.profile_picture.delete(save=False)
                # CASCADE : adhésions, demandes, messages, favoris et
                # orchestres créés sont supprimés avec le compte.
                user.delete()
                messages.info(request, 'Votre compte a été supprimé.')
                return redirect('home')

    return render(request, 'accounts/settings.html', {
        'profile_form': profile_form,
        'password_form': password_form,
        'theme_form': theme_form,
        'delete_form': delete_form,
    })


@login_required
@require_POST
def set_theme(request):
    """Enregistre le thème choisi avec le bouton de la barre latérale.

    Appelée par main.js ($.post) à chaque clic : le thème est gardé en base
    et retrouvé à la prochaine connexion, sur n'importe quel ordinateur.
    On vérifie la valeur reçue : seules 'light' et 'dark' sont acceptées.
    """
    theme = request.POST.get('theme')
    if theme not in (User.LIGHT, User.DARK):
        return JsonResponse({'error': 'Thème inconnu.'}, status=400)
    request.user.theme = theme
    # update_fields : on n'écrit que la colonne theme dans la requête SQL
    request.user.save(update_fields=['theme'])
    return JsonResponse({'theme': theme})
