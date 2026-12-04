"""Tests automatiques de l'authentification.

Lancer :  python manage.py test accounts

Django crée une base de test vide et temporaire : ces tests ne touchent
jamais à db.sqlite3. Chaque méthode test_... est un scénario ; self.client
joue le rôle d'un navigateur.
"""
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from orchestras.models import Orchestra
from .models import User

# Dossier temporaire pour les photos envoyées pendant les tests
TEST_MEDIA_ROOT = tempfile.mkdtemp()

VALID_DATA = {
    'username': 'nouveau_musicien',
    'email': 'Nouveau@Example.com',
    'password': 'UnBonMotDePasse42',
    'city': 'Mulhouse',
    'main_instrument': 'violon',
    'musical_level': User.INTERMEDIATE,
}


class RegisterTests(TestCase):

    def test_register_creates_user_with_hashed_password(self):
        response = self.client.post(reverse('accounts:register'), VALID_DATA)
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(username='nouveau_musicien')
        self.assertEqual(user.email, 'nouveau@example.com')  # mis en minuscules
        self.assertNotEqual(user.password, VALID_DATA['password'])  # pas en clair
        self.assertTrue(user.check_password(VALID_DATA['password']))

    def test_register_logs_user_in(self):
        self.client.post(reverse('accounts:register'), VALID_DATA)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_email_already_used(self):
        User.objects.create_user(email='nouveau@example.com', username='autre',
                                 password='x')
        response = self.client.post(reverse('accounts:register'), VALID_DATA)
        self.assertContains(response, 'Cette adresse email est déjà utilisée.')
        self.assertEqual(User.objects.count(), 1)

    def test_password_too_short(self):
        data = {**VALID_DATA, 'password': 'abc'}
        response = self.client.post(reverse('accounts:register'), data)
        self.assertContains(response, 'trop court')
        self.assertFalse(User.objects.exists())

    def test_missing_field(self):
        data = {**VALID_DATA, 'city': ''}
        response = self.client.post(reverse('accounts:register'), data)
        self.assertContains(response, 'Ce champ est obligatoire.')
        self.assertFalse(User.objects.exists())


class LoginLogoutTests(TestCase):

    def setUp(self):
        """Exécuté avant chaque test : crée un utilisateur."""
        self.user = User.objects.create_user(
            email='lea@example.com', username='lea', password='MotDePasse123!')

    def test_login_ok_redirects_to_dashboard(self):
        response = self.client.post(reverse('accounts:login'), {
            'email': 'LEA@example.com', 'password': 'MotDePasse123!'})
        self.assertRedirects(response, reverse('dashboard'))

    def test_login_wrong_password(self):
        response = self.client.post(reverse('accounts:login'), {
            'email': 'lea@example.com', 'password': 'faux'})
        self.assertContains(response, 'Adresse email ou mot de passe incorrect.')

    def test_private_page_redirects_to_login_then_back(self):
        # Pas connecté : redirection vers la connexion avec ?next=
        response = self.client.get(reverse('orchestras:discover'))
        login_url = reverse('accounts:login') + '?next=' + reverse('orchestras:discover')
        self.assertRedirects(response, login_url)
        # Après la connexion, on revient sur la page demandée
        response = self.client.post(login_url, {
            'email': 'lea@example.com', 'password': 'MotDePasse123!',
            'next': reverse('orchestras:discover')})
        self.assertRedirects(response, reverse('orchestras:discover'))

    def test_next_to_other_site_is_ignored(self):
        response = self.client.post(reverse('accounts:login'), {
            'email': 'lea@example.com', 'password': 'MotDePasse123!',
            'next': 'https://site-pirate.example/'})
        self.assertRedirects(response, reverse('dashboard'))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 405)  # méthode non autorisée

    def test_logout(self):
        self.client.force_login(self.user)
        self.client.post(reverse('accounts:logout'))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)  # renvoyé vers la connexion

    def test_public_pages_stay_public(self):
        for name in ['home', 'accounts:register', 'accounts:login']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)


# override_settings : pendant ces tests, les photos vont dans un dossier
# temporaire et pas dans media/
@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class SettingsTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user(
            email='lea@example.com', username='lea', password='MotDePasse123!',
            city='Mulhouse', main_instrument='violon')
        self.other = User.objects.create_user(
            email='tom@example.com', username='tom', password='MotDePasse123!',
            city='Colmar', main_instrument='batterie')
        self.client.force_login(self.user)
        self.url = reverse('accounts:settings')

    def profile_data(self, **changes):
        """Données valides du formulaire de profil, modifiables."""
        data = {'action': 'profile', 'username': 'lea', 'email': 'lea@example.com',
                'city': 'Mulhouse', 'main_instrument': 'violon',
                'secondary_instruments': '', 'musical_level': User.BEGINNER,
                'biography': ''}
        data.update(changes)
        return data

    def test_settings_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_update_profile(self):
        response = self.client.post(self.url, self.profile_data(
            city='Strasbourg', secondary_instruments='alto, piano',
            musical_level=User.ADVANCED, biography='Bonjour !'))
        self.assertRedirects(response, self.url)
        self.user.refresh_from_db()  # relit l'utilisateur depuis la base
        self.assertEqual(self.user.city, 'Strasbourg')
        self.assertEqual(self.user.secondary_instruments_list(), ['alto', 'piano'])
        self.assertEqual(self.user.musical_level, User.ADVANCED)

    def test_cannot_take_email_of_other_user(self):
        response = self.client.post(self.url, self.profile_data(email='tom@example.com'))
        self.assertContains(response, 'Cette adresse email est déjà utilisée.')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'lea@example.com')

    def test_only_own_profile_is_modified(self):
        self.client.post(self.url, self.profile_data(city='Paris'))
        self.other.refresh_from_db()
        self.assertEqual(self.other.city, 'Colmar')

    def test_upload_and_remove_picture(self):
        picture = SimpleUploadedFile('photo.png', b'fausse image', content_type='image/png')
        self.client.post(self.url, self.profile_data(profile_picture=picture))
        self.user.refresh_from_db()
        self.assertTrue(self.user.profile_picture.name.startswith('profile_pictures/photo'))

        self.client.post(self.url, self.profile_data(remove_picture='on'))
        self.user.refresh_from_db()
        self.assertFalse(self.user.profile_picture)

    def test_picture_wrong_extension(self):
        bad_file = SimpleUploadedFile('virus.exe', b'MZ', content_type='application/octet-stream')
        response = self.client.post(self.url, self.profile_data(profile_picture=bad_file))
        self.assertContains(response, 'extension')
        self.user.refresh_from_db()
        self.assertFalse(self.user.profile_picture)

    def test_picture_too_big(self):
        big_file = SimpleUploadedFile('grosse.png', b'0' * (2 * 1024 * 1024 + 1))
        response = self.client.post(self.url, self.profile_data(profile_picture=big_file))
        self.assertContains(response, 'Image trop lourde')

    def test_change_password_keeps_user_logged_in(self):
        response = self.client.post(self.url, {
            'action': 'password', 'old_password': 'MotDePasse123!',
            'new_password1': 'NouveauSecret456', 'new_password2': 'NouveauSecret456'})
        self.assertRedirects(response, self.url)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NouveauSecret456'))
        self.assertEqual(self.client.get(self.url).status_code, 200)  # toujours connecté

    def test_change_password_wrong_old_password(self):
        self.client.post(self.url, {
            'action': 'password', 'old_password': 'faux',
            'new_password1': 'NouveauSecret456', 'new_password2': 'NouveauSecret456'})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('MotDePasse123!'))

    def test_theme_is_saved_and_used(self):
        self.client.post(self.url, {'action': 'theme', 'theme': User.DARK})
        self.user.refresh_from_db()
        self.assertEqual(self.user.theme, User.DARK)
        self.assertContains(self.client.get(self.url), 'data-bs-theme="dark"')

    def test_delete_account_wrong_password(self):
        self.client.post(self.url, {'action': 'delete', 'password': 'faux'})
        self.assertTrue(User.objects.filter(id=self.user.id).exists())

    def test_delete_account(self):
        Orchestra.objects.create(name='Test', description='d', city='Mulhouse',
                                 musical_style='jazz', creator=self.user)
        response = self.client.post(self.url, {'action': 'delete', 'password': 'MotDePasse123!'})
        self.assertRedirects(response, reverse('home'))
        self.assertFalse(User.objects.filter(id=self.user.id).exists())
        self.assertFalse(Orchestra.objects.exists())  # supprimé en cascade


class ProfilePageTests(TestCase):

    def setUp(self):
        self.lea = User.objects.create_user(
            email='lea@example.com', username='lea', password='x',
            city='Mulhouse', main_instrument='violon', biography='Violoniste')
        self.tom = User.objects.create_user(
            email='tom@example.com', username='tom', password='x')

    def test_other_profile_is_visible_but_not_editable(self):
        self.client.force_login(self.tom)
        response = self.client.get(reverse('accounts:profile', args=[self.lea.id]))
        self.assertContains(response, 'Violoniste')
        self.assertNotContains(response, 'Modifier mon profil')

    def test_own_profile_has_edit_link(self):
        self.client.force_login(self.lea)
        response = self.client.get(reverse('accounts:profile', args=[self.lea.id]))
        self.assertContains(response, 'Modifier mon profil')


class ThemeTests(TestCase):
    """Étape 9 : le bouton de thème enregistre le choix en AJAX."""

    def setUp(self):
        self.user = User.objects.create_user(email='lea@example.com', username='lea', password='x')

    def test_theme_is_saved(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('accounts:set_theme'), {'theme': 'dark'})
        self.assertEqual(response.json(), {'theme': 'dark'})
        self.user.refresh_from_db()
        self.assertEqual(self.user.theme, 'dark')
        # Le thème enregistré est appliqué sur toutes les pages
        self.assertContains(self.client.get(reverse('dashboard')), 'data-bs-theme="dark"')

    def test_unknown_theme_is_refused(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('accounts:set_theme'), {'theme': 'rose'})
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertEqual(self.user.theme, 'light')

    def test_login_required(self):
        response = self.client.post(reverse('accounts:set_theme'), {'theme': 'dark'})
        self.assertEqual(response.status_code, 302)
