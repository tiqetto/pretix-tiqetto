"""Pretix compatibility module."""

from importlib import import_module
from typing import Any


def get_plugin_config() -> Any:
    """Import Pretix's PluginConfig base class."""
    try:
        module = import_module("pretix.base.plugins")

        return module.PluginConfig
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's PluginConfig class."
        ) from exception


def get_base_auth_backend() -> Any:
    """Import Pretix's BaseAuthBackend class."""
    try:
        module = import_module("pretix.base.auth")

        return module.BaseAuthBackend
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's BaseAuthBackend class."
        ) from exception


def get_email_address_taken_error() -> Any:
    """Import Pretix's EmailAddressTakenError exception."""
    try:
        module = import_module("pretix.base.models.auth")

        return module.EmailAddressTakenError
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's EmailAddressTakenError exception. "
        ) from exception


def get_event_model() -> Any:
    """Import Pretix's Event model."""
    try:
        module = import_module("pretix.base.models.event")

        return module.Event
    except (ImportError, AttributeError) as exception:
        raise RuntimeError("Could not import Pretix's Event model.") from exception


def get_celery_app() -> Any:
    """Import Pretix's Celery app."""
    try:
        module = import_module("pretix.celery_app")

        return module.app
    except (ImportError, AttributeError) as exception:
        raise RuntimeError("Could not import Pretix's Celery app.") from exception


def get_process_login() -> Any:
    """Import Pretix's process_login view."""
    try:
        module = import_module("pretix.control.views.auth")

        return module.process_login
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's process_login view."
        ) from exception


def get_nav_event_settings() -> Any:
    """Import Pretix's nav_event_settings signal."""
    try:
        module = import_module("pretix.control.signals")

        return module.nav_event_settings
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's nav_event_settings signal."
        ) from exception


def get_global_html_head() -> Any:
    """Import Pretix's global HTML head signal."""
    try:
        module = import_module("pretix.presale.signals")

        return module.global_html_head
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's global_html_head signal. "
        ) from exception


def get_register_fonts() -> Any:
    """Import Pretix's font registration signal."""
    try:
        module = import_module("pretix.presale.style")

        return module.register_fonts
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's register_fonts signal. "
        ) from exception


def get_order_model() -> Any:
    """Import Pretix's Order model."""
    try:
        module = import_module("pretix.base.models.orders")

        return module.Order
    except (ImportError, AttributeError) as exception:
        raise RuntimeError("Could not import Pretix's Order model.") from exception


def get_order_payment_model() -> Any:
    """Import Pretix's OrderPayment model."""
    try:
        module = import_module("pretix.base.models.orders")

        return module.OrderPayment
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's OrderPayment model."
        ) from exception


def get_base_payment_provider() -> Any:
    """Import Pretix's BasePaymentProvider class."""
    try:
        module = import_module("pretix.base.payment")

        return module.BasePaymentProvider
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's BasePaymentProvider class."
        ) from exception


def get_payment_exception() -> Any:
    """Import Pretix's PaymentException class."""
    try:
        module = import_module("pretix.base.payment")

        return module.PaymentException
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's PaymentException class."
        ) from exception


def get_quota_model() -> Any:
    """Import Pretix's quota model."""
    try:
        module = import_module("pretix.base.models")

        return module.Quota
    except (ImportError, AttributeError) as exception:
        raise RuntimeError("Could not import Pretix's Quota model.") from exception


def get_change_decimal_field() -> Any:
    """Import Pretix's currency-aware decimal form-field helper."""
    try:
        module = import_module("pretix.helpers.money")

        return module.change_decimal_field
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's change_decimal_field helper."
        ) from exception


def get_order_error() -> Any:
    """Import Pretix's order service exception."""
    try:
        module = import_module("pretix.base.services.orders")

        return module.OrderError
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's OrderError exception."
        ) from exception


def get_order_placed() -> Any:
    """Import Pretix's order_placed signal."""
    try:
        module = import_module("pretix.base.signals")

        return module.order_placed
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's order_placed signal."
        ) from exception


def get_register_payment_providers() -> Any:
    """Import Pretix's register_payment_providers signal."""
    try:
        module = import_module("pretix.base.signals")

        return module.register_payment_providers
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's register_payment_providers signal."
        ) from exception


def get_register_notification_types() -> Any:
    """Import Pretix's register_notification_types signal."""
    try:
        module = import_module("pretix.base.signals")

        return module.register_notification_types
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's register_notification_types signal."
        ) from exception


def get_parametrized_order_notification_type() -> Any:
    """Import Pretix's order notification type."""
    try:
        module = import_module("pretix.base.notifications")

        return module.ParametrizedOrderNotificationType
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's ParametrizedOrderNotificationType class."
        ) from exception


def get_event_view_mixin() -> Any:
    """Import Pretix's EventViewMixin class."""
    try:
        module = import_module("pretix.presale.views")

        return module.EventViewMixin
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's EventViewMixin class."
        ) from exception


def get_order_detail_mixin() -> Any:
    """Import Pretix's OrderDetailMixin class."""
    try:
        module = import_module("pretix.presale.views.order")

        return module.OrderDetailMixin
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's OrderDetailMixin class."
        ) from exception


def get_eventreverse() -> Any:
    """Import Pretix's eventreverse function."""
    try:
        module = import_module("pretix.multidomain.urlreverse")

        return module.eventreverse
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's eventreverse function."
        ) from exception


def get_eventreverse_absolute() -> Any:
    """Import Pretix's absolute multidomain event URL helper."""
    try:
        module = import_module("pretix.multidomain.urlreverse")

        return module.eventreverse_absolute
    except (ImportError, AttributeError) as exception:
        raise RuntimeError(
            "Could not import Pretix's eventreverse_absolute function."
        ) from exception


_COMPONENT_GETTERS = {
    "plugin_config": "get_plugin_config",
    "base_auth_backend": "get_base_auth_backend",
    "email_address_taken_error": "get_email_address_taken_error",
    "event_model": "get_event_model",
    "celery_app": "get_celery_app",
    "process_login": "get_process_login",
    "nav_event_settings": "get_nav_event_settings",
    "global_html_head": "get_global_html_head",
    "register_fonts": "get_register_fonts",
    "order_model": "get_order_model",
    "order_payment_model": "get_order_payment_model",
    "base_payment_provider": "get_base_payment_provider",
    "payment_exception": "get_payment_exception",
    "quota_model": "get_quota_model",
    "change_decimal_field": "get_change_decimal_field",
    "order_error": "get_order_error",
    "order_placed": "get_order_placed",
    "register_payment_providers": "get_register_payment_providers",
    "register_notification_types": "get_register_notification_types",
    "parametrized_order_notification_type": "get_parametrized_order_notification_type",
    "event_view_mixin": "get_event_view_mixin",
    "order_detail_mixin": "get_order_detail_mixin",
    "eventreverse_func": "get_eventreverse",
    "eventreverse_absolute": "get_eventreverse_absolute",
}


def __getattr__(name: str) -> Any:
    """Load a Pretix API only when a plugin feature first needs it."""
    getter_name = _COMPONENT_GETTERS.get(name)

    if getter_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    component = globals()[getter_name]()
    globals()[name] = component

    return component
