# Pengin-Pi-3 — Pengin Open Source
# main/forms/__init__.py
#
# Collects the site's form classes so they can be imported from main.forms.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from .slug import SlugForm, SlugChildMetaForm
from .auth import LoginForm, SignUpForm, PasswordResetForm, SetPasswordForm
from .profile import ProfileForm
from .subscription import SubscribeForm