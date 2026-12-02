"""Django test settings."""

import sys
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

from django.dispatch import Signal

# Pretix is an optional host application dependency for this plugin. Provide its
# small import surface with unittest mocks so unit tests run without Pretix.
pretix_api: Any = ModuleType("pretix_tiqetto.pretix")
pretix_api.plugin_config = MagicMock
pretix_api.base_auth_backend = MagicMock
pretix_api.base_payment_provider = type(
    "BasePaymentProvider",
    (MagicMock,),
    {"settings_form_fields": property(lambda self: {})},
)
pretix_api.event_view_mixin = type("EventViewMixin", (MagicMock,), {})
pretix_api.order_detail_mixin = type("OrderDetailMixin", (MagicMock,), {})
pretix_api.event_model = MagicMock
pretix_api.order_model = SimpleNamespace(
    STATUS_PENDING="pending",
    STATUS_EXPIRED="expired",
    objects=MagicMock(),
)
pretix_api.order_payment_model = SimpleNamespace(
    PAYMENT_STATE_CREATED="created",
    PAYMENT_STATE_PENDING="pending",
    PAYMENT_STATE_CONFIRMED="confirmed",
    objects=MagicMock(),
)
pretix_api.quota_model = SimpleNamespace(QuotaExceededException=Exception)
pretix_api.payment_exception = Exception
pretix_api.order_error = Exception
pretix_api.email_address_taken_error = Exception
pretix_api.change_decimal_field = MagicMock()
pretix_api.process_login = MagicMock()
pretix_api.eventreverse_func = MagicMock(
    side_effect=lambda event, name, kwargs=None: f"/{name}/"
)
pretix_api.eventreverse_absolute = MagicMock(
    side_effect=lambda event, name, kwargs=None: f"/{name}/"
)
pretix_api.register_payment_providers = Signal()
pretix_api.register_notification_types = Signal()
pretix_api.parametrized_order_notification_type = MagicMock()
pretix_api.order_placed = Signal()
pretix_api.global_html_head = Signal()
pretix_api.register_fonts = Signal()

sys.modules[pretix_api.__name__] = pretix_api

# Django settings.
SECRET_KEY = "pretix-tiqetto"

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "pretix_tiqetto",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
USE_TZ = True
TIME_ZONE = "UTC"
SILENCED_SYSTEM_CHECKS = ["fields.E300", "fields.E307"]

# Plugin settings.
PRETIX_TIQETTO_SSO_CLIENT_ID = ""
PRETIX_TIQETTO_SSO_CLIENT_SECRET = ""
PRETIX_TIQETTO_SSO_AUTH_URL = ""
PRETIX_TIQETTO_SSO_TOKEN_URL = ""
PRETIX_TIQETTO_SSO_USERINFO_URL = ""
