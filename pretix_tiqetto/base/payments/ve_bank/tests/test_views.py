"""Test views module."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest import TestCase

from pretix_tiqetto.base.payments.ve_bank.views import UpsertPaymentEvidence
from pretix_tiqetto.pretix import order_model as Order


class TestUpsertPaymentEvidence(TestCase):
    """Test UpsertPaymentEvidence view."""

    def setUp(self):
        """Set up test fixtures."""
        self.view = UpsertPaymentEvidence()
        self.order = SimpleNamespace(
            status=Order.STATUS_PENDING,
            _can_be_paid=lambda: True,
            payment_term_last=None,
        )

    def test_order_must_be_pending_payable_and_before_deadline(self):
        """Reject paid, unpayable, and overdue orders."""
        self.assertTrue(self.view.can_pay_order(self.order))
        self.order.status = "paid"
        self.assertFalse(self.view.can_pay_order(self.order))
        self.order.status = Order.STATUS_PENDING
        self.order._can_be_paid = lambda: False
        self.assertFalse(self.view.can_pay_order(self.order))
        self.order._can_be_paid = lambda: True
        self.order.payment_term_last = datetime.now(UTC) - timedelta(minutes=1)
        self.assertFalse(self.view.can_pay_order(self.order))

    def test_form_errors_are_flattened(self):
        """Join field errors into a single user-facing message."""
        form = SimpleNamespace(
            errors={"reference": ["Invalid reference"], "sending_bank": ["Required"]}
        )

        self.assertEqual(self.view.get_form_errors(form), "Invalid reference; Required")
