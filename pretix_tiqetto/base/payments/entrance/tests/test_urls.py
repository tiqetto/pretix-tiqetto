"""Test urls module."""

from unittest import TestCase

from pretix_tiqetto.base.payments.entrance.urls import app_name, urlpatterns


class TestURLPatterns(TestCase):
    """Test URL configuration."""

    def test_evidence_route_is_named_and_order_scoped(self):
        """The evidence endpoint includes order, secret, and payment identifiers."""
        self.assertEqual(app_name, "entrance")
        self.assertEqual(urlpatterns[0].name, "confirm_payment")
        self.assertEqual(
            str(urlpatterns[0].pattern),
            "<str:order>/<str:secret>/<int:payment>/confirm/",
        )
