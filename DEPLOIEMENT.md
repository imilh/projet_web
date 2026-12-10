# Déployer Écho sur Alwaysdata

Même démarche que le **TD9** (SSH, environnement virtuel, WSGI, `collectstatic`), adaptée au projet.
Dans les commandes, remplacer `<compte>` par le nom du compte Alwaysdata : le site sera à l'adresse
`https://<compte>.alwaysdata.net`. Alwaysdata n'accepte pas de sous-domaine du type `<compte>.alwaysdata.net` :
le projet prend donc la place du site du TD9 (les fichiers du TD9 restent sur le serveur, voir l'étape 6).

> Un seul membre du groupe fait le déploiement, sur son compte. Les deux autres peuvent tester le site en ligne.

## 0. Ce qui change entre la machine et le serveur

Les réglages sensibles de `echo/settings.py` sont lus dans des **variables d'environnement**.
On n'a donc pas à modifier `settings.py` sur le serveur avec `nano` comme dans le TD9 :

| Variable | En local (par défaut) | Sur Alwaysdata |
|---|---|---|
| `DJANGO_DEBUG` | `True` | `False` |
| `DJANGO_SECRET_KEY` | clé de développement (publique) | une clé secrète générée (étape 4) |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | `<compte>.alwaysdata.net` |

Avec `DEBUG = False`, Django n'affiche plus ses pages de débogage : on voit nos pages `404.html`, `403.html`
et `500.html`. Les cookies de session ne circulent alors qu'en HTTPS (`SESSION_COOKIE_SECURE`).

## 1. Préparer l'archive du projet (sur la machine, PowerShell)

Depuis le dossier `programmation-web` (le dossier **parent** de `projet_web`) :

```powershell
tar -czf echo.tar.gz --exclude=.venv --exclude=.git --exclude=__pycache__ --exclude=staticfiles --exclude=db.sqlite3 --exclude=profile_pictures projet_web
```

On n'envoie ni l'environnement virtuel (il est recréé sur le serveur, qui tourne sous Linux), ni la base
locale (le serveur aura la sienne), ni les photos de test.

## 2. Envoyer l'archive et se connecter en SSH

```powershell
scp echo.tar.gz <compte>@ssh-<compte>.alwaysdata.net:
```

```powershell
ssh <compte>@ssh-<compte>.alwaysdata.net
```

Les commandes suivantes sont tapées **sur le serveur** :

```bash
tar -xzf echo.tar.gz
cd projet_web
```

## 3. Environnement virtuel et dépendances

```bash
python -m venv ~/echoenv
source ~/echoenv/bin/activate
pip install -r requirements.txt
python --version
```

Un venv séparé (`echoenv`) laisse intact celui du TD9 (`djangoenv`).
Django 5.2 demande **Python 3.10 ou plus récent**. Si `python --version` affiche une version plus ancienne,
choisir une version récente dans **Environnement > Python** sur l'interface Alwaysdata, puis recréer le venv.

## 4. Variables d'environnement pour les commandes SSH

Générer une clé secrète (à garder pour l'étape 6, ne pas la mettre dans le code ni dans le rapport) :

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Puis, dans la même session SSH :

```bash
export DJANGO_DEBUG=False
export DJANGO_ALLOWED_HOSTS=<compte>.alwaysdata.net
export DJANGO_SECRET_KEY='la-clé-générée'
```

## 5. Base de données et fichiers statiques

```bash
python manage.py migrate
python manage.py seed
python manage.py collectstatic --noinput
python manage.py check --deploy
```

- `migrate` crée `db.sqlite3` sur le serveur, et `seed` la remplit avec les données de démonstration.
- `collectstatic` copie Bootstrap, jQuery, nos CSS/JS et ceux de l'admin dans `staticfiles/`.
- `check --deploy` doit afficher seulement 2 avertissements :
  - W004 (HSTS) : volontairement non activé ; mal réglé, il peut bloquer le site en HTTP pendant des mois.
  - W008 (redirection HTTPS) : elle est faite par Alwaysdata (étape 6).

**Sécurité du compte administrateur** : le mot de passe des comptes de test est écrit dans `seed.py`,
donc toute personne qui a le code le connaît. Sur le serveur, changer celui de l'administrateur :

```bash
python manage.py changepassword admin@example.com
```

Les comptes musiciens de test gardent le mot de passe commun : ils servent pour la démonstration.

## 6. Configurer le site (interface Alwaysdata, Web > Sites, engrenage du site `<compte>.alwaysdata.net`)

On reprend le site existant (celui du TD9). **Avant de modifier, noter ses valeurs actuelles** (capture
d'écran) : pour remettre le TD9 en ligne, il suffira de les remettre, ses fichiers n'étant pas supprimés.

| Champ | Valeur |
|---|---|
| Adresses | `<compte>.alwaysdata.net` |
| Type | Python WSGI |
| Chemin de l'application | `/projet_web/echo/wsgi.py` |
| Répertoire de travail | `/projet_web/` |
| Répertoire du virtualenv | `/echoenv/` |
| Chemins statiques (un par ligne) | `/static=/projet_web/staticfiles`<br>`/media=/projet_web/media` |
| Variables d'environnement | les 3 lignes `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=...`, `DJANGO_SECRET_KEY=...` |
| SSL | cocher **Forcer HTTPS** |

- **Pourquoi `/media`** : avec `DEBUG = False`, Django ne sert plus les photos de profil (voir `urls.py`).
  C'est donc le serveur web qui les envoie directement depuis le dossier `media/`.
- **Si le champ « Variables d'environnement » n'existe pas** dans votre interface : ajouter ces trois lignes
  dans `echo/wsgi.py` **sur le serveur uniquement**, juste après `import os` :

  ```python
  os.environ.setdefault('DJANGO_DEBUG', 'False')
  os.environ.setdefault('DJANGO_ALLOWED_HOSTS', '<compte>.alwaysdata.net')
  os.environ.setdefault('DJANGO_SECRET_KEY', 'la-clé-générée')
  ```

Enregistrer, puis **redémarrer** le site (icône deux flèches).

## 7. Vérifier en ligne

Sur `https://<compte>.alwaysdata.net` :

- [ ] L'accueil s'affiche avec ses couleurs : les fichiers statiques sont bien servis.
- [ ] `/page-qui-n-existe-pas/` affiche notre page « Page introuvable », pas la page jaune de Django.
- [ ] La connexion avec un compte de test fonctionne : cookies HTTPS et CSRF sont bons.
- [ ] Sur deux navigateurs connectés à deux comptes membres du même orchestre, le chat se met à jour.
- [ ] Après l'envoi d'une photo de profil, elle s'affiche : `/media` est bon.
- [ ] `/admin/` fonctionne avec le nouveau mot de passe administrateur.

## Mettre à jour le site après une modification

1. Refaire l'archive (étape 1) et l'envoyer avec `scp` (étape 2).
2. Sur le serveur :

   ```bash
   tar -xzf echo.tar.gz
   cd projet_web
   source ~/echoenv/bin/activate
   python manage.py migrate
   python manage.py collectstatic --noinput
   ```

3. Redémarrer le site dans l'interface Alwaysdata.

`db.sqlite3` et `media/` ne sont pas dans l'archive : les comptes, messages et photos du serveur sont conservés.

## En cas de problème

| Symptôme | Cause probable |
|---|---|
| `Bad Request (400)` | `DJANGO_ALLOWED_HOSTS` absent ou différent de l'adresse du site |
| Alerte de certificat sur `https://echo...` | le certificat HTTPS de la nouvelle adresse n'est pas encore créé : voir **Web > SSL** |
| « Quota dépassé » | l'offre gratuite a 100 Mo pour tout le compte : `du -sh ~` puis supprimer `echo.tar.gz` |
| Page sans couleurs ni mise en page | `collectstatic` pas lancé, ou chemin statique `/static=...` faux |
| `403 CSRF` à la connexion | site ouvert en `http://` : activer « Forcer HTTPS » |
| `Server Error (500)` | lire les journaux : **Logs** dans l'interface, ou `~/admin/logs/` en SSH |
