from pathlib import Path
import re

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models

from .storage import CloudinaryVideoStorage


_CLOUDINARY_PUBLIC_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_./-]{0,199}$")


def is_cloudinary_public_id(value: object) -> bool:
    """Allow a Cloudinary public ID, not a delivery URL or filesystem path."""
    public_id = str(value or "")
    return bool(
        _CLOUDINARY_PUBLIC_ID.fullmatch(public_id)
        and not public_id.startswith(("/", "."))
        and ".." not in public_id
    )


def validate_upload(file, *, extensions: set[str], max_size: int, label: str) -> None:
    """Reject oversized or unexpected admin uploads before they are stored."""
    extension = Path(file.name).suffix.lower()
    if extension not in extensions:
        allowed = ", ".join(sorted(extensions))
        raise ValidationError(f"{label} must use one of: {allowed}.")
    if file.size > max_size:
        raise ValidationError(f"{label} must be smaller than {max_size // (1024 * 1024)} MB.")


def validate_project_video(file) -> None:
    # Direct browser uploads store Cloudinary's public ID in the FileField.
    # With dynamic folders, an asset can be located in portfolio/video while
    # its public ID is simply e.g. "Comp_1_1".
    reference = str(getattr(file, "name", file) or "")
    if (isinstance(file, str) or getattr(file, "_committed", False)) and is_cloudinary_public_id(reference):
        return
    validate_upload(file, extensions={".mp4", ".webm"}, max_size=250 * 1024 * 1024, label="Project media")


def validate_credential_image(file) -> None:
    validate_upload(file, extensions={".jpg", ".jpeg", ".png", ".webp"}, max_size=5 * 1024 * 1024, label="Credential image")


def project_image_upload_to(instance, filename: str) -> str:
    """Keep a project's gallery files together without trusting client paths."""
    return f"projects/gallery/{instance.project_id or 'new'}/{filename}"


class PortfolioItem(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField(max_length=500)
    link = models.URLField(validators=[URLValidator(schemes=["http", "https"])])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class Project(PortfolioItem):
    class Category(models.TextChoices):
        DEVELOPMENT = "development", "Development"
        VIDEO_EDITING = "video-editing", "Video editing"

    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.DEVELOPMENT,
        db_index=True,
        help_text="Choose where this project appears in the public work collection.",
    )
    link = models.URLField(
        blank=True,
        validators=[URLValidator(schemes=["http", "https"])],
        help_text="Optional link to the live project or repository.",
    )
    thumbnail = models.ImageField(
        upload_to="projects/thumbnails/%Y/%m/",
        blank=True,
        validators=[validate_credential_image],
        help_text="Project cover image (JPG, PNG, or WebP; up to 5 MB).",
    )
    file = models.FileField(
        upload_to="projects/%Y/%m/",
        blank=True,
        storage=CloudinaryVideoStorage(),
        validators=[validate_project_video],
        help_text="Optional MP4 or WebM video, up to 250 MB.",
    )


class ProjectImage(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(
        upload_to=project_image_upload_to,
        validators=[validate_credential_image],
        help_text="JPG, PNG, or WebP image, up to 5 MB.",
    )
    title = models.CharField(max_length=100, blank=True, help_text="Optional label for this screen or page.")
    description = models.TextField(max_length=500, help_text="Describe this screen, page, or design decision.")
    position = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers appear first.")

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "project image"
        verbose_name_plural = "project images"

    def __str__(self) -> str:
        return f"{self.project.title}: {self.title or 'Image'}"


class ProjectComment(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="comments")
    guest_name = models.CharField(max_length=32, editable=False)
    body = models.TextField(max_length=1000)
    is_approved = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["project", "is_approved", "created_at"])]
        verbose_name = "project comment"
        verbose_name_plural = "project comments"

    def __str__(self) -> str:
        return f"{self.guest_name} on {self.project.title}"


class Credentials(PortfolioItem):
    image = models.ImageField(
        upload_to="credentials/%Y/%m/",
        validators=[validate_credential_image],
        help_text="JPG, PNG, or WebP image, up to 5 MB.",
    )
