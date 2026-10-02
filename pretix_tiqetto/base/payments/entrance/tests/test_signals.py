"""Test signals module."""

from unittest import TestCase

from pretix_tiqetto.base.payments.entrance.providers import EntrancePaymentProvider
from pretix_tiqetto.base.payments.entrance.signals import (
    register_entrance_payment_provider,
)


class TestRegisterEntrancePaymentProvider(TestCase):
    """Test register_entrance_payment_provider signal receiver."""

    def test_payment_provider_signal_returns_entrance_provider(self):
        """Register the entrance payment provider class."""
        self.assertIs(
            register_entrance_payment_provider(sender=object()),
            EntrancePaymentProvider,
        )
