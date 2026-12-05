from django.contrib import admin

from .models import Credentials, Project, ProjectImage


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1
    fields = ("image", "title", "description", "position")
    ordering = ("position", "id")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "gallery_count", "created_at", "link")
    search_fields = ("title", "description")
    list_filter = ("category", "created_at")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
    inlines = (ProjectImageInline,)
    fieldsets = (
        ("Project overview", {"fields": ("title", "category", "thumbnail", "description", "link")} ),
        ("Record", {"fields": ("created_at",)}),
    )

    @admin.display(description="Gallery images")
    def gallery_count(self, obj):
        return obj.images.count()


@admin.register(Credentials)
class CredentialsAdmin(admin.ModelAdmin):
    list_display = ("title", "created_at", "link")
    search_fields = ("title", "description")
    list_filter = ("created_at",)
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
