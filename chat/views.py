"""Vues du chat : un salon par orchestre, réservé à ses membres.

Fonctionnement (polling AJAX, voir CONCEPTION.md §2.1 et §7.3) :
  1. room          : affiche la page du salon ;
  2. get_messages  : chat.js l'appelle toutes les 2 secondes et reçoit en
                     JSON les messages plus récents que le dernier affiché ;
  3. send_message  : chat.js y envoie un nouveau message ;
  4. delete_message: l'administrateur supprime un message (modération).

IMPORTANT : chacune de ces vues vérifie CÔTÉ SERVEUR que l'utilisateur est
membre de l'orchestre. Cacher le salon dans le HTML ne suffirait pas :
n'importe qui pourrait appeler ces adresses à la main.
"""
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET, require_POST

from orchestras.models import Orchestra
from orchestras.views import get_orchestra_as_admin
from .models import Message

# Nombre de messages chargés à l'ouverture du salon
HISTORY_SIZE = 50


def get_orchestra_as_member(request, orchestra_id):
    """Renvoie l'orchestre si l'utilisateur connecté en est membre.

    Sinon : 404 si l'orchestre n'existe pas, 403 (accès interdit) si
    l'utilisateur n'en fait pas partie.
    """
    orchestra = get_object_or_404(Orchestra, id=orchestra_id)
    if not orchestra.is_member(request.user):
        raise PermissionDenied
    return orchestra


def read_int(value):
    """Convertit un paramètre de l'adresse en entier (0 s'il est invalide)."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


@login_required
def room(request, orchestra_id):
    """Page du salon de discussion.

    Les messages ne sont pas mis dans le HTML : chat.js les charge dès
    l'ouverture avec get_messages, puis toutes les 2 secondes. Un seul
    code affiche donc les anciens et les nouveaux messages.
    """
    orchestra = get_orchestra_as_member(request, orchestra_id)
    return render(request, 'chat/room.html', {
        'orchestra': orchestra,
        'members': orchestra.members.select_related('user').order_by('role', 'joined_at'),
        'is_admin': orchestra.is_admin(request.user),
        'emojis': ['😀', '😂', '😍', '👍', '👏', '🎵', '🎶', '🎸', '🎻', '🎷', '🥁', '🎹', '🎺', '🔥'],
        'max_length': Message.MAX_LENGTH,
    })


@login_required
@require_GET
def get_messages(request, orchestra_id):
    """Renvoie en JSON les nouveaux messages du salon.

    Paramètres de l'adresse :
      after : id du dernier message affiché. Les id augmentent toujours,
              donc « id > after » = les messages arrivés depuis.
              after=0 (ouverture du salon) : les 50 derniers messages.
      first : id du plus ancien message affiché. On renvoie la liste des id
              encore existants à partir de lui : chat.js retire de l'écran
              ceux qui ont été supprimés par la modération.
    """
    orchestra = get_orchestra_as_member(request, orchestra_id)
    after = read_int(request.GET.get('after'))
    first = read_int(request.GET.get('first'))

    all_messages = orchestra.messages.select_related('user').order_by('id')
    if after == 0:
        # Les 50 derniers : on les prend du plus récent au plus ancien, puis
        # on retourne la liste ([::-1]) pour l'ordre chronologique.
        new_messages = list(all_messages.order_by('-id')[:HISTORY_SIZE])[::-1]
    else:
        new_messages = all_messages.filter(id__gt=after)

    can_moderate = orchestra.is_admin(request.user)
    data = {
        'messages': [message.to_dict(request.user, can_moderate)
                     for message in new_messages],
    }
    if first:
        data['ids'] = list(orchestra.messages.filter(id__gte=first)
                           .values_list('id', flat=True))
    return JsonResponse(data)


@login_required
@require_POST
def send_message(request, orchestra_id):
    """Enregistre un message envoyé par chat.js et le renvoie en JSON."""
    orchestra = get_orchestra_as_member(request, orchestra_id)
    content = request.POST.get('content', '').strip()

    # Vérifications côté serveur (le navigateur peut être contourné)
    if not content:
        return JsonResponse({'error': 'Le message est vide.'}, status=400)
    if len(content) > Message.MAX_LENGTH:
        return JsonResponse(
            {'error': f'Message trop long ({Message.MAX_LENGTH} caractères maximum).'},
            status=400)

    message = Message.objects.create(
        user=request.user, orchestra=orchestra, content=content)
    # Code 201 = « créé »
    return JsonResponse(
        {'message': message.to_dict(request.user, orchestra.is_admin(request.user))},
        status=201)


@login_required
@require_POST
def delete_message(request, orchestra_id):
    """Modération : l'administrateur de l'orchestre supprime un message.

    Les autres membres le verront disparaître à leur prochaine mise à jour
    (grâce au paramètre first de get_messages).
    """
    orchestra = get_orchestra_as_admin(request, orchestra_id)
    # orchestra=orchestra : impossible de supprimer un message d'un autre salon
    message = get_object_or_404(
        Message, id=read_int(request.POST.get('message_id')), orchestra=orchestra)
    message.delete()
    return JsonResponse({'deleted': True})
