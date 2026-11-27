# Pengin-Pi-3 — Pengin Open Source
# util/mail/ses/__init__.py
#
# Re-exports the SES mailer as SES.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Amazon SES mailer module, re-exporting SESMailer as SES."""
from util.mail.ses.config import SESMailer as SES
