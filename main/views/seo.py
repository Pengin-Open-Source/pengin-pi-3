# Pengin-Pi-3 — Pengin Open Source
# main/views/seo.py
#
# Serves robots.txt, built from the RobotsRule entries.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from django.http import HttpRequest, HttpResponse
from django.urls import reverse

from main.models import RobotsRule


def robots_txt(request: HttpRequest) -> HttpResponse:
    """Serve robots.txt grouped by user_agent with a Sitemap directive."""
    rules = RobotsRule.objects.order_by("user_agent", "pk")
    lines = []
    current_agent = None

    for rule in rules:
        if rule.user_agent != current_agent:
            lines.append(f"User-agent: {rule.user_agent}")
            current_agent = rule.user_agent
        directive = "Allow" if rule.allow else "Disallow"
        lines.append(f"{directive}: {rule.path}")

    # Fallback default if no rules are defined in the DB yet
    if not lines:
        lines = [
            "User-agent: *",
            "Disallow: /admin/",
            "Disallow: /login/",
            "Disallow: /slug/",
        ]

    # Append absolute URL for dynamic sitemap.xml
    sitemap_url = request.build_absolute_uri(reverse('sitemap'))
    lines.append(f"\nSitemap: {sitemap_url}")

    return HttpResponse("\n".join(lines), content_type="text/plain")