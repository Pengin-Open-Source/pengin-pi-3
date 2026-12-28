# Pengin-Pi-3 - Pengin Open Source
# main/tests/test_wiki_markdown.py
#
# Unit tests for util/wiki_markdown.py wikilinks and TOC extraction.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim
#
# SPDX-License-Identifier: GPL-3.0-or-later
from django.test import SimpleTestCase

from util.wiki_markdown import render_wiki_markdown


class WikiMarkdownTests(SimpleTestCase):
    """Unit tests for wikilink tokenization, rendering, and TOC anchors."""

    def test_existing_wikilink_renders_anchor(self) -> None:
        """[[Page]] resolves via the callback into a wiki-link anchor."""
        seen_targets: list[str] = []

        def resolver(target: str) -> tuple[str, bool]:
            seen_targets.append(target)
            return "/docs/installation/", True

        html, toc = render_wiki_markdown("See [[Installation]] first.", resolver)
        self.assertEqual(seen_targets, ["Installation"])
        self.assertEqual(toc, [])
        self.assertIn('class="wiki-link"', html)
        self.assertIn('href="/docs/installation/"', html)
        self.assertIn(">Installation</a>", html)

    def test_custom_display_text_wikilink(self) -> None:
        """[[Target|Label]] resolves Target and renders Label."""
        seen_targets: list[str] = []

        def resolver(target: str) -> tuple[str, bool]:
            seen_targets.append(target)
            return "/docs/installation/", True

        html, _ = render_wiki_markdown(
            "Read [[Installation|the setup guide]].",
            resolver,
        )
        self.assertEqual(seen_targets, ["Installation"])
        self.assertIn('href="/docs/installation/"', html)
        self.assertIn(">the setup guide</a>", html)

    def test_missing_wikilink_adds_missing_class_and_title(self) -> None:
        """Unresolved wikilinks include wiki-link-missing and a tooltip title."""

        def resolver(target: str) -> tuple[str, bool]:
            return f"/docs/create/?name={target}", False

        html, _ = render_wiki_markdown("See [[New Page]].", resolver)
        self.assertIn("wiki-link-missing", html)
        self.assertIn('title="This page doesn\'t exist yet - click to create it."', html)
        self.assertIn(">New Page</a>", html)

    def test_missing_resolver_renders_inert_text(self) -> None:
        """Passing resolve_wikilink=None renders inert text with no anchor."""
        html, _ = render_wiki_markdown("See [[Unresolved]].", None)
        self.assertNotIn("<a ", html)
        self.assertIn("Unresolved", html)

    def test_wikilink_ignored_inside_code_spans_and_fences(self) -> None:
        """[[...]] inside inline code or fenced blocks is not tokenized as a link."""
        calls: list[str] = []

        def resolver(target: str) -> tuple[str, bool]:
            calls.append(target)
            return "/docs/real/", True

        md_text = (
            "Inline `[[Not A Link]]` and real [[Real Page]].\n\n"
            "```\n[[Also Not A Link]]\n```\n"
        )
        html, _ = render_wiki_markdown(md_text, resolver)
        self.assertEqual(calls, ["Real Page"])
        self.assertIn("<code>[[Not A Link]]</code>", html)
        self.assertIn("[[Also Not A Link]]", html)
        self.assertIn(">Real Page</a>", html)

    def test_toc_extracts_headings_and_deduplicates_anchors(self) -> None:
        """Duplicate headings receive suffixed unique anchor ids in TOC and HTML."""
        md_text = (
            "# Overview\n\n"
            "## Setup\n\n"
            "### Setup\n\n"
            "## Setup\n\n"
            "## !!!\n"
        )
        html, toc = render_wiki_markdown(md_text, lambda t: ("/docs/", True))
        self.assertEqual(
            toc,
            [
                {"level": 1, "text": "Overview", "anchor": "overview"},
                {"level": 2, "text": "Setup", "anchor": "setup"},
                {"level": 3, "text": "Setup", "anchor": "setup-2"},
                {"level": 2, "text": "Setup", "anchor": "setup-3"},
                {"level": 2, "text": "!!!", "anchor": "section"},
            ],
        )
        self.assertIn('<h1 id="overview">Overview</h1>', html)
        self.assertIn('<h2 id="setup">Setup</h2>', html)
        self.assertIn('<h3 id="setup-2">Setup</h3>', html)
        self.assertIn('<h2 id="setup-3">Setup</h2>', html)
        self.assertIn('<h2 id="section">!!!</h2>', html)

    def test_wikilink_sanitizes_javascript_url_and_html_display(self) -> None:
        """Dangerous URL schemes and HTML in display text are neutralized."""

        def resolver(target: str) -> tuple[str, bool]:
            return "javascript:alert(1)", True

        html, _ = render_wiki_markdown("[[Page|<script>x</script>]]", resolver)
        self.assertNotIn("javascript:", html)
        self.assertNotIn("<script>", html)
