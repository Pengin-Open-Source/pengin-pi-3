# Pengin-Pi-3 — Pengin Open Source
# main/forms/subscription.py
#
# Only needed for the anonymous email-only path (main.views.subscription.
# SubscribeView) - an authenticated subscription needs no form, since the
# account's own email is used directly.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from django import forms


class SubscribeForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}))
