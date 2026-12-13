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
        """L'inscription crée le compte, email en minuscules et mot de passe haché."""
        response = self.client.post(reverse('accounts:register'), VALID_DATA)
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(username='nouveau_musicien')
        self.assertEqual(user.email, 'nouveau@example.com')  # mis en minuscules
        self.assertNotEqual(user.password, VALID_DATA['password'])  # pas en clair
        self.assertTrue(user.check_password(VALID_DATA['password']))

    def test_register_logs_user_in(self):
        """Après l'inscription, le musicien est déjà connecté."""
        self.client.post(reverse('accounts:register'), VALID_DATA)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_email_already_used(self):
        """Un email déjà utilisé est refusé."""
        User.objects.create_user(email='nouveau@example.com', username='autre',
                                 password='x')
        response = self.client.post(reverse('accounts:register'), VALID_DATA)
        self.assertContains(response, 'Cette adresse email est déjà utilisée.')
        self.assertEqual(User.objects.count(), 1)

    def test_password_too_short(self):
        """Un mot de passe trop court est refusé."""
        data = {**VALID_DATA, 'password': 'abc'}
        response = self.client.post(reverse('accounts:register'), data)
        self.assertContains(response, 'trop court')
        self.assertFalse(User.objects.exists())

    def test_missing_field(self):
        """Un champ obligatoire vide bloque l'inscription."""
        data = {**VALID_DATA, 'city': ''}
        response = self.client.post(reverse('accounts:register'), data)
        self.assertContains(response, 'Ce champ est obligatoire.')
        self.assertFalse(User.objects.exists())


class LoginLogoutTests(TestCase):

    def setUp(self):
        """Crée le compte de test lea."""
        self.user = User.objects.create_user(
            email='lea@example.com', username='lea', password='MotDePasse123!')

    def test_login_ok_redirects_to_dashboard(self):
        """Une connexion réussie mène au tableau de bord, même avec l'email en majuscules."""
        response = self.client.post(reverse('accounts:login'), {
            'email': 'LEA@example.com', 'password': 'MotDePasse123!'})
        self.assertRedirects(response, reverse('dashboard'))

    def test_login_wrong_password(self):
        """Un mauvais mot de passe affiche un message d'erreur."""
        response = self.client.post(reverse('accounts:login'), {
            'email': 'lea@example.com', 'password': 'faux'})
        self.assertContains(response, 'Adresse email ou mot de passe incorrect.')

    def test_private_page_redirects_to_login_then_back(self):
        """Une page privée renvoie vers la connexion, puis on revient sur cette page."""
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
        """Un next qui pointe vers un autre site est ignoré."""
        response = self.client.post(reverse('accounts:login'), {
            'email': 'lea@example.com', 'password': 'MotDePasse123!',
            'next': 'https://site-pirate.example/'})
        self.assertRedirects(response, reverse('dashboard'))

    def test_logout_requires_post(self):
        """La déconnexion refuse le GET."""
        self.client.force_login(self.user)
        response = self.client.get(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 405)  # méthode non autorisée

    def test_logout(self):
        """Après la déconnexion, les pages privées ne sont plus accessibles."""
        self.client.force_login(self.user)
        self.client.post(reverse('accounts:logout'))
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)  # renvoyé vers la connexion

    def test_public_pages_stay_public(self):
        """L'accueil, l'inscription et la connexion restent publiques."""
        for name in ['home', 'accounts:register', 'accounts:login']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)


# override_settings : pendant ces tests, les photos vont dans un dossier
# temporaire et pas dans media/
@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class SettingsTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        """Supprime le dossier temporaire des photos."""
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        """Crée deux comptes (lea et tom) et connecte lea."""
        self.user = User.objects.create_user(
            email='lea@example.com', username='lea', password='MotDePasse123!',
            city='Mulhouse', main_instrument='violon')
        self.other = User.objects.create_user(
            email='tom@example.com', username='tom', password='MotDePasse123!',
            city='Colmar', main_instrument='batterie')
        self.client.force_login(self.user)
        self.url = reverse('accounts:settings')

    def profile_data(self, **changes):
        """Données valides du formulaire de profil, avec les changements demandés."""
        data = {'action': 'profile', 'username': 'lea', 'email': 'lea@example.com',
                'city': 'Mulhouse', 'main_instrument': 'violon',
                'secondary_instruments': '', 'musical_level': User.BEGINNER,
                'biography': ''}
        data.update(changes)
        return data

    def test_settings_requires_login(self):
        """La page des paramètres demande d'être connecté."""
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_update_profile(self):
        """Le profil modifié est enregistré."""
        response = self.client.post(self.url, self.profile_data(
            city='Strasbourg', secondary_instruments='alto, piano',
            musical_level=User.ADVANCED, biography='Bonjour !'))
        self.assertRedirects(response, self.url)
        self.user.refresh_from_db()
        self.assertEqual(self.user.city, 'Strasbourg')
        self.assertEqual(self.user.secondary_instruments_list(), ['alto', 'piano'])
        self.assertEqual(self.user.musical_level, User.ADVANCED)

    def test_cannot_take_email_of_other_user(self):
        """On ne peut pas prendre l'email d'un autre compte."""
        response = self.client.post(self.url, self.profile_data(email='tom@example.com'))
        self.assertContains(response, 'Cette adresse email est déjà utilisée.')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'lea@example.com')

    def test_only_own_profile_is_modified(self):
        """Seul le profil de l'utilisateur connecté est modifié."""
        self.client.post(self.url, self.profile_data(city='Paris'))
        self.other.refresh_from_db()
        self.assertEqual(self.other.city, 'Colmar')

    def test_upload_and_remove_picture(self):
        """Une photo envoyée est enregistrée, puis supprimée avec la case à cocher."""
        picture = SimpleUploadedFile('photo.png', b'fausse image', content_type='image/png')
        self.client.post(self.url, self.profile_data(profile_picture=picture))
        self.user.refresh_from_db()
        self.assertTrue(self.user.profile_picture.name.startswith('profile_pictures/photo'))

        self.client.post(self.url, self.profile_data(remove_picture='on'))
        self.user.refresh_from_db()
        self.assertFalse(self.user.profile_picture)

    def test_picture_wrong_extension(self):
        """Un fichier qui n'est pas une image est refusé."""
        bad_file = SimpleUploadedFile('virus.exe', b'MZ', content_type='application/octet-stream')
        response = self.client.post(self.url, self.profile_data(profile_picture=bad_file))
        self.assertContains(response, 'extension')
        self.user.refresh_from_db()
        self.assertFalse(self.user.profile_picture)

    def test_picture_too_big(self):
        """Une photo de plus de 2 Mo est refusée."""
        big_file = SimpleUploadedFile('grosse.png', b'0' * (2 * 1024 * 1024 + 1))
        response = self.client.post(self.url, self.profile_data(profile_picture=big_file))
        self.assertContains(response, 'Image trop lourde')

    def test_change_password_keeps_user_logged_in(self):
        """Après un changement de mot de passe, l'utilisateur reste connecté."""
        response = self.client.post(self.url, {
            'action': 'password', 'old_password': 'MotDePasse123!',
            'new_password1': 'NouveauSecret456', 'new_password2': 'NouveauSecret456'})
        self.assertRedirects(response, self.url)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NouveauSecret456'))
        self.assertEqual(self.client.get(self.url).status_code, 200)  # toujours connecté

    def test_change_password_wrong_old_password(self):
        """Un ancien mot de passe faux bloque le changement."""
        self.client.post(self.url, {
            'action': 'password', 'old_password': 'faux',
            'new_password1': 'NouveauSecret456', 'new_password2': 'NouveauSecret456'})
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('MotDePasse123!'))

    def test_theme_is_saved_and_used(self):
        """Le thème choisi dans les paramètres est enregistré et appliqué."""
        self.client.post(self.url, {'action': 'theme', 'theme': User.DARK})
        self.user.refresh_from_db()
        self.assertEqual(self.user.theme, User.DARK)
        self.assertContains(self.client.get(self.url), 'data-bs-theme="dark"')

    def test_delete_account_wrong_password(self):
        """Un mot de passe faux empêche la suppression du compte."""
        self.client.post(self.url, {'action': 'delete', 'password': 'faux'})
        self.assertTrue(User.objects.filter(id=self.user.id).exists())

    def test_delete_account(self):
        """La suppression du compte efface aussi ses orchestres."""
        Orchestra.objects.create(name='Test', description='d', city='Mulhouse',
                                 musical_style='jazz', creator=self.user)
        response = self.client.post(self.url, {'action': 'delete', 'password': 'MotDePasse123!'})
        self.assertRedirects(response, reverse('home'))
        self.assertFalse(User.objects.filter(id=self.user.id).exists())
        self.assertFalse(Orchestra.objects.exists())  # supprimé en cascade


class ProfilePageTests(TestCase):

    def setUp(self):
        """Crée deux musiciens : lea et tom."""
        self.lea = User.objects.create_user(
            email='lea@example.com', username='lea', password='x',
            city='Mulhouse', main_instrument='violon', biography='Violoniste')
        self.tom = User.objects.create_user(
            email='tom@example.com', username='tom', password='x')

    def test_other_profile_is_visible_but_not_editable(self):
        """Le profil d'un autre est visible, sans lien de modification."""
        self.client.force_login(self.tom)
        response = self.client.get(reverse('accounts:profile', args=[self.lea.id]))
        self.assertContains(response, 'Violoniste')
        self.assertNotContains(response, 'Modifier mon profil')

    def test_own_profile_has_edit_link(self):
        """Son propre profil a le lien « Modifier mon profil »."""
        self.client.force_login(self.lea)
        response = self.client.get(reverse('accounts:profile', args=[self.lea.id]))
        self.assertContains(response, 'Modifier mon profil')


class ThemeTests(TestCase):
    def setUp(self):
        """Crée le compte de test lea."""
        self.user = User.objects.create_user(email='lea@example.com', username='lea', password='x')

    def test_theme_is_saved(self):
        """Le bouton de thème enregistre le choix en AJAX et l'applique aux pages."""
        self.client.force_login(self.user)
        response = self.client.post(reverse('accounts:set_theme'), {'theme': 'dark'})
        self.assertEqual(response.json(), {'theme': 'dark'})
        self.user.refresh_from_db()
        self.assertEqual(self.user.theme, 'dark')
        # Le thème enregistré est appliqué sur toutes les pages
        self.assertContains(self.client.get(reverse('dashboard')), 'data-bs-theme="dark"')

    def test_unknown_theme_is_refused(self):
        """Un thème inconnu est refusé (erreur 400)."""
        self.client.force_login(self.user)
        response = self.client.post(reverse('accounts:set_theme'), {'theme': 'rose'})
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertEqual(self.user.theme, 'light')

    def test_login_required(self):
        """Il faut être connecté pour enregistrer un thème."""
        response = self.client.post(reverse('accounts:set_theme'), {'theme': 'dark'})
        self.assertEqual(response.status_code, 302)
