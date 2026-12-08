from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from two_factor.admin import AdminSiteOTPRequired
from two_factor.urls import urlpatterns as two_factor_urlpatterns

from core import views


# Keep third-party registrations on Django's default admin instance, then make
# that instance OTP-aware. Password-only staff sessions cannot access /admin/.
admin.site.__class__ = AdminSiteOTPRequired
admin.site.site_header = "Portfolio administration"
admin.site.site_title = "Portfolio admin"
admin.site.index_title = "Content management"

urlpatterns = [
    path("", include(two_factor_urlpatterns)),
    # This JavaScript contains no credentials. Keep it publicly reachable so
    # Django Admin can always load its Save handler; the endpoint that creates
    # upload signatures remains protected by admin.site.admin_view below.
    path("admin/direct-video-uploader.js", views.admin_direct_video_uploader, name="admin_direct_video_uploader"),
    path("admin/cloudinary-video-signature/", admin.site.admin_view(views.cloudinary_video_signature), name="cloudinary_video_signature"),
    path("admin/project-drafts/", admin.site.admin_view(views.admin_project_create_draft), name="admin_project_create_draft"),
    path("admin/projects/<int:pk>/attach-video/", admin.site.admin_view(views.admin_project_attach_video), name="admin_project_attach_video"),
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
