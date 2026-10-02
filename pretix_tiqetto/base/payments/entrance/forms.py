"""Django forms."""

from decimal import Decimal
from typing import Any

from django import forms
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _

from pretix_tiqetto.base.payments.constants import VENEZUELA_BANK_CHOICES
from pretix_tiqetto.pretix import change_decimal_field


class EntranceEvidenceForm(forms.Form):
    """Form for recording entrance payment evidence."""

    METHOD_CHOICES = (
        ("cash", _("Cash")),
        ("card", _("External card terminal")),
        ("transfer", _("Bank transfer")),
        ("mobile", _("Mobile Payment")),
        ("paypal", _("External PayPal payment")),
        ("binance", _("Binance")),
        ("other", _("Other")),
    )

    method = forms.ChoiceField(
        label=_("Payment method"),
        choices=METHOD_CHOICES,
    )
    amount = forms.DecimalField(
        label=_("Amount received"),
        max_digits=13,
    )
    received_at = forms.DateTimeField(
        label=_("Payment date and time"),
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={"type": "datetime-local"},
        ),
        input_formats=["%Y-%m-%dT%H:%M"],
    )
    reference = forms.CharField(
        label=_("Transaction reference"), max_length=20, required=False
    )
    terminal = forms.CharField(
        label=_("Terminal or acquirer"), max_length=100, required=False
    )
    sending_bank = forms.ChoiceField(
        label=_("Sending bank"),
        choices=[
            ("", _("Select a bank")),
            *VENEZUELA_BANK_CHOICES,
        ],
        required=False,
    )
    receiving_bank = forms.ChoiceField(
        label=_("Receiving bank"),
        choices=[
            ("", _("Select a bank")),
            *VENEZUELA_BANK_CHOICES,
        ],
        required=False,
    )
    payer_email = forms.EmailField(
        label=_("Payer email"),
        required=False,
    )
    method_description = forms.CharField(
        label=_("Payment method description"),
        max_length=100,
        required=False,
    )
    notes = forms.CharField(
        label=_("Payment notes"),
        max_length=2000,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def __init__(self, *args: Any, payment: Any, **kwargs: Any) -> None:
        self.payment = payment
        super().__init__(*args, **kwargs)

        # Use the event currency's precision and native amount widget.
        change_decimal_field(self.fields["amount"], payment.order.event.currency)

    def validate_amount(self, data: dict[str, Any]) -> None:
        """Reject amounts that are nonpositive or exceed the outstanding balance."""
        amount = data.get("amount")

        if amount is not None and (
            amount <= Decimal(0) or amount > self.payment.order.pending_sum
        ):
            self.add_error(
                "amount",
                _("Enter a positive amount no greater than the remaining balance."),
            )

    def validate_received_at(self, data: dict[str, Any]) -> None:
        """Reject payment dates in the future."""
        if data.get("received_at") and data["received_at"] > now():
            self.add_error(
                "received_at", _("The payment date cannot be in the future.")
            )

    def validate_reference(self, data: dict[str, Any], method: str) -> None:
        """Require a transaction reference except for cash payments."""
        if method and method != "cash" and not data.get("reference"):
            self.add_error("reference", _("Enter the transaction reference."))

    def validate_required_fields(self, data: dict[str, Any], method: str) -> None:
        """Require bank or description fields for the selected payment method."""
        required = {
            "transfer": ("sending_bank", "receiving_bank"),
            "mobile": ("sending_bank", "receiving_bank"),
            "other": ("method_description",),
        }

        for field in required.get(method, ()):
            if not data.get(field):
                self.add_error(field, _("This field is required."))

    def validate_mobile_reference(self, data: dict[str, Any], method: str) -> None:
        """Require mobile payment references to contain only ASCII digits."""
        reference = data.get("reference")

        if (
            method == "mobile"
            and reference
            and (not reference.isascii() or not reference.isdigit())
        ):
            self.add_error("reference", _("Enter a numeric payment reference."))

    def clear_irrelevant_fields(self, data: dict[str, Any], method: str) -> None:
        """Clear fields that do not apply to the selected payment method."""
        allowed = {
            "card": {"terminal"},
            "transfer": {"sending_bank", "receiving_bank"},
            "mobile": {"sending_bank", "receiving_bank"},
            "paypal": {"payer_email"},
            "binance": {"payer_email"},
            "other": {"method_description"},
        }.get(method, set())

        for field in (
            "terminal",
            "sending_bank",
            "receiving_bank",
            "payer_email",
            "method_description",
        ):
            if field not in allowed:
                data[field] = ""

    def clean(self) -> dict[str, Any]:
        """Clean and validate the form data."""
        data = super().clean() or {}
        method = str(data.get("method") or "")

        self.validate_amount(data)
        self.validate_received_at(data)
        self.validate_reference(data, method)
        self.validate_required_fields(data, method)
        self.validate_mobile_reference(data, method)
        self.clear_irrelevant_fields(data, method)

        return data

    def evidence(self, operator: Any) -> dict[str, Any]:
        """Return JSON-safe evidence."""
        data = self.cleaned_data.copy()
        data["amount"] = str(data["amount"])
        data["received_at"] = data["received_at"].isoformat()
        data["recorded_by"] = operator.pk
        data["recorded_at"] = now().isoformat()

        return data
