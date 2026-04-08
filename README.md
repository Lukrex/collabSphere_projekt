# Sprava projektov a timov

Webova aplikacia v Django na spravu projektov, clenov timu a uloh. Projekt splna zadanie s CRUD operaciami, autentifikaciou, dvoma rolami, M:N vztahom User ↔ Project cez model Membership a filtrovanim uloh aj projektov.

## Funkcionalita

- CRUD pre Project, Task a Team
- prihlasenie pouzivatela cez Django auth
- roly manager a team_member cez Django Groups
- M:N vztah medzi pouzivatelom a projektom cez Membership
- priradovanie uloh pouzivatelom v projekte
- zmena stavu ulohy
- filtrovanie podla stavu, priority, projektu a clena timu
- jednoduche JSON API na endpoint /api/tasks/

## Modely

- Team: nazov, popis, datum vytvorenia, clenovia
- Project: nazov, popis, datum vytvorenia, termin odovzdania, stav projektu, tim
- Membership: pouzivatel, projekt, rola v projekte, datum priradenia
- Task: nazov, popis, priorita, termin, stav, projekt, riesitel

## Lokalny beh

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Pouzivatelske roly

- manager: plny pristup k projektom, timom, uloham a clenstvam
- team_member: prehlad projektov a uloh, zmena stavu vlastnych uloh

Skupiny manager a team_member sa vytvoria automaticky po migracii.

## Nasadenie na Render

1. Pushnite projekt do Git repozitara.
2. V Render vytvorte novy Web Service z Git repozitara.
3. Nastavte build command na ./build.sh.
4. Nastavte start command na gunicorn config.wsgi.
5. Pridajte premenne prostredia:
   - DJANGO_SECRET_KEY
   - DJANGO_DEBUG=false
   - DJANGO_ALLOWED_HOSTS=vasa-app.onrender.com
   - DJANGO_CSRF_TRUSTED_ORIGINS=https://vasa-app.onrender.com
6. Po deployi vytvorte superusera cez Render shell alebo jednorazovy command.

Poznamka: Pre produkciu odporucam pridat externu PostgreSQL databazu a nastavit DATABASE_URL.

## Odovzdanie

- Git repozitar
- online URL aplikacie po nasadeni
- README
- strucna dokumentacia alebo prezentacia funkcionalit

## Testy

```bash
python manage.py test
```