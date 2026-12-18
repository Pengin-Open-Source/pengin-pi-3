# Pengin-Pi-3 — Pengin Open Source
# main/tests/test_wiki_markdown_tables.py
#
# Tests for Markdown table rendering and sanitization in util/wiki_markdown.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim <chafic@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings

from main.models import Slug
from util.wiki_markdown import get_wiki_markdown_renderer, render_wiki_markdown

LOCMEM = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}


class WikiMarkdownTableTests(SimpleTestCase):
    """Behavior tests for Markdown pipe tables in wiki articles."""

    @staticmethod
    def _resolve(target: str) -> tuple[str, bool]:
        if target.lower() == 'installation':
            return '/docs/installation/', True
        return f'/docs/create/?name={target}', False

    def test_renderer_enables_table_without_linkify_dependency(self) -> None:
        """get_wiki_markdown_renderer() enables table parsing cleanly."""
        md = get_wiki_markdown_renderer()
        self.assertIn('table', [rule.name for rule in md.block.ruler.__rules__ if rule.enabled])

    def test_pipe_table_renders_html_table_instead_of_paragraph(self) -> None:
        """A Markdown pipe table renders semantic thead/tbody table HTML."""
        body = (
            '| Path | Contents |\n'
            '|---|---|\n'
            '| `main/views/wiki.py` | Views and resolver |\n'
        )
        html, toc = render_wiki_markdown(body, self._resolve)
        self.assertEqual(toc, [])
        self.assertIn('<table>', html)
        self.assertIn('<thead>', html)
        self.assertIn('<tbody>', html)
        self.assertIn('<th>Path</th>', html)
        self.assertIn('<td><code>main/views/wiki.py</code></td>', html)
        self.assertNotIn('<p>| Path', html)

    def test_wikilinks_and_inline_markdown_inside_table_cells(self) -> None:
        """Resolved, missing, and escaped-pipe wikilinks work inside table cells."""
        body = (
            '| Guide | Status |\n'
            '|---|---|\n'
            '| [[Installation]] | **ready** |\n'
            '| [[Installation\\|Setup Guide]] | [[Missing Page]] |\n'
        )
        html, _ = render_wiki_markdown(body, self._resolve)
        self.assertIn('<a class="wiki-link" href="/docs/installation/" rel="noopener noreferrer">Installation</a>', html)
        self.assertIn('<strong>ready</strong>', html)
        self.assertIn('<a class="wiki-link" href="/docs/installation/" rel="noopener noreferrer">Setup Guide</a>', html)
        self.assertIn('class="wiki-link wiki-link-missing"', html)
        self.assertIn('>Missing Page</a>', html)

    def test_sanitization_keeps_table_safe_against_xss_and_inline_styles(self) -> None:
        """nh3 strips unsafe tags, scripts, href payloads, and inline style attributes in tables."""
        body = (
            '| Col A | Col B |\n'
            '|:---:|---:|\n'
            '| <script>alert(1)</script>ok | [bad](javascript:alert(1)) |\n'
            '| <img src="x" onerror="alert(1)"> | <a href="javascript:alert(1)">raw</a> |\n'
        )
        html, _ = render_wiki_markdown(body, self._resolve)
        self.assertIn('<table>', html)
        self.assertNotIn('<script', html)
        self.assertNotIn('href="javascript:', html)
        self.assertNotIn('onerror', html)
        self.assertNotIn('style=', html)
        self.assertIn('<a rel="noopener noreferrer">raw</a>', html)


@override_settings(CACHES=LOCMEM, SECURE_SSL_REDIRECT=False)
class WikiTableViewRenderTests(TestCase):
    """End-to-end check that a wiki page view renders pipe tables as HTML tables."""

    def setUp(self) -> None:
        cache.clear()
        patcher = mock.patch('main.views.base.SuperTemplateView.log_request')
        patcher.start()
        self.addCleanup(patcher.stop)

        self.wiki = Slug(
            name='docs',
            meta_tags='',
            meta_description='',
            wiki_body='# Overview\n\n| Key | Value |\n|---|---|\n| Engine | Django |\n',
        )
        self.wiki.wiki_root = self.wiki
        self.wiki.save()

    def test_wiki_page_renders_table_html(self) -> None:
        """GET /docs/ renders the Markdown table as an HTML <table> inside .wiki-article."""
        response = self.client.get('/docs/')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        self.assertIn('<table>', content)
        self.assertIn('<th>Key</th>', content)
        self.assertIn('<td>Django</td>', content)
        self.assertNotIn('<p>| Key', content)
