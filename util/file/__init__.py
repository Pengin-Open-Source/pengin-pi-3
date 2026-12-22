# Pengin-Pi-3 — Pengin Open Source
# util/file/__init__.py
#
# File storage handlers: local disk or S3, chosen by get_file_handler().
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""File storage backend interface, local storage handler, and backend factory."""
from pathlib import Path
from typing import IO, Protocol, runtime_checkable
from uuid import uuid4 as id

from django.conf import settings
from django.core.files.base import File as DjangoFile
from django.core.files.storage import FileSystemStorage
from util.defaults import default
from util.s3 import File as S3File


@runtime_checkable
class FileBackend(Protocol):
    """Structural interface satisfied by both local and S3 storage backends."""

    def create(self, file: DjangoFile) -> str:
        """Store an uploaded or file-like object and return its saved name or key."""
        ...

    def read(self, file_name: str) -> IO[bytes] | Exception | None:
        """Read or retrieve ``file_name`` from the configured storage backend."""
        ...

    def get_URL(self, file_name: str, exp: int | None = None) -> str:
        """Return a public or presigned URL for accessing ``file_name``."""
        ...


class LocalFile:
    """Handle file operations for local storage, matching the FileBackend protocol."""

    def __init__(self) -> None:
        """Initialize local filesystem storage rooted at ``settings.MEDIA_ROOT``."""
        self.storage = FileSystemStorage(location=settings.MEDIA_ROOT, base_url=settings.MEDIA_URL)

    def create(self, file: DjangoFile) -> str:
        """Save an uploaded file to local storage and return its generated filename.

        Args:
            file: Uploaded file object from a Django request.

        Returns:
            Saved filename, or the default fallback image path if saving fails.
        """
        try:
            # Sanitize filename and ensure uniqueness
            ext = Path(file.name).suffix
            filename = f"{id()}{ext}"
            
            # The FileSystemStorage.save method handles filename conflicts
            saved_filename = self.storage.save(filename, file)
            return saved_filename
        except Exception as e:
            print(f"LocalFile create Exception: {e}")
            return default.image

    def read(self, file_name: str) -> IO[bytes] | Exception:
        """Open and return a binary file handle from local storage.

        Note: Kept for interface symmetry with S3; direct URL access is usually preferred.

        Args:
            file_name: Name of the stored file to open.

        Returns:
            Binary file object, or the caught ``Exception`` on failure.
        """
        try:
            return self.storage.open(file_name, 'rb')
        except Exception as e:
            print(f"LocalFile read Exception: {e}")
            return e

    def get_URL(self, file_name: str, exp: int | None = None) -> str:
        """Return the public URL for ``file_name`` in local media storage.

        Args:
            file_name: Name of the stored file.
            exp: Optional expiration in seconds; unused for local storage and kept
                for ``FileBackend`` compatibility.

        Returns:
            Public URL to access the file, or the default image path on error.
        """
        if not file_name:
            return default.image
        try:
            return self.storage.url(file_name)
        except Exception as e:
            print(f"LocalFile get_URL Exception: {e}")
            return default.image


def get_file_handler() -> FileBackend:
    """Return the configured file storage backend (``local`` or ``s3``)."""
    backend = getattr(settings, 'FILE_STORAGE_BACKEND', 'local')
    if backend == 's3':
        return S3File()
    elif backend == 'local':
        return LocalFile()
    else:
        raise ValueError(f"Invalid FILE_STORAGE_BACKEND: {backend}")