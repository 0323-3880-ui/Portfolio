from django.contrib import admin
from django.conf import settings
from django.urls import reverse

from .forms import DirectCloudinaryProjectForm
from .models import Credentials, Project, ProjectComment, ProjectImage


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    # No image is required. Add rows only for project screens you want to show.
    extra = 1
    fields = ("image", "title", "description", "position")
    ordering = ("position", "id")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    form = DirectCloudinaryProjectForm
    list_display = ("title", "category", "gallery_count", "created_at")
    search_fields = ("title", "description")
    list_filter = ("category", "created_at")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
    inlines = (ProjectImageInline,)
    fieldsets = (
        (
            "Project overview",
            {"fields": ("title", "category", "thumbnail", "file", "cloudinary_video_id", "description")},
        ),
        ("Record", {"fields": ("created_at",)}),
    )

    class Media:
        # This is served by Django with no-store caching, avoiding stale
        # static assets in the protected admin upload workflow.
        js = ("/admin/direct-video-uploader.js",)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if settings.CLOUDINARY_URL:
            form.base_fields["file"].widget.attrs["data-cloudinary-signature-url"] = reverse("cloudinary_video_signature")
            if obj is None:
                form.base_fields["file"].widget.attrs["data-project-create-url"] = reverse("admin_project_create_draft")
            else:
                form.base_fields["file"].widget.attrs["data-project-attach-url"] = reverse(
                    "admin_project_attach_video", args=(obj.pk,)
                )
        else:
            # Keep local development usable without a Cloudinary account.
            from django import forms

            form.base_fields["file"] = forms.FileField(
                required=False,
                help_text="Set CLOUDINARY_URL to enable direct video uploads.",
            )
        return form

    @admin.display(description="Gallery images")
    def gallery_count(self, obj):
        return obj.images.count()


@admin.register(ProjectComment)
class ProjectCommentAdmin(admin.ModelAdmin):
    list_display = ("guest_name", "project", "preview", "is_approved", "created_at")
    list_filter = ("is_approved", "created_at")
    search_fields = ("guest_name", "body", "project__title")
    list_editable = ("is_approved",)
    readonly_fields = ("guest_name", "project", "body", "created_at")
    ordering = ("-created_at",)

    @admin.display(description="Comment")
    def preview(self, obj):
        return obj.body[:80] + ("..." if len(obj.body) > 80 else "")


@admin.register(Credentials)
class CredentialsAdmin(admin.ModelAdmin):
    list_display = ("title", "created_at", "link")
    search_fields = ("title", "description")
    list_filter = ("created_at",)
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
