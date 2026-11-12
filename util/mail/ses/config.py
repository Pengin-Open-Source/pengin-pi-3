# Pengin-Pi-3 — Pengin Open Source
# util/mail/ses/config.py
#
# Amazon SES connection settings (sender, credentials, host), read from
# environment variables.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Amazon SES connection settings and SMTP credentials."""
import os
from dotenv import load_dotenv


load_dotenv()


class SESMailer:
    """Holds Amazon SES configuration and SMTP credentials loaded from environment variables."""

    def __init__(
        self,
        SENDER: str | None = os.getenv('SES_SENDER'),
        SENDER_NAME: str | None = os.getenv('SES_SENDER_NAME'),
        USERNAME_SMTP: str | None = os.getenv('SES_USERNAME_SMTP'),
        PASSWORD_SMTP: str | None = os.getenv('SES_PASSWORD_SMTP'),
        HOST: str | None = os.getenv('SES_HOST'),
        PORT: int = 465,
    ) -> None:
        """Initialize Amazon SES connection settings and SMTP credentials."""
        self.SENDER = SENDER
        self.SENDER_NAME = SENDER_NAME
        self.USERNAME_SMTP = USERNAME_SMTP
        self.PASSWORD_SMTP = PASSWORD_SMTP
        self.HOST = HOST
        self.PORT = PORT


