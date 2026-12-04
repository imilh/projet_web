# Orchester Map : rapport de projet

**Programmation Web, ENSISA 1A IR, 2026-2027**
**Groupe** : LAHMAR Meriem Imene, PASSERINO Louis, PINIER Sacha
**Adresse du site** : `https://<compte>.alwaysdata.net` *(à compléter après le déploiement, voir DEPLOIEMENT.md)*
**Comptes de démonstration** : `lea_violon@example.com`, `hugo_sax@example.com`… *(mot de passe communiqué au jury à part)*

> **Trame à compléter par le groupe.** Pour chaque fonctionnalité, le sujet demande : un intitulé, qui l'a
> développée, une capture d'écran (**pas de capture de code**) et de brèves explications (comment, difficultés,
> solutions, limites). Les explications ci-dessous sont un point de départ : **reformulez-les avec vos mots**,
> car le jury posera des questions sur le code.
> Les captures vont dans un dossier `captures/`. Les lignes « Capture » indiquent quoi photographier.

---

## Présentation générale

Orchester Map met en relation des musiciens amateurs et des orchestres ou groupes près de chez eux.
Un musicien crée son profil, découvre les orchestres de sa ville, demande à les rejoindre, puis discute avec les
autres membres dans le salon de l'orchestre.

**Technologies** : Django (serveur), jQuery (client), Bootstrap (interface), SQLite (base de données).
Aucune autre librairie n'est utilisée, conformément au sujet. Les choix qui en découlent sont expliqués dans
CONCEPTION.md, partie 2 : polling AJAX à la place des WebSockets, `FileField` à la place d'`ImageField` (qui exige Pillow).

**Organisation du code** : trois applications Django.
- `accounts` : comptes et profils.
- `orchestras` : orchestres, adhésions, favoris, tableau de bord.
- `chat` : salons de discussion.

Un modèle par table, et des méthodes métier dans les modèles : `Orchestra.is_admin()`, `JoinRequest.accept()`,
`Message.to_dict()`, etc.

---

## 1. Inscription, connexion et déconnexion

- **Développé par** : *à compléter*
- **Capture** : page d'inscription avec un message d'erreur (email déjà utilisé).
- **Comment** :
  - modèle `User` personnalisé (hérite d'`AbstractUser`), connexion par **email** (`USERNAME_FIELD = 'email'`) ;
  - mot de passe haché par Django (PBKDF2) et vérifié par les validateurs (longueur, mots de passe trop courants) ;
  - déconnexion en POST, pour qu'un simple lien piégé ne puisse pas déconnecter l'utilisateur.
- **Difficulté / solution** : après la connexion, il faut revenir à la page demandée (`?next=`). L'adresse est
  vérifiée par `url_has_allowed_host_and_scheme`, pour qu'un lien piégé ne renvoie pas vers un autre site.
- **Limites** : pas de confirmation par email ni de « mot de passe oublié » (il faudrait un serveur d'envoi d'emails).

## 2. Profils musiciens et photo de profil

- **Développé par** : *à compléter*
- **Capture** : page de profil public d'un musicien avec photo, instruments et orchestres.
- **Comment** : ville, instrument principal et secondaires, niveau, biographie et photo. La photo est un
  `FileField` limité aux extensions d'images et à 2 Mo. Sans photo, l'avatar affiche l'initiale du pseudo.
- **Difficulté / solution** : quand la photo est remplacée ou supprimée, l'ancien fichier restait sur le disque.
  On retient son nom avant l'enregistrement et on l'efface avec `default_storage.delete`.
- **Limites** : pas de redimensionnement des photos (il faudrait Pillow, interdit). L'affichage les recadre en CSS (`object-fit`).

## 3. Paramètres du compte

- **Développé par** : *à compléter*
- **Capture** : page Paramètres (formulaires profil, mot de passe, thème, zone de suppression).
- **Comment** : quatre formulaires sur une page, distingués par un champ caché `action`. Le changement de mot de
  passe garde la session ouverte (`update_session_auth_hash`). La suppression du compte demande le mot de passe,
  dans une fenêtre modale Bootstrap.

## 4. Création d'orchestres (création de salons de discussion)

- **Développé par** : *à compléter*
- **Capture** : formulaire de création rempli.
- **Comment** : `ModelForm`. Le créateur n'est jamais lu dans le formulaire : la vue le prend dans
  `request.user`. Il devient **administrateur** de l'orchestre, dans une `transaction.atomic`. Chaque orchestre
  a son propre salon de discussion, ce qui donne plusieurs salons dans l'application.

## 5. Découverte des orchestres et filtres dynamiques

- **Développé par** : *à compléter*
- **Capture** : page Découvrir avec un filtre ville et instrument appliqué.
- **Comment** :
  - filtres par ville, instrument recherché, style et recrutement ;
  - jQuery envoie le formulaire en AJAX (`$.get`) 300 ms après la dernière frappe, et le serveur ne renvoie que la
    liste des cartes (un template partiel) ;
  - l'adresse est mise à jour avec `history.replaceState`, pour qu'un lien copié garde les filtres.
- **Limites** : pas de pagination. C'est suffisant pour quelques dizaines d'orchestres.

## 6. Demandes d'adhésion

- **Développé par** : *à compléter*
- **Capture** : page d'un orchestre avec le bouton « Demande en attente ».
- **Comment** : modèle `JoinRequest` avec trois états (en attente, acceptée, refusée) et une contrainte d'unicité
  (musicien, orchestre). `accept()` crée le membre dans une transaction. Après un refus, une nouvelle demande
  réutilise la même ligne.

## 7. Gestion des droits : administrateur d'orchestre et compte admin du site

- **Développé par** : *à compléter*
- **Capture** : page « Gérer » d'un orchestre (demandes à traiter, liste des membres) et page 403.
- **Comment** :
  - deux niveaux de droits :
    - l'**administrateur d'un orchestre** modifie son orchestre, accepte ou refuse les demandes, retire des membres, supprime l'orchestre ;
    - le **superutilisateur Django** gère tout le site depuis `/admin/` ;
  - toutes les vues de gestion appellent `get_orchestra_as_admin()`, qui renvoie une erreur 403 sinon ;
  - les objets sont toujours cherchés **dans** l'orchestre (`get_object_or_404(..., orchestra=orchestra)`), donc
    changer un numéro dans l'adresse ne permet pas d'agir sur un autre orchestre.
- **Vérification** : un test automatique fait le tour de toutes les adresses du site (`orchester_map/tests.py`).

## 8. Chat « temps réel » et émojis

- **Développé par** : *à compléter*
- **Capture** : salon de discussion avec plusieurs messages et la barre d'émojis.
- **Comment** :
  - toutes les 2 secondes, `chat.js` demande au serveur les messages plus récents que le dernier affiché
    (`?after=<id>`), puis les ajoute à la page ;
  - l'envoi se fait en `$.post`, avec le jeton CSRF dans un en-tête ;
  - les messages sont insérés avec `.text()` et jamais `.html()` : un message contenant du HTML s'affiche comme du
    texte (protection XSS) ;
  - les émojis s'insèrent à la position du curseur.
- **Difficulté / solution** : les WebSockets nécessitent des librairies interdites (Channels, Socket.IO) ; on
  utilise donc le **polling**. Le polling s'arrête quand l'onglet est caché, et la page ne défile vers le bas que
  si l'utilisateur y était déjà.
- **Limites** : jusqu'à 2 secondes de délai, et une requête toutes les 2 secondes par utilisateur. Cela reste
  raisonnable pour un petit site.

## 9. Modération

- **Développé par** : *à compléter*
- **Capture** : un message avec l'icône 🗑️, vu par l'administrateur.
- **Comment** :
  - l'administrateur de l'orchestre supprime n'importe quel message de son salon ;
  - à chaque polling, le serveur renvoie la liste des identifiants encore présents, et les autres membres voient
    donc le message disparaître ;
  - un administrateur peut aussi retirer un membre, qui perd aussitôt l'accès au salon (erreur 403) ;
  - le superutilisateur modère tous les salons depuis `/admin/`.

## 10. Favoris

- **Développé par** : *à compléter*
- **Capture** : page « Mes favoris ».
- **Comment** : le bouton ☆/★ envoie un `$.post`, et la vue répond en JSON (`{"is_favorite": true}`). Le bouton
  change sans recharger la page. Sans JavaScript, le même formulaire fonctionne avec une redirection classique.

## 11. Tableau de bord et notifications

- **Développé par** : *à compléter*
- **Capture** : tableau de bord d'un administrateur qui a une demande en attente.
- **Comment** : on y trouve les orchestres de l'utilisateur avec l'accès aux salons, les orchestres qu'il a créés
  avec le nombre de demandes en attente, l'état de ses demandes, et des notifications. Les notifications ne sont pas
  stockées : la fonction `build_notifications()` les calcule à partir des demandes et des messages.
- **Limites** : pas de notion « lu / non lu ». Une réponse à une demande est datée du jour de la demande, car la date
  de réponse n'est pas enregistrée.

## 12. Mode jour / nuit

- **Développé par** : *à compléter*
- **Capture** : la même page en thème clair et en thème sombre, côte à côte.
- **Comment** : Bootstrap 5.3 change ses couleurs selon l'attribut `data-bs-theme` de `<html>`, et nos couleurs
  sont des variables CSS. Le bouton change l'attribut en jQuery et enregistre le choix en base (`$.post`), donc on
  retrouve son thème à la prochaine connexion.

## 13. Utilisation d'une API publique

- **Développé par** : *à compléter*
- **Capture** : champ Ville avec les suggestions (« Colm » donne Colmar (68)…).
- **Comment** : les champs Ville interrogent l'API du gouvernement `geo.api.gouv.fr/communes`, gratuite et sans
  clé, avec `$.getJSON`. Les suggestions remplissent une balise `<datalist>`.
- **Limites** : uniquement les communes françaises. Si l'API ne répond pas, le champ reste un champ texte normal.

## 14. Accessibilité sans souris et affichage sur mobile

- **Développé par** : *à compléter*
- **Capture** : le site sur téléphone (menu ouvert), et le lien « Aller au contenu » visible après la touche Tab.
- **Comment** :
  - tout est utilisable au clavier : lien d'évitement, contour de focus visible, boutons de vrais `<button>` ;
  - le chat est annoncé aux lecteurs d'écran (`aria-live`), le bouton Favori utilise `aria-pressed`, et les
    étiquettes sont présentes sur tous les champs ;
  - mise en page responsive avec la grille Bootstrap, et menu latéral qui devient un `offcanvas` sur petit écran.

## 15. Sécurité et tests automatisés

- **Développé par** : *à compléter*
- **Capture** : terminal montrant le résultat de `python manage.py test` *(ce n'est pas du code)*.
- **Comment** :
  - jeton CSRF sur tous les formulaires et requêtes AJAX ;
  - ORM Django, donc pas d'injection SQL possible ;
  - protection XSS (échappement des templates et `.text()` en jQuery) ;
  - mots de passe hachés, et réglages de production lus dans des variables d'environnement.
- **Tests** : 81 tests automatiques, qui couvrent les comptes, les droits, les demandes, le chat, la modération,
  les favoris, le thème et le tour complet des adresses du site.

## 16. Déploiement

- **Développé par** : *à compléter*
- **Capture** : le site en ligne avec son adresse alwaysdata visible.
- **Comment** : Alwaysdata en Python WSGI, comme dans le TD9 (détails dans DEPLOIEMENT.md). `DEBUG = False`, avec nos
  pages 403, 404 et 500. Les fichiers statiques et les photos sont servis directement par le serveur web.

---

## Bilan

*À rédiger par le groupe* : ce que chacun a appris, ce qui a été le plus difficile, et ce que vous ajouteriez avec
plus de temps (par exemple : traduction en anglais, notifications « lues / non lues », pagination).
