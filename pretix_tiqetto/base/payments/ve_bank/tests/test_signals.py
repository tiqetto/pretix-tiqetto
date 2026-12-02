"""Test signals module."""

from unittest import TestCase
from unittest.mock import patch

from pretix_tiqetto.base.payments.ve_bank.providers import VEBankPaymentProvider
from pretix_tiqetto.base.payments.ve_bank.signals import (
    register_ve_bank_notification_types,
    register_ve_bank_payment_provider,
)
from pretix_tiqetto.pretix import register_notification_types


class TestRegisterVEBankPaymentProvider(TestCase):
    """Test register_ve_bank_payment_provider signal receiver."""

    def test_payment_provider_signal_returns_bank_provider(self):
        """Return the bank provider class to Pretix registration."""
        self.assertIs(
            register_ve_bank_payment_provider(sender=object()), VEBankPaymentProvider
        )

    @patch(
        "pretix_tiqetto.base.payments.ve_bank.signals.ParametrizedOrderNotificationType"
    )
    def test_notification_signal_registers_evidence_action(self, notification_mock):
        """Connect the evidence audit action to Pretix's order notifications."""
        event = object()

        responses = register_notification_types.send(sender=event)

        self.assertIn(
            (register_ve_bank_notification_types, notification_mock.return_value),
            responses,
        )
        notification_mock.assert_called_once_with(
            event,
            "pretix_tiqetto.payment.ve_bank.evidence.submitted",
            "Bank payment evidence submitted",
            "Payment evidence submitted for order {order.code}. Review the payment.",
        )
