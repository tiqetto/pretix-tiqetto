"""Test providers module."""

import json
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from django import forms
from django.core.exceptions import ValidationError

from pretix_tiqetto.base.payments.constants import VENEZUELA_BANKS
from pretix_tiqetto.base.payments.ve_bank.models import PaymentEvidence
from pretix_tiqetto.base.payments.ve_bank.providers import VEBankPaymentProvider

MODULE_PATH = "pretix_tiqetto.base.payments.ve_bank.providers"


class Settings:
    """Provide provider settings values for unit tests."""

    def __init__(self, values=None):
        self.values = values or {}

    def get(self, name, default=None):
        return self.values.get(name, default)

    def get_prefix(self):
        return "payment_tiqetto_mobile_ve_manual_"


class TestVEBankPaymentProvider(TestCase):
    """Test VEBankPaymentProvider payment provider."""

    def setUp(self):
        """Set up test fixtures."""
        self.settings = Settings()
        self.event = SimpleNamespace(currency="VES", settings=self.settings)
        self.provider = self.make_provider()

    def make_provider(self, currency="VES", settings=None):
        """Build a provider with explicit event and settings attributes."""
        event = SimpleNamespace(currency=currency, settings=settings or Settings())
        provider = VEBankPaymentProvider()
        provider.event = event
        provider.settings = event.settings
        provider.is_enabled = True
        return provider

    def test_provider_only_allows_supported_currencies(self):
        """Accept VES and USD and reject other currencies."""
        self.assertTrue(self.make_provider("VES").is_configured())
        self.assertTrue(self.make_provider("USD").is_configured())
        self.assertFalse(self.make_provider("EUR").is_configured())

    def test_settings_form_exposes_three_banks_and_contact_fields(self):
        """Expose a required first bank, two optional banks, and instructions."""
        fields = self.provider.settings_form_fields

        self.assertTrue(fields["bank_1"].required)
        self.assertFalse(fields["bank_2"].required)
        self.assertFalse(fields["bank_3"].required)
        self.assertEqual(
            fields["bank_1"].choices[1:],
            [(code, f"{code} - {name}") for code, name in VENEZUELA_BANKS],
        )
        self.assertIn("additional_info", fields)

    def test_settings_clean_requires_contact_details_and_a_bank(self):
        """Require at least one configured bank with phone or account details."""
        with self.assertRaises(ValidationError):
            self.provider.settings_form_clean({})

        with self.assertRaises(ValidationError):
            self.provider.settings_form_clean(
                {"payment_tiqetto_mobile_ve_manual_bank_1": "0102"}
            )

        valid = {
            "payment_tiqetto_mobile_ve_manual_bank_1": "0102",
            "payment_tiqetto_mobile_ve_manual_phone_number_1": "04121234567",
        }
        self.assertIs(self.provider.settings_form_clean(valid), valid)

    def test_get_configured_banks_skips_unknown_codes(self):
        """Return known configured banks with their recipient information."""
        provider = self.make_provider(
            settings=Settings(
                {
                    "bank_1": "0102",
                    "phone_number_1": "04121234567",
                    "bank_2": "9999",
                    "account_number_2": "123",
                }
            )
        )

        self.assertEqual(
            provider.get_configured_banks(),
            [
                {
                    "code": "0102",
                    "name": "Banco de Venezuela",
                    "phone_number": "04121234567",
                    "account_number": "",
                }
            ],
        )

    @patch.object(
        PaymentEvidence.objects, "get", side_effect=PaymentEvidence.DoesNotExist
    )
    def test_get_payment_evidence_returns_empty_when_record_is_missing(self, get_mock):
        """Return an empty mapping when no evidence record exists."""
        self.assertEqual(self.provider.get_payment_evidence(SimpleNamespace(pk=1)), {})
        get_mock.assert_called_once_with(payment=SimpleNamespace(pk=1))

    def test_payment_form_uses_configured_receiving_banks(self):
        """Use the shared bank codes and only configured receiving banks."""
        provider = self.make_provider(
            settings=Settings({"bank_1": "0102", "phone_number_1": "04121234567"})
        )
        provider.payment_form_class = forms.Form
        request = Mock(method="GET", POST={}, resolver_match=None)

        form = provider.payment_form(request)

        self.assertEqual(
            form.fields["sending_bank"].choices[1:],
            [(code, f"{code} - {name}") for code, name in VENEZUELA_BANKS],
        )
        self.assertEqual(
            form.fields["receiving_bank"].choices,
            [("", "Select a bank"), ("0102", "0102 - Banco de Venezuela")],
        )

    @patch.object(PaymentEvidence.objects, "update_or_create")
    def test_save_evidence_upserts_and_preserves_other_metadata(self, upsert_mock):
        """Upsert evidence and preserve unrelated order metadata."""
        evidence = Mock()
        evidence.as_order_metadata.return_value = {"reference": "001234"}
        upsert_mock.return_value = (evidence, True)
        order = SimpleNamespace(
            meta_info_data={"other": {"keep": True}},
            save=Mock(),
            log_action=Mock(),
        )
        payment = SimpleNamespace(pk=8, local_id=2)

        self.provider.save_payment_evidence(order, payment, {"reference": "001234"})

        upsert_mock.assert_called_once_with(
            payment=payment,
            defaults={"reference": "001234"},
        )
        self.assertEqual(
            json.loads(order.meta_info),
            {
                "other": {"keep": True},
                "tiqetto_mobile_ve_manual": {
                    "payments": {"8": {"reference": "001234"}}
                },
            },
        )
        order.save.assert_called_once_with(update_fields=["meta_info"])
        self.assertNotIn("meta_info_data", order.__dict__)
        order.log_action.assert_called_once_with(
            "pretix_tiqetto.payment.ve_bank.evidence.submitted",
            data={"local_id": 2, "reference": "001234"},
        )

    @patch.object(PaymentEvidence.objects, "update_or_create")
    def test_updating_evidence_notifies_again(self, upsert_mock):
        """Notify staff when customers replace previously submitted evidence."""
        evidence = Mock()
        evidence.as_order_metadata.return_value = {"reference": "009876"}
        upsert_mock.return_value = (evidence, False)
        order = SimpleNamespace(meta_info_data={}, save=Mock(), log_action=Mock())
        payment = SimpleNamespace(pk=8, local_id=2)

        self.provider.save_payment_evidence(order, payment, {"reference": "009876"})

        order.log_action.assert_called_once_with(
            "pretix_tiqetto.payment.ve_bank.evidence.submitted",
            data={"local_id": 2, "reference": "009876"},
        )

    @patch.object(PaymentEvidence.objects, "update_or_create")
    def test_failed_evidence_save_does_not_notify(self, upsert_mock):
        """Do not announce evidence that could not be saved."""
        upsert_mock.side_effect = ValidationError("Invalid evidence")
        order = SimpleNamespace(log_action=Mock())

        with self.assertRaises(ValidationError):
            self.provider.save_payment_evidence(order, Mock(), {})

        order.log_action.assert_not_called()
