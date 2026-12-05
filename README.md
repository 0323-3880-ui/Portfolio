# Portfolio

A responsive, admin-managed Django portfolio. Projects and credentials are managed at `/admin/`; public content is available from the site navigation.

## Local setup

1. Create and activate a Python 3.11+ virtual environment.
2. Install dependencies: `python -m pip install -r requirements.txt`
3. Copy `.env.example` to `.env`, then replace `DJANGO_SECRET_KEY` with a long random value.
4. Run `python manage.py migrate`
5. Create an administrator: `python manage.py createsuperuser`
6. Start the site: `python manage.py runserver`

## Admin two-factor authentication

The admin is protected by a password **and** a time-based one-time password
(TOTP). Install an authenticator app such as Microsoft Authenticator, Google
Authenticator, 1Password, or Authy before the first setup.

1. Start the server and sign in at `/account/login/` with the administrator account.
2. Visit `/account/two_factor/setup/`, scan the displayed QR code, and confirm an authenticator code.
3. Save the generated recovery codes in a password manager, then open `/admin/`.

After setup, a password-only login cannot access the admin. The two-step login
must be completed within five minutes and admin browser sessions expire when the
browser closes (or after four hours).

## Database query safety

All current database access uses Django QuerySets, which bind values separately
from SQL. Do not add `raw()`, `extra()`, `RawSQL`, or `cursor.execute()` with
string interpolation. If raw SQL is ever unavoidable, use `%s` placeholders and
a separate parameter list—never an f-string, `.format()`, or `%` interpolation.

SQLite is the default local database. To retain or use the existing MySQL database, install `requirements-mysql.txt`, then set `DB_ENGINE=mysql` and the `DB_*` variables in `.env` before running migrations.

## Content rules

- Projects support an optional MP4 or WebM preview up to 50 MB.
- Credentials accept JPG, PNG, or WebP images up to 5 MB.
- External portfolio links must use HTTPS or HTTP.

## Adding a project gallery

1. Go to `/admin/`, then select **Projects** and choose **Add project**.
2. Add the project title, short description, and a thumbnail (the image shown on the public Work page). The live-project link is optional.
3. In **Project images**, upload each project screen/page. Give every image its own description and set its position; lower positions are shown first.
4. Save the project. Visitors can open its card, browse the image gallery, and use the on-screen arrows or keyboard arrow keys in the image viewer.

## Deployment

Set `DJANGO_ENV=production`, `DJANGO_DEBUG=false`, `DJANGO_ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS`. On Vercel, create a managed PostgreSQL database (the Neon Marketplace integration is suitable) and connect it to this project. It provides `DATABASE_URL` for requests and normally `DATABASE_URL_UNPOOLED` for migrations. SQLite is for local development only and cannot be used by a Vercel Function. On Vercel, the active deployment hostname is accepted automatically through `VERCEL_URL`; add any custom domain explicitly to both host-related variables. Terminate HTTPS at the reverse proxy, set `TRUST_X_FORWARDED_PROTO=true` only when that proxy sets `X-Forwarded-Proto`, then run:

```text
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
gunicorn myportfolio.wsgi:application
```

Never commit `.env`, serve development media through Django in production, or use Django's `runserver` as the production web server.

### Media uploads on Vercel

Set `CLOUDINARY_URL` in Vercel for Production and Preview. Project thumbnails,
gallery images, credential images, and project videos are then stored in
Cloudinary rather than Vercel's read-only function filesystem. Keep this secret
out of Git. Large video uploads should be sent directly from the browser to
Cloudinary; Vercel Functions have request-size limits.
