# Écho — Étape 1 : analyse et conception

> Projet de Programmation Web, ENSISA 1A IR, 2026-2027.
> Rendu le **13/12/2026 à 23h59** sur Moodle, présentation le **18/12/2026** au matin.

---

## 1. Reformulation du projet

**Écho** (slogan : *Ne jouez plus jamais seul.*) est un site communautaire pour musiciens :

1. Un musicien **crée un compte** et renseigne son **profil musical** (ville, instrument, niveau…).
2. Il **découvre les orchestres** (cartes + filtres : ville, instrument recherché, style, recrutement).
3. Il **demande à rejoindre** un orchestre ; l'administrateur de l'orchestre **accepte ou refuse**.
4. Une fois membre, il **discute avec les autres membres** dans le salon de l'orchestre.
5. Il peut aussi **créer son propre orchestre** (il en devient administrateur), mettre des orchestres en
   **favoris** et personnaliser son compte (**paramètres**, **thème clair/sombre**).

Le salon de discussion de chaque orchestre correspond au « chat centralisé avec plusieurs salons » demandé
par le prof.

---

## 2. Adaptation aux contraintes du prof

Le cahier des charges détaillé (celui « musiciens ») proposait Node.js, Express, Socket.IO et bcrypt.
Le PDF du prof est plus strict : **« Interdiction d'utiliser des librairies/frameworks autres que Django,
jQuery, Bootstrap »**. On remplace donc chaque techno par son équivalent **intégré à Django** :

| Proposé dans le cahier des charges | Ce qu'on utilise | Pourquoi |
|---|---|---|
| Node.js + Express | **Django** (Python) | Imposé par le prof |
| SQLite | **SQLite** (base par défaut de Django) | Rien à installer |
| Requêtes SQL paramétrées | **ORM Django** (`Orchestra.objects.filter(...)`) | L'ORM génère des requêtes paramétrées, donc pas d'injection SQL |
| bcrypt | **Hachage intégré de Django** (PBKDF2-SHA256) | bcrypt est une librairie externe donc interdite ; le hachage de Django est sûr et automatique |
| express-session | **Sessions Django** (`django.contrib.sessions`) | Intégré |
| Auth maison | **`django.contrib.auth`** (`login`, `logout`, `@login_required`) | Intégré et simple |
| Socket.IO (WebSockets) | **Polling AJAX avec jQuery** (voir §2.1) | Socket.IO et Django Channels sont des librairies externes, donc interdites |
| JavaScript natif | **jQuery** | Imposé par le prof |
| CSS perso / Bootstrap | **Bootstrap 5.3** + un petit `style.css` perso | Bootstrap 5.3 gère le thème sombre nativement |
| `ImageField` (photo de profil) | **`FileField`** + vérification de l'extension | `ImageField` demande la librairie Pillow, donc interdite |

### 2.1 Pourquoi du polling AJAX et pas des WebSockets ?

- Les **WebSockets en Django** demandent **Django Channels** + un serveur ASGI (Daphne). Ce sont des librairies
  en plus, interdites par le prof.
- Le site sera hébergé sur **Alwaysdata en WSGI** (comme au TD9). WSGI ne sait pas garder une connexion
  WebSocket ouverte.
- Le PDF du prof parle d'ailleurs de **« rafraîchissement de la fenêtre de chat »** côté client.

**Principe du polling** : toutes les 2 secondes, jQuery demande au serveur « y a-t-il des messages plus récents
que le dernier que j'ai ? ». Le serveur répond en JSON et jQuery ajoute les nouveaux messages à la page.
Pour l'utilisateur, l'effet est presque instantané.

> Limite à citer dans le rapport : une requête toutes les 2 s par utilisateur connecté au chat. C'est parfait
> pour un projet étudiant, mais ce serait trop lourd pour des milliers d'utilisateurs, où il faudrait des WebSockets.

### 2.2 Ajouts demandés par le PDF du prof

Le cahier des charges du prof ajoute des points absents du sujet « musiciens » :

| Demande du prof | Comment on la couvre | Priorité |
|---|---|---|
| Inscription / connexion | Fonctionnalité A | Indispensable |
| **Gestion des droits (compte admin)** | Rôles *administrateur / membre* par orchestre + **superutilisateur Django** (`/admin/`) pour le site entier | Indispensable |
| **Fonction de modération** | L'admin d'un orchestre peut **supprimer un message** du salon et **retirer un membre** ; le superutilisateur peut tout gérer depuis `/admin/` | Indispensable |
| Plusieurs salons, création de salon | 1 salon par orchestre, créé automatiquement avec l'orchestre | Indispensable |
| Mode jour/nuit | Thème clair/sombre enregistré en base (`users.theme`) | Indispensable |
| Profils + photos | Fonctionnalité B | Indispensable |
| **Émojis** | Petite barre d'émojis sous la zone de saisie du chat (jQuery insère le caractère) | Facile |
| **API publique** | Autocomplétion des villes avec l'API gouvernementale gratuite `geo.api.gouv.fr` (appel `$.getJSON`, sans clé) | Facile |
| **Accessibilité sans souris** | Labels sur tous les champs, `Tab` dans un ordre logique, focus visible, envoi du message avec `Entrée`, lien « Aller au contenu » | Facile |
| Multilingue | i18n intégré à Django (`{% translate %}`), FR/EN | **Bonus** si le temps le permet (il faut installer *gettext* sous Windows) |

Les fonctionnalités exclues par le sujet (GPS, carte, appels, paiements, IA, messagerie privée…) ne seront
**pas** développées.

---

## 3. Fonctionnalités indispensables

Dans l'ordre où on les construira :

1. **Comptes** : inscription (pseudo, email, mot de passe, ville, instrument, niveau), connexion par email,
   déconnexion, pages privées protégées.
2. **Profil** : page publique d'un musicien, modification de son profil, page paramètres (mot de passe,
   thème, photo, suppression du compte).
3. **Orchestres** : création (le créateur devient admin), page de découverte avec filtres, page de détail.
4. **Adhésion** : demande pour rejoindre (une seule par orchestre), acceptation ou refus par l'admin, suivi de
   ses demandes, quitter un orchestre, retirer un membre, modifier et supprimer l'orchestre.
5. **Chat** : un salon par orchestre, réservé aux membres (vérifié **côté serveur**), anciens messages
   chargés à l'ouverture, nouveaux messages par polling, pseudo et heure affichés, modération.
6. **Tableau de bord** : bienvenue, résumé du profil, mes orchestres, mes demandes, orchestres créés,
   notifications simples, raccourcis.
7. **Favoris** : ajouter ou retirer (bouton jQuery sans rechargement), liste des favoris.
8. **Thème clair/sombre**, émojis, API des villes, accessibilité.

---

## 4. Architecture générale

### 4.1 Le modèle MVT de Django (rappel des TD7-TD8)

```
Navigateur ──requête HTTP──▶ urls.py ──▶ views.py ──▶ models.py ──▶ SQLite
    ▲                         (aiguillage)  (contrôleur)  (ORM)
    │                                          │
    └──────── page HTML ◀── templates/*.html ◀─┘   (ou JSON pour les appels AJAX)
```

- **Model** (`models.py`) : une classe Python = une table. Les méthodes des modèles portent la logique
  (« penser objet », comme le demande le prof), par exemple `orchestra.is_admin(user)`.
- **View** (`views.py`) : une fonction par page ou action. Elle vérifie les droits, lit et écrit en base, puis
  renvoie une page HTML ou du JSON.
- **Template** (`templates/`) : le HTML avec Bootstrap. `base.html` contient la navigation et toutes les
  pages en héritent (`{% extends %}`, vu au TD7).
- **Forms** (`forms.py`) : `ModelForm` pour générer et **valider côté serveur** les formulaires (vu au TD8).
- **Static** (`static/`) : Bootstrap, jQuery, `style.css`, nos fichiers `.js`.

### 4.2 Découpage en applications Django

Trois applications, une par grand domaine. Cela permet aussi de **répartir le travail entre les trois membres
du trinôme** (le rapport demande « qui l'a développé ? ») :

| Application | Contenu | Tables |
|---|---|---|
| `accounts` | Inscription, connexion, profil, paramètres, thème | `users` |
| `orchestras` | Découverte, détail, création, gestion, demandes, favoris, tableau de bord | `orchestras`, `orchestra_members`, `join_requests`, `favorites` |
| `chat` | Page de discussion, envoi et récupération des messages (JSON), modération | `messages` |

### 4.3 Arborescence prévue (aucun code pour l'instant)

```
projet_web/
├── manage.py
├── CONCEPTION.md                 ← ce document
├── echo/                         ← configuration du projet
│   ├── settings.py
│   └── urls.py                   ← inclut les urls des 3 applications
├── accounts/
│   ├── models.py  forms.py  views.py  urls.py  admin.py
│   └── templates/accounts/       ← register, login, profile, settings
├── orchestras/
│   ├── models.py  forms.py  views.py  urls.py  admin.py
│   └── templates/orchestras/     ← discover, detail, create, manage, favorites, dashboard
├── chat/
│   ├── models.py  views.py  urls.py  admin.py
│   └── templates/chat/           ← room
├── templates/
│   ├── base.html                 ← squelette commun (navigation, thème)
│   └── home.html                 ← page d'accueil publique
├── static/
│   ├── css/  bootstrap.min.css  style.css
│   └── js/   jquery.min.js  bootstrap.bundle.min.js  chat.js  main.js
├── media/                        ← photos de profil envoyées
└── db.sqlite3
```

Bootstrap et jQuery seront **copiés dans `static/`** plutôt que chargés par CDN : le site marche même sans
Internet le jour de la soutenance. Les fichiers actuels `index.html` et `style.css` du dépôt seront repris
dans `home.html` et `static/css/style.css`.

---

## 5. Modèle de la base de données

### 5.1 Schéma entité-association

```mermaid
erDiagram
    USERS ||--o{ ORCHESTRAS : "crée (creator_id)"
    USERS ||--o{ ORCHESTRA_MEMBERS : "est membre"
    ORCHESTRAS ||--o{ ORCHESTRA_MEMBERS : "a pour membres"
    USERS ||--o{ JOIN_REQUESTS : "envoie"
    ORCHESTRAS ||--o{ JOIN_REQUESTS : "reçoit"
    USERS ||--o{ MESSAGES : "écrit"
    ORCHESTRAS ||--o{ MESSAGES : "salon de"
    USERS ||--o{ FAVORITES : "met en favori"
    ORCHESTRAS ||--o{ FAVORITES : "est favori de"

    USERS {
        int id PK
        string username UK "pseudo"
        string email UK "identifiant de connexion"
        string password "haché, jamais en clair"
        string city
        string main_instrument
        string secondary_instruments "facultatif, séparés par des virgules"
        string musical_level "beginner / intermediate / advanced"
        text biography
        file profile_picture "facultatif"
        string theme "light / dark"
        datetime date_joined "= created_at"
    }
    ORCHESTRAS {
        int id PK
        string name
        text description
        string city
        string musical_style "rock, jazz, classique..."
        string wanted_instruments "séparés par des virgules"
        bool recruitment_open
        int creator_id FK
        datetime created_at
    }
    ORCHESTRA_MEMBERS {
        int id PK
        int user_id FK
        int orchestra_id FK
        string role "admin / member"
        datetime joined_at
    }
    JOIN_REQUESTS {
        int id PK
        int user_id FK
        int orchestra_id FK
        string status "pending / accepted / refused"
        datetime created_at
    }
    MESSAGES {
        int id PK
        int user_id FK
        int orchestra_id FK
        text content
        datetime created_at
    }
    FAVORITES {
        int id PK
        int user_id FK
        int orchestra_id FK
    }
```

> Le diagramme s'affiche directement sur GitHub. On peut aussi le recopier dans le rapport.

### 5.2 Les relations expliquées

- **users → orchestras** (1 à plusieurs) : un utilisateur peut créer plusieurs orchestres ; chaque orchestre a
  un seul créateur (`creator_id`).
- **users ↔ orchestras via `orchestra_members`** (plusieurs à plusieurs) : un musicien peut être dans plusieurs
  orchestres, un orchestre a plusieurs musiciens. La table intermédiaire porte en plus le **rôle** et la
  **date d'arrivée**, c'est pourquoi on l'écrit nous-mêmes au lieu d'un `ManyToManyField` automatique.
- **`join_requests`**, **`messages`**, **`favorites`** : même principe, chacune relie un utilisateur à un orchestre.

### 5.3 Contraintes anti-doublons et anti-incohérences

| Table | Contrainte | Effet |
|---|---|---|
| `users` | `email` unique, `username` unique | « Email déjà utilisé » à l'inscription |
| `orchestra_members` | unique (`user_id`, `orchestra_id`) | On ne peut pas être deux fois membre |
| `join_requests` | unique (`user_id`, `orchestra_id`) | **Une seule demande par orchestre** |
| `favorites` | unique (`user_id`, `orchestra_id`) | Pas de favori en double |
| champs à choix | `choices=` dans le modèle | `musical_level`, `role`, `status`, `theme` n'acceptent que des valeurs prévues |

**Suppressions en cascade (`on_delete=CASCADE`)** : quand on supprime un orchestre, ses membres, demandes,
messages et favoris disparaissent avec lui. Quand un utilisateur supprime son compte, ses adhésions, demandes,
messages, favoris **et les orchestres qu'il a créés** sont supprimés. C'est le choix le plus simple ; on le
signalera comme limite dans le rapport.

### 5.4 Adaptations par rapport aux tables proposées (et pourquoi)

1. **`users` est un modèle Django personnalisé** qui hérite de `AbstractUser`. On garde tous les outils
   d'authentification de Django (hachage, `login`, `@login_required`, `/admin/`) et on ajoute nos champs.
   - La connexion se fait **par email** (`USERNAME_FIELD = "email"`), et `username` sert de pseudonyme.
   - `created_at` correspond au champ `date_joined`, qui existe déjà dans `AbstractUser`.
   - Les champs `is_staff` et `is_superuser` (déjà présents) servent au **compte admin du site**.
   - ⚠️ Ce modèle doit être créé **avant la toute première migration**, sinon il faut recréer la base.
2. **`secondary_instruments` et `wanted_instruments` sont du texte** du type `"violon, alto"`, et non une
   table à part. Le filtre « instrument recherché » utilise `wanted_instruments__icontains="violon"`. C'est
   moins « propre » qu'une table `instruments`, mais beaucoup plus simple, et le sujet demande d'éviter les
   tables inutiles. Une méthode `wanted_instruments_list()` découpera le texte pour l'affichage en badges.
3. **`creator_id` et `role = admin` coexistent** : `creator_id` dit *qui a créé* l'orchestre (pour « mes
   orchestres créés ») ; `role` dans `orchestra_members` dit *qui a les droits*. Pour rester simple, **un seul
   admin par orchestre : son créateur**. Tous les contrôles de droits passent par
   `orchestra.is_admin(user)`.
4. **Redemander après un refus** : comme il n'y a qu'une ligne par couple (utilisateur, orchestre), une nouvelle
   demande après un refus ou après avoir quitté l'orchestre **remet la ligne existante à `pending`** au lieu
   d'en créer une deuxième.
5. **Notifications simples : pas de table en plus.** Le tableau de bord les **calcule** à partir des tables
   existantes : mes demandes acceptées ou refusées, les demandes en attente reçues pour mes orchestres et les
   derniers messages de mes salons.

---

## 6. Pages et URL

| # | Page | URL | Accès |
|---|---|---|---|
| 1 | Accueil public | `/` | tous |
| 2 | Inscription | `/accounts/register/` | visiteur |
| 3 | Connexion / déconnexion | `/accounts/login/`, `/accounts/logout/` | visiteur / connecté |
| 4 | Tableau de bord | `/dashboard/` | connecté |
| 5 | Découverte + filtres | `/orchestras/` | connecté |
| 6 | Détail d'un orchestre | `/orchestras/<id>/` | connecté |
| 7 | Création d'orchestre | `/orchestras/create/` | connecté |
| 8 | Gestion d'un orchestre | `/orchestras/<id>/manage/` | **admin de cet orchestre** |
| 9 | Discussion | `/chat/<orchestra_id>/` | **membre de cet orchestre** |
| 10 | Profil d'un musicien | `/accounts/profile/<id>/` | connecté |
| 11 | Favoris | `/orchestras/favorites/` | connecté |
| 12 | Paramètres | `/accounts/settings/` | connecté (son propre compte uniquement) |
| – | Administration du site | `/admin/` | superutilisateur |

Les **actions** (accepter une demande, retirer un membre, ajouter un favori, envoyer un message…) sont des URL
en **POST uniquement**, protégées par le jeton CSRF de Django.

**Navigation** : barre latérale fixe sur ordinateur, qui devient un menu repliable sur téléphone (composant
Bootstrap `offcanvas-lg`, sans JavaScript à écrire).

---

## 7. Fonctionnement global

### 7.1 Parcours type

```
 Visiteur ──▶ Accueil ──▶ Inscription ──▶ (connecté) ──▶ Tableau de bord
                                                         │
          ┌───────────────────────┬──────────────────────┼─────────────────────┐
          ▼                       ▼                      ▼                     ▼
     Découverte  ──▶  Détail ──▶ « Rejoindre »    Créer un orchestre     Paramètres
     (filtres)        (★ favori)   │                     │               (thème, profil)
                                   ▼                     ▼
                          join_request = pending    je suis admin ──▶ Gestion
                                   │                                  (accepter / refuser,
                                   └────────── l'admin accepte ──────▶ retirer, modifier)
                                                         │
                                                         ▼
                                           membre ──▶ Salon de discussion
```

### 7.2 Exemple : une page classique (la découverte avec filtres)

1. Le navigateur demande `GET /orchestras/?city=Mulhouse&style=jazz`.
2. `urls.py` envoie la requête à la vue `discover`.
3. `@login_required` vérifie que l'utilisateur est connecté, sinon il est redirigé vers la connexion.
4. La vue construit la requête :
   `Orchestra.objects.filter(city__icontains=..., musical_style=...)`. L'ORM en fait une requête SQL
   paramétrée.
5. Le template `discover.html` affiche une **carte Bootstrap** par orchestre.
6. jQuery améliore l'expérience : quand on change un filtre, il recharge la liste avec `$.get` sans recharger
   toute la page. **Le filtrage reste fait par le serveur, avec les données de la base.**

### 7.3 Exemple : le chat (polling AJAX)

```
 Navigateur (chat.js, jQuery)                       Serveur Django
 ───────────────────────────                        ──────────────
 Ouverture de /chat/5/          ── GET ──▶  vue room : membre de l'orchestre 5 ?
                                                non → 403 (accès refusé)
                                ◀── HTML ──  oui → page + 50 derniers messages
                                                (triés par created_at)

 toutes les 2 s :
 $.getJSON("/chat/5/messages/?after=123")  ──▶  vue get_messages : membre ? sinon 403
                                ◀── JSON ──  messages avec id > 123
 ajoute chaque message (pseudo + heure)
 avec .text() (jamais .html() : anti-XSS)

 clic « Envoyer » / touche Entrée :
 $.post("/chat/5/send/", {content}) ──▶  vue send_message : membre ? sinon 403
   (+ en-tête X-CSRFToken)                 contenu non vide et ≤ 1000 caractères ?
                                ◀── JSON ──  Message.objects.create(...) puis ok
```

La vérification « est membre » se fait **dans les trois vues côté serveur**. Cacher le bouton dans le HTML ne
suffit pas : n'importe qui pourrait appeler l'URL à la main.

### 7.4 Où jQuery intervient

| Fonction | Appel jQuery |
|---|---|
| Chat : récupérer et envoyer des messages | `$.getJSON` + `setInterval`, `$.post` |
| Filtres de la découverte sans rechargement | `$.get` → remplace la liste des cartes |
| Bouton ★ favori | `$.post` → change l'icône |
| Bouton thème clair/sombre | change `data-bs-theme` + `$.post` pour l'enregistrer en base |
| Autocomplétion des villes (API publique) | `$.getJSON("https://geo.api.gouv.fr/communes?nom=...")` |
| Barre d'émojis | insère l'émoji dans le champ de saisie |
| Suppression du compte | fenêtre modale Bootstrap de confirmation |

### 7.5 Thème clair/sombre

Bootstrap 5.3 gère le thème sombre avec un simple attribut : `<html data-bs-theme="dark">`. `base.html`
écrira `data-bs-theme="{{ user.theme }}"`, donc le choix enregistré en base est **conservé entre les
connexions**. Le CSS perso utilise des variables (violet électrique `#7c3aed` comme couleur principale) qui
s'adaptent aux deux thèmes.

---

## 8. Sécurité : qui vérifie quoi

| Règle | Mécanisme Django |
|---|---|
| Mots de passe jamais en clair | `user.set_password()` / `create_user()` → hachage PBKDF2 |
| Validation des formulaires côté serveur | `form.is_valid()` (ModelForm) + messages d'erreur dans le template |
| Pages privées | décorateur `@login_required` |
| Droits d'admin d'un orchestre | `orchestra.is_admin(request.user)` sinon erreur 403, au début de chaque vue de gestion |
| Accès au chat | `orchestra.is_member(request.user)` sinon erreur 403, dans les 3 vues du chat |
| Modifier uniquement son profil | la vue paramètres modifie toujours `request.user`, jamais un id venu de l'URL |
| Injection SQL | ORM (requêtes paramétrées) |
| XSS | échappement automatique des templates Django + `.text()` en jQuery |
| CSRF | `{% csrf_token %}` dans les formulaires, en-tête `X-CSRFToken` dans les `$.post` |
| Données sensibles | jamais de mot de passe dans les templates ni dans le JSON renvoyé |

---

## 9. Planning proposé (9 jours avant le rendu)

| Jour | Étapes du sujet | Contenu |
|---|---|---|
| 4-5/12 | 1-2-3 | Conception validée, projet Django, modèles + migrations, données de test |
| 6/12 | 4-5 | `base.html` + navigation + CSS, inscription, connexion, déconnexion |
| 7/12 | 6 | Profils, paramètres, photo, thème |
| 8-9/12 | 7 | Orchestres : création, découverte, filtres, détail, gestion, demandes |
| 10/12 | 8 | Chat (polling) + modération + émojis |
| 11/12 | 9 | Favoris, tableau de bord, notifications, API des villes, accessibilité |
| 12/12 | 10 | Tests, déploiement Alwaysdata, captures d'écran, rapport |
| 13/12 | – | Marge, puis rendu sur Moodle avant 23h59 |

Répartition possible dans le trinôme : une personne sur `accounts`, une sur `orchestras`, une sur `chat`, avec
le tableau de bord, le design et le rapport en commun. Chacun travaille sur sa branche git puis on fusionne.
