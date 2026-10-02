"""Test providers module."""

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from pretix_tiqetto.base.payments.entrance.providers import EntrancePaymentProvider
from pretix_tiqetto.pretix import order_payment_model as OrderPayment

MODULE_PATH = "pretix_tiqetto.base.payments.entrance.providers"


class TestEntrancePaymentProvider(TestCase):
    """Test EntrancePaymentProvider payment provider."""

    def setUp(self):
        """Set up provider and pending payment fixtures."""
        self.event = SimpleNamespace(timezone=ZoneInfo("UTC"))
        self.provider = EntrancePaymentProvider()
        self.provider.event = self.event
        self.provider.is_enabled = True
        self.payment = SimpleNamespace(
            state=OrderPayment.PAYMENT_STATE_PENDING,
            pk=5,
            order=SimpleNamespace(
                require_approval=False,
                pending_sum=10,
                code="ORDER",
                secret="secret",
            ),
        )

    def test_receipt_acceptance_requires_enabled_pending_due_payment(self):
        """Only enabled, approved, pending orders with a due balance can accept."""
        self.assertTrue(self.provider.can_accept_receipt(self.payment))

        self.payment.order.require_approval = True
        self.assertFalse(self.provider.can_accept_receipt(self.payment))
        self.payment.order.require_approval = False
        self.payment.order.pending_sum = 0
        self.assertFalse(self.provider.can_accept_receipt(self.payment))
        self.payment.order.pending_sum = 10
        self.payment.state = OrderPayment.PAYMENT_STATE_CONFIRMED
        self.assertFalse(self.provider.can_accept_receipt(self.payment))
        self.payment.state = OrderPayment.PAYMENT_STATE_PENDING
        self.provider.is_enabled = False
        self.assertFalse(self.provider.can_accept_receipt(self.payment))

    @patch(f"{MODULE_PATH}.render_to_string", return_value="rendered instruction")
    def test_payment_instruction_uses_template(self, render_mock):
        """Render the checkout instruction through its template."""
        request = Mock()
        result = self.provider.payment_form_render(request=request)

        self.assertEqual(result, "rendered instruction")
        render_mock.assert_called_once_with(
            "pretix_tiqetto/base/payments/entrance/instructions.html",
            request=request,
        )

    def test_pending_mail_does_not_include_evidence(self):
        """Pending mail contains no private receipt evidence."""
        result = self.provider.order_pending_mail_render(
            SimpleNamespace(),
            SimpleNamespace(info_data={"entrance": {"reference": "123"}}),
        )

        self.assertIn("confirmed by the event staff", result)
        self.assertNotIn("123", result)

    @patch(f"{MODULE_PATH}.render_to_string", return_value="rendered receipt")
    @patch(f"{MODULE_PATH}.EntranceEvidenceForm", return_value="form")
    def test_pending_form_restores_session_data_and_renders_template(
        self, form_class_mock, render_mock
    ):
        """Restore invalid session input and render the receipt form."""
        request = Mock()
        request.session = {"tiqetto_entrance_form_5": {"amount": "4"}}

        result = self.provider.payment_pending_render(request, self.payment)

        self.assertEqual(result, "rendered receipt")
        self.assertNotIn("tiqetto_entrance_form_5", request.session)
        form_class_mock.assert_called_once_with(
            data={"amount": "4"}, payment=self.payment
        )
        self.assertEqual(
            render_mock.call_args.args[0],
            "pretix_tiqetto/base/payments/entrance/receipt.html",
        )
