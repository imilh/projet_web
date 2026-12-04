"""Modèles des orchestres : orchestras, orchestra_members, join_requests,
favorites.

settings.AUTH_USER_MODEL désigne notre modèle accounts.User. On l'utilise
dans les ForeignKey plutôt que d'importer User directement : c'est la
méthode recommandée par Django.
"""
from django.conf import settings
from django.db import models, transaction


class Orchestra(models.Model):
    """Un orchestre (ou groupe) que les musiciens peuvent rejoindre."""

    STYLE_CHOICES = [
        ('classical', 'Classique'),
        ('jazz', 'Jazz'),
        ('rock', 'Rock'),
        ('pop', 'Pop'),
        ('metal', 'Métal'),
        ('brass_band', 'Fanfare'),
        ('folk', 'Folk'),
        ('other', 'Autre'),
    ]

    name = models.CharField('nom', max_length=100)
    description = models.TextField('description')
    city = models.CharField('ville', max_length=100)
    musical_style = models.CharField(
        'style musical', max_length=20, choices=STYLE_CHOICES)
    # Texte libre, instruments séparés par des virgules : "violon, flûte"
    wanted_instruments = models.CharField(
        'instruments recherchés', max_length=200, blank=True)
    recruitment_open = models.BooleanField('recrutement ouvert', default=True)
    # ForeignKey = clé étrangère vers users.id
    # on_delete=CASCADE : si le créateur supprime son compte, l'orchestre
    # est supprimé aussi.
    # related_name : depuis un utilisateur, user.created_orchestras.all()
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='created_orchestras', verbose_name='créateur')
    # auto_now_add : la date est remplie automatiquement à la création
    created_at = models.DateTimeField('créé le', auto_now_add=True)

    class Meta:
        db_table = 'orchestras'
        ordering = ['-created_at']  # les plus récents d'abord

    def __str__(self):
        return self.name

    def wanted_instruments_list(self):
        """Transforme "violon, flûte" en ['violon', 'flûte']."""
        return [name.strip() for name in self.wanted_instruments.split(',')
                if name.strip()]

    def member_count(self):
        """Nombre de membres (administrateur compris)."""
        return self.members.count()

    def is_member(self, user):
        """True si user fait partie de l'orchestre (quel que soit son rôle)."""
        if not user.is_authenticated:
            return False
        return self.members.filter(user=user).exists()

    def is_admin(self, user):
        """True si user est administrateur de l'orchestre.

        Toutes les vues de gestion appelleront cette méthode avant d'agir.
        """
        if not user.is_authenticated:
            return False
        return self.members.filter(
            user=user, role=OrchestraMember.ADMIN).exists()

    def is_favorite_of(self, user):
        """True si user a mis cet orchestre dans ses favoris."""
        if not user.is_authenticated:
            return False
        return self.favorited_by.filter(user=user).exists()

    def pending_requests_count(self):
        """Nombre de demandes d'adhésion en attente."""
        return self.join_requests.filter(status=JoinRequest.PENDING).count()


class OrchestraMember(models.Model):
    """Lien entre un musicien et un orchestre, avec son rôle.

    C'est la table intermédiaire de la relation plusieurs-à-plusieurs
    users <-> orchestras.
    """

    ADMIN = 'admin'
    MEMBER = 'member'
    ROLE_CHOICES = [
        (ADMIN, 'Administrateur'),
        (MEMBER, 'Membre'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='memberships')
    orchestra = models.ForeignKey(
        Orchestra, on_delete=models.CASCADE, related_name='members')
    role = models.CharField(
        'rôle', max_length=10, choices=ROLE_CHOICES, default=MEMBER)
    joined_at = models.DateTimeField('arrivé le', auto_now_add=True)

    class Meta:
        db_table = 'orchestra_members'
        constraints = [
            # Un musicien ne peut pas être deux fois membre du même orchestre
            models.UniqueConstraint(
                fields=['user', 'orchestra'], name='unique_member'),
        ]

    def __str__(self):
        return f'{self.user} dans {self.orchestra} ({self.role})'


class JoinRequest(models.Model):
    """Demande d'un musicien pour rejoindre un orchestre."""

    PENDING = 'pending'
    ACCEPTED = 'accepted'
    REFUSED = 'refused'
    STATUS_CHOICES = [
        (PENDING, 'En attente'),
        (ACCEPTED, 'Acceptée'),
        (REFUSED, 'Refusée'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='join_requests')
    orchestra = models.ForeignKey(
        Orchestra, on_delete=models.CASCADE, related_name='join_requests')
    status = models.CharField(
        'statut', max_length=10, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField('envoyée le', auto_now_add=True)

    class Meta:
        db_table = 'join_requests'
        ordering = ['-created_at']
        constraints = [
            # Une seule demande par musicien et par orchestre.
            # Une nouvelle demande après un refus réutilisera cette ligne.
            models.UniqueConstraint(
                fields=['user', 'orchestra'], name='unique_join_request'),
        ]

    def __str__(self):
        return f'{self.user} -> {self.orchestra} ({self.status})'

    def accept(self):
        """Accepte la demande : le musicien devient membre de l'orchestre.

        transaction.atomic : les deux écritures réussissent ensemble ou pas
        du tout (jamais une demande acceptée sans le membre correspondant).
        get_or_create ne crée pas de doublon si le musicien est déjà membre.
        """
        with transaction.atomic():
            self.status = self.ACCEPTED
            self.save()
            OrchestraMember.objects.get_or_create(
                user=self.user, orchestra=self.orchestra,
                defaults={'role': OrchestraMember.MEMBER})

    def refuse(self):
        """Refuse la demande."""
        self.status = self.REFUSED
        self.save()


class Favorite(models.Model):
    """Orchestre mis en favori par un musicien."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='favorites')
    orchestra = models.ForeignKey(
        Orchestra, on_delete=models.CASCADE, related_name='favorited_by')

    class Meta:
        db_table = 'favorites'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'orchestra'], name='unique_favorite'),
        ]

    def __str__(self):
        return f'{self.user} aime {self.orchestra}'
