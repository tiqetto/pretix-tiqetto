"""Test constants module."""

from unittest import TestCase

from pretix_tiqetto.base.payments.constants import (
    VENEZUELA_BANK_CHOICES,
    VENEZUELA_BANKS,
)


class TestPaymentConstants(TestCase):
    """Test shared payment constants."""

    def test_bank_choices_show_code_and_name_without_changing_values(self):
        """Display codes and names while preserving submitted values."""
        self.assertEqual(
            VENEZUELA_BANK_CHOICES,
            [(code, f"{code} - {name}") for code, name in VENEZUELA_BANKS],
        )
