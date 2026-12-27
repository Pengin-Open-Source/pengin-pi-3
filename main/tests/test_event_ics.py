# Pengin-Pi-3 - Pengin Open Source
# main/tests/test_event_ics.py
#
# Tests for Event.to_ics() recurrence (RRULE) export.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Chafic Al Hakim
#
# SPDX-License-Identifier: GPL-3.0-or-later
from datetime import date, datetime, timezone

from django.contrib.auth import get_user_model
from django.test import TestCase

from main.models import Event


class EventToIcsTests(TestCase):
    """Verify Event.to_ics() exports RRULE only for recurring events."""

    def setUp(self) -> None:
        """Create a user to own test events."""
        User = get_user_model()
        self.user = User.objects.create_user(
            email="ics-organizer@example.com",
            password="test-password-123",
            validated=True,
        )
        self.start = datetime(2026, 10, 5, 15, 0, tzinfo=timezone.utc)
        self.end = datetime(2026, 10, 5, 16, 0, tzinfo=timezone.utc)

    def test_recurring_event_with_until_exports_rrule(self) -> None:
        """Weekly recurring event with recur_until includes RRULE with UTC UNTIL."""
        event = Event.objects.create(
            title="Weekly Standup",
            start_datetime=self.start,
            end_datetime=self.end,
            author=self.user,
            organizer=self.user,
            is_recurring=True,
            recur_until=date(2026, 12, 28),
        )

        ics = event.to_ics()
        self.assertIn("RRULE:FREQ=WEEKLY;UNTIL=20261228T235959Z\r\n", ics)

    def test_recurring_event_without_until_exports_open_rrule(self) -> None:
        """Weekly recurring event without recur_until includes RRULE:FREQ=WEEKLY."""
        event = Event.objects.create(
            title="Open Weekly Sync",
            start_datetime=self.start,
            end_datetime=self.end,
            author=self.user,
            organizer=self.user,
            is_recurring=True,
            recur_until=None,
        )

        ics = event.to_ics()
        self.assertIn("RRULE:FREQ=WEEKLY\r\n", ics)
        self.assertNotIn("UNTIL=", ics)

    def test_one_off_event_omits_rrule(self) -> None:
        """Non-recurring event does not include an RRULE line."""
        event = Event.objects.create(
            title="One-Off Workshop",
            start_datetime=self.start,
            end_datetime=self.end,
            author=self.user,
            organizer=self.user,
            is_recurring=False,
        )

        ics = event.to_ics()
        self.assertNotIn("RRULE:", ics)
