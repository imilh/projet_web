# Écho

*Ne jouez plus jamais seul.*

Plateforme communautaire pour musiciens : projet de Programmation Web, ENSISA 1A IR.
Technologies autorisées : **Django, jQuery, Bootstrap** (voir [CONCEPTION.md](CONCEPTION.md)).

## Installer le projet sur sa machine (Windows, PowerShell)

Une seule fois, depuis le dossier `projet_web` :

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
```

`migrate` crée les tables dans `db.sqlite3`, et `seed` les remplit avec des données de test
(musiciens, orchestres, messages…). Les emails et le mot de passe commun des comptes de test sont
dans `orchestras/management/commands/seed.py`. Le compte `admin@example.com` donne accès à `/admin/`.

Pour repartir d'une base propre : supprimer `db.sqlite3`, puis relancer `migrate` et `seed`.

Si PowerShell refuse d'exécuter `Activate.ps1`, lancer d'abord
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Lancer le site

```powershell
.venv\Scripts\Activate.ps1
python manage.py runserver
```

Puis ouvrir http://127.0.0.1:8000/

## Lancer les tests automatiques

```powershell
python manage.py test
```

Django crée une base temporaire pour les tests : `db.sqlite3` n'est pas modifiée.

## Mettre le site en ligne

Voir [DEPLOIEMENT.md](DEPLOIEMENT.md) (Alwaysdata, comme au TD9).

## Rendu Moodle (avant le 13/12/2026, 23h59)

1. Compléter [RAPPORT.md](RAPPORT.md) (qui a fait quoi, captures dans `captures/`, adresse du site), puis
   l'exporter en PDF.
2. Depuis le dossier **parent** `programmation-web`, créer le zip sans l'environnement virtuel ni la base :

```powershell
tar -a -cf LAHMAR_PASSERINO_PINIER.zip --exclude=.venv --exclude=.git --exclude=__pycache__ --exclude=staticfiles --exclude=db.sqlite3 --exclude=profile_pictures projet_web
```

Le jury recrée la base avec `migrate` puis `seed`. La préparation de la soutenance est dans [DEMO.md](DEMO.md).

## Organisation

| Dossier | Rôle |
|---|---|
| `echo/` | configuration (`settings.py`, `urls.py`, `wsgi.py`) |
| `accounts/` | comptes, profils, paramètres |
| `orchestras/` | orchestres, adhésions, favoris, tableau de bord |
| `chat/` | salons de discussion |
| `templates/` | templates communs (`base.html`, `home.html`) |
| `static/` | Bootstrap, jQuery, CSS et JS du site |
| `CONCEPTION.md` | conception (étape 1) : choix techniques, modèle de données, pages |
