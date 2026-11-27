# Pengin-Pi-3 — Pengin Open Source
# util/mail/__init__.py
#
# Entry point for sending site email through AWS SES.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point for sending site email through AWS SES."""
import os
from typing import Any

import boto3
from django.conf import settings
from dotenv import load_dotenv

from util.mail.config import Message as Mail

load_dotenv()


def send_mail(
    RECIPIENT: str,
    TOKEN: str | None = None,
    TYPE: str | None = None,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Send site email through Amazon SES.

    Skips sending and returns None if AWS SES is not configured or enabled
    (settings.AWS_SES_ENABLED is False).

    Supported mail types (TYPE):
        - 'staff_account_otp': Activation email with a one-time password for
          staff-created accounts.
        - 'user_validation': Account validation link for newly registered users.
        - 'password_reset': Password reset instructions with a secure reset token.
        - 'subscription_confirm': Confirmation link to subscribe to object updates.
        - 'subscription_notify': Notification email with updates for a subscribed
          object and an unsubscribe link.
        - None or any other type: Generic notification email fallback.

    Args:
        RECIPIENT: Destination email address.
        TOKEN: Verification, reset, or subscription token.
        TYPE: Type identifier selecting the email subject and body template.
        **kwargs: Additional message parameters passed to Message (e.g. URL, OTP,
            OBJECT_LABEL, OBJECT_URL, UNSUBSCRIBE_URL).

    Returns:
        Boto3 SES response dictionary on success, or None if SES is disabled or
        if sending fails.
    """
    if not getattr(settings, 'AWS_SES_ENABLED', False):
        print(f"[mail] AWS SES not configured - skipping email to {RECIPIENT} (type={TYPE})")
        return None

    mailer = Mail(RECIPIENT=RECIPIENT, TOKEN=TOKEN, TYPE=TYPE, **kwargs)
    try:
        client = boto3.client(
            'ses',
            region_name=os.getenv('AWS_REGION', 'us-west-2'),
            aws_access_key_id=mailer.USERNAME_SMTP,
            aws_secret_access_key=mailer.PASSWORD_SMTP,
        )

        response = client.send_raw_email(
            Source=mailer.msg['From'],
            Destinations=[RECIPIENT],
            RawMessage={'Data': mailer.msg.as_bytes()},
        )
        print('Email sent via boto3! MessageId:', response.get('MessageId'))
        return response
    except Exception as e:
        print('Error sending email via Boto3: ', e)

