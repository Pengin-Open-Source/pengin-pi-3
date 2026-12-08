# Pengin-Pi-3 — Pengin Open Source
# util/mail/ses/config.py
#
# Amazon SES connection settings (sender, credentials, host), read from
# Django settings.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Amazon SES connection settings and SMTP credentials."""
from django.conf import settings


class SESMailer:
    """Holds Amazon SES configuration and SMTP credentials read from Django settings."""

    def __init__(
        self,
        SENDER: str | None = None,
        SENDER_NAME: str | None = None,
        USERNAME_SMTP: str | None = None,
        PASSWORD_SMTP: str | None = None,
        HOST: str | None = None,
        PORT: int | None = None,
    ) -> None:
        """Initialize Amazon SES connection settings and SMTP credentials."""
        self.SENDER = settings.SES_SENDER if SENDER is None else SENDER
        self.SENDER_NAME = settings.SES_SENDER_NAME if SENDER_NAME is None else SENDER_NAME
        self.USERNAME_SMTP = settings.SES_USERNAME_SMTP if USERNAME_SMTP is None else USERNAME_SMTP
        self.PASSWORD_SMTP = settings.SES_PASSWORD_SMTP if PASSWORD_SMTP is None else PASSWORD_SMTP
        self.HOST = settings.SES_HOST if HOST is None else HOST
        self.PORT = settings.SES_PORT if PORT is None else PORT


