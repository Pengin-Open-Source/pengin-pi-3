# Pengin-Pi-3 — Pengin Open Source
# main/tests/test_redis_errors.py
#
# A page renders regardless of Redis outage. Run: python manage.py test main.tests.test_redis_errors
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Huda Khan <hudak@umich.edu>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from unittest import mock

from redis import exceptions as redis_exceptions
from django.test import TestCase, override_settings
from main.models import Slug


@override_settings(SECURE_SSL_REDIRECT=False)
class RedisUnavailableTests(TestCase):

    def setUp(self):
        # A page to request
        self.page = Slug.objects.create(name='target-page', meta_tags='', meta_description='')

    @mock.patch('util.mixins.get_redis_connection')
    def test_connection_error(self, mock_get_redis):
        mock_get_redis.return_value.set.side_effect = redis_exceptions.ConnectionError("redis unavailable")

        with self.assertLogs('util.mixins', level='WARNING') as logs:
            response = self.client.get('/target-page/')

            self.assertEqual(response.status_code, 200)

            self.assertIn("Redis unavailable, skipping request log:", logs.output[0])

    @mock.patch('util.mixins.get_redis_connection')
    def test_timeout_error(self, mock_get_redis):
        mock_get_redis.return_value.set.side_effect = redis_exceptions.TimeoutError("redis unavailable")

        with self.assertLogs('util.mixins', level='WARNING') as logs:
            response = self.client.get('/target-page/')

            self.assertEqual(response.status_code, 200)

            self.assertIn("Redis unavailable, skipping request log:", logs.output[0])
