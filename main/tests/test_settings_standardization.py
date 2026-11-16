# Pengin-Pi-3 — Pengin Open Source
# main/tests/test_settings_standardization.py
#
# Tests for standardizing mail, S3, and site-URL config from django.conf.settings.
# Acceptance criteria:
# 1. New settings (SITE_URL, AWS_REGION, S3_*, SES_*), consumed as settings.X
# 2. No import-time default arguments read the environment
# 3. The only load_dotenv() left is in settings.py
# 4. The app still starts with SES and S3 unset
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim <chafic@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests verifying settings standardization across util/mail, util/s3, and subscription."""
import inspect
import os
from unittest import mock

import django
from django.apps import apps
if not apps.ready:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'main.settings')
    django.setup()

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from util.file import get_file_handler, LocalFile
from util.mail import send_mail
from util.mail.config import Message
from util.mail.ses.config import SESMailer
from util.s3 import File as S3File


class SettingsDefinedTests(SimpleTestCase):
    """Verifies all new and standardized settings are defined on django.conf.settings."""

    def test_site_url_and_aws_region_exist(self):
        self.assertTrue(hasattr(settings, 'SITE_URL'))
        self.assertTrue(hasattr(settings, 'AWS_REGION'))

    def test_ses_settings_exist(self):
        for attr in [
            'SES_SENDER',
            'SES_SENDER_NAME',
            'SES_USERNAME_SMTP',
            'SES_PASSWORD_SMTP',
            'SES_HOST',
            'SES_PORT',
            'AWS_SES_ENABLED',
        ]:
            self.assertTrue(hasattr(settings, attr), f"settings missing {attr}")

    def test_s3_settings_exist(self):
        for attr in [
            'S3_KEY',
            'S3_SECRET',
            'S3_BUCKET',
            'S3_LOCATION',
            'AWS_S3_ENABLED',
        ]:
            self.assertTrue(hasattr(settings, attr), f"settings missing {attr}")


class NoImportTimeEnvDefaultsTests(SimpleTestCase):
    """Verifies that constructors do not evaluate environment variables in default arguments."""

    def test_message_init_defaults(self):
        sig = inspect.signature(Message.__init__)
        self.assertIsNone(sig.parameters['URL'].default)

    def test_sesmailer_init_defaults(self):
        sig = inspect.signature(SESMailer.__init__)
        for param_name in ['SENDER', 'SENDER_NAME', 'USERNAME_SMTP', 'PASSWORD_SMTP', 'HOST', 'PORT']:
            self.assertIsNone(sig.parameters[param_name].default, f"SESMailer.{param_name} default is not None")

    def test_s3_file_init_defaults(self):
        sig = inspect.signature(S3File.__init__)
        for param_name in ['aws_access_key_id', 'aws_secret_access_key', 'aws_bucket', 'aws_location']:
            self.assertIsNone(sig.parameters[param_name].default, f"S3File.{param_name} default is not None")


class SettingsConsumedDynamicallyTests(SimpleTestCase):
    """Verifies that mail, s3, and message classes consume settings dynamically."""

    @override_settings(
        SES_SENDER="sender@example.org",
        SES_SENDER_NAME="Example Team",
        SES_USERNAME_SMTP="smtp-user-123",
        SES_PASSWORD_SMTP="smtp-pass-456",
        SES_HOST="email-smtp.eu-west-1.amazonaws.com",
        SES_PORT=587,
    )
    def test_sesmailer_reads_settings(self):
        mailer = SESMailer()
        self.assertEqual(mailer.SENDER, "sender@example.org")
        self.assertEqual(mailer.SENDER_NAME, "Example Team")
        self.assertEqual(mailer.USERNAME_SMTP, "smtp-user-123")
        self.assertEqual(mailer.PASSWORD_SMTP, "smtp-pass-456")
        self.assertEqual(mailer.HOST, "email-smtp.eu-west-1.amazonaws.com")
        self.assertEqual(mailer.PORT, 587)

    def test_sesmailer_explicit_args_override_settings(self):
        mailer = SESMailer(SENDER="override@custom.org", PORT=2525)
        self.assertEqual(mailer.SENDER, "override@custom.org")
        self.assertEqual(mailer.PORT, 2525)

    @override_settings(SITE_URL="site.example.org")
    def test_message_reads_site_url_setting(self):
        msg = Message(
            RECIPIENT="user@example.org",
            TOKEN="tok-xyz",
            TYPE="password_reset",
        )
        self.assertEqual(msg.URL, "site.example.org")
        self.assertIn("https://site.example.org/reset-password/tok-xyz", msg.part1.get_payload())

    def test_message_explicit_url_overrides_setting(self):
        msg = Message(
            RECIPIENT="user@example.org",
            TOKEN="tok-xyz",
            TYPE="password_reset",
            URL="custom-domain.org",
        )
        self.assertEqual(msg.URL, "custom-domain.org")
        self.assertIn("https://custom-domain.org/reset-password/tok-xyz", msg.part1.get_payload())

    @override_settings(
        AWS_SES_ENABLED=True,
        AWS_REGION="us-east-1",
        SES_USERNAME_SMTP="user1",
        SES_PASSWORD_SMTP="pass1",
        SES_SENDER="sender@test.org",
    )
    def test_send_mail_uses_aws_region_setting(self):
        mock_client = mock.MagicMock()
        mock_client.send_raw_email.return_value = {"MessageId": "test-id"}
        with mock.patch("boto3.client", return_value=mock_client) as mock_boto:
            send_mail("test@test.org", TYPE="user_validation")
            mock_boto.assert_called_once_with(
                "ses",
                region_name="us-east-1",
                aws_access_key_id="user1",
                aws_secret_access_key="pass1",
            )

    @override_settings(
        S3_KEY="test-s3-key",
        S3_SECRET="test-s3-secret",
        S3_BUCKET="test-s3-bucket",
        S3_LOCATION="us-east-1",
        FILE_STORAGE_BACKEND="local",
    )
    def test_s3_file_reads_settings(self):
        s3_file = S3File()
        self.assertEqual(s3_file.aws_access_key_id, "test-s3-key")
        self.assertEqual(s3_file.aws_secret_access_key, "test-s3-secret")
        self.assertEqual(s3_file.aws_bucket, "test-s3-bucket")
        self.assertEqual(s3_file.aws_location, "us-east-1")

    @override_settings(FILE_STORAGE_BACKEND="local")
    def test_s3_file_explicit_args_override_settings(self):
        s3_file = S3File(aws_bucket="custom-bucket", aws_access_key_id="custom-key")
        self.assertEqual(s3_file.aws_bucket, "custom-bucket")
        self.assertEqual(s3_file.aws_access_key_id, "custom-key")

    @override_settings(SITE_URL="notify.example.org")
    def test_notify_subscribers_reads_site_url(self):
        from main.models.subscription import notify_subscribers

        mock_instance = mock.MagicMock()
        mock_instance.pk = "inst-123"
        mock_instance.__str__.return_value = "Test Instance"

        mock_sub = mock.MagicMock()
        mock_sub.email = "sub@example.org"
        mock_sub.unsubscribe_token = "unsub-tok-999"

        with mock.patch("django.contrib.contenttypes.models.ContentType.objects.get_for_model") as mock_ct, \
             mock.patch("main.models.subscription.Subscription.objects.filter", return_value=[mock_sub]), \
             mock.patch("util.mail.send_mail") as mock_send_mail:
            notify_subscribers(mock_instance, "https://notify.example.org/item/1")
            mock_send_mail.assert_called_once_with(
                "sub@example.org",
                TYPE="subscription_notify",
                OBJECT_URL="https://notify.example.org/item/1",
                OBJECT_LABEL="Test Instance",
                UNSUBSCRIBE_URL="https://notify.example.org/subscriptions/unsubscribe/unsub-tok-999/",
            )


class SafeUnsetSubsystemsTests(SimpleTestCase):
    """Verifies that app and utilities run safely with SES and S3 unset."""

    @override_settings(
        AWS_SES_ENABLED=False,
        SES_USERNAME_SMTP="",
        SES_PASSWORD_SMTP="",
        SES_SENDER="",
        FILE_STORAGE_BACKEND="local",
        AWS_S3_ENABLED=False,
        S3_KEY="",
        S3_SECRET="",
        S3_BUCKET="",
    )
    def test_app_starts_and_operates_with_ses_and_s3_unset(self):
        # send_mail safely skips without raising
        result = send_mail("recipient@example.com", TYPE="user_validation")
        self.assertIsNone(result)

        # S3File instantiates without raising or initializing boto3
        s3_file = S3File()
        self.assertFalse(hasattr(s3_file, "conn"))

        # File handler returns LocalFile
        handler = get_file_handler()
        self.assertIsInstance(handler, LocalFile)
