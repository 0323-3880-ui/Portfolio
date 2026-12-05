# Security notes

## Administrator access

`/admin/` requires an active staff account and a verified authenticator-app
TOTP code. The setup flow also creates single-use recovery codes. Keep those
codes in a password manager; they are the recovery path when the phone is lost.

Do not leave an administrator account without an enrolled device. After creating
or restoring an administrator, complete enrollment at
`/account/two_factor/setup/` before using the admin.

## SQL injection prevention

This project uses Django's ORM for all application queries. QuerySet values are
bound as query parameters rather than being joined into SQL strings.

Raw SQL is prohibited unless there is a documented exception. An exception must
use parameter placeholders and a separate argument sequence, for example:

```python
Model.objects.raw("SELECT * FROM core_project WHERE id = %s", [project_id])
```

Never compose SQL with f-strings, `.format()`, `%` interpolation, or string
concatenation.

## Deployment essentials

Use HTTPS, keep `DJANGO_DEBUG=false`, configure `DJANGO_ALLOWED_HOSTS` and
`CSRF_TRUSTED_ORIGINS`, store the secret key only in environment variables, and
apply security updates promptly. Run `python manage.py check --deploy` before
each production release.
