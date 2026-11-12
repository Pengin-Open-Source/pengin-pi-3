# Pengin-Pi-3 — Pengin Open Source
# main/apps.py
#
# Django app configuration for main (MainConfig).
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from django.apps import AppConfig


class MainConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'main'

    def ready(self):
        from util.macros_patch import patch_macros_node_mutation_bug
        patch_macros_node_mutation_bug()
