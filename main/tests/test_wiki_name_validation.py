# Pengin-Pi-3 — Pengin Open Source
# main/tests/test_wiki_name_validation.py
#
# Wiki reserved name validation tests.
# Acceptance criteria:
# - Reserved names are rejected with a clear message, in the wiki views and in Slug.clean()
# - Tests cover edit as a wiki child and login as a top-level slug
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim <chafic@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from unittest import mock

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.test import SimpleTestCase, RequestFactory, override_settings

from main.models import Slug, User
from main.views.wiki import WikiRootCreateView, WikiPageCreateView, WikiPageEditView

LOCMEM = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}


@override_settings(CACHES=LOCMEM, SECURE_SSL_REDIRECT=False)
class SlugCleanReservedNameTests(SimpleTestCase):
    """Verifies Slug.clean() rejects route-colliding names."""

    def setUp(self):
        self.parent = Slug(name='parent-page', meta_tags='', meta_description='')
        self.parent.id = '00000000-0000-0000-0000-000000000001'

    def test_child_rejects_edit(self):
        """A child slug named 'edit' collides with <path>/edit/ and must be rejected."""
        slug = Slug(name='edit', parent=self.parent)
        with self.assertRaises(ValidationError) as ctx:
            slug.clean()
        self.assertIn('name', ctx.exception.message_dict)
        self.assertIn('reserved name', ctx.exception.message_dict['name'][0])

    def test_child_rejects_create(self):
        """A child slug named 'create' collides with <path>/create/ and must be rejected."""
        slug = Slug(name='create', parent=self.parent)
        with self.assertRaises(ValidationError) as ctx:
            slug.clean()
        self.assertIn('name', ctx.exception.message_dict)
        self.assertIn('reserved name', ctx.exception.message_dict['name'][0])

    def test_child_rejection_is_case_insensitive(self):
        """Rejection must apply regardless of case before normalization."""
        for variant in ['Edit', 'EDIT', 'Create', 'CREATE']:
            slug = Slug(name=variant, parent=self.parent)
            with self.assertRaises(ValidationError) as ctx:
                slug.clean()
            self.assertIn('name', ctx.exception.message_dict)

    def test_top_level_rejects_login(self):
        """A top-level slug named 'login' collides with /login/ and must be rejected."""
        slug = Slug(name='login', parent=None)
        with self.assertRaises(ValidationError) as ctx:
            slug.clean()
        self.assertIn('name', ctx.exception.message_dict)
        self.assertIn('reserved name', ctx.exception.message_dict['name'][0])

    def test_top_level_rejects_other_core_routes(self):
        """Top-level slugs cannot take reserved routes like 'staff', 'admin', 'create', 'edit', 'static', 'media'."""
        for reserved in ['staff', 'admin', 'signup', 'logout', 'profile', 'create', 'edit', 'wiki', 'static', 'media']:
            slug = Slug(name=reserved, parent=None)
            with self.assertRaises(ValidationError) as ctx:
                slug.clean()
            self.assertIn('name', ctx.exception.message_dict)
            self.assertIn('reserved name', ctx.exception.message_dict['name'][0])

    def test_valid_child_and_top_level_names_pass_clean(self):
        """Non-reserved names must validate without error."""
        valid_child = Slug(name='getting-started', parent=self.parent)
        valid_child.clean()

        valid_root = Slug(name='knowledge-base', parent=None)
        valid_root.clean()

        # 'home' is special-cased to '/' and is allowed as a top-level slug
        home_slug = Slug(name='home', parent=None)
        home_slug.clean()


@override_settings(CACHES=LOCMEM, SECURE_SSL_REDIRECT=False)
class WikiViewReservedNameTests(SimpleTestCase):
    """Verifies that wiki views reject reserved names with a clear error message."""

    def setUp(self):
        cache.clear()
        patcher = mock.patch('main.views.base.SuperTemplateView.log_request')
        patcher.start()
        self.addCleanup(patcher.stop)

        self.rf = RequestFactory()
        self.staff = User(email='staff@example.com', is_staff=True, is_active=True)

        self.parent_page = Slug(name='docs', meta_tags='', meta_description='', wiki_body='root')
        self.parent_page.wiki_root = self.parent_page

    def test_wiki_page_create_view_rejects_edit(self):
        """Posting 'edit' to <path>/create/ is rejected with an error message."""
        with mock.patch('main.views.wiki.render') as mock_render:
            mock_render.return_value = HttpResponse("rendered")
            view = WikiPageCreateView()
            view._require_wiki_page = mock.MagicMock(return_value=self.parent_page)

            req = self.rf.post('/docs/create/', {'name': 'edit', 'wiki_body': 'test'})
            req.user = self.staff

            view.post(req, 'docs')
            self.assertTrue(mock_render.called)
            template, context = mock_render.call_args[0][1], mock_render.call_args[0][2]
            self.assertEqual(template, 'wiki/create.html')
            self.assertIn('error', context)
            self.assertIn("'edit' is a reserved name", context['error'])

    def test_wiki_page_create_view_rejects_create(self):
        """Posting 'create' to <path>/create/ is rejected with an error message."""
        with mock.patch('main.views.wiki.render') as mock_render:
            mock_render.return_value = HttpResponse("rendered")
            view = WikiPageCreateView()
            view._require_wiki_page = mock.MagicMock(return_value=self.parent_page)

            req = self.rf.post('/docs/create/', {'name': 'create', 'wiki_body': 'test'})
            req.user = self.staff

            view.post(req, 'docs')
            self.assertTrue(mock_render.called)
            template, context = mock_render.call_args[0][1], mock_render.call_args[0][2]
            self.assertEqual(template, 'wiki/create.html')
            self.assertIn('error', context)
            self.assertIn("'create' is a reserved name", context['error'])

    def test_wiki_root_create_view_rejects_login(self):
        """Starting a top-level wiki named 'login' is rejected with an error message."""
        with mock.patch('main.views.wiki.render') as mock_render:
            mock_render.return_value = HttpResponse("rendered")
            view = WikiRootCreateView()
            view._require_base = mock.MagicMock(return_value=None)

            req = self.rf.post('/wiki/create/', {'name': 'login', 'wiki_body': 'test'})
            req.user = self.staff

            view.post(req, '')
            self.assertTrue(mock_render.called)
            template, context = mock_render.call_args[0][1], mock_render.call_args[0][2]
            self.assertEqual(template, 'wiki/create.html')
            self.assertIn('error', context)
            self.assertIn("'login' is a reserved name", context['error'])

    def test_wiki_page_edit_view_rejects_edit(self):
        """Renaming a child wiki page to 'edit' is rejected with an error message."""
        with mock.patch('main.views.wiki.render') as mock_render:
            mock_render.return_value = HttpResponse("rendered")
            view = WikiPageEditView()
            child = Slug(name='section', parent=self.parent_page, wiki_root=self.parent_page)
            child.parent_id = '00000000-0000-0000-0000-000000000002'
            view._require_wiki_page = mock.MagicMock(return_value=child)

            req = self.rf.post('/docs/section/edit/', {'name': 'edit', 'wiki_body': 'new content'})
            req.user = self.staff

            view.post(req, 'docs/section')
            self.assertTrue(mock_render.called)
            template, context = mock_render.call_args[0][1], mock_render.call_args[0][2]
            self.assertEqual(template, 'wiki/edit.html')
            self.assertIn('error', context)
            self.assertIn("'edit' is a reserved name", context['error'])
            self.assertEqual(context.get('initial_name'), 'edit')
