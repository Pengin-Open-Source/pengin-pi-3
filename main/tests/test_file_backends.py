# Pengin-Pi-3 — Pengin Open Source
# main/tests/test_file_backends.py
#
# Behavior and interface tests for util.file (LocalFile, FileBackend,
# get_file_handler) and util.s3 (File).
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim <chafic@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings

from util.defaults import default
from util.file import FileBackend, LocalFile, get_file_handler
from util.s3 import File as S3File


class FileBackendFactoryTests(SimpleTestCase):
    """Tests for get_file_handler() selection and FileBackend protocol conformance."""

    @override_settings(FILE_STORAGE_BACKEND='local')
    def test_factory_returns_local_backend_satisfying_protocol(self) -> None:
        handler = get_file_handler()
        self.assertIsInstance(handler, LocalFile)
        self.assertIsInstance(handler, FileBackend)

    @override_settings(
        FILE_STORAGE_BACKEND='s3',
        S3_KEY='key',
        S3_SECRET='secret',
        S3_BUCKET='bucket',
        S3_LOCATION='us-west-2',
    )
    def test_factory_returns_s3_backend_satisfying_protocol(self) -> None:
        with mock.patch('util.s3.boto3.client') as mock_client:
            handler = get_file_handler()
        self.assertIsInstance(handler, S3File)
        self.assertIsInstance(handler, FileBackend)
        mock_client.assert_called_once_with(
            's3',
            aws_access_key_id='key',
            aws_secret_access_key='secret',
        )

    @override_settings(FILE_STORAGE_BACKEND='gcs')
    def test_factory_rejects_unknown_backend(self) -> None:
        with self.assertRaises(ValueError):
            get_file_handler()


class LocalFileBehaviorTests(SimpleTestCase):
    """Behavior tests for LocalFile create, read, and get_URL."""

    def test_create_read_and_get_url_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir, MEDIA_URL='/media/'):
                backend = LocalFile()
                upload = SimpleUploadedFile('sample.txt', b'hello pengin', content_type='text/plain')
                saved_name = backend.create(upload)

                self.assertTrue(saved_name.endswith('.txt'))
                self.assertEqual(backend.get_URL(saved_name), f'/media/{saved_name}')

                handle = backend.read(saved_name)
                try:
                    self.assertEqual(handle.read(), b'hello pengin')
                finally:
                    handle.close()

    def test_error_and_empty_fallbacks(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir, MEDIA_URL='/media/'):
                backend = LocalFile()
                self.assertEqual(backend.create(None), default.image)
                self.assertIsInstance(backend.read('does-not-exist.txt'), Exception)
                self.assertEqual(backend.get_URL(''), default.image)


class S3FileBehaviorTests(SimpleTestCase):
    """Behavior tests for util.s3.File with boto3 mocked."""

    @override_settings(
        FILE_STORAGE_BACKEND='s3',
        S3_KEY='k',
        S3_SECRET='s',
        S3_BUCKET='my-bucket',
        S3_LOCATION='us-west-2',
    )
    def test_s3_create_read_and_get_url(self) -> None:
        mock_conn = mock.MagicMock()
        mock_conn.generate_presigned_url.return_value = 'https://s3.example.com/signed'

        with mock.patch('util.s3.boto3.client', return_value=mock_conn):
            backend = S3File()

        fake_file = SimpleUploadedFile('photo.png', b'data', content_type='image/png')
        key = backend.create(fake_file)
        self.assertTrue(key.endswith('.png'))
        mock_conn.upload_fileobj.assert_called_once_with(fake_file, 'my-bucket', key)

        url = backend.get_URL(key, exp=300)
        self.assertEqual(url, 'https://s3.example.com/signed')
        mock_conn.generate_presigned_url.assert_called_once_with(
            ClientMethod='get_object',
            Params={'Bucket': 'my-bucket', 'Key': key},
            ExpiresIn=300,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            prev_cwd = os.getcwd()
            os.chdir(tmpdir)
            try:
                result = backend.read('downloaded.bin')
                self.assertIsNone(result)
                self.assertTrue(os.path.exists('downloaded.bin'))
            finally:
                os.chdir(prev_cwd)
        self.assertEqual(mock_conn.download_fileobj.call_count, 1)

    @override_settings(
        FILE_STORAGE_BACKEND='s3',
        S3_KEY='k',
        S3_SECRET='s',
        S3_BUCKET='my-bucket',
        S3_LOCATION='us-west-2',
    )
    def test_s3_error_paths_return_fallback_and_exception(self) -> None:
        mock_conn = mock.MagicMock()
        mock_conn.upload_fileobj.side_effect = RuntimeError('upload failed')
        mock_conn.download_fileobj.side_effect = RuntimeError('download failed')

        with mock.patch('util.s3.boto3.client', return_value=mock_conn):
            backend = S3File()

        bad_file = SimpleUploadedFile('err.jpg', b'x', content_type='image/jpeg')
        self.assertEqual(backend.create(bad_file), default.image)

        with tempfile.TemporaryDirectory() as tmpdir:
            prev_cwd = os.getcwd()
            os.chdir(tmpdir)
            try:
                err = backend.read('missing.bin')
            finally:
                os.chdir(prev_cwd)
        self.assertIsInstance(err, RuntimeError)
