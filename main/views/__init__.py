# Pengin-Pi-3 — Pengin Open Source
# main/views/__init__.py
#
# Collects main's views so they can be imported from main.views.
#
# Copyright (C) 2026 Tobu Pengin, L.L.C. and contributors
# Authors:
#   Stuart Anderson <stuart@tobupengin.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
from .auth import (
    LoginView, 
    SignupView, 
    LogoutView, 
    PasswordResetRequestView, 
    PasswordResetView,
    ValidateView,
    ActivateAccountView,
    SendEmailView,
    EditPasswordView
)
from .slug import (
    SlugView,
    SlugCreateView,
    SlugEditView,
    SlugDeleteView
)
from .slug_dynamic import (
    SlugDynamicCreateView,
    SlugDynamicEditView,
)
from .base import SuperTemplateView
from .profile import ProfileView
from .seo import robots_txt
from .staff import (
    StaffUserListView,
    StaffUserCreateView,
    StaffUserSendValidationEmailView,
    StaffUserEditView,
    StaffUserSendResetPasswordView,
    StaffUserDeleteView,
    StaffTeamRolesApiView,
)
from .roles import (
    StaffRoleListView,
    StaffDepartmentCreateView,
    StaffDepartmentEditView,
    StaffDepartmentDeleteView,
    StaffRoleCreateView,
    StaffRoleEditView,
    StaffRoleDeleteView,
)
from .team import MyTeamView, MyTeamRemoveView
from .subscription import SubscribeView, ConfirmSubscriptionView, UnsubscribeView
from util.mixins import RedisLoggingMixin


__all__ = [
    'LoginView',
    'SignupView',
    'LogoutView',
    'PasswordResetRequestView',
    'PasswordResetView',
    'ValidateView',
    'ActivateAccountView',
    'SendEmailView',
    'EditPasswordView',
    'SlugView',
    'SlugCreateView',
    'SlugEditView',
    'SlugDeleteView',
    'SlugDynamicCreateView',
    'SlugDynamicEditView',
    'SuperTemplateView',
    'RedisLoggingMixin',
    'ProfileView',
    'robots_txt',
    'StaffUserListView',
    'StaffUserCreateView',
    'StaffUserSendValidationEmailView',
    'StaffUserEditView',
    'StaffUserSendResetPasswordView',
    'StaffUserDeleteView',
    'StaffTeamRolesApiView',
    'StaffRoleListView',
    'StaffDepartmentCreateView',
    'StaffDepartmentEditView',
    'StaffDepartmentDeleteView',
    'StaffRoleCreateView',
    'StaffRoleEditView',
    'StaffRoleDeleteView',
    'MyTeamView',
    'MyTeamRemoveView',
    'SubscribeView',
    'ConfirmSubscriptionView',
    'UnsubscribeView',
]