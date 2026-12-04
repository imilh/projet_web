# Soutenance du 18/12 : démonstration et préparation aux questions

Format : **3 minutes de présentation du site**, puis **questions du jury sur le code**.
L'ordinateur qui présente doit avoir la dernière version du code ouverte.

## Avant de passer

- [ ] Deux navigateurs (ou une fenêtre normale + une fenêtre privée) connectés :
  - **A** : `lea_violon@example.com`, administratrice de l'Orchestre Symphonique du Haut-Rhin ;
  - **B** : `chloe_violoncelle@example.com`, membre du même orchestre.
- [ ] Site en ligne ouvert (adresse alwaysdata). En secours : `python manage.py runserver` sur une base
  fraîche (supprimer `db.sqlite3`, puis lancer `migrate` et `seed`).
- [ ] VS Code ouvert sur le projet, avec les fichiers clés en onglets (voir plus bas).
- [ ] Thème clair au départ, zoom du navigateur à 125 % pour que le jury lise.

## Scénario de 3 minutes (une personne au clavier, une qui parle)

| Temps | Action | Ce qu'on dit |
|---|---|---|
| 0:00 | Accueil, puis tableau de bord de **A** | « Orchester Map met en relation des musiciens et des orchestres près de chez eux. Ici, le tableau de bord de Léa : ses orchestres, ses demandes, ses notifications. » |
| 0:25 | **Découvrir** : taper « Strasbourg », cliquer « Cherchent mon instrument » | « Les filtres se mettent à jour sans recharger la page, en AJAX avec jQuery. » |
| 0:50 | Ouvrir un orchestre, ☆ Favori, puis « Demander à rejoindre » | « Favori en AJAX ; la demande part à l'administrateur de l'orchestre. » |
| 1:10 | Revenir à l'Orchestre Symphonique, page **Gérer** | « Léa est administratrice : elle modifie l'orchestre, traite les demandes, retire des membres. Un simple membre reçoit une erreur 403, vérifiée côté serveur. » |
| 1:35 | **Salon** côte à côte A / B : B écrit un message avec un émoji | « Le message apparaît chez Léa en moins de 2 secondes : polling AJAX, car les WebSockets demanderaient des librairies interdites. » |
| 2:05 | A supprime le message (🗑️) | « Modération : le message disparaît aussi chez Chloé. » |
| 2:20 | Bouton **Thème sombre**, puis champ Ville dans les paramètres (« Colm ») | « Mode nuit enregistré dans le profil ; autocomplétion des villes avec l'API publique geo.api.gouv.fr. » |
| 2:40 | Réduire la fenêtre (vue mobile), puis touche Tab | « Le site est responsive et utilisable sans souris. » |
| 2:55 | Fin | « Django, jQuery et Bootstrap uniquement ; 81 tests automatiques. » |

Répétez le scénario au moins deux fois avec un chronomètre : 3 minutes passent très vite.

## Questions probables du jury : où regarder dans le code

Préparez **vous-mêmes** une réponse de deux ou trois phrases à chaque question, en relisant le fichier indiqué.
Chaque membre du groupe doit pouvoir répondre sur toutes les parties, pas seulement sur les siennes.

| Question | Fichier à relire |
|---|---|
| Comment le chat se met-il à jour sans recharger la page ? | `static/js/chat.js` (`fetchNewMessages`), `chat/views.py` (`get_messages`) |
| Pourquoi pas de WebSockets ? | `CONCEPTION.md` §2 |
| Comment empêchez-vous un membre de supprimer l'orchestre ? | `orchestras/views.py` (`get_orchestra_as_admin`), `orchestras/models.py` (`is_admin`) |
| Qu'est-ce que le jeton CSRF ? Comment l'envoyez-vous en AJAX ? | `static/js/main.js` (`$.ajaxSetup`), `templates/base.html` (balise meta) |
| Que se passe-t-il si quelqu'un écrit `<script>` dans le chat ? | `chat.js` (`buildMessage`, `.text()`) |
| Où est la programmation objet ? | `orchestras/models.py` (`accept()`, `is_member()`…), `chat/models.py` (`to_dict()`) |
| Comment le mot de passe est-il stocké ? | `accounts/forms.py` (`RegisterForm.save`, `set_password`) |
| Comment fonctionne le thème sombre ? | `main.js` (`#theme-toggle`), `static/css/style.css` (variables), `accounts/views.py` (`set_theme`) |
| Que fait `transaction.atomic` ? | `orchestras/models.py` (`JoinRequest.accept`), `orchestras/views.py` (`create`) |
| Comment testez-vous votre code ? | `orchester_map/tests.py`, `*/tests.py`, commande `python manage.py test` |
| Qu'est-ce qui change en production ? | `orchester_map/settings.py` (variables d'environnement), `DEPLOIEMENT.md` |
| Que feriez-vous avec plus de temps ? | Bilan du rapport : multilingue, notifications lues/non lues, pagination |

## Fichiers à ouvrir dans VS Code avant de passer

`orchestras/models.py`, `orchestras/views.py`, `chat/views.py`, `static/js/chat.js`, `static/js/main.js`,
`templates/base.html`, `orchester_map/settings.py`
