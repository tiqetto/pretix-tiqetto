"""Test models module."""

from datetime import UTC, datetime
from unittest import TestCase

from django.core.exceptions import ValidationError

from pretix_tiqetto.base.payments.ve_bank.models import PaymentEvidence


class TestPaymentEvidence(TestCase):
    """Test PaymentEvidence model."""

    def setUp(self):
        """Set up test fixtures."""
        self.evidence = PaymentEvidence(
            payment_id=3,
            reference="001234",
            sending_bank="0102",
            receiving_bank="0105",
            payment_datetime=datetime(2026, 10, 1, 12, 30, tzinfo=UTC),
            submitted_at=datetime(2026, 10, 1, 12, 35, tzinfo=UTC),
        )

    def test_order_metadata_is_json_safe_and_preserves_leading_zeros(self):
        """Serialize evidence fields without losing leading zeros."""
        self.assertEqual(
            self.evidence.as_order_metadata(),
            {
                "reference": "001234",
                "sending_bank": "0102",
                "receiving_bank": "0105",
                "payment_datetime": "2026-10-01T12:30:00+00:00",
                "submitted_at": "2026-10-01T12:35:00+00:00",
            },
        )

    def test_full_clean_rejects_non_numeric_reference(self):
        """Reject references that fail the model validator."""
        self.evidence.reference = "12A4"

        with self.assertRaises(ValidationError) as context:
            self.evidence.full_clean(exclude=["payment"])

        self.assertIn("reference", context.exception.message_dict)

    def test_full_clean_rejects_bank_outside_choices(self):
        """Reject bank codes outside the shared bank choices."""
        self.evidence.sending_bank = "9999"

        with self.assertRaises(ValidationError) as context:
            self.evidence.full_clean(exclude=["payment"])

        self.assertIn("sending_bank", context.exception.message_dict)
