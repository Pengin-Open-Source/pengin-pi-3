# Pengin-Pi-3 — Pengin Open Source
# util/s3/__init__.py
#
# File storage on Amazon S3 via boto3.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Amazon S3 file storage backend using boto3."""
from pathlib import Path
from uuid import uuid4 as id

import boto3
# from app.util.log import log
from django.conf import settings
from django.core.files.base import File as DjangoFile
from util.defaults import default


class File:
    """Handle file uploads, downloads, and presigned URLs on Amazon S3."""

    def __init__(
        self,
        aws_access_key_id: str | None = None,
        aws_secret_access_key: str | None = None,
        aws_bucket: str | None = None,
        aws_location: str | None = None,
    ) -> None:
        """Initialize S3 credentials and bucket settings from Django settings."""
        self.aws_access_key_id = (
            settings.S3_KEY if aws_access_key_id is None else aws_access_key_id
        )
        self.aws_secret_access_key = (
            settings.S3_SECRET if aws_secret_access_key is None else aws_secret_access_key
        )
        self.aws_bucket = (
            settings.S3_BUCKET if aws_bucket is None else aws_bucket
        )
        self.aws_location = (
            settings.S3_LOCATION if aws_location is None else aws_location
        )
        
        # Only initialize boto3 client if S3 is the configured backend
        if getattr(settings, 'FILE_STORAGE_BACKEND', 'local') == 's3':
            self.conn = boto3.client(
                "s3",
                aws_access_key_id=self.aws_access_key_id,
                aws_secret_access_key=self.aws_secret_access_key,
            )

    def create(self, file: DjangoFile) -> str:
        """Upload a Django File object to S3 and return its generated key.

        Returns the default fallback image path if the upload fails.
        """
        try:
            ext = Path(file.name).suffix
            filename = f"{id()}{ext}"
            self.conn.upload_fileobj(file, self.aws_bucket, filename)
            return filename
        except Exception as e:
            print("Exception: " + str(e))
            return default.image

    def read(self, file_name: str) -> Exception | None:
        """Download an S3 object to a local file matching ``file_name``.

        Returns ``None`` on success, or the caught ``Exception`` on failure.
        """
        try:
            with open(file_name, "wb") as file:
                self.conn.download_fileobj(self.aws_bucket, file_name, file)
        except Exception as e:
            print("Exception: " + str(e))
            return e

    def get_URL(self, file_name: str, exp: int | None = 900) -> str:
        """Generate a presigned S3 URL for ``file_name`` expiring after ``exp`` seconds."""
        return self.conn.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": self.aws_bucket, "Key": file_name},
            ExpiresIn=exp,
        )


if __name__ == "__main__":
    # file = File("AWS ID", "AWS KEY", "AWS BUCKET", "AWS LOCATION")
    pass
