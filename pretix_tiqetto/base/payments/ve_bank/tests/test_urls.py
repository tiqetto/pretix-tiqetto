"""Test urls module."""

from unittest import TestCase

from pretix_tiqetto.base.payments.ve_bank.urls import app_name, urlpatterns


class TestURLPatterns(TestCase):
    """Test URL configuration."""

    def test_evidence_route_uses_ve_bank_namespace(self):
        """Register the evidence route under the ve_bank namespace."""
        self.assertEqual(app_name, "ve_bank")
        self.assertEqual(urlpatterns[0].name, "upsert_payment_evidence")
        self.assertEqual(
            str(urlpatterns[0].pattern),
            "<str:order>/<str:secret>/<int:payment>/evidence/",
        )
