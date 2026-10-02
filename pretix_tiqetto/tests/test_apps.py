"""Test apps module."""

from unittest import TestCase

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.base.payments.entrance.providers import EntrancePaymentProvider
from pretix_tiqetto.base.payments.ve_bank.providers import VEBankPaymentProvider
from pretix_tiqetto.pretix import register_payment_providers


class TestPluginApp(TestCase):
    """Test PluginApp class."""

    def test_plugin_path_helpers(self):
        """Build plugin dispatch, URL, and template names."""
        self.assertEqual(PluginApp.dispatch_uid("feature"), "pretix_tiqetto_feature")
        self.assertEqual(
            PluginApp.plugin_url("control:auth:callback"),
            "plugins:pretix_tiqetto:control:auth:callback",
        )
        self.assertEqual(
            PluginApp.template_path("base/example.html"),
            "pretix_tiqetto/base/example.html",
        )

    def test_ready_imports_payment_provider_registration_signals(self):
        """Load provider signal modules and register both payment providers."""
        PluginApp().ready()

        providers = [
            result for _, result in register_payment_providers.send(sender=object())
        ]

        self.assertIn(EntrancePaymentProvider, providers)
        self.assertIn(VEBankPaymentProvider, providers)
