"""Test forms module."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest import TestCase

from pretix_tiqetto.base.payments.entrance.forms import EntranceEvidenceForm


class TestEntranceEvidenceForm(TestCase):
    """Test EntranceEvidenceForm form."""

    def setUp(self):
        """Set up test fixtures."""
        self.payment = SimpleNamespace(
            amount=Decimal("100.00"),
            order=SimpleNamespace(
                pending_sum=Decimal("100.00"),
                event=SimpleNamespace(currency="VES"),
            ),
        )
        self.received_at = (datetime.now(UTC) - timedelta(minutes=1)).strftime(
            "%Y-%m-%dT%H:%M"
        )

    def form_data(self, method="cash", **values):
        """Build a valid baseline submission for a receipt method."""
        return {
            "method": method,
            "amount": "25.00",
            "received_at": self.received_at,
            "reference": "12345" if method != "cash" else "",
            **values,
        }

    def test_cash_accepts_no_reference(self):
        """Cash receipts do not require a transaction reference."""
        form = EntranceEvidenceForm(self.form_data(), payment=self.payment)

        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["reference"], "")

    def test_mobile_requires_numeric_reference_and_banks(self):
        """Mobile receipt references must be numeric."""
        form = EntranceEvidenceForm(
            self.form_data(
                "mobile", reference="A123", sending_bank="0102", receiving_bank="0105"
            ),
            payment=self.payment,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("reference", form.errors)

    def test_transfer_requires_banks(self):
        """Transfers require both bank selections."""
        form = EntranceEvidenceForm(self.form_data("transfer"), payment=self.payment)

        self.assertFalse(form.is_valid())
        self.assertIn("sending_bank", form.errors)
        self.assertIn("receiving_bank", form.errors)

    def test_binance_keeps_payer_email(self):
        """Binance evidence retains the payer email field."""
        form = EntranceEvidenceForm(
            self.form_data("binance", payer_email="payer@example.com"),
            payment=self.payment,
        )

        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["payer_email"], "payer@example.com")

    def test_payment_fields_are_cleared_for_other_methods(self):
        """Fields that belong to another method are cleared during cleaning."""
        form = EntranceEvidenceForm(
            self.form_data("card", terminal="POS 1", sending_bank="0102"),
            payment=self.payment,
        )

        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["terminal"], "POS 1")
        self.assertEqual(form.cleaned_data["sending_bank"], "")

    def test_amount_cannot_exceed_remaining_balance(self):
        """Amounts above the outstanding payment balance are invalid."""
        form = EntranceEvidenceForm(
            {**self.form_data(), "amount": "100.01"},
            payment=self.payment,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("amount", form.errors)
