# Pengin-Pi-3 — Pengin Open Source
# main/views/base.py
#
# SuperTemplateView: base view that logs each request to Redis.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from django.views import View

from util.mixins import RedisLoggingMixin


class SuperTemplateView(RedisLoggingMixin, View):
    def dispatch(self, request, *args, **kwargs):
        self.log_request(request)
        return super().dispatch(request, *args, **kwargs)
