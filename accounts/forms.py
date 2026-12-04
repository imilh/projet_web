"""Formulaires de l'application accounts.

Un formulaire Django décrit les champs attendus, génère le HTML des champs
et surtout VÉRIFIE côté serveur les données envoyées : form.is_valid()
renvoie False et remplit form.errors si quelque chose ne va pas.
"""
from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.files.storage import default_storage

from .models import User

# Textes communs à l'inscription et à la modification du profil
USER_LABELS = {'username': 'Pseudonyme'}
USER_HELP_TEXTS = {'username': 'Lettres, chiffres et @ . + - _ uniquement.'}
USER_ERROR_MESSAGES = {
    'username': {'unique': 'Ce pseudonyme est déjà pris.'},
    'email': {'unique': 'Cette adresse email est déjà utilisée.'},
}

# Taille maximale d'une photo de profil : 2 Mo
MAX_PICTURE_SIZE = 2 * 1024 * 1024


def city_widget():
    """Champ texte « ville » avec autocomplétion des communes françaises.

    L'attribut data-city-autocomplete est repéré par main.js, qui interroge
    l'API publique geo.api.gouv.fr. autocomplete="off" désactive les
    suggestions du navigateur, qui se superposeraient aux nôtres.
    Utilisé dans les formulaires des musiciens ET des orchestres.
    """
    return forms.TextInput(attrs={'data-city-autocomplete': 'true',
                                  'autocomplete': 'off'})


def add_bootstrap_classes(form):
    """Ajoute à chaque champ du formulaire la classe CSS Bootstrap adaptée.

    Fonction réutilisée par tous les formulaires du site (orchestres
    compris), pour ne pas répéter les classes dans chaque template.
    """
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs['class'] = 'form-check-input'
        elif isinstance(widget, forms.Select):
            widget.attrs['class'] = 'form-select'
        else:
            widget.attrs['class'] = 'form-control'


class RegisterForm(forms.ModelForm):
    """Formulaire d'inscription.

    ModelForm : les champs, leurs types et leurs règles (obligatoire,
    longueur max, email unique...) sont déduits du modèle User.
    """

    # Le mot de passe est déclaré à part : on ne veut surtout pas le
    # recopier tel quel dans user.password (il doit être haché).
    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text='8 caractères minimum, pas uniquement des chiffres.')

    class Meta:
        model = User
        fields = ['username', 'email', 'city', 'main_instrument', 'musical_level']
        labels = USER_LABELS
        help_texts = USER_HELP_TEXTS
        # Messages d'erreur plus clairs que ceux de Django par défaut
        error_messages = USER_ERROR_MESSAGES
        widgets = {'city': city_widget()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean_email(self):
        """Une méthode clean_<champ> vérifie ou transforme un champ.

        On met l'email en minuscules : « Lea@Mail.fr » et « lea@mail.fr »
        désignent la même personne.
        """
        return self.cleaned_data['email'].lower()

    def clean_password(self):
        """Vérifie la solidité du mot de passe avec les règles de Django
        (AUTH_PASSWORD_VALIDATORS dans settings.py).

        Les champs sont vérifiés dans l'ordre : pseudo et email le sont déjà.
        Un utilisateur temporaire (non enregistré) permet de refuser un mot
        de passe trop proche du pseudo ou de l'email.
        """
        password = self.cleaned_data['password']
        candidate = User(username=self.cleaned_data.get('username', ''),
                         email=self.cleaned_data.get('email', ''))
        # Lève une ValidationError (affichée sous le champ) si refusé
        validate_password(password, user=candidate)
        return password

    def save(self, commit=True):
        """Crée l'utilisateur avec un mot de passe haché."""
        user = super().save(commit=False)  # objet créé mais pas enregistré
        user.set_password(self.cleaned_data['password'])  # hachage PBKDF2
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    """Formulaire de connexion par email et mot de passe.

    forms.Form (et pas ModelForm) : on ne crée rien en base, on vérifie
    seulement des identifiants.
    """

    email = forms.EmailField(
        label='Adresse email',
        widget=forms.EmailInput(attrs={'autocomplete': 'email'}))
    password = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))

    def __init__(self, request, *args, **kwargs):
        self.request = request
        self.user = None  # rempli par clean() si les identifiants sont bons
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean(self):
        """Vérifie le couple email / mot de passe.

        authenticate() cherche l'utilisateur et compare le mot de passe
        avec le hash enregistré. Il renvoie None si ça ne correspond pas.
        Le message ne dit pas lequel des deux est faux : on ne révèle pas
        quels emails sont inscrits.
        """
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        password = cleaned_data.get('password')
        if email and password:
            self.user = authenticate(self.request, email=email.lower(),
                                     password=password)
            if self.user is None:
                raise forms.ValidationError(
                    'Adresse email ou mot de passe incorrect.')
        return cleaned_data


class ProfileForm(forms.ModelForm):
    """Modification du profil musical depuis la page des paramètres."""

    # Case à cocher en plus des champs du modèle (pas enregistrée en base)
    remove_picture = forms.BooleanField(
        label='Supprimer ma photo de profil', required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'city', 'main_instrument',
                  'secondary_instruments', 'musical_level', 'biography',
                  'profile_picture']
        labels = USER_LABELS
        help_texts = {
            **USER_HELP_TEXTS,
            'secondary_instruments': 'Séparés par des virgules, ex. « alto, piano ».',
            'profile_picture': 'Image JPG, PNG, GIF ou WEBP de 2 Mo maximum.',
        }
        error_messages = USER_ERROR_MESSAGES
        widgets = {
            'city': city_widget(),
            'biography': forms.Textarea(attrs={'rows': 4}),
            # FileInput simple : la suppression passe par la case remove_picture.
            # accept="image/*" : le sélecteur de fichiers propose des images.
            'profile_picture': forms.FileInput(attrs={'accept': 'image/*'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)
        # On retient le nom de l'ancienne photo pour pouvoir effacer le
        # fichier du disque si elle est remplacée ou supprimée.
        self.old_picture_name = self.instance.profile_picture.name

    def clean_email(self):
        return self.cleaned_data['email'].lower()

    def clean_profile_picture(self):
        """Refuse les fichiers trop lourds (l'extension est déjà vérifiée par
        le validateur du modèle)."""
        picture = self.cleaned_data.get('profile_picture')
        if picture and picture.size > MAX_PICTURE_SIZE:
            raise forms.ValidationError('Image trop lourde : 2 Mo maximum.')
        return picture

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data['remove_picture']:
            # Chaîne vide = pas de photo (la colonne n'accepte pas NULL)
            user.profile_picture = ''
        # Si la photo a changé, l'ancien fichier ne sert plus : on l'efface
        if self.old_picture_name and user.profile_picture.name != self.old_picture_name:
            default_storage.delete(self.old_picture_name)
        if commit:
            user.save()
        return user


class PasswordForm(PasswordChangeForm):
    """Changement de mot de passe.

    On réutilise le formulaire de Django : il demande l'ancien mot de passe,
    le nouveau deux fois, et applique les règles de solidité.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)
        # Django met ici une liste HTML : on la remplace par une phrase simple
        self.fields['new_password1'].help_text = (
            '8 caractères minimum, pas uniquement des chiffres.')


class ThemeForm(forms.ModelForm):
    """Choix du thème clair ou sombre (enregistré dans users.theme)."""

    class Meta:
        model = User
        fields = ['theme']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)


class DeleteAccountForm(forms.Form):
    """Confirmation de la suppression du compte par le mot de passe.

    Redemander le mot de passe évite qu'une autre personne supprime le
    compte depuis un ordinateur resté connecté.
    """

    password = forms.CharField(
        label='Mot de passe actuel',
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}))

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        add_bootstrap_classes(self)

    def clean_password(self):
        password = self.cleaned_data['password']
        # check_password compare avec le hash enregistré en base
        if not self.user.check_password(password):
            raise forms.ValidationError('Mot de passe incorrect.')
        return password
