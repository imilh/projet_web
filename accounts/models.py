"""Modèle des utilisateurs (table users).

On hérite de AbstractUser, le modèle utilisateur de Django. On récupère
ainsi gratuitement : username, password (haché), date_joined, is_staff,
is_superuser... et tous les outils de connexion. On ajoute seulement nos
champs « musicien ».
"""
from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator
from django.db import models


class User(AbstractUser):
    """Un musicien inscrit sur le site."""

    # Valeurs possibles du niveau : (valeur en base, texte affiché)
    BEGINNER = 'beginner'
    INTERMEDIATE = 'intermediate'
    ADVANCED = 'advanced'
    LEVEL_CHOICES = [
        (BEGINNER, 'Débutant'),
        (INTERMEDIATE, 'Intermédiaire'),
        (ADVANCED, 'Avancé'),
    ]

    LIGHT = 'light'
    DARK = 'dark'
    THEME_CHOICES = [
        (LIGHT, 'Clair'),
        (DARK, 'Sombre'),
    ]

    # username (le pseudonyme) existe déjà dans AbstractUser et il est unique.
    # On redéfinit email pour le rendre obligatoire et unique : c'est lui
    # qui sert à se connecter.
    email = models.EmailField('adresse email', unique=True)
    city = models.CharField('ville', max_length=100)
    main_instrument = models.CharField('instrument principal', max_length=50)
    # Texte libre, instruments séparés par des virgules : "alto, piano"
    secondary_instruments = models.CharField(
        'instruments secondaires', max_length=200, blank=True)
    musical_level = models.CharField(
        'niveau musical', max_length=20, choices=LEVEL_CHOICES,
        default=BEGINNER)
    biography = models.TextField('description', blank=True)
    # FileField et pas ImageField : ImageField demande la librairie Pillow,
    # interdite dans ce projet. On vérifie au moins l'extension du fichier.
    profile_picture = models.FileField(
        'photo de profil', upload_to='profile_pictures/', blank=True,
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'gif', 'webp'])])
    theme = models.CharField(
        'thème', max_length=10, choices=THEME_CHOICES, default=LIGHT)
    # created_at : on utilise date_joined, déjà fourni par AbstractUser.

    # On se connecte avec l'email au lieu du pseudo.
    USERNAME_FIELD = 'email'
    # Champs demandés en plus par "python manage.py createsuperuser"
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users'  # même nom de table que dans CONCEPTION.md
        verbose_name = 'utilisateur'

    def __str__(self):
        return self.username

    def secondary_instruments_list(self):
        """Transforme "alto, piano" en ['alto', 'piano'] pour l'affichage."""
        return [name.strip() for name in self.secondary_instruments.split(',')
                if name.strip()]
