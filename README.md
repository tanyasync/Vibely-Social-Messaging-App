# VIBELY — Share Your World

A small social media web app built with Django 5.2, Bootstrap 5 and SQLite.

## Features
- Register, log in, log out (hashed passwords, Django password validators)
- Profiles with picture, username, bio, follower and following counts and lists
- Create, edit and delete posts with text and/or an image
- Feed of your posts and posts from people you follow, newest first, paginated
- Like/unlike, comments, follow/unfollow
- Username search and people discovery
- In-app notifications for likes, comments and new followers

## Run it

You need Python 3.10 or newer. Run these inside the `Vibely` folder.

**Windows (PowerShell)**
```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py runserver
```

**macOS / Linux**
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

Open http://127.0.0.1:8000/ and sign up. The database starts empty, so create a
second account (in a private window) to try following, likes and notifications.

Optional admin panel: `python manage.py createsuperuser`, then visit `/admin/`.

## Test
```bash
python manage.py check
python manage.py test
```
(Use the virtual environment's Python, as above.)

## Project layout
| Folder | What it holds |
|---|---|
| `vibely/` | Settings and root URLs |
| `core/` | Landing page, image handling, shared helpers and template tags |
| `accounts/` | Custom user, follow model, auth, profiles, search |
| `posts/` | Posts, likes, comments, feed |
| `notifications/` | Notification model, service functions, pages |
| `templates/`, `static/` | UI. Bootstrap, icons and fonts are bundled, so no CDN is needed |
| `tests/` | Automated tests |

## Rules worth knowing
- Only the author can edit or delete a post.
- A comment can be deleted by its writer or by the owner of the post.
- Database constraints block duplicate likes, duplicate follows and self-follows.
- Images: JPG, PNG, WEBP or GIF, up to 5 MB. Files get random names, and camera
  metadata such as GPS is removed from still images.
- Any signed-in member can see any profile and post (there are no private accounts).

## Before putting it online
The defaults are for local development. For a public deployment:
- Set `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS`
- Run `python manage.py collectstatic`, and serve `/static/` and `/media/` from a
  web server (Django does not serve them with debug off)
- Run behind HTTPS with a production server such as Gunicorn
- Add rate limiting for login and sign-up, and a password reset flow (not included)
