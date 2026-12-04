"""Commande « python manage.py seed » : remplit la base avec des données de test.

La base (db.sqlite3) n'est pas sur git : chaque membre du groupe la recrée
avec "python manage.py migrate" puis "python manage.py seed" et obtient
exactement les mêmes données.

Tous les comptes de test ont le mot de passe TEST_PASSWORD ci-dessous.
Ce sont de fausses données, à ne jamais utiliser sur le vrai site.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from chat.models import Message
from orchestras.models import Favorite, JoinRequest, Orchestra, OrchestraMember

TEST_PASSWORD = 'musique2026'

# (pseudo, ville, instrument principal, instruments secondaires, niveau, bio)
TEST_USERS = [
    ('lea_violon', 'Mulhouse', 'violon', 'alto', User.ADVANCED,
     'Violoniste depuis 15 ans, passionnée de musique de chambre.'),
    ('hugo_sax', 'Strasbourg', 'saxophone', 'clarinette', User.INTERMEDIATE,
     'Saxophoniste alto, fan de bebop et de jam sessions.'),
    ('camille_piano', 'Colmar', 'piano', 'chant', User.ADVANCED,
     'Pianiste classique qui aime aussi la pop.'),
    ('theo_batterie', 'Mulhouse', 'batterie', 'percussions', User.INTERMEDIATE,
     'Batteur, du rock au métal.'),
    ('ines_guitare', 'Strasbourg', 'guitare', 'basse', User.BEGINNER,
     'Je joue de la guitare depuis un an et je cherche un premier groupe.'),
    ('nathan_trompette', 'Mulhouse', 'trompette', '', User.INTERMEDIATE,
     'Trompettiste en fanfare depuis le collège.'),
    ('chloe_violoncelle', 'Colmar', 'violoncelle', '', User.ADVANCED,
     'Violoncelliste, diplômée du conservatoire.'),
    ('lucas_basse', 'Strasbourg', 'basse', 'contrebasse', User.BEGINNER,
     'Bassiste débutant, motivé !'),
]

# (nom, ville, style, instruments recherchés, recrutement ouvert,
#  pseudo du créateur, description)
TEST_ORCHESTRAS = [
    ('Orchestre Symphonique du Haut-Rhin', 'Mulhouse', 'classical',
     'violoncelle, flûte, hautbois', True, 'lea_violon',
     'Orchestre amateur qui prépare deux concerts par an.'),
    ('Les Cuivres de la Thur', 'Mulhouse', 'brass_band',
     'trompette, trombone, tuba', True, 'nathan_trompette',
     'Fanfare festive pour les carnavals et fêtes de village.'),
    ('Strasbourg Jazz Collective', 'Strasbourg', 'jazz',
     'contrebasse, piano', True, 'hugo_sax',
     'Jam session tous les jeudis soir, standards et compositions.'),
    ('Riff Raff', 'Strasbourg', 'rock',
     'chant, guitare', False, 'lucas_basse',
     'Groupe de rock qui reprend les classiques des années 70.'),
    ('Colmar Pop Session', 'Colmar', 'pop',
     'batterie, basse', True, 'camille_piano',
     'On monte un groupe pop pour jouer dans les bars de Colmar.'),
    ('Iron Rhine', 'Mulhouse', 'metal',
     'guitare, batterie', True, 'theo_batterie',
     'Métal mélodique, répétitions le samedi.'),
]

# (pseudo, nom de l'orchestre) : membres simples, en plus des créateurs
TEST_MEMBERS = [
    ('chloe_violoncelle', 'Orchestre Symphonique du Haut-Rhin'),
    ('camille_piano', 'Orchestre Symphonique du Haut-Rhin'),
    ('theo_batterie', 'Les Cuivres de la Thur'),
    ('ines_guitare', 'Strasbourg Jazz Collective'),
    ('theo_batterie', 'Riff Raff'),
]

# (pseudo, nom de l'orchestre, statut)
TEST_REQUESTS = [
    ('chloe_violoncelle', 'Orchestre Symphonique du Haut-Rhin', JoinRequest.ACCEPTED),
    ('camille_piano', 'Orchestre Symphonique du Haut-Rhin', JoinRequest.ACCEPTED),
    ('theo_batterie', 'Les Cuivres de la Thur', JoinRequest.ACCEPTED),
    ('ines_guitare', 'Strasbourg Jazz Collective', JoinRequest.ACCEPTED),
    ('theo_batterie', 'Riff Raff', JoinRequest.ACCEPTED),
    ('lucas_basse', 'Strasbourg Jazz Collective', JoinRequest.PENDING),
    ('camille_piano', 'Strasbourg Jazz Collective', JoinRequest.PENDING),
    ('lea_violon', 'Colmar Pop Session', JoinRequest.PENDING),
    ('ines_guitare', 'Riff Raff', JoinRequest.REFUSED),
]

# (pseudo, nom de l'orchestre, message, il y a combien de minutes)
TEST_MESSAGES = [
    ('lea_violon', 'Orchestre Symphonique du Haut-Rhin',
     'Bienvenue à tous ! Première répétition mardi à 19h.', 180),
    ('chloe_violoncelle', 'Orchestre Symphonique du Haut-Rhin',
     'Super, je serai là. On travaille quelle symphonie ?', 170),
    ('lea_violon', 'Orchestre Symphonique du Haut-Rhin',
     'La 9e de Dvořák, je vous envoie les partitions.', 160),
    ('camille_piano', 'Orchestre Symphonique du Haut-Rhin',
     'Merci Léa 🎻', 30),
    ('nathan_trompette', 'Les Cuivres de la Thur',
     'Le carnaval approche, on répète samedi ?', 90),
    ('theo_batterie', 'Les Cuivres de la Thur',
     'Ok pour samedi 14h 🥁', 85),
    ('hugo_sax', 'Strasbourg Jazz Collective',
     'Jam jeudi : on commence par Autumn Leaves.', 60),
    ('ines_guitare', 'Strasbourg Jazz Collective',
     'Je vais réviser les accords !', 45),
]

# (pseudo, nom de l'orchestre)
TEST_FAVORITES = [
    ('ines_guitare', 'Orchestre Symphonique du Haut-Rhin'),
    ('ines_guitare', 'Les Cuivres de la Thur'),
    ('camille_piano', 'Strasbourg Jazz Collective'),
    ('theo_batterie', 'Strasbourg Jazz Collective'),
]


class Command(BaseCommand):
    help = 'Remplit la base avec des données de test réalistes.'

    # transaction.atomic : tout est enregistré, ou rien du tout en cas d'erreur
    @transaction.atomic
    def handle(self, *args, **options):
        if User.objects.filter(email='admin@example.com').exists():
            self.stdout.write('Les données de test sont déjà présentes.')
            return

        # Compte administrateur du site (accès à /admin/)
        User.objects.create_superuser(
            email='admin@example.com', username='admin',
            password=TEST_PASSWORD, city='Mulhouse',
            main_instrument='piano')

        # Musiciens. create_user hache le mot de passe automatiquement.
        users = {}
        for username, city, main, secondary, level, bio in TEST_USERS:
            users[username] = User.objects.create_user(
                email=f'{username}@example.com', username=username,
                password=TEST_PASSWORD, city=city, main_instrument=main,
                secondary_instruments=secondary, musical_level=level,
                biography=bio)

        # Orchestres : le créateur devient automatiquement administrateur
        orchestras = {}
        for name, city, style, wanted, is_open, creator, desc in TEST_ORCHESTRAS:
            orchestra = Orchestra.objects.create(
                name=name, city=city, musical_style=style,
                wanted_instruments=wanted, recruitment_open=is_open,
                creator=users[creator], description=desc)
            OrchestraMember.objects.create(
                user=users[creator], orchestra=orchestra,
                role=OrchestraMember.ADMIN)
            orchestras[name] = orchestra

        for username, orchestra_name in TEST_MEMBERS:
            OrchestraMember.objects.create(
                user=users[username], orchestra=orchestras[orchestra_name],
                role=OrchestraMember.MEMBER)

        for username, orchestra_name, status in TEST_REQUESTS:
            JoinRequest.objects.create(
                user=users[username], orchestra=orchestras[orchestra_name],
                status=status)

        now = timezone.now()
        for username, orchestra_name, content, minutes_ago in TEST_MESSAGES:
            message = Message.objects.create(
                user=users[username], orchestra=orchestras[orchestra_name],
                content=content)
            # auto_now_add a mis l'heure actuelle : on la recule pour avoir
            # une conversation étalée dans le temps.
            message.created_at = now - timedelta(minutes=minutes_ago)
            message.save()

        for username, orchestra_name in TEST_FAVORITES:
            Favorite.objects.create(
                user=users[username], orchestra=orchestras[orchestra_name])

        self.stdout.write(self.style.SUCCESS(
            f'{User.objects.count()} utilisateurs, '
            f'{Orchestra.objects.count()} orchestres, '
            f'{OrchestraMember.objects.count()} adhésions, '
            f'{JoinRequest.objects.count()} demandes, '
            f'{Message.objects.count()} messages, '
            f'{Favorite.objects.count()} favoris créés.'))
