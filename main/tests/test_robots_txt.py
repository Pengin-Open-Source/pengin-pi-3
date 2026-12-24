# Pengin-Pi-3 - Pengin Open Source
# main/tests/test_robots_txt.py
#
# Tests for robots.txt grouping and ordering behavior.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim
#
# SPDX-License-Identifier: GPL-3.0-or-later
from django.test import TestCase, override_settings
from django.urls import reverse

from main.models import RobotsRule


@override_settings(SECURE_SSL_REDIRECT=False)
class RobotsTxtViewTests(TestCase):
    """Verify robots.txt groups directives once per User-agent."""

    def test_interleaved_rows_emit_each_user_agent_once(self) -> None:
        """Interleaved RobotsRule rows produce one group per user_agent."""
        RobotsRule.objects.create(user_agent="*", path="/admin/", allow=False)
        RobotsRule.objects.create(user_agent="Googlebot", path="/private/", allow=False)
        RobotsRule.objects.create(user_agent="*", path="/public/", allow=True)
        RobotsRule.objects.create(user_agent="Googlebot", path="/public/", allow=True)
        RobotsRule.objects.create(user_agent="Bingbot", path="/tmp/", allow=False)
        RobotsRule.objects.create(user_agent="*", path="/login/", allow=False)

        response = self.client.get(reverse("robots_txt"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain")

        lines = response.content.decode().splitlines()
        agent_lines = [line for line in lines if line.startswith("User-agent: ")]
        self.assertEqual(len(agent_lines), len(set(agent_lines)))
        self.assertEqual(
            agent_lines,
            ["User-agent: *", "User-agent: Bingbot", "User-agent: Googlebot"],
        )

        # Verify each directive appears under its matching User-agent block.
        groups: dict[str, list[str]] = {}
        current_agent: str | None = None
        for line in lines:
            if line.startswith("User-agent: "):
                current_agent = line.removeprefix("User-agent: ")
                groups[current_agent] = []
            elif current_agent and (line.startswith("Allow: ") or line.startswith("Disallow: ")):
                groups[current_agent].append(line)

        self.assertEqual(
            groups["*"],
            ["Disallow: /admin/", "Allow: /public/", "Disallow: /login/"],
        )
        self.assertEqual(groups["Bingbot"], ["Disallow: /tmp/"])
        self.assertEqual(
            groups["Googlebot"],
            ["Disallow: /private/", "Allow: /public/"],
        )

    def test_fallback_defaults_when_no_rules_exist(self) -> None:
        """Empty RobotsRule table falls back to the default Disallow rules."""
        response = self.client.get(reverse("robots_txt"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn("User-agent: *", body)
        self.assertIn("Disallow: /admin/", body)
        self.assertIn("Disallow: /login/", body)
        self.assertIn("Disallow: /slug/", body)

    def test_sitemap_url_is_appended(self) -> None:
        """robots.txt includes the absolute Sitemap URL."""
        response = self.client.get(reverse("robots_txt"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn(f"Sitemap: http://testserver{reverse('sitemap')}", body)
