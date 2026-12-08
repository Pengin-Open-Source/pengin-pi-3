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
import boto3
# from app.util.log import log
from django.conf import settings
from util.defaults import default
from uuid import uuid4 as id


class File:
    def __init__(
        self,
        aws_access_key_id=None,
        aws_secret_access_key=None,
        aws_bucket=None,
        aws_location=None,
    ):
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

    def create(self, file):
        """
        param file: Readable-binary file-like object
        """
        try:
            ext = file.filename.split(".")[-1]  # get the file extension
            filename = str(id()) + "." + ext
            self.conn.upload_fileobj(file, self.aws_bucket, filename)
            return filename
        except Exception as e:
            print("Exception: " + str(e))
            return default.image

    def read(self, file_name):
        try:
            with open(file_name, "wb") as file:
                self.conn.download_fileobj(self.aws_bucket, file_name, file)
        except Exception as e:
            print("Exception: " + str(e))
            return e

    def get_URL(self, file_name, exp=900):
        return self.conn.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": self.aws_bucket, "Key": file_name},
            ExpiresIn=exp,
        )


if __name__ == "__main__":
    # file = File("AWS ID", "AWS KEY", "AWS BUCKET", "AWS LOCATION")
    pass
