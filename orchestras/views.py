"""Vues des orchestres : découverte et filtres, détail, création, gestion,
demandes d'adhésion, favoris et tableau de bord.

Toutes ces pages sont privées : @login_required renvoie les visiteurs non
connectés vers la page de connexion.

Règles de sécurité appliquées dans chaque vue d'action :
  - @require_POST : une action qui modifie la base ne passe jamais par un
    simple lien (GET), toujours par un formulaire avec jeton CSRF ;
  - les droits sont vérifiés CÔTÉ SERVEUR (get_orchestra_as_admin...),
    même si les boutons sont déjà cachés dans le HTML.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from chat.models import Message
from .forms import OrchestraForm
from .models import Favorite, JoinRequest, Orchestra, OrchestraMember


# ---------------------------------------------------------------------
# Fonctions utilitaires
# ---------------------------------------------------------------------

def get_orchestra_as_admin(request, orchestra_id):
    """Renvoie l'orchestre si l'utilisateur connecté en est l'administrateur.

    Sinon : erreur 404 si l'orchestre n'existe pas, erreur 403 (accès
    interdit) si l'utilisateur n'est pas son administrateur.
    Appelée au début de TOUTES les vues de gestion.
    """
    orchestra = get_object_or_404(Orchestra, id=orchestra_id)
    if not orchestra.is_admin(request.user):
        raise PermissionDenied
    return orchestra


def read_filters(request):
    """Lit les filtres de recherche dans l'adresse (?city=...&style=...)."""
    return {
        'city': request.GET.get('city', '').strip(),
        'instrument': request.GET.get('instrument', '').strip(),
        'style': request.GET.get('style', ''),
        'status': request.GET.get('status', ''),
    }


def filter_orchestras(filters):
    """Renvoie les orchestres qui correspondent aux filtres.

    Chaque .filter() ajoute une condition WHERE à la requête SQL ; l'ORM
    la rend paramétrée (pas d'injection SQL possible).
    __icontains : « contient », sans tenir compte des majuscules.
    """
    orchestras = Orchestra.objects.all()
    if filters['city']:
        orchestras = orchestras.filter(city__icontains=filters['city'])
    if filters['instrument']:
        orchestras = orchestras.filter(wanted_instruments__icontains=filters['instrument'])
    if filters['style']:
        orchestras = orchestras.filter(musical_style=filters['style'])
    if filters['status'] == 'open':
        orchestras = orchestras.filter(recruitment_open=True)
    elif filters['status'] == 'closed':
        orchestras = orchestras.filter(recruitment_open=False)
    return orchestras


def is_ajax(request):
    """True si la requête vient de jQuery ($.get, $.post...).

    jQuery ajoute l'en-tête « X-Requested-With: XMLHttpRequest ».
    """
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


# ---------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------

@login_required
def discover(request):
    """Page de découverte : cartes des orchestres et filtres.

    Appelée normalement : renvoie la page entière.
    Appelée par jQuery (filtres sans rechargement) : renvoie seulement la
    liste des cartes, que discover.js insère dans la page.
    """
    filters = read_filters(request)
    orchestras = filter_orchestras(filters)

    if is_ajax(request):
        return render(request, 'orchestras/_orchestra_list.html',
                      {'orchestras': orchestras})

    # Valeurs proposées dans les champs (balise <datalist>) : uniquement
    # des villes et des instruments présents dans la base.
    all_orchestras = Orchestra.objects.all()
    cities = sorted({orchestra.city for orchestra in all_orchestras})
    instruments = sorted({name for orchestra in all_orchestras
                          for name in orchestra.wanted_instruments_list()})

    return render(request, 'orchestras/discover.html', {
        'orchestras': orchestras,
        'filters': filters,
        'style_choices': Orchestra.STYLE_CHOICES,
        'cities': cities,
        'instruments': instruments,
    })


@login_required
def detail(request, orchestra_id):
    """Page de détail d'un orchestre : informations, membres, actions."""
    orchestra = get_object_or_404(Orchestra, id=orchestra_id)
    # select_related('user') charge les utilisateurs dans la même requête SQL.
    # Tri par rôle : 'admin' < 'member' dans l'ordre alphabétique.
    members = orchestra.members.select_related('user').order_by('role', 'joined_at')
    # La demande de l'utilisateur pour cet orchestre, s'il en a une
    join_request = JoinRequest.objects.filter(
        user=request.user, orchestra=orchestra).first()
    return render(request, 'orchestras/detail.html', {
        'orchestra': orchestra,
        'members': members,
        'join_request': join_request,
        # Un template ne peut pas appeler une méthode avec un argument :
        # on calcule donc ces booléens ici.
        'is_member': orchestra.is_member(request.user),
        'is_admin': orchestra.is_admin(request.user),
        'is_favorite': orchestra.is_favorite_of(request.user),
    })


@login_required
def create(request):
    """Création d'un orchestre ; le créateur en devient l'administrateur."""
    if request.method == 'POST':
        form = OrchestraForm(request.POST)
        if form.is_valid():
            # transaction.atomic : l'orchestre et son administrateur sont
            # créés ensemble, ou pas du tout en cas d'erreur.
            with transaction.atomic():
                orchestra = form.save(commit=False)
                orchestra.creator = request.user  # jamais lu dans le formulaire
                orchestra.save()
                OrchestraMember.objects.create(
                    user=request.user, orchestra=orchestra,
                    role=OrchestraMember.ADMIN)
            messages.success(request, f'L\'orchestre « {orchestra.name} » est créé. Vous en êtes l\'administrateur.')
            return redirect('orchestras:detail', orchestra.id)
    else:
        form = OrchestraForm()
    return render(request, 'orchestras/create.html', {'form': form})


@login_required
def manage(request, orchestra_id):
    """Page de gestion : modifier l'orchestre, traiter les demandes, gérer
    les membres. Réservée à l'administrateur."""
    orchestra = get_orchestra_as_admin(request, orchestra_id)

    if request.method == 'POST':
        # Copie fraîche : un formulaire invalide modifierait sinon l'objet
        # affiché dans le titre de la page (même piège qu'à l'étape 6).
        form = OrchestraForm(request.POST,
                             instance=Orchestra.objects.get(id=orchestra.id))
        if form.is_valid():
            form.save()
            messages.success(request, 'Les informations de l\'orchestre sont enregistrées.')
            return redirect('orchestras:manage', orchestra.id)
    else:
        form = OrchestraForm(instance=orchestra)

    return render(request, 'orchestras/manage.html', {
        'orchestra': orchestra,
        'form': form,
        'members': orchestra.members.select_related('user').order_by('role', 'joined_at'),
        'pending_requests': orchestra.join_requests.filter(
            status=JoinRequest.PENDING).select_related('user'),
    })


# ---------------------------------------------------------------------
# Actions de l'administrateur
# ---------------------------------------------------------------------

@login_required
@require_POST
def delete(request, orchestra_id):
    """Supprime l'orchestre (et en cascade : membres, demandes, messages,
    favoris)."""
    orchestra = get_orchestra_as_admin(request, orchestra_id)
    name = orchestra.name
    orchestra.delete()
    messages.success(request, f'L\'orchestre « {name} » a été supprimé.')
    return redirect('dashboard')


@login_required
@require_POST
def answer_request(request, orchestra_id, request_id):
    """Accepte ou refuse une demande d'adhésion.

    Le bouton cliqué envoie decision=accept ou decision=refuse.
    get_object_or_404(..., orchestra=orchestra) : impossible de traiter une
    demande adressée à un AUTRE orchestre en changeant l'id dans l'adresse.
    """
    orchestra = get_orchestra_as_admin(request, orchestra_id)
    join_request = get_object_or_404(
        JoinRequest, id=request_id, orchestra=orchestra,
        status=JoinRequest.PENDING)

    if request.POST.get('decision') == 'accept':
        join_request.accept()
        messages.success(request, f'{join_request.user.username} fait maintenant partie de l\'orchestre.')
    else:
        join_request.refuse()
        messages.info(request, f'La demande de {join_request.user.username} a été refusée.')
    return redirect('orchestras:manage', orchestra.id)


@login_required
@require_POST
def remove_member(request, orchestra_id, member_id):
    """Retire un membre de l'orchestre (l'administrateur ne peut pas se
    retirer lui-même : il doit supprimer l'orchestre)."""
    orchestra = get_orchestra_as_admin(request, orchestra_id)
    member = get_object_or_404(OrchestraMember, id=member_id, orchestra=orchestra)
    if member.role == OrchestraMember.ADMIN:
        messages.error(request, 'L\'administrateur ne peut pas être retiré.')
    else:
        member.delete()
        messages.success(request, f'{member.user.username} a été retiré de l\'orchestre.')
    return redirect('orchestras:manage', orchestra.id)


# ---------------------------------------------------------------------
# Actions des musiciens
# ---------------------------------------------------------------------

@login_required
@require_POST
def request_join(request, orchestra_id):
    """Envoie une demande pour rejoindre un orchestre.

    La table join_requests n'autorise qu'une ligne par couple (musicien,
    orchestre). Après un refus, ou après avoir quitté l'orchestre, une
    nouvelle demande réutilise donc cette ligne en la remettant « en attente ».
    """
    orchestra = get_object_or_404(Orchestra, id=orchestra_id)

    if orchestra.is_member(request.user):
        messages.info(request, 'Vous faites déjà partie de cet orchestre.')
    elif not orchestra.recruitment_open:
        messages.error(request, 'Cet orchestre ne recrute pas en ce moment.')
    else:
        join_request, created = JoinRequest.objects.get_or_create(
            user=request.user, orchestra=orchestra)
        if not created and join_request.status == JoinRequest.PENDING:
            messages.info(request, 'Votre demande est déjà en attente.')
        else:
            join_request.status = JoinRequest.PENDING
            join_request.created_at = timezone.now()
            join_request.save()
            messages.success(request, 'Votre demande a été envoyée à l\'administrateur.')
    return redirect('orchestras:detail', orchestra.id)


@login_required
@require_POST
def leave(request, orchestra_id):
    """Quitter un orchestre (pas possible pour l'administrateur)."""
    orchestra = get_object_or_404(Orchestra, id=orchestra_id)
    membership = get_object_or_404(OrchestraMember, user=request.user, orchestra=orchestra)
    if membership.role == OrchestraMember.ADMIN:
        messages.error(request, 'En tant qu\'administrateur, vous ne pouvez pas quitter l\'orchestre : supprimez-le depuis la page de gestion.')
    else:
        membership.delete()
        messages.info(request, f'Vous avez quitté « {orchestra.name} ».')
    return redirect('orchestras:detail', orchestra.id)


@login_required
@require_POST
def toggle_favorite(request, orchestra_id):
    """Ajoute l'orchestre aux favoris, ou l'en retire s'il y est déjà.

    Appelée par jQuery ($.post) : répond en JSON, la page ne se recharge pas.
    Sans JavaScript (formulaire classique) : message puis retour à la page.
    """
    orchestra = get_object_or_404(Orchestra, id=orchestra_id)
    # get_or_create renvoie (objet, created) : created vaut False si le
    # favori existait déjà ; dans ce cas, le clic veut dire « retirer ».
    favorite, created = Favorite.objects.get_or_create(
        user=request.user, orchestra=orchestra)
    if not created:
        favorite.delete()
    is_favorite = created

    if is_ajax(request):
        return JsonResponse({'is_favorite': is_favorite})

    if is_favorite:
        messages.success(request, f'« {orchestra.name} » est dans vos favoris.')
    else:
        messages.info(request, f'« {orchestra.name} » a été retiré de vos favoris.')
    return redirect('orchestras:detail', orchestra.id)


# ---------------------------------------------------------------------
# Favoris et tableau de bord
# ---------------------------------------------------------------------

@login_required
def favorites(request):
    """Page des orchestres favoris de l'utilisateur connecté."""
    # On part de request.user : impossible de voir les favoris d'un autre.
    user_favorites = request.user.favorites.select_related('orchestra')
    return render(request, 'orchestras/favorites.html',
                  {'orchestras': [favorite.orchestra for favorite in user_favorites]})


def build_notifications(user, limit=8):
    """Construit la liste des notifications du tableau de bord.

    Pas de table « notifications » : on les calcule à partir des données
    existantes. Chaque notification est un dictionnaire
    {icon, text, url, date}, et la liste est triée de la plus récente à la
    plus ancienne.
    """
    notifications = []

    # 1. Demandes reçues pour les orchestres que l'utilisateur administre
    received = JoinRequest.objects.filter(
        status=JoinRequest.PENDING,
        orchestra__members__user=user,
        orchestra__members__role=OrchestraMember.ADMIN,
    ).select_related('user', 'orchestra')
    for join_request in received:
        notifications.append({
            'icon': '📩',
            'text': f'{join_request.user.username} veut rejoindre « {join_request.orchestra.name} »',
            'url': reverse('orchestras:manage', args=[join_request.orchestra_id]),
            'date': join_request.created_at,
        })

    # 2. Réponses aux demandes de l'utilisateur (acceptées ou refusées).
    # Limite : on n'a pas de date de réponse, on affiche la date de la demande.
    answered = user.join_requests.exclude(
        status=JoinRequest.PENDING).select_related('orchestra')
    for join_request in answered:
        accepted = join_request.status == JoinRequest.ACCEPTED
        notifications.append({
            'icon': '✅' if accepted else '❌',
            'text': f'Votre demande pour « {join_request.orchestra.name} » a été '
                    + ('acceptée' if accepted else 'refusée'),
            'url': reverse('orchestras:detail', args=[join_request.orchestra_id]),
            'date': join_request.created_at,
        })

    # 3. Derniers messages des AUTRES membres dans les salons de l'utilisateur
    recent_messages = Message.objects.filter(
        orchestra__members__user=user,
    ).exclude(user=user).select_related('user', 'orchestra').order_by('-created_at')[:5]
    for message in recent_messages:
        notifications.append({
            'icon': '💬',
            'text': f'{message.user.username} dans « {message.orchestra.name} » : {message.content[:60]}',
            'url': reverse('chat:room', args=[message.orchestra_id]),
            'date': message.created_at,
        })

    # .sort(key=...) : trie selon la date ; reverse=True : récentes d'abord
    notifications.sort(key=lambda notification: notification['date'], reverse=True)
    return notifications[:limit]


@login_required
def dashboard(request):
    """Tableau de bord personnel : orchestres, demandes, notifications."""
    user = request.user
    return render(request, 'orchestras/dashboard.html', {
        'memberships': user.memberships.select_related('orchestra').order_by('-joined_at'),
        'created_orchestras': user.created_orchestras.all(),
        'join_requests': user.join_requests.select_related('orchestra'),
        'notifications': build_notifications(user),
    })
