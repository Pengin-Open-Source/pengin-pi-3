# Pengin-Pi-3 — Pengin Open Source
# main/auth/decorators.py
#
# Function-based view auth guards.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from functools import wraps
from django.shortcuts import redirect
from django.conf import settings
from django.http import HttpResponseForbidden


def group_required(group_name):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            # There is no group staff cannot access
            if not request.user.is_authenticated:
                return HttpResponseForbidden("<h1>Login required.</h1>")

            if not request.user.is_staff:
                return HttpResponseForbidden("<h1>You are not an admin.</h1>")

            if not request.user.validated:
                return HttpResponseForbidden("<h1>Admin account not validated.</h1>")

            if request.user.is_authenticated and request.user.validated and (request.user.is_staff or request.user.groups.filter(name=group_name).exists()):
                return view_func(request, *args, **kwargs)
            else:
                return HttpResponseForbidden("<h1> You don't have permission to access this page. </h1>")
        # Marker main.sitemaps._requires_login() checks for - covers both a
        # plain function view decorated directly and a CBV decorated via
        # @method_decorator(group_required(...), name='dispatch'), neither
        # of which LoginRequiredMixin-MRO introspection alone can see.
        wrapped_view.requires_auth = True
        return wrapped_view
    return decorator


def is_admin_provider(view_func):
    """
    Decorator for views that checks if the user is authenticated and is_staff.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        is_admin = request.user.is_authenticated and request.user.validated and request.user.is_staff
        return view_func(request, is_admin=is_admin, *args, **kwargs)
    return _wrapped_view


def is_admin_required(view_func):
    """
    Decorator for views that checks if the user is authenticated and is_staff.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # 1️⃣ Not authenticated → redirect to login
        if not request.user.is_authenticated:
            return redirect(f"{settings.LOGIN_URL}?next={request.path}")

        # 2️⃣ Not admin → 403
        if not request.user.is_staff:
            return HttpResponseForbidden("<h1>You are not an admin.</h1>")

        # 3️⃣ Admin but not validated → 403
        if not getattr(request.user, "validated", False):
            return HttpResponseForbidden("<h1>Admin account not validated.</h1>")

        # 4️⃣ All checks passed, proceed to the view
        if request.user.is_authenticated and request.user.validated and request.user.is_staff:
            return view_func(request, *args, **kwargs)
        else:
            # This is a fallback, but the checks above should handle all cases.
            return HttpResponseForbidden("<h1>You must be a validated admin to access this page.</h1>")
    # Marker main.sitemaps._requires_login() checks for - see group_required
    # above for why this can't just rely on LoginRequiredMixin-MRO checks.
    _wrapped_view.requires_auth = True
    return _wrapped_view


def user_group_provider(view_func):
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        groups = []
        if request.user.is_authenticated and request.user.validated:
            groups = list(request.user.groups.values_list('name', flat=True))
        return view_func(request, groups=groups, *args, **kwargs)
    return wrapped_view
