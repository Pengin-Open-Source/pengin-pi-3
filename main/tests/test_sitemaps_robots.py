# Pengin-Pi-3 - Pengin Open Source
# main/tests/test_sitemaps_robots.py
#
# Unit tests for main/sitemaps.py robots.txt rule matching (is_disallowed).
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim
#
# SPDX-License-Identifier: GPL-3.0-or-later
from types import SimpleNamespace

from django.test import SimpleTestCase

from main.sitemaps import is_disallowed


def _rule(path: str, allow: bool = False) -> SimpleNamespace:
    """Build a lightweight RobotsRule stand-in for matcher tests."""
    return SimpleNamespace(path=path, allow=allow)


class SitemapRobotsMatcherTests(SimpleTestCase):
    """Unit tests for main.sitemaps.is_disallowed precedence and wildcards."""

    def test_empty_path_or_empty_rules_returns_false(self) -> None:
        """Empty paths and empty rule lists are never disallowed."""
        rules = [_rule("/admin/", allow=False)]
        self.assertFalse(is_disallowed("", rules=rules))
        self.assertFalse(is_disallowed("/admin/", rules=[]))

    def test_prefix_disallow_matches_exact_and_subpaths_only(self) -> None:
        """Prefix rule /admin/ blocks /admin/ and subpaths, not /administrator/."""
        rules = [_rule("/admin/", allow=False)]
        self.assertTrue(is_disallowed("/admin/", rules=rules))
        self.assertTrue(is_disallowed("admin", rules=rules))
        self.assertTrue(is_disallowed("/admin/users/", rules=rules))
        self.assertFalse(is_disallowed("/administrator/", rules=rules))

    def test_longest_match_wins_allow_overrides_shorter_disallow(self) -> None:
        """A longer Allow rule overrides a shorter Disallow prefix."""
        rules = [
            _rule("/docs/", allow=False),
            _rule("/docs/public/", allow=True),
        ]
        self.assertTrue(is_disallowed("/docs/private/", rules=rules))
        self.assertFalse(is_disallowed("/docs/public/", rules=rules))
        self.assertFalse(is_disallowed("/docs/public/guide/", rules=rules))

    def test_longest_match_wins_disallow_overrides_shorter_allow(self) -> None:
        """A longer Disallow rule overrides a shorter Allow prefix."""
        rules = [
            _rule("/docs/", allow=True),
            _rule("/docs/secret/", allow=False),
        ]
        self.assertFalse(is_disallowed("/docs/overview/", rules=rules))
        self.assertTrue(is_disallowed("/docs/secret/notes/", rules=rules))

    def test_equal_length_tie_favors_allow_regardless_of_order(self) -> None:
        """When Allow and Disallow have equal specificity, Allow wins."""
        disallow_first = [
            _rule("/private/", allow=False),
            _rule("/private/", allow=True),
        ]
        allow_first = [
            _rule("/private/", allow=True),
            _rule("/private/", allow=False),
        ]
        self.assertFalse(is_disallowed("/private/page/", rules=disallow_first))
        self.assertFalse(is_disallowed("/private/page/", rules=allow_first))

    def test_wildcard_patterns_match_and_respect_specificity(self) -> None:
        """Wildcard rules match via fnmatch and compete by raw rule length."""
        rules = [
            _rule("*/draft/*", allow=False),
            _rule("/docs/draft/public/", allow=True),
        ]
        self.assertTrue(is_disallowed("/blog/draft/post-1/", rules=rules))
        self.assertFalse(is_disallowed("/blog/published/post-1/", rules=rules))
        self.assertFalse(is_disallowed("/docs/draft/public/", rules=rules))
