from django.conf import settings


def site_details(request):
    return {
        "site_name": settings.SITE_NAME,
        "site_owner": settings.SITE_OWNER,
        "site_role": settings.SITE_ROLE,
        "site_url": settings.SITE_URL,
    }
