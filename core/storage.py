"""Durable media storage for local development and Vercel deployments."""

from pathlib import PurePosixPath
from urllib.parse import unquote, urlparse
from urllib.request import urlopen
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, Storage
from django.utils.deconstruct import deconstructible


def configure_cloudinary() -> None:
    """Configure the SDK from Django settings, including during a Vercel request."""
    import cloudinary

    parsed = urlparse(settings.CLOUDINARY_URL)
    if parsed.scheme != "cloudinary" or not parsed.hostname or not parsed.username or parsed.password is None:
        raise ValueError("CLOUDINARY_URL must be cloudinary://api_key:api_secret@cloud_name")

    cloudinary.config(
        cloud_name=unquote(parsed.hostname),
        api_key=unquote(parsed.username),
        api_secret=unquote(parsed.password),
        secure=True,
    )


@deconstructible
class CloudinaryMediaStorage(Storage):
    """Store a single Cloudinary resource type, with a local development fallback."""

    resource_type = "image"

    def _uses_cloudinary(self) -> bool:
        return bool(getattr(settings, "CLOUDINARY_URL", ""))

    def _configure_cloudinary(self) -> None:
        """Use Django's configured value instead of ambient process state."""
        configure_cloudinary()

    def _local_storage(self) -> FileSystemStorage:
        return FileSystemStorage(location=settings.MEDIA_ROOT, base_url=settings.MEDIA_URL)

    def _public_id(self, name: str) -> str:
        normalized_name = name.replace("\\", "/")
        path = PurePosixPath(normalized_name)
        # Keep the database value comfortably inside Django's default 100-char
        # FileField limit while retaining a readable hint of the file name.
        stem = path.stem[:24] or "upload"
        # The UUID prevents one admin upload from ever overwriting another.
        return f"portfolio/{self.resource_type}/{stem}-{uuid4().hex}"

    def _save(self, name, content):
        if not self._uses_cloudinary():
            return self._local_storage()._save(name, content)

        self._configure_cloudinary()
        import cloudinary.uploader

        result = cloudinary.uploader.upload(
            content,
            public_id=self._public_id(name),
            resource_type=self.resource_type,
            overwrite=False,
            unique_filename=False,
        )
        return result["public_id"]

    def url(self, name):
        if not self._uses_cloudinary():
            return self._local_storage().url(name)

        self._configure_cloudinary()
        from cloudinary.utils import cloudinary_url

        options = {"resource_type": self.resource_type, "secure": True}
        if self.resource_type == "video":
            # Editors may export HEVC, AV1, an unusual audio stream, or another
            # codec a visitor's browser cannot play. Request a broadly-supported
            # delivery rendition instead of relying on the uploaded original.
            options.update(
                {
                    "format": "mp4",
                    "transformation": [
                        {
                            "video_codec": "h264",
                            "audio_codec": "aac",
                            "quality": "auto:good",
                        }
                    ],
                }
            )
        url, _options = cloudinary_url(name, **options)
        return url

    def delete(self, name):
        if not name:
            return
        if not self._uses_cloudinary():
            self._local_storage().delete(name)
            return

        self._configure_cloudinary()
        import cloudinary.uploader

        cloudinary.uploader.destroy(name, resource_type=self.resource_type, invalidate=True)

    def exists(self, name):
        if not self._uses_cloudinary():
            return self._local_storage().exists(name)
        # Cloudinary public IDs are generated with UUIDs in _public_id().
        return False

    def _open(self, name, mode="rb"):
        if not self._uses_cloudinary():
            return self._local_storage()._open(name, mode)

        with urlopen(self.url(name)) as response:
            return ContentFile(response.read(), name=PurePosixPath(name).name)


@deconstructible
class CloudinaryImageStorage(CloudinaryMediaStorage):
    resource_type = "image"


@deconstructible
class CloudinaryVideoStorage(CloudinaryMediaStorage):
    resource_type = "video"
