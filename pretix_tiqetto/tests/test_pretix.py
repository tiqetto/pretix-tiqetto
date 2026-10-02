"""Test pretix module."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

MODULE_PATH = "pretix_compat_test"
MODULE_FILE = Path(__file__).parents[1] / "pretix.py"

# Load the production compatibility module separately from the test Pretix shim.
MODULE_SPEC = importlib.util.spec_from_file_location(MODULE_PATH, MODULE_FILE)

if MODULE_SPEC is None or MODULE_SPEC.loader is None:
    raise RuntimeError("Could not load Pretix compatibility module for tests.")

PRETIX_COMPAT = importlib.util.module_from_spec(MODULE_SPEC)

# Register it first so @patch can resolve MODULE_PATH during test execution.
sys.modules[MODULE_PATH] = PRETIX_COMPAT
MODULE_SPEC.loader.exec_module(PRETIX_COMPAT)


@patch(f"{MODULE_PATH}.import_module")
class TestPretix(TestCase):
    """Test every lazy Pretix API getter."""

    def assert_getter(
        self, import_module_mock, getter_name, module_name, attribute, error_message
    ):
        """Check a getter's imported value and handled import failures."""
        component = object()
        import_module_mock.return_value = SimpleNamespace(**{attribute: component})
        getter = getattr(PRETIX_COMPAT, getter_name)

        self.assertIs(getter(), component)
        import_module_mock.assert_called_once_with(module_name)

        for import_error in (ImportError, AttributeError):
            import_module_mock.reset_mock()
            import_module_mock.side_effect = import_error
            with self.assertRaises(RuntimeError) as context:
                getter()
            self.assertTrue(str(context.exception).startswith(error_message))
            import_module_mock.assert_called_once_with(module_name)

        import_module_mock.reset_mock()
        import_module_mock.side_effect = None

    def test_get_plugin_config(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_plugin_config",
            "pretix.base.plugins",
            "PluginConfig",
            "Could not import Pretix's PluginConfig class.",
        )

    def test_get_base_auth_backend(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_base_auth_backend",
            "pretix.base.auth",
            "BaseAuthBackend",
            "Could not import Pretix's BaseAuthBackend class.",
        )

    def test_get_email_address_taken_error(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_email_address_taken_error",
            "pretix.base.models.auth",
            "EmailAddressTakenError",
            "Could not import Pretix's EmailAddressTakenError exception.",
        )

    def test_get_event_model(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_event_model",
            "pretix.base.models.event",
            "Event",
            "Could not import Pretix's Event model.",
        )

    def test_get_celery_app(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_celery_app",
            "pretix.celery_app",
            "app",
            "Could not import Pretix's Celery app.",
        )

    def test_get_process_login(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_process_login",
            "pretix.control.views.auth",
            "process_login",
            "Could not import Pretix's process_login view.",
        )

    def test_get_nav_event_settings(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_nav_event_settings",
            "pretix.control.signals",
            "nav_event_settings",
            "Could not import Pretix's nav_event_settings signal.",
        )

    def test_get_global_html_head(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_global_html_head",
            "pretix.presale.signals",
            "global_html_head",
            "Could not import Pretix's global_html_head signal.",
        )

    def test_get_register_fonts(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_register_fonts",
            "pretix.presale.style",
            "register_fonts",
            "Could not import Pretix's register_fonts signal.",
        )

    def test_get_order_model(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_order_model",
            "pretix.base.models.orders",
            "Order",
            "Could not import Pretix's Order model.",
        )

    def test_get_order_payment_model(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_order_payment_model",
            "pretix.base.models.orders",
            "OrderPayment",
            "Could not import Pretix's OrderPayment model.",
        )

    def test_get_base_payment_provider(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_base_payment_provider",
            "pretix.base.payment",
            "BasePaymentProvider",
            "Could not import Pretix's BasePaymentProvider class.",
        )

    def test_get_payment_exception(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_payment_exception",
            "pretix.base.payment",
            "PaymentException",
            "Could not import Pretix's PaymentException class.",
        )

    def test_get_quota_model(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_quota_model",
            "pretix.base.models",
            "Quota",
            "Could not import Pretix's Quota model.",
        )

    def test_get_change_decimal_field(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_change_decimal_field",
            "pretix.helpers.money",
            "change_decimal_field",
            "Could not import Pretix's change_decimal_field helper.",
        )

    def test_get_order_error(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_order_error",
            "pretix.base.services.orders",
            "OrderError",
            "Could not import Pretix's OrderError exception.",
        )

    def test_get_order_placed(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_order_placed",
            "pretix.base.signals",
            "order_placed",
            "Could not import Pretix's order_placed signal.",
        )

    def test_get_register_payment_providers(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_register_payment_providers",
            "pretix.base.signals",
            "register_payment_providers",
            "Could not import Pretix's register_payment_providers signal.",
        )

    def test_get_event_view_mixin(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_event_view_mixin",
            "pretix.presale.views",
            "EventViewMixin",
            "Could not import Pretix's EventViewMixin class.",
        )

    def test_get_order_detail_mixin(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_order_detail_mixin",
            "pretix.presale.views.order",
            "OrderDetailMixin",
            "Could not import Pretix's OrderDetailMixin class.",
        )

    def test_get_eventreverse(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_eventreverse",
            "pretix.multidomain.urlreverse",
            "eventreverse",
            "Could not import Pretix's eventreverse function.",
        )

    def test_get_eventreverse_absolute(self, import_module_mock):
        self.assert_getter(
            import_module_mock,
            "get_eventreverse_absolute",
            "pretix.multidomain.urlreverse",
            "eventreverse_absolute",
            "Could not import Pretix's eventreverse_absolute function.",
        )

    def test_getattr_dispatches_getter_and_caches_component(self, import_module_mock):
        component = object()
        import_module_mock.return_value = SimpleNamespace(eventreverse=component)
        PRETIX_COMPAT.__dict__.pop("eventreverse_func", None)
        self.addCleanup(PRETIX_COMPAT.__dict__.pop, "eventreverse_func", None)

        self.assertIs(PRETIX_COMPAT.__getattr__("eventreverse_func"), component)
        self.assertIs(PRETIX_COMPAT.eventreverse_func, component)
        import_module_mock.assert_called_once_with("pretix.multidomain.urlreverse")

    def test_getattr_rejects_unknown_component(self, import_module_mock):
        with self.assertRaises(AttributeError):
            PRETIX_COMPAT.__getattr__("unknown_component")

        import_module_mock.assert_not_called()
