"""Tests de sécurité : on fait le tour de TOUTES les adresses du site
pour vérifier les droits d'accès."""
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from chat.models import Message
from orchestras.models import JoinRequest, Orchestra, OrchestraMember


class SiteAccessTests(TestCase):

    def setUp(self):
        """Crée l'orchestre de test, ses utilisateurs et les listes d'adresses à vérifier."""
        self.admin = User.objects.create_user(email='admin@ex.com', username='chef', password='x')
        self.member = User.objects.create_user(email='membre@ex.com', username='membre', password='x')
        self.visitor = User.objects.create_user(email='visiteur@ex.com', username='visiteur', password='x')
        self.orchestra = Orchestra.objects.create(
            name='Jazz Band', description='d', city='Mulhouse',
            musical_style='jazz', creator=self.admin)
        OrchestraMember.objects.create(user=self.admin, orchestra=self.orchestra,
                                       role=OrchestraMember.ADMIN)
        self.membership = OrchestraMember.objects.create(user=self.member, orchestra=self.orchestra)
        self.join_request = JoinRequest.objects.create(user=self.visitor, orchestra=self.orchestra)
        self.message = Message.objects.create(user=self.member, orchestra=self.orchestra, content='x')

        oid = self.orchestra.id
        # Pages affichées avec GET : il faut être connecté
        self.private_pages = [
            reverse('dashboard'),
            reverse('orchestras:discover'),
            reverse('orchestras:create'),
            reverse('orchestras:favorites'),
            reverse('orchestras:detail', args=[oid]),
            reverse('orchestras:manage', args=[oid]),
            reverse('accounts:profile', args=[self.member.id]),
            reverse('accounts:settings'),
            reverse('chat:room', args=[oid]),
            reverse('chat:get_messages', args=[oid]),
        ]
        # Actions qui modifient la base : POST uniquement
        self.post_actions = [
            reverse('accounts:logout'),
            reverse('accounts:set_theme'),
            reverse('orchestras:delete', args=[oid]),
            reverse('orchestras:join', args=[oid]),
            reverse('orchestras:leave', args=[oid]),
            reverse('orchestras:toggle_favorite', args=[oid]),
            reverse('orchestras:answer_request', args=[oid, self.join_request.id]),
            reverse('orchestras:remove_member', args=[oid, self.membership.id]),
            reverse('chat:send_message', args=[oid]),
            reverse('chat:delete_message', args=[oid]),
        ]
        # Actions réservées à l'administrateur de l'orchestre (envoyées en POST)
        self.admin_actions = [
            (reverse('orchestras:manage', args=[oid]), {'name': 'Piraté'}),
            (reverse('orchestras:delete', args=[oid]), {}),
            (reverse('orchestras:answer_request', args=[oid, self.join_request.id]),
             {'decision': 'accept'}),
            (reverse('orchestras:remove_member', args=[oid, self.membership.id]), {}),
            (reverse('chat:delete_message', args=[oid]), {'message_id': self.message.id}),
        ]

    def test_public_pages(self):
        """Les pages publiques s'ouvrent sans connexion."""
        for url in (reverse('home'), reverse('accounts:login'), reverse('accounts:register')):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_anonymous_is_sent_to_login_everywhere(self):
        """Un visiteur non connecté est renvoyé vers la connexion sur chaque page privée."""
        login_url = reverse('accounts:login')
        for url in self.private_pages:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(login_url))

    def test_actions_refuse_get(self):
        """Les actions refusent le GET (erreur 405)."""
        self.client.force_login(self.admin)
        for url in self.post_actions:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)

    def test_admin_actions_forbidden_for_member(self):
        """Un simple membre reçoit 403 sur toutes les actions de l'administrateur."""
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse('orchestras:manage', args=[self.orchestra.id])).status_code, 403)
        for url, data in self.admin_actions:
            with self.subTest(url=url):
                response = self.client.post(url, data) if data or 'manage' not in url \
                    else self.client.get(url)
                self.assertEqual(response.status_code, 403)
        # Rien n'a changé dans la base
        self.assertEqual(Orchestra.objects.get(id=self.orchestra.id).name, 'Jazz Band')
        self.assertTrue(Message.objects.filter(id=self.message.id).exists())
        self.join_request.refresh_from_db()
        self.assertEqual(self.join_request.status, JoinRequest.PENDING)
        self.assertTrue(OrchestraMember.objects.filter(id=self.membership.id).exists())

    def test_post_without_csrf_token_is_refused(self):
        """Un POST sans jeton CSRF est refusé."""
        # Le client de test ignore le CSRF par défaut : on l'active ici
        self.client = self.client_class(enforce_csrf_checks=True)
        self.client.force_login(self.admin)
        response = self.client.post(reverse('orchestras:delete', args=[self.orchestra.id]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Orchestra.objects.filter(id=self.orchestra.id).exists())

    def test_custom_error_pages(self):
        """Les pages d'erreur 404 et 403 du site sont utilisées."""
        # Pendant les tests, DEBUG vaut False : on voit les vraies pages d'erreur
        self.client.force_login(self.visitor)
        response = self.client.get('/cette-page-n-existe-pas/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        response = self.client.get(reverse('chat:room', args=[self.orchestra.id]))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, '403.html')
