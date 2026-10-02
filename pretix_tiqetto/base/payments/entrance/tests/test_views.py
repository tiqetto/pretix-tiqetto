"""Test views module."""

from decimal import Decimal
from inspect import unwrap
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from django.core.exceptions import PermissionDenied

from pretix_tiqetto.base.payments.entrance.providers import EntrancePaymentProvider
from pretix_tiqetto.base.payments.entrance.views import EntrancePaymentEvidence
from pretix_tiqetto.pretix import order_model as Order
from pretix_tiqetto.pretix import order_payment_model as OrderPayment

MODULE_PATH = "pretix_tiqetto.base.payments.entrance.views"


class TestEntrancePaymentEvidence(TestCase):
    """Test EntrancePaymentEvidence view."""

    def setUp(self):
        """Set up test fixtures."""
        self.view = EntrancePaymentEvidence()
        self.order = SimpleNamespace(
            status=Order.STATUS_PENDING,
            _can_be_paid=Mock(return_value=True),
            payments=SimpleNamespace(create=Mock()),
        )

    def test_can_confirm_receipt_uses_provider_and_order_eligibility(self):
        """Check provider acceptance and Pretix order eligibility."""
        payment = object()
        provider = SimpleNamespace(can_accept_receipt=Mock(return_value=True))

        self.assertTrue(self.view.can_confirm_receipt(self.order, payment, provider))
        provider.can_accept_receipt.assert_called_once_with(payment)
        self.assertFalse(
            self.view.can_confirm_receipt(
                SimpleNamespace(status="paid", _can_be_paid=Mock(return_value=True)),
                payment,
                provider,
            )
        )
        self.assertFalse(
            self.view.can_confirm_receipt(
                SimpleNamespace(
                    status=Order.STATUS_PENDING,
                    _can_be_paid=Mock(return_value=False),
                ),
                payment,
                provider,
            )
        )

    def test_remaining_balance_only_applies_to_open_orders(self):
        """Partial payments are available only while orders remain open."""
        self.assertTrue(self.view.has_remaining_balance(self.order, Decimal(2)))
        self.assertTrue(
            self.view.has_remaining_balance(
                SimpleNamespace(status=Order.STATUS_EXPIRED), Decimal(2)
            )
        )
        self.assertFalse(self.view.has_remaining_balance(self.order, Decimal(0)))
        self.assertFalse(
            self.view.has_remaining_balance(SimpleNamespace(status="paid"), Decimal(2))
        )

    def test_save_receipt_evidence_merges_json_and_audits_operator(self):
        """Save the evidence, amount, and audit action using the provided objects."""
        order = SimpleNamespace(log_action=Mock())
        payment = SimpleNamespace(
            info_data={"existing": "value"},
            local_id="A-1",
            save=Mock(),
        )
        operator = SimpleNamespace(pk=7)
        form = SimpleNamespace(
            evidence=Mock(return_value={"method": "cash", "amount": "5"}),
            cleaned_data={"amount": Decimal(5)},
        )

        self.view.save_receipt_evidence(order, payment, form, operator)

        self.assertEqual(
            payment.info_data,
            {
                "existing": "value",
                "entrance": {"method": "cash", "amount": "5"},
            },
        )
        self.assertEqual(payment.amount, Decimal(5))
        payment.save.assert_called_once_with(update_fields=["info", "amount"])
        order.log_action.assert_called_once_with(
            "pretix_tiqetto.payment.evidence.saved",
            user=operator,
            data={"local_id": "A-1", "method": "cash", "amount": "5"},
        )

    @patch.object(EntrancePaymentEvidence, "provider")
    @patch(f"{MODULE_PATH}.messages.success")
    def test_partial_payment_creates_next_attempt(self, success_mock, provider_mock):
        """A remaining balance creates a pending payment attempt."""
        provider_mock.identifier = "entrance"
        request = object()

        self.view.record_payment_result(request, self.order, Decimal(3))

        self.order.payments.create.assert_called_once_with(
            provider="entrance",
            amount=Decimal(3),
            state=OrderPayment.PAYMENT_STATE_PENDING,
            info="{}",
            process_initiated=True,
        )
        success_mock.assert_called_once()

    @patch(f"{MODULE_PATH}.messages.success")
    def test_paid_order_only_gets_success_message(self, success_mock):
        """A fully paid order gets the standard confirmation message."""
        request = object()
        paid_order = SimpleNamespace(status="paid")

        self.view.record_payment_result(request, paid_order, Decimal(0))

        success_mock.assert_called_once_with(request, "Payment confirmed.")

    @patch(f"{MODULE_PATH}.get_entrance_operator", return_value=None)
    def test_post_rejects_missing_staff_operator_before_loading_order(
        self, get_operator_mock
    ):
        """Reject unauthorized receipt submissions before touching the order."""
        request = SimpleNamespace(event=object())

        with self.assertRaises(PermissionDenied):
            unwrap(EntrancePaymentEvidence.post)(
                self.view, request, order="ORDER", payment=1
            )

        get_operator_mock.assert_called_once_with(request, request.event)

    @patch(f"{MODULE_PATH}.get_entrance_operator", return_value=object())
    @patch(f"{MODULE_PATH}.get_object_or_404")
    @patch.object(Order.objects, "select_for_update", return_value=Mock())
    @patch(f"{MODULE_PATH}.eventreverse", return_value="/order/")
    @patch.object(EntrancePaymentProvider, "can_accept_receipt", return_value=False)
    @patch(f"{MODULE_PATH}.messages.error")
    @patch(f"{MODULE_PATH}.redirect", return_value="redirected")
    def test_post_redirects_when_receipt_is_no_longer_eligible(
        self,
        redirect_mock,
        error_mock,
        can_accept_mock,
        eventreverse_mock,
        select_for_update_mock,
        get_object_mock,
        get_operator_mock,
    ):
        """Ineligible attempts report an error and return to the order page."""
        request = SimpleNamespace(event=object(), session={})
        self.order.event = SimpleNamespace()
        self.order.code = "ORDER"
        self.order.secret = "secret"
        self.order.payments = SimpleNamespace(select_for_update=Mock())
        payment = SimpleNamespace()
        get_object_mock.side_effect = [self.order, payment]

        result = unwrap(EntrancePaymentEvidence.post)(
            self.view, request, order="ORDER", payment=1
        )

        self.assertEqual(result, "redirected")
        get_operator_mock.assert_called_once_with(request, request.event)
        self.assertEqual(get_object_mock.call_count, 2)
        eventreverse_mock.assert_called_once()
        can_accept_mock.assert_called_once_with(payment)
        error_mock.assert_called_once()
        redirect_mock.assert_called_once_with("/order/")
