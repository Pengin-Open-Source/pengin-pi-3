# Pengin-Pi-3 - Pengin Open Source
# main/tests/test_meta_description.py
#
# Tests for rendering Slug.meta_description into the page <head>.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim
#
# SPDX-License-Identifier: GPL-3.0-or-later
from unittest import mock

from django.test import TestCase, override_settings

from main.models import Slug


@override_settings(
    SECURE_SSL_REDIRECT=False,
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
)
@mock.patch("util.mixins.get_redis_connection")
class MetaDescriptionRenderTests(TestCase):
    """Verify layout.html renders Slug.meta_description safely in <head>."""

    def test_slug_page_renders_meta_description_in_head(self, _mock_redis: mock.MagicMock) -> None:
        """GETting a slug with meta_description emits the meta tag in <head>."""
        Slug.objects.create(
            name="about-meta",
            meta_tags="",
            meta_description="Overview of Pengin Pi 3 features.",
            render_template='{% extends "layout.html" %}',
        )

        response = self.client.get("/about-meta/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        head = html.split("</head>", 1)[0]
        self.assertIn(
            '<meta name="description" content="Overview of Pengin Pi 3 features.">',
            head,
        )

    def test_meta_description_is_autoescaped(self, _mock_redis: mock.MagicMock) -> None:
        """Special HTML characters in meta_description are autoescaped."""
        Slug.objects.create(
            name="escape-meta",
            meta_tags="",
            meta_description='Quotes "and" <script>alert(1)</script>',
            render_template='{% extends "layout.html" %}',
        )

        response = self.client.get("/escape-meta/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn(
            '<meta name="description" content="Quotes &quot;and&quot; &lt;script&gt;alert(1)&lt;/script&gt;">',
            html,
        )
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_empty_meta_description_omits_tag(self, _mock_redis: mock.MagicMock) -> None:
        """GETting a slug with an empty meta_description omits the meta tag."""
        Slug.objects.create(
            name="empty-meta",
            meta_tags="",
            meta_description="",
            render_template='{% extends "layout.html" %}',
        )

        response = self.client.get("/empty-meta/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('<meta name="description"', response.content.decode())

    def test_wiki_page_renders_meta_description(self, _mock_redis: mock.MagicMock) -> None:
        """GETting a wiki page with meta_description emits the meta tag."""
        wiki_root = Slug(
            name="docs-meta",
            meta_tags="",
            meta_description="Wiki documentation summary.",
            wiki_body="# Docs\n\nWelcome.",
        )
        wiki_root.wiki_root = wiki_root
        wiki_root.save()

        response = self.client.get("/docs-meta/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            '<meta name="description" content="Wiki documentation summary.">',
            response.content.decode(),
        )
