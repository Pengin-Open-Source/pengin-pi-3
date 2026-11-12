# Pengin-Pi-3 — Pengin Open Source
# main/tests/test_mail.py
#
# Unit tests for util/mail package: type hints, docstrings, SES configuration,
# Message construction, and send_mail delivery behavior.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim <chafic@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for util.mail package (SESMailer, Message, send_mail)."""
import os
import inspect
from unittest import mock

import django
from django.apps import apps
if not apps.ready:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'main.settings')
    django.setup()

from django.test import SimpleTestCase, override_settings

from util.mail import send_mail
from util.mail.config import Message
from util.mail.ses.config import SESMailer


class MailTypeHintsAndDocstringsTests(SimpleTestCase):
    """Verifies all definitions have type hints and PEP 257 docstrings."""

    def test_sesmailer_annotations_and_docstring(self):
        """SESMailer class and __init__ must have docstrings and full type annotations."""
        self.assertTrue(SESMailer.__doc__, "SESMailer missing class docstring")
        sig = inspect.signature(SESMailer.__init__)
        for name, param in sig.parameters.items():
            if name == "self":
                continue
            self.assertNotEqual(
                param.annotation,
                inspect.Parameter.empty,
                f"SESMailer.__init__ parameter '{name}' missing type annotation",
            )
        self.assertNotEqual(sig.return_annotation, inspect.Signature.empty)

    def test_message_annotations_and_docstring(self):
        """Message class and __init__ must have docstrings and full type annotations."""
        self.assertTrue(Message.__doc__, "Message missing class docstring")
        sig = inspect.signature(Message.__init__)
        for name, param in sig.parameters.items():
            if name == "self":
                continue
            self.assertNotEqual(
                param.annotation,
                inspect.Parameter.empty,
                f"Message.__init__ parameter '{name}' missing type annotation",
            )
        self.assertNotEqual(sig.return_annotation, inspect.Signature.empty)

    def test_send_mail_annotations_and_docstring(self):
        """send_mail must have docstring detailing mail types, SES off behavior, and full annotations."""
        doc = send_mail.__doc__
        self.assertTrue(doc, "send_mail missing docstring")
        self.assertIn("staff_account_otp", doc)
        self.assertIn("user_validation", doc)
        self.assertIn("password_reset", doc)
        self.assertIn("subscription_confirm", doc)
        self.assertIn("subscription_notify", doc)
        self.assertIn("AWS_SES_ENABLED", doc)

        sig = inspect.signature(send_mail)
        for name, param in sig.parameters.items():
            self.assertNotEqual(
                param.annotation,
                inspect.Parameter.empty,
                f"send_mail parameter '{name}' missing type annotation",
            )
        self.assertNotEqual(sig.return_annotation, inspect.Signature.empty)


class MessageBuilderTests(SimpleTestCase):
    """Verifies email construction across all supported mail types."""

    def test_staff_account_otp(self):
        msg = Message(
            RECIPIENT="staff@example.com",
            TOKEN="token123",
            TYPE="staff_account_otp",
            URL="example.com",
            OTP="987654",
        )
        self.assertEqual(msg.SUBJECT, "Activate Your Account")
        self.assertEqual(msg.msg["To"], "staff@example.com")
        self.assertIn("987654", msg.part1.get_payload())
        self.assertIn("https://example.com/activate/token123", msg.part1.get_payload())
        self.assertIn("987654", msg.part2.get_payload())

    def test_user_validation(self):
        msg = Message(
            RECIPIENT="user@example.com",
            TOKEN="val123",
            TYPE="user_validation",
            URL="example.com",
        )
        self.assertEqual(msg.SUBJECT, "Validation Email")
        self.assertEqual(msg.msg["To"], "user@example.com")
        self.assertIn("https://example.com/profile/validate/val123", msg.part1.get_payload())

    def test_password_reset(self):
        msg = Message(
            RECIPIENT="user@example.com",
            TOKEN="reset123",
            TYPE="password_reset",
            URL="example.com",
        )
        self.assertEqual(msg.SUBJECT, "Password Reset Email")
        self.assertEqual(msg.msg["To"], "user@example.com")
        self.assertIn("https://example.com/reset-password/reset123", msg.part1.get_payload())

    def test_subscription_confirm(self):
        msg = Message(
            RECIPIENT="user@example.com",
            TOKEN="sub123",
            TYPE="subscription_confirm",
            URL="example.com",
            OBJECT_LABEL="Release Notes",
        )
        self.assertEqual(msg.SUBJECT, "Confirm your subscription to Release Notes")
        self.assertIn("https://example.com/subscriptions/confirm/sub123/", msg.part1.get_payload())

    def test_subscription_notify(self):
        msg = Message(
            RECIPIENT="user@example.com",
            TYPE="subscription_notify",
            OBJECT_LABEL="BlogPost",
            OBJECT_URL="https://example.com/blog/post",
            UNSUBSCRIBE_URL="https://example.com/unsub/123",
        )
        self.assertEqual(msg.SUBJECT, "Update: BlogPost")
        self.assertIn("https://example.com/blog/post", msg.part1.get_payload())
        self.assertIn("https://example.com/unsub/123", msg.part1.get_payload())

    def test_default_notification(self):
        msg = Message(RECIPIENT="user@example.com", TYPE=None)
        self.assertEqual(msg.SUBJECT, "Notification")
        self.assertEqual(msg.part1.get_payload(), "Notification")


class SendMailDeliveryTests(SimpleTestCase):
    """Verifies send_mail execution with SES enabled, disabled, and error handling."""

    @override_settings(AWS_SES_ENABLED=False)
    def test_skips_when_ses_disabled(self):
        """When AWS_SES_ENABLED is False, send_mail returns None without sending."""
        result = send_mail("recipient@example.com", TYPE="user_validation")
        self.assertIsNone(result)

    @override_settings(AWS_SES_ENABLED=True)
    def test_sends_via_boto3_when_ses_enabled(self):
        """When AWS_SES_ENABLED is True, send_mail calls boto3 send_raw_email."""
        mock_client = mock.MagicMock()
        mock_client.send_raw_email.return_value = {"MessageId": "msg-abc-123"}

        with mock.patch("boto3.client", return_value=mock_client) as mock_boto:
            result = send_mail(
                "recipient@example.com",
                TOKEN="tok456",
                TYPE="password_reset",
            )
            self.assertEqual(result, {"MessageId": "msg-abc-123"})
            mock_boto.assert_called_once()
            mock_client.send_raw_email.assert_called_once()
            args, kwargs = mock_client.send_raw_email.call_args
            self.assertEqual(kwargs["Destinations"], ["recipient@example.com"])
            self.assertIn("RawMessage", kwargs)

    @override_settings(AWS_SES_ENABLED=True)
    def test_handles_boto3_exception(self):
        """When boto3 client raises an exception, send_mail returns None without raising."""
        with mock.patch("boto3.client", side_effect=Exception("AWS SES Error")):
            result = send_mail("recipient@example.com", TYPE="user_validation")
            self.assertIsNone(result)
