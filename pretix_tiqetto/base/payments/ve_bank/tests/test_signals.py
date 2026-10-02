"""Test signals module."""

from unittest import TestCase

from pretix_tiqetto.base.payments.ve_bank.providers import VEBankPaymentProvider
from pretix_tiqetto.base.payments.ve_bank.signals import (
    register_ve_bank_payment_provider,
)


class TestRegisterVEBankPaymentProvider(TestCase):
    """Test register_ve_bank_payment_provider signal receiver."""

    def test_payment_provider_signal_returns_bank_provider(self):
        """Return the bank provider class to Pretix registration."""
        self.assertIs(
            register_ve_bank_payment_provider(sender=object()), VEBankPaymentProvider
        )
