# Pengin-Pi-3 — Pengin Open Source
# main/tests/test_slug_uniqueness.py
#
# Behavior tests ensuring duplicate sibling Slug/Wiki names under the same
# parent are rejected before they trigger Slug.MultipleObjectsReturned.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim <chafic@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from unittest import mock

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from main.forms.slug import SlugChildMetaForm, SlugForm
from main.models import Slug, SlugHistory, User

LOCMEM = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}


@override_settings(CACHES=LOCMEM, SECURE_SSL_REDIRECT=False)
class SiblingSlugUniquenessTests(TestCase):
    """Verify wiki views, static SlugForm, and dynamic Slug views block sibling collisions."""

    def setUp(self) -> None:
        cache.clear()
        patcher = mock.patch('main.views.base.SuperTemplateView.log_request')
        patcher.start()
        self.addCleanup(patcher.stop)

        self.staff = User.objects.create_user(email='staff@example.com', password='pw', is_staff=True)
        self.wiki_root = Slug(
            name='docs',
            meta_tags='',
            meta_description='',
            wiki_body='# Docs\n',
            author=self.staff,
        )
        self.wiki_root.wiki_root = self.wiki_root
        self.wiki_root.save()

        self.install_page = Slug.objects.create(
            name='installation',
            parent=self.wiki_root,
            wiki_root=self.wiki_root,
            meta_tags='',
            meta_description='',
            wiki_body='# Install\n',
            author=self.staff,
        )
        self.quickstart_page = Slug.objects.create(
            name='quickstart',
            parent=self.wiki_root,
            wiki_root=self.wiki_root,
            meta_tags='',
            meta_description='',
            wiki_body='# Quickstart\n',
            author=self.staff,
        )

    def test_top_level_wiki_root_rejects_duplicate_name(self) -> None:
        """Starting a top-level wiki with an existing top-level Slug name is rejected."""
        self.client.force_login(self.staff)
        before = Slug.objects.count()
        response = self.client.post('/wiki/create/', {'name': 'Docs', 'wiki_body': 'duplicate'})
        self.assertEqual(response.status_code, 200)
        self.assertIn("already exists at this location", response.content.decode('utf-8'))
        self.assertEqual(Slug.objects.count(), before)
        self.assertEqual(self.client.get('/docs/').status_code, 200)

    def test_child_wiki_root_rejects_duplicate_sibling_name(self) -> None:
        """Starting a sub-wiki under an existing parent cannot shadow an existing sibling page."""
        hub = Slug.objects.create(name='handbook', meta_tags='', meta_description='')
        Slug.objects.create(name='guide', parent=hub, meta_tags='', meta_description='')
        self.client.force_login(self.staff)
        before = Slug.objects.count()

        response = self.client.post('/handbook/wiki/create/', {'name': 'Guide', 'wiki_body': 'dup'})
        self.assertEqual(response.status_code, 200)
        self.assertIn("already exists at this location", response.content.decode('utf-8'))
        self.assertEqual(Slug.objects.count(), before)

    def test_wiki_page_create_rejects_duplicate_but_allows_same_name_under_other_parent(self) -> None:
        """Duplicate child wiki names under one parent fail cleanly; other parents stay allowed."""
        other_root = Slug(name='handbook', meta_tags='', meta_description='', wiki_body='# Handbook\n')
        other_root.wiki_root = other_root
        other_root.save()

        self.client.force_login(self.staff)
        before = Slug.objects.count()
        dup = self.client.post('/docs/create/', {'name': 'Installation', 'wiki_body': 'duplicate'})
        self.assertEqual(dup.status_code, 200)
        self.assertIn("already exists at this location", dup.content.decode('utf-8'))

        punct_dup = self.client.post('/docs/create/', {'name': 'Installation!', 'wiki_body': 'dup'})
        self.assertEqual(punct_dup.status_code, 200)
        self.assertIn("already exists at this location", punct_dup.content.decode('utf-8'))
        self.assertEqual(Slug.objects.count(), before)

        ok = self.client.post('/handbook/create/', {'name': 'Installation', 'wiki_body': 'handbook install'})
        self.assertEqual(ok.status_code, 302)
        self.assertEqual(ok['Location'], '/handbook/installation/')
        self.assertEqual(self.client.get('/docs/installation/').status_code, 200)
        self.assertEqual(self.client.get('/handbook/installation/').status_code, 200)

    def test_wiki_page_edit_allows_same_name_and_rejects_sibling_collision(self) -> None:
        """Editing body without renaming works; renaming onto a sibling fails before save_history."""
        self.client.force_login(self.staff)

        same_name = self.client.post(
            '/docs/quickstart/edit/',
            {'name': 'Quickstart', 'wiki_body': '# Quickstart updated\n'},
        )
        self.assertEqual(same_name.status_code, 302)
        self.quickstart_page.refresh_from_db()
        self.assertEqual(self.quickstart_page.wiki_body, '# Quickstart updated\n')

        history_before = SlugHistory.objects.filter(object=self.quickstart_page).count()
        collision = self.client.post(
            '/docs/quickstart/edit/',
            {'name': 'Installation', 'wiki_body': 'should not save'},
        )
        self.assertEqual(collision.status_code, 200)
        self.assertIn("already exists at this location", collision.content.decode('utf-8'))
        self.quickstart_page.refresh_from_db()
        self.assertEqual(self.quickstart_page.name, 'quickstart')
        self.assertEqual(SlugHistory.objects.filter(object=self.quickstart_page).count(), history_before)
        self.assertEqual(self.client.get('/docs/installation/').status_code, 200)

    def test_validate_unique_and_slug_form_reject_case_insensitive_siblings(self) -> None:
        """Slug.validate_unique() and SlugForm reject top-level, child, and reparent collisions."""
        top_dup = SlugForm(data={
            'parent': '',
            'name': 'DOCS',
            'meta_tags': 'a',
            'meta_description': 'b',
        })
        self.assertFalse(top_dup.is_valid())
        self.assertIn('name', top_dup.errors)

        child_dup = SlugForm(data={
            'parent': str(self.wiki_root.pk),
            'name': 'Installation',
            'meta_tags': 'a',
            'meta_description': 'b',
        })
        self.assertFalse(child_dup.is_valid())
        self.assertIn('name', child_dup.errors)

        # Reparenting an existing slug into a parent that already has that name must fail.
        other_parent = Slug.objects.create(name='notes', meta_tags='', meta_description='')
        moveable = Slug.objects.create(
            name='installation', parent=other_parent, meta_tags='', meta_description=''
        )
        reparent_dup = SlugForm(
            data={
                'parent': str(self.wiki_root.pk),
                'name': 'installation',
                'meta_tags': 'a',
                'meta_description': 'b',
            },
            instance=moveable,
        )
        self.assertFalse(reparent_dup.is_valid())
        self.assertIn('name', reparent_dup.errors)

        # Updating the same Slug without changing its name to a sibling remains valid.
        self.install_page.validate_unique()
        same_slug_form = SlugForm(
            data={
                'parent': str(self.wiki_root.pk),
                'name': 'installation',
                'meta_tags': 'a',
                'meta_description': 'b',
            },
            instance=self.install_page,
        )
        self.assertTrue(same_slug_form.is_valid())
        with self.assertRaises(ValidationError):
            Slug(name='installation', parent=self.wiki_root, meta_tags='a', meta_description='b').validate_unique()

    @mock.patch('main.views.slug_dynamic.save_dynamic_data')
    @mock.patch('main.views.slug_dynamic.get_dynamic_data', return_value={'summary': 'hello'})
    def test_dynamic_slug_views_reject_duplicate_child_names(self, _mock_get, _mock_save) -> None:
        """SlugDynamicCreateView and SlugDynamicEditView reject colliding dynamic child names."""
        parent = Slug.objects.create(
            name='items',
            meta_tags='',
            meta_description='',
            is_dynamic=True,
            parent=self.wiki_root,
            json={'type': 'object', 'properties': {'summary': {'type': 'string'}}},
        )
        item_a = Slug.objects.create(name='alpha', parent=parent, meta_tags='', meta_description='')
        item_b = Slug.objects.create(name='beta', parent=parent, meta_tags='', meta_description='')
        self.client.force_login(self.staff)

        before = Slug.objects.count()
        create_dup = self.client.post(
            f'/slug_parent/{parent.pk}/create/',
            {'name': 'Alpha', 'summary': 'dup'},
        )
        self.assertEqual(create_dup.status_code, 200)
        self.assertEqual(Slug.objects.count(), before)

        edit_dup = self.client.post(
            f'/slug_parent/{parent.pk}/{item_b.pk}/edit/',
            {'name': 'Alpha', 'summary': 'dup'},
        )
        self.assertEqual(edit_dup.status_code, 200)
        item_b.refresh_from_db()
        self.assertEqual(item_b.name, 'beta')

        edit_same = self.client.post(
            f'/slug_parent/{parent.pk}/{item_a.pk}/edit/',
            {'name': 'alpha', 'summary': 'ok'},
        )
        self.assertEqual(edit_same.status_code, 302)
        self.assertTrue(SlugChildMetaForm(data={'name': 'alpha'}, instance=item_a).is_valid())
