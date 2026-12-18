# Pengin-Pi-3 — Pengin Open Source
# util/mixins.py
#
# Generic, non-auth view mixins. Auth/permission mixins live in
# main/auth/mixins.py instead - this file is for reusable behavior that has
# nothing to do with who the user is or what they're allowed to do.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import time

from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpRequest
from django_redis import get_redis_connection
from redis import exceptions as redis_exceptions

from util.analytics import get_client_ip

logger = logging.getLogger(__name__)


class RedisLoggingMixin:
    """Log each request to Redis."""
    redis_prefix = "request_log"
    redis_expire = 3600

    def log_request(self, request: HttpRequest) -> None:
        """Log an HTTP request to the Redis database."""
        redis_conn = get_redis_connection("default")
        log_entry = {
            "user_id": getattr(request.user, "id", None),
            "username": getattr(request.user, "email", "Anonymous"),
            "method": request.method,
            "path": request.path,
            "ip": get_client_ip(request),
        }
        key = f"{self.redis_prefix}:{int(time.time() * 1000)}"
        # Use DjangoJSONEncoder to serialize UUIDs, datetime, etc.
        try:
            redis_conn.set(key, json.dumps(log_entry, cls=DjangoJSONEncoder), ex=self.redis_expire)
        except redis_exceptions.RedisError as conn_error:
            logger.warning("Redis unavailable, skipping request log: %s", conn_error)
