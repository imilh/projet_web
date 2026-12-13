from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from orchestras.models import Orchestra, OrchestraMember
from .models import Message


class ChatTestCase(TestCase):
    """Un orchestre avec un administrateur (admin) et un membre (member),
    et un utilisateur extérieur (outsider)."""

    def setUp(self):
        """Crée l'orchestre, son administrateur, un membre et un utilisateur extérieur."""
        self.admin = User.objects.create_user(email='admin@ex.com', username='chef', password='x')
        self.member = User.objects.create_user(email='membre@ex.com', username='membre', password='x')
        self.outsider = User.objects.create_user(email='autre@ex.com', username='autre', password='x')
        self.orchestra = Orchestra.objects.create(
            name='Jazz Band', description='d', city='Mulhouse',
            musical_style='jazz', creator=self.admin)
        OrchestraMember.objects.create(user=self.admin, orchestra=self.orchestra,
                                       role=OrchestraMember.ADMIN)
        OrchestraMember.objects.create(user=self.member, orchestra=self.orchestra)

    def url(self, name):
        """Adresse d'une vue du chat pour l'orchestre de test."""
        return reverse(f'chat:{name}', args=[self.orchestra.id])

    def say(self, user, content):
        """Enregistre un message de user dans le salon de test."""
        return Message.objects.create(user=user, orchestra=self.orchestra, content=content)


class AccessTests(ChatTestCase):
    """Seuls les membres accèdent au salon : vérifié côté serveur."""

    def test_anonymous_is_redirected_to_login(self):
        """Un visiteur non connecté est renvoyé vers la connexion."""
        self.assertEqual(self.client.get(self.url('room')).status_code, 302)

    def test_outsider_gets_403_everywhere(self):
        """Un utilisateur extérieur reçoit 403 sur toutes les adresses du chat."""
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(self.url('room')).status_code, 403)
        self.assertEqual(self.client.get(self.url('get_messages')).status_code, 403)
        response = self.client.post(self.url('send_message'), {'content': 'Coucou'})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Message.objects.exists())

    def test_member_can_open_room(self):
        """Un membre peut ouvrir le salon."""
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(self.url('room')).status_code, 200)

    def test_removed_member_loses_access(self):
        """Un membre retiré de l'orchestre perd l'accès au chat."""
        OrchestraMember.objects.filter(user=self.member).delete()
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(self.url('get_messages')).status_code, 403)


class MessagesTests(ChatTestCase):

    def test_send_message(self):
        """Un membre envoie un message ; les espaces autour sont retirés."""
        self.client.force_login(self.member)
        response = self.client.post(self.url('send_message'), {'content': '  Salut 🎷  '})
        self.assertEqual(response.status_code, 201)
        message = Message.objects.get()
        self.assertEqual(message.content, 'Salut 🎷')  # espaces retirés
        self.assertEqual(message.user, self.member)
        self.assertEqual(response.json()['message']['author'], 'membre')

    def test_empty_or_too_long_message_refused(self):
        """Un message vide ou trop long est refusé."""
        self.client.force_login(self.member)
        self.assertEqual(self.client.post(self.url('send_message'), {'content': '   '}).status_code, 400)
        too_long = 'a' * (Message.MAX_LENGTH + 1)
        self.assertEqual(self.client.post(self.url('send_message'), {'content': too_long}).status_code, 400)
        self.assertFalse(Message.objects.exists())

    def test_history_in_chronological_order(self):
        """L'historique est dans l'ordre chronologique."""
        for number in range(3):
            self.say(self.admin, f'message {number}')
        self.client.force_login(self.member)
        data = self.client.get(self.url('get_messages'), {'after': 0}).json()
        contents = [message['content'] for message in data['messages']]
        self.assertEqual(contents, ['message 0', 'message 1', 'message 2'])

    def test_history_limited_to_last_50(self):
        """À l'ouverture, seuls les 50 derniers messages sont envoyés."""
        for number in range(60):
            self.say(self.admin, f'message {number}')
        self.client.force_login(self.member)
        data = self.client.get(self.url('get_messages'), {'after': 0}).json()
        self.assertEqual(len(data['messages']), 50)
        self.assertEqual(data['messages'][-1]['content'], 'message 59')

    def test_polling_returns_only_new_messages(self):
        """Le polling ne renvoie que les messages arrivés depuis le dernier affiché."""
        old = self.say(self.admin, 'ancien')
        new = self.say(self.admin, 'nouveau')
        self.client.force_login(self.member)
        data = self.client.get(self.url('get_messages'), {'after': old.id}).json()
        self.assertEqual([m['id'] for m in data['messages']], [new.id])

    def test_rooms_are_independent(self):
        """Les messages d'un autre salon n'apparaissent pas."""
        other = Orchestra.objects.create(name='Autre', description='d', city='Colmar',
                                         musical_style='rock', creator=self.outsider)
        OrchestraMember.objects.create(user=self.member, orchestra=other)
        Message.objects.create(user=self.member, orchestra=other, content='ailleurs')
        self.client.force_login(self.member)
        data = self.client.get(self.url('get_messages'), {'after': 0}).json()
        self.assertEqual(data['messages'], [])

    def test_is_mine_and_no_sensitive_data(self):
        """is_mine est juste et la réponse ne contient ni email ni mot de passe."""
        self.say(self.member, 'à moi')
        self.client.force_login(self.member)
        response = self.client.get(self.url('get_messages'), {'after': 0})
        self.assertTrue(response.json()['messages'][0]['is_mine'])
        self.assertNotContains(response, 'membre@ex.com')
        self.assertNotContains(response, 'pbkdf2')

    def test_get_messages_requires_get(self):
        """get_messages refuse le POST."""
        self.client.force_login(self.member)
        self.assertEqual(self.client.post(self.url('get_messages')).status_code, 405)


class ModerationTests(ChatTestCase):

    def test_only_admin_can_delete(self):
        """Seul l'administrateur peut supprimer un message."""
        message = self.say(self.member, 'message gênant')
        self.client.force_login(self.member)
        response = self.client.post(self.url('delete_message'), {'message_id': message.id})
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Message.objects.filter(id=message.id).exists())

        self.client.force_login(self.admin)
        response = self.client.post(self.url('delete_message'), {'message_id': message.id})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Message.objects.filter(id=message.id).exists())

    def test_admin_cannot_delete_message_of_other_room(self):
        """L'administrateur ne peut pas supprimer un message d'un autre salon."""
        other = Orchestra.objects.create(name='Autre', description='d', city='Colmar',
                                         musical_style='rock', creator=self.outsider)
        foreign = Message.objects.create(user=self.outsider, orchestra=other, content='x')
        self.client.force_login(self.admin)
        response = self.client.post(self.url('delete_message'), {'message_id': foreign.id})
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Message.objects.filter(id=foreign.id).exists())

    def test_deleted_message_disappears_from_ids(self):
        """Un message supprimé disparaît de la liste des id renvoyée au polling."""
        first = self.say(self.admin, 'un')
        second = self.say(self.admin, 'deux')
        second_id = second.id  # après delete(), Django remet second.id à None
        second.delete()
        self.client.force_login(self.member)
        data = self.client.get(self.url('get_messages'),
                               {'after': second_id, 'first': first.id}).json()
        self.assertEqual(data['ids'], [first.id])

    def test_can_delete_flag(self):
        """can_delete vaut True pour l'administrateur, False pour un membre."""
        self.say(self.member, 'x')
        self.client.force_login(self.admin)
        self.assertTrue(self.client.get(self.url('get_messages')).json()['messages'][0]['can_delete'])
        self.client.force_login(self.member)
        self.assertFalse(self.client.get(self.url('get_messages')).json()['messages'][0]['can_delete'])
