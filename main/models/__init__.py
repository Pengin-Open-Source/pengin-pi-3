# Pengin-Pi-3 — Pengin Open Source
# main/models/__init__.py
#
# Collects main's models so they can be imported from main.models.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from .users import User, UserHistory
from .site import Site, SiteHistory
from .slug import Slug, SlugHistory
from .mixins import HistoryMixin, AbstractHistory
from .seo import RobotsRule
from .sequence_counter import SequenceCounter
from .event import (
    Event, EventHistory, EventParticipant, EventReservation,
    expand_recurring_occurrences, get_local_time_beginning_of_month_in_utc,
)
from .subscription import Subscription, SubscriptionHistory, notify_subscribers
# TeamRole/TeamUserRole are defined in main/auth/models.py (the central RBAC
# framework - see main/auth/__init__.py), but registered here so Django
# picks them up as part of the 'main' app and their migrations land in
# main/migrations/ rather than needing a separate app/migrations dir.
from main.auth.models import TeamRole, TeamRoleHistory, TeamUserRole, TeamUserRoleHistory


__all__ = [
    'User',
    'UserHistory',
    'Site',
    'SiteHistory',
    'Slug',
    'SlugHistory',
    'HistoryMixin',
    'AbstractHistory',
    'RobotsRule',
    'SequenceCounter',
    'Event',
    'EventHistory',
    'EventParticipant',
    'EventReservation',
    'expand_recurring_occurrences',
    'get_local_time_beginning_of_month_in_utc',
    'Subscription',
    'SubscriptionHistory',
    'notify_subscribers',
    'TeamRole',
    'TeamRoleHistory',
    'TeamUserRole',
    'TeamUserRoleHistory',
]