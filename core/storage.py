"""Durable media storage for local development and Vercel deployments."""

from pathlib import PurePosixPath
from urllib.request import urlopen
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class CloudinaryMediaStorage(Storage):
    """Store a single Cloudinary resource type, with a local development fallback."""

    resource_type = "image"

    def _uses_cloudinary(self) -> bool:
        return bool(getattr(settings, "CLOUDINARY_URL", ""))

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

        from cloudinary.utils import cloudinary_url

        url, _options = cloudinary_url(name, resource_type=self.resource_type, secure=True)
        return url

    def delete(self, name):
        if not name:
            return
        if not self._uses_cloudinary():
            self._local_storage().delete(name)
            return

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
