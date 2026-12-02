"""Pretix payment providers."""

import json
from decimal import Decimal
from typing import Any, cast

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.utils.timezone import now, override
from django.utils.translation import gettext_lazy as _

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.base.payments.constants import (
    VENEZUELA_BANK_CHOICES,
    VENEZUELA_BANKS,
)
from pretix_tiqetto.base.payments.ve_bank.models import PaymentEvidence
from pretix_tiqetto.pretix import base_payment_provider as BasePaymentProvider
from pretix_tiqetto.pretix import eventreverse_func as eventreverse
from pretix_tiqetto.pretix import order_model as Order
from pretix_tiqetto.pretix import order_payment_model as OrderPayment
from pretix_tiqetto.pretix import payment_exception as PaymentException

VENEZUELA_BANK_NAMES = dict(VENEZUELA_BANKS)
EVIDENCE_SUBMITTED_ACTION = "pretix_tiqetto.payment.ve_bank.evidence.submitted"


class VEBankPaymentProvider(BasePaymentProvider):
    """Payment provider for Venezuelan bank transfers and mobile payments.

    It handles mobile payments and bank transfers that use Venezuelan banks.

    """

    verbose_name = _("Mobile Payment / Bank Transfer")

    # The unique identifier for this payment provider.
    identifier = "tiqetto_mobile_ve_manual"

    # Make sure execute_payment does not require user interaction.
    execute_payment_needs_user = False

    # This provider only supports single-use payments.
    multi_use_supported = False

    # Hide the customer action for abandoning an attempt awaiting manual review.
    abort_pending_allowed = False

    # Event currencies accepted by this provider.
    supported_currencies = frozenset({"VES", "USD"})

    evidence_model = PaymentEvidence

    @property
    def test_mode_message(self) -> str:
        """Return the test mode message."""
        return str(
            _(
                "No money is transferred by this provider. "
                "Test orders must also be confirmed manually."
            )
        )

    @property
    def settings_form_fields(self) -> dict[str, Any]:
        """Add settings form fields."""
        fields = super().settings_form_fields

        for bank_number in range(1, 4):
            fields[f"bank_{bank_number}"] = forms.ChoiceField(
                label=_("Bank %(number)s") % {"number": bank_number},
                choices=[("", _("Select a bank")), *VENEZUELA_BANK_CHOICES],
                required=bank_number == 1,
            )
            fields[f"phone_number_{bank_number}"] = forms.CharField(
                label=_("Phone Number"),
                required=False,
            )
            fields[f"account_number_{bank_number}"] = forms.CharField(
                label=_("Account No."),
                required=False,
            )

        fields["additional_info"] = forms.CharField(
            label=_("Additional Information"),
            required=False,
            widget=forms.Textarea,
            help_text=_("Any additional information regarding the payment."),
        )

        return fields

    def settings_form_clean(self, cleaned_data: dict[str, Any]) -> dict[str, Any]:
        """Require a bank and at least one contact/account detail per entry."""
        errors: list[Any] = []
        settings_prefix = self.settings.get_prefix()
        configured_banks = 0

        for bank_number in range(1, 4):
            bank = cleaned_data.get(f"{settings_prefix}bank_{bank_number}")
            phone_number = cleaned_data.get(
                f"{settings_prefix}phone_number_{bank_number}"
            )
            account_number = cleaned_data.get(
                f"{settings_prefix}account_number_{bank_number}"
            )

            if bank:
                configured_banks += 1
                if not phone_number and not account_number:
                    errors.append(
                        _("Bank %(number)s must have a phone number or account number.")
                        % {"number": bank_number}
                    )
            elif phone_number or account_number:
                errors.append(
                    _("Bank details in row %(number)s must include a bank.")
                    % {"number": bank_number}
                )

        if not configured_banks:
            errors.append(_("Configure at least one bank."))

        if errors:
            raise ValidationError(errors)

        return cleaned_data

    def get_configured_banks(self) -> list[dict[str, str]]:
        """Return valid configured bank details in organizer-defined order."""
        banks = []

        for bank_number in range(1, 4):
            code = self.settings.get(f"bank_{bank_number}", default="")

            if code not in VENEZUELA_BANK_NAMES:
                continue

            banks.append(
                {
                    "code": code,
                    "name": VENEZUELA_BANK_NAMES[code],
                    "phone_number": self.settings.get(
                        f"phone_number_{bank_number}", default=""
                    ),
                    "account_number": self.settings.get(
                        f"account_number_{bank_number}", default=""
                    ),
                }
            )

        return banks

    def is_configured(self) -> bool:
        """Check if this provider is properly configured for the event."""
        return (
            # The event currency must be supported by the provider.
            self.event.currency in self.supported_currencies
        )

    def is_allowed(
        self,
        request: HttpRequest,
        total: Decimal | None = None,
    ) -> bool:
        """Check if this payment method is allowed for the current request."""
        return self.is_configured() and super().is_allowed(request, total)

    def order_change_allowed(
        self,
        order: Any,
        request: HttpRequest | None = None,
    ) -> bool:
        """Check whether an existing order may switch to this payment method."""
        return self.is_configured() and super().order_change_allowed(order, request)

    def get_payment_evidence(self, payment: Any) -> dict[str, Any]:
        """Return the payment evidence."""
        try:
            evidence = self.evidence_model.objects.get(payment=payment)  # type: ignore
        except self.evidence_model.DoesNotExist:
            return {}

        return {
            "reference": evidence.reference,
            "sending_bank": evidence.sending_bank,
            "receiving_bank": evidence.receiving_bank,
            "sending_bank_name": VENEZUELA_BANK_NAMES.get(evidence.sending_bank),
            "receiving_bank_name": VENEZUELA_BANK_NAMES.get(evidence.receiving_bank),
            "payment_datetime": evidence.payment_datetime,
            "submitted_at": evidence.submitted_at,
        }

    def save_payment_evidence(
        self, order: Any, payment: Any, values: dict[str, Any]
    ) -> None:
        """Upsert evidence for a payment and mirror it into the order metadata."""
        # Upsert the payment evidence record in the database.
        evidence, _ = self.evidence_model.objects.update_or_create(  # type: ignore
            payment=payment,
            defaults=values,
        )

        # Extract the existing metadata for the order.
        metadata = dict(order.meta_info_data)

        # Set up the namespace for this provider within the order metadata.
        namespace = metadata.setdefault(self.identifier, {})
        namespace.setdefault("payments", {})[str(payment.pk)] = (
            evidence.as_order_metadata()
        )

        # Persist the updated metadata back to the order.
        order.meta_info = json.dumps(metadata)
        order.save(update_fields=["meta_info"])

        # Pretix caches the decoded JSON; discard it so the next read sees this save.
        order.__dict__.pop("meta_info_data", None)

        order.log_action(
            EVIDENCE_SUBMITTED_ACTION,
            data={"local_id": payment.local_id, **evidence.as_order_metadata()},
        )

    def payment_is_valid_session(self, request: HttpRequest) -> bool:
        """Validate if the payment session is valid."""
        payment = self.request_payment(request)

        return (
            # The session is valid if there is no payment.
            not payment
            # The session is also valid if there is existing payment evidence.
            or self.evidence_model.objects.filter(payment=payment).exists()  # type: ignore
        )

    def request_payment(self, request: HttpRequest) -> Any:
        """Resolve an existing attempt from URL parameters.

        Initial checkout has no order/payment IDs yet. Existing-order views
        supply them and enforce customer access before invoking the provider.
        This lookup additionally scopes the attempt to this event and provider.

        """
        kwargs = request.resolver_match.kwargs if request.resolver_match else {}

        if kwargs.get("order") and kwargs.get("payment"):
            return (
                OrderPayment.objects.filter(
                    pk=kwargs["payment"],
                    order__event=self.event,
                    order__code=kwargs["order"],
                    provider=self.identifier,
                )
                .select_related("order")
                .first()
            )

        return None

    @property
    def payment_form_fields(self) -> dict[str, forms.Field]:
        """Payment form fields."""
        return {
            "reference": forms.RegexField(
                regex=PaymentEvidence.REFERENCE_REGEX,
                strip=False,
                label=_("Payment reference"),
                help_text=_(
                    "Enter the numeric payment reference, including leading zeros."
                ),
                widget=forms.TextInput(
                    attrs={
                        "inputmode": "numeric",
                        "autocomplete": "off",
                    }
                ),
            ),
            "payment_datetime": forms.DateTimeField(
                label=_("Payment date and time"),
                widget=forms.DateTimeInput(
                    format="%Y-%m-%dT%H:%M",
                    attrs={"type": "datetime-local"},
                ),
            ),
            "sending_bank": forms.ChoiceField(
                label=_("Sending bank"),
                choices=[("", _("Select a bank")), *VENEZUELA_BANK_CHOICES],
                help_text=_("Bank the payment was made from."),
            ),
            "receiving_bank": forms.ChoiceField(
                label=_("Receiving bank"),
                choices=[
                    ("", _("Select a bank")),
                    *[
                        (bank["code"], f"{bank['code']} - {bank['name']}")
                        for bank in self.get_configured_banks()
                    ],
                ],
                help_text=_("Bank the payment was made to."),
            ),
        }

    def payment_form(self, request: HttpRequest, payment: Any = None) -> Any:
        """Build payment form."""
        # Determine if we are dealing with an existing payment attempt.
        existing_payment = payment or self.request_payment(request)

        # Check if the form is being submitted for an existing payment attempt.
        submitted = request.method == "POST" and existing_payment

        # Prepare initial data for the form based on existing payment evidence.
        initial = (
            self.get_payment_evidence(existing_payment) if existing_payment else {}
        )

        # Build the payment form.
        form = self.payment_form_class(
            # Pass POST data if the form is being submitted, otherwise None.
            data=request.POST if submitted else None,
            # Set the prefix for the form to avoid conflicts with other forms on the page.
            prefix=f"payment_{self.identifier}",
            # Set the initial data for the form fields.
            initial=initial,
        )
        form.fields = self.payment_form_fields

        # Multiple providers share the page. Avoid browser-required validation
        # on an unselected provider; PaymentProviderForm checks _required on POST.
        for field in form.fields.values():
            cast(Any, field)._required = field.required
            field.required = False
            field.widget.is_required = False

        if submitted:
            # datetime-local has no offset. Interpret it in the event timezone,
            # not whichever timezone happens to be active for this request.
            with override(self.event.timezone):
                form.full_clean()

        return form

    def payment_form_render(self, request: HttpRequest, **kwargs: Any) -> str:
        """Render the payment selection during checkout."""
        return render_to_string(
            "pretix_tiqetto/base/payments/ve_bank/selection.html",
            {"banks": self.get_configured_banks()},
            request=request,
        )

    def checkout_prepare(self, request: HttpRequest, cart: dict[str, Any]) -> bool:
        """Prepare the checkout process."""
        return (
            # The provider must be enabled.
            self.is_enabled
            # The provider must be allowed for the current request.
            and self.is_allowed(request, cart["total"])
        )

    def can_submit_payment(self, request: HttpRequest, payment: Any) -> bool:
        """Check if the payment can be submitted."""
        return (
            payment.provider == self.identifier
            and payment.state == OrderPayment.PAYMENT_STATE_CREATED
            and self.is_enabled
            and self.configured()
            and payment.order._can_be_paid()
            and not (
                payment.order.payment_term_last
                and now() > payment.order.payment_term_last
            )
        )

    @transaction.atomic
    def payment_prepare(self, request: HttpRequest, payment: Any) -> bool:
        """Prepare the payment by validating and saving evidence."""
        # Lock the order and payment for update to prevent concurrent modifications.
        order = Order.objects.select_for_update().get(pk=payment.order_id)
        current = order.payments.select_for_update().get(pk=payment.pk)

        # Check if the current payment can be submitted.
        if not self.can_submit_payment(request, current):
            messages.error(
                request,
                _("This payment can no longer be submitted."),
            )
            return False

        # Validate payment form.
        form = self.payment_form(request)

        if not form.is_valid():
            return False

        # Save the validated payment evidence.
        self.save_payment_evidence(order, current, form.cleaned_data)

        return True

    @transaction.atomic
    def execute_payment(self, request: HttpRequest | None, payment: Any) -> None:
        """Execute the payment process."""
        # Get the order and the current payment instance for update.
        order = Order.objects.select_for_update().get(pk=payment.order_id)
        current = order.payments.select_for_update().get(pk=payment.pk)

        # Skip processing if the payment is already pending or confirmed.
        if current.state in (
            OrderPayment.PAYMENT_STATE_PENDING,
            OrderPayment.PAYMENT_STATE_CONFIRMED,
        ):
            return

        if (
            # Ensure the payment belongs to this provider.
            current.provider != self.identifier
            # Ensure the payment is still in the created state.
            or current.state != OrderPayment.PAYMENT_STATE_CREATED
            # Ensure the payment is in the correct currency.
            or not self.is_configured()
        ):
            raise PaymentException(_("The payment information is missing or invalid."))

        # Mark the payment as pending while awaiting evidence or organizer confirmation.
        current.state = OrderPayment.PAYMENT_STATE_PENDING
        current.save(update_fields=["state"])
        payment.state = current.state

    def checkout_confirm_render(self, request: HttpRequest, **kwargs: Any) -> str:
        """Render the checkout confirmation page."""
        return render_to_string(
            PluginApp.template_path("base/payments/ve_bank/selection.html"),
            {
                "banks": self.get_configured_banks(),
            },
            request=request,
        )

    def payment_pending_render(self, request: HttpRequest, payment: Any) -> str:
        """Render pending payment form for the customer."""
        with override(self.event.timezone):
            return render_to_string(
                PluginApp.template_path("base/payments/ve_bank/pending_form.html"),
                {
                    "form": self.payment_form(request, payment=payment),
                    "form_action": eventreverse(
                        self.event,
                        PluginApp.plugin_url(
                            "event_base:payments:ve_bank:upsert_payment_evidence"
                        ),
                        kwargs={
                            "order": payment.order.code,
                            "secret": payment.order.secret,
                            "payment": payment.pk,
                        },
                    ),
                    "banks": self.get_configured_banks(),
                    "additional_info": self.settings.get("additional_info", default=""),
                },
                request=request,
            )

    def order_pending_mail_render(self, **kwargs: Any) -> str:
        """Render additional information in order confirmation email."""
        return str(
            _(
                "Open your order page to submit your payment reference, date, and "
                "bank details. The order remains unpaid until the organizer "
                "verifies the transfer."
            )
        )

    def payment_control_render(self, request: HttpRequest, payment: Any) -> str:
        """Render the payment control for the organizer."""
        return render_to_string(
            PluginApp.template_path("base/payments/ve_bank/control.html"),
            {
                "evidence": self.get_payment_evidence(payment),
            },
            request=request,
        )
