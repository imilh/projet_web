"""Modèle des messages du chat (table messages)."""
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from orchestras.models import Orchestra


class Message(models.Model):
    """Un message envoyé dans le salon d'un orchestre.

    Il n'y a pas de table « salon » : le salon d'un orchestre, ce sont
    simplement tous les messages qui ont cet orchestra_id.
    """

    MAX_LENGTH = 1000  # longueur maximale d'un message

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='messages')
    orchestra = models.ForeignKey(
        Orchestra, on_delete=models.CASCADE, related_name='messages')
    content = models.TextField('contenu', max_length=MAX_LENGTH)
    created_at = models.DateTimeField('envoyé le', auto_now_add=True)

    class Meta:
        db_table = 'messages'
        # Ordre chronologique ; l'id départage deux messages à la même seconde
        ordering = ['created_at', 'id']

    def __str__(self):
        return f'{self.user} : {self.content[:30]}'

    def to_dict(self, viewer, can_moderate):
        """Transforme le message en dictionnaire, envoyé en JSON au navigateur.

        viewer : l'utilisateur qui lit (pour savoir si le message est le sien).
        can_moderate : True si viewer est l'administrateur de l'orchestre.
        On n'envoie que le nécessaire : jamais l'email ni le mot de passe.
        """
        return {
            'id': self.id,
            'author': self.user.username,
            'author_url': reverse('accounts:profile', args=[self.user_id]),
            'content': self.content,
            # localtime : heure de Paris (TIME_ZONE) et pas UTC
            'time': timezone.localtime(self.created_at).strftime('%d/%m %H:%M'),
            'is_mine': self.user_id == viewer.id,
            'can_delete': can_moderate,
        }
