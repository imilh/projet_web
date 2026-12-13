from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from .forms import normalize_instruments
from chat.models import Message
from .models import Favorite, JoinRequest, Orchestra, OrchestraMember


def create_orchestra(admin, **fields):
    """Crée un orchestre et son administrateur."""
    data = {'name': 'Jazz Band', 'description': 'Un groupe', 'city': 'Mulhouse',
            'musical_style': 'jazz', 'wanted_instruments': 'piano, contrebasse',
            'recruitment_open': True}
    data.update(fields)
    orchestra = Orchestra.objects.create(creator=admin, **data)
    OrchestraMember.objects.create(user=admin, orchestra=orchestra,
                                   role=OrchestraMember.ADMIN)
    return orchestra


class OrchestraTestCase(TestCase):
    """Trois utilisateurs : admin (administrateur), member (membre) et
    visitor (ni l'un ni l'autre)."""

    def setUp(self):
        """Crée les trois utilisateurs et l'orchestre de test."""
        self.admin = User.objects.create_user(email='admin@ex.com', username='chef', password='x')
        self.member = User.objects.create_user(email='membre@ex.com', username='membre', password='x')
        self.visitor = User.objects.create_user(email='visiteur@ex.com', username='visiteur', password='x')
        self.orchestra = create_orchestra(self.admin)
        OrchestraMember.objects.create(user=self.member, orchestra=self.orchestra)

    def url(self, name, *args):
        """Adresse d'une vue de l'orchestre de test."""
        return reverse(f'orchestras:{name}', args=[self.orchestra.id, *args])


class CreateTests(OrchestraTestCase):

    def test_creator_becomes_admin(self):
        """Le créateur devient administrateur et les instruments sont nettoyés."""
        self.client.force_login(self.visitor)
        response = self.client.post(reverse('orchestras:create'), {
            'name': 'Mon groupe', 'description': 'Rock', 'city': 'Colmar',
            'musical_style': 'rock', 'wanted_instruments': ' Batterie,basse , ',
            'recruitment_open': 'on'})
        orchestra = Orchestra.objects.get(name='Mon groupe')
        self.assertRedirects(response, reverse('orchestras:detail', args=[orchestra.id]))
        self.assertEqual(orchestra.creator, self.visitor)
        self.assertTrue(orchestra.is_admin(self.visitor))
        self.assertEqual(orchestra.wanted_instruments, 'batterie, basse')

    def test_missing_name(self):
        """Un orchestre sans nom est refusé."""
        self.client.force_login(self.visitor)
        response = self.client.post(reverse('orchestras:create'), {
            'name': '', 'description': 'd', 'city': 'Colmar', 'musical_style': 'rock'})
        self.assertContains(response, 'Ce champ est obligatoire.')

    def test_normalize_instruments(self):
        """normalize_instruments met en minuscules et retire espaces, vides et doublons."""
        self.assertEqual(normalize_instruments(' Violon,flûte , ,violon'), 'violon, flûte')


class FilterTests(OrchestraTestCase):

    def setUp(self):
        """Ajoute un deuxième orchestre (Rockers) pour tester les filtres."""
        super().setUp()
        create_orchestra(self.admin, name='Rockers', city='Strasbourg',
                         musical_style='rock', wanted_instruments='guitare',
                         recruitment_open=False)
        self.client.force_login(self.visitor)

    def names(self, **filters):
        """Noms des orchestres affichés par la page Découvrir avec ces filtres."""
        response = self.client.get(reverse('orchestras:discover'), filters)
        return {orchestra.name for orchestra in response.context['orchestras']}

    def test_filters(self):
        """Chaque filtre garde seulement les orchestres qui correspondent."""
        self.assertEqual(self.names(), {'Jazz Band', 'Rockers'})
        self.assertEqual(self.names(city='strasb'), {'Rockers'})
        self.assertEqual(self.names(instrument='piano'), {'Jazz Band'})
        self.assertEqual(self.names(style='jazz'), {'Jazz Band'})
        self.assertEqual(self.names(status='closed'), {'Rockers'})
        self.assertEqual(self.names(city='Mulhouse', style='rock'), set())

    def test_ajax_returns_only_the_list(self):
        """Une requête jQuery reçoit seulement la liste, pas la page entière."""
        response = self.client.get(reverse('orchestras:discover'), {'style': 'rock'},
                                   HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertContains(response, 'Rockers')
        self.assertNotContains(response, '<html')  # pas la page entière


class AdminRightsTests(OrchestraTestCase):
    """Un non-administrateur ne doit accéder à AUCUNE action de gestion."""

    def test_non_admin_gets_403(self):
        """Un non-administrateur reçoit 403 sur la gestion et la suppression."""
        for user in [self.member, self.visitor]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.url('manage')).status_code, 403)
            self.assertEqual(self.client.post(self.url('manage'), {'name': 'Piraté'}).status_code, 403)
            self.assertEqual(self.client.post(self.url('delete')).status_code, 403)
        self.orchestra.refresh_from_db()
        self.assertEqual(self.orchestra.name, 'Jazz Band')

    def test_non_admin_cannot_answer_or_remove(self):
        """Un non-administrateur ne peut ni répondre à une demande ni retirer un membre."""
        join_request = JoinRequest.objects.create(user=self.visitor, orchestra=self.orchestra)
        membership = OrchestraMember.objects.get(user=self.member)
        self.client.force_login(self.member)
        response = self.client.post(self.url('answer_request', join_request.id), {'decision': 'accept'})
        self.assertEqual(response.status_code, 403)
        response = self.client.post(self.url('remove_member', membership.id))
        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.orchestra.is_member(self.visitor))
        self.assertTrue(self.orchestra.is_member(self.member))

    def test_admin_can_edit(self):
        """L'administrateur peut modifier son orchestre."""
        self.client.force_login(self.admin)
        response = self.client.post(self.url('manage'), {
            'name': 'Jazz Band 2', 'description': 'd', 'city': 'Mulhouse',
            'musical_style': 'jazz', 'wanted_instruments': ''})
        self.assertRedirects(response, self.url('manage'))
        self.orchestra.refresh_from_db()
        self.assertEqual(self.orchestra.name, 'Jazz Band 2')
        self.assertFalse(self.orchestra.recruitment_open)  # case décochée

    def test_admin_cannot_answer_request_of_other_orchestra(self):
        """L'administrateur ne peut pas traiter la demande d'un autre orchestre (404)."""
        other = create_orchestra(self.visitor, name='Autre')
        foreign_request = JoinRequest.objects.create(user=self.member, orchestra=other)
        self.client.force_login(self.admin)
        response = self.client.post(self.url('answer_request', foreign_request.id), {'decision': 'accept'})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(other.is_member(self.member))

    def test_admin_cannot_remove_himself(self):
        """L'administrateur ne peut pas se retirer lui-même."""
        admin_membership = OrchestraMember.objects.get(user=self.admin)
        self.client.force_login(self.admin)
        self.client.post(self.url('remove_member', admin_membership.id))
        self.assertTrue(self.orchestra.is_admin(self.admin))

    def test_admin_removes_member(self):
        """L'administrateur peut retirer un membre."""
        membership = OrchestraMember.objects.get(user=self.member)
        self.client.force_login(self.admin)
        self.client.post(self.url('remove_member', membership.id))
        self.assertFalse(self.orchestra.is_member(self.member))

    def test_admin_deletes_orchestra(self):
        """L'administrateur peut supprimer l'orchestre."""
        self.client.force_login(self.admin)
        response = self.client.post(self.url('delete'))
        self.assertRedirects(response, reverse('dashboard'))
        self.assertFalse(Orchestra.objects.filter(id=self.orchestra.id).exists())

    def test_actions_refuse_get(self):
        """La suppression refuse le GET."""
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.url('delete')).status_code, 405)


class JoinRequestTests(OrchestraTestCase):

    def test_request_then_accept(self):
        """Une demande acceptée fait du musicien un membre."""
        self.client.force_login(self.visitor)
        self.client.post(self.url('join'))
        join_request = JoinRequest.objects.get(user=self.visitor)
        self.assertEqual(join_request.status, JoinRequest.PENDING)

        self.client.force_login(self.admin)
        self.client.post(self.url('answer_request', join_request.id), {'decision': 'accept'})
        join_request.refresh_from_db()
        self.assertEqual(join_request.status, JoinRequest.ACCEPTED)
        self.assertTrue(self.orchestra.is_member(self.visitor))

    def test_refuse(self):
        """Une demande refusée ne rend pas membre."""
        join_request = JoinRequest.objects.create(user=self.visitor, orchestra=self.orchestra)
        self.client.force_login(self.admin)
        self.client.post(self.url('answer_request', join_request.id), {'decision': 'refuse'})
        join_request.refresh_from_db()
        self.assertEqual(join_request.status, JoinRequest.REFUSED)
        self.assertFalse(self.orchestra.is_member(self.visitor))

    def test_no_duplicate_request(self):
        """Deux clics sur « Rejoindre » ne créent qu'une seule demande."""
        self.client.force_login(self.visitor)
        self.client.post(self.url('join'))
        self.client.post(self.url('join'))
        self.assertEqual(JoinRequest.objects.filter(user=self.visitor).count(), 1)

    def test_request_again_after_refusal_reuses_row(self):
        """Une nouvelle demande après un refus réutilise la même ligne."""
        JoinRequest.objects.create(user=self.visitor, orchestra=self.orchestra,
                                   status=JoinRequest.REFUSED)
        self.client.force_login(self.visitor)
        self.client.post(self.url('join'))
        self.assertEqual(JoinRequest.objects.filter(user=self.visitor).count(), 1)
        self.assertEqual(JoinRequest.objects.get(user=self.visitor).status, JoinRequest.PENDING)

    def test_cannot_request_when_recruitment_closed(self):
        """Impossible de demander à rejoindre un orchestre qui ne recrute plus."""
        self.orchestra.recruitment_open = False
        self.orchestra.save()
        self.client.force_login(self.visitor)
        self.client.post(self.url('join'))
        self.assertFalse(JoinRequest.objects.filter(user=self.visitor).exists())

    def test_member_can_leave_but_not_admin(self):
        """Un membre peut quitter l'orchestre, pas l'administrateur."""
        self.client.force_login(self.member)
        self.client.post(self.url('leave'))
        self.assertFalse(self.orchestra.is_member(self.member))

        self.client.force_login(self.admin)
        self.client.post(self.url('leave'))
        self.assertTrue(self.orchestra.is_admin(self.admin))


class FavoriteTests(OrchestraTestCase):
    AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}  # en-tête envoyé par jQuery

    def test_toggle_with_ajax(self):
        """En AJAX, un clic ajoute le favori et un deuxième clic le retire."""
        self.client.force_login(self.visitor)
        response = self.client.post(self.url('toggle_favorite'), **self.AJAX)
        self.assertEqual(response.json(), {'is_favorite': True})
        self.assertTrue(self.orchestra.is_favorite_of(self.visitor))
        # Deuxième clic : le favori est retiré
        response = self.client.post(self.url('toggle_favorite'), **self.AJAX)
        self.assertEqual(response.json(), {'is_favorite': False})
        self.assertFalse(Favorite.objects.exists())

    def test_toggle_without_javascript_redirects(self):
        """Sans JavaScript, le favori est ajouté et on revient à la page de l'orchestre."""
        self.client.force_login(self.visitor)
        response = self.client.post(self.url('toggle_favorite'))
        self.assertRedirects(response, self.url('detail'))
        self.assertTrue(self.orchestra.is_favorite_of(self.visitor))

    def test_toggle_requires_post_and_login(self):
        """Le bouton favori demande d'être connecté et refuse le GET."""
        self.assertEqual(self.client.post(self.url('toggle_favorite')).status_code, 302)
        self.client.force_login(self.visitor)
        self.assertEqual(self.client.get(self.url('toggle_favorite')).status_code, 405)

    def test_favorites_page_lists_only_my_favorites(self):
        """La page des favoris ne montre que mes favoris."""
        other = create_orchestra(self.admin, name='Rock Club')
        Favorite.objects.create(user=self.visitor, orchestra=self.orchestra)
        Favorite.objects.create(user=self.member, orchestra=other)
        self.client.force_login(self.visitor)
        response = self.client.get(reverse('orchestras:favorites'))
        self.assertContains(response, 'Jazz Band')
        self.assertNotContains(response, 'Rock Club')

    def test_detail_button_shows_state(self):
        """Le bouton favori indique son état avec aria-pressed."""
        self.client.force_login(self.visitor)
        self.assertContains(self.client.get(self.url('detail')), 'aria-pressed="false"')
        Favorite.objects.create(user=self.visitor, orchestra=self.orchestra)
        self.assertContains(self.client.get(self.url('detail')), 'aria-pressed="true"')


class DashboardTests(OrchestraTestCase):
    def test_dashboard_requires_login(self):
        """Le tableau de bord demande d'être connecté."""
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 302)

    def test_member_sees_orchestra_and_chat_link(self):
        """Un membre voit son orchestre et le lien vers le salon."""
        self.client.force_login(self.member)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Jazz Band')
        self.assertContains(response, reverse('chat:room', args=[self.orchestra.id]))

    def test_admin_sees_pending_requests_count_and_notification(self):
        """L'administrateur voit le nombre de demandes et la notification."""
        JoinRequest.objects.create(user=self.visitor, orchestra=self.orchestra)
        self.client.force_login(self.admin)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, '1 demande en attente')
        self.assertContains(response, 'visiteur veut rejoindre')

    def test_request_status_and_answer_notification(self):
        """Le demandeur voit l'état de sa demande et la notification de réponse."""
        JoinRequest.objects.create(user=self.visitor, orchestra=self.orchestra,
                                   status=JoinRequest.REFUSED)
        self.client.force_login(self.visitor)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Refusée')
        self.assertContains(response, 'a été refusée')

    def test_message_notifications_exclude_my_messages_and_other_rooms(self):
        """Les notifications de messages excluent mes messages et les salons des autres."""
        Message.objects.create(user=self.admin, orchestra=self.orchestra, content='Répétition jeudi')
        Message.objects.create(user=self.member, orchestra=self.orchestra, content='Mon propre message')
        other = create_orchestra(self.visitor, name='Rock Club')
        Message.objects.create(user=self.visitor, orchestra=other, content='Secret du Rock Club')
        self.client.force_login(self.member)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Répétition jeudi')
        self.assertNotContains(response, 'Mon propre message')
        self.assertNotContains(response, 'Secret du Rock Club')


class CityAutocompleteTests(OrchestraTestCase):
    """Le champ ville est marqué pour l'autocomplétion (main.js)."""

    def test_city_fields_have_autocomplete_attribute(self):
        """Les champs ville sont marqués pour l'autocomplétion."""
        self.client.force_login(self.admin)
        for url in (reverse('orchestras:create'), reverse('accounts:settings')):
            self.assertContains(self.client.get(url), 'data-city-autocomplete')
        self.client.logout()
        self.assertContains(self.client.get(reverse('accounts:register')), 'data-city-autocomplete')
