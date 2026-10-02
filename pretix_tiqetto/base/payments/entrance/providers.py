"""Pretix payment providers."""

from typing import Any

from django.template.loader import render_to_string
from django.utils.html import format_html
from django.utils.timezone import override
from django.utils.translation import gettext_lazy as _

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.base.payments.entrance.forms import EntranceEvidenceForm
from pretix_tiqetto.pretix import base_payment_provider as BasePaymentProvider
from pretix_tiqetto.pretix import eventreverse_absolute
from pretix_tiqetto.pretix import eventreverse_func as eventreverse
from pretix_tiqetto.pretix import order_payment_model as OrderPayment


class EntrancePaymentProvider(BasePaymentProvider):
    """Entrance payment provider

    This provider handles payments made at the entrance of the event.
    It records externally collected money without changing checkout rules.

    """

    verbose_name = _("Pay at entrance")

    # The unique identifier for this payment provider.
    identifier = "tiqetto_pay_at_entrance"

    # Make sure execute_payment does not require user interaction.
    execute_payment_needs_user = False

    def payment_is_valid_session(self, request: Any) -> bool:
        """This method needs no payment-form session data."""
        return True

    def payment_form_render(self, request: Any, **kwargs: Any) -> str:
        """Describe the staff payment workflow before ordering."""
        return render_to_string(
            PluginApp.template_path("base/payments/entrance/instructions.html"),
            request=request,
        )

    def checkout_confirm_render(self, request: Any, **kwargs: Any) -> str:
        """Show safe instructions before creating the order."""
        return self.payment_form_render(request)

    def order_pending_mail_render(self, order: Any, payment: Any) -> str:
        """Never include private receipt evidence in customer mail."""
        return str(_("Your payment will be confirmed by the event staff."))

    def can_accept_receipt(self, payment: Any) -> bool:
        """Check whether this payment attempt still needs a receipt."""
        return (
            self.is_enabled
            and payment.state
            in (
                OrderPayment.PAYMENT_STATE_CREATED,
                OrderPayment.PAYMENT_STATE_PENDING,
            )
            and not payment.order.require_approval
            and payment.order.pending_sum > 0
        )

    def payment_pending_render(self, request: Any, payment: Any) -> str:
        """Render pending payment form for the staff."""
        # If the payment cannot accept a receipt, show the pending mail message.
        if not self.can_accept_receipt(payment):
            return format_html(
                "<p>{}</p>",
                self.order_pending_mail_render(payment.order, payment),
            )

        # Restore invalid input only for this payment attempt on the next GET.
        data = request.session.pop(f"tiqetto_entrance_form_{payment.pk}", None)

        # Render the receipt form for the staff to upload evidence.
        with override(self.event.timezone):
            return render_to_string(
                PluginApp.template_path("base/payments/entrance/receipt.html"),
                {
                    "payment": payment,
                    "form": EntranceEvidenceForm(data=data, payment=payment),
                    "receipt_url": eventreverse(
                        self.event,
                        PluginApp.plugin_url(
                            "event_base:payments:entrance:confirm_payment"
                        ),
                        kwargs={
                            "order": payment.order.code,
                            "secret": payment.order.secret,
                            "payment": payment.pk,
                        },
                    ),
                },
                request=request,
            )

    def payment_control_render(self, request: Any, payment: Any) -> str:
        """Show saved receipt details to users who can read the order."""
        return render_to_string(
            PluginApp.template_path("base/payments/entrance/control.html"),
            {
                "payment": payment,
                "evidence": payment.info_data.get("entrance", {}),
                "order_page_url": eventreverse_absolute(
                    self.event,
                    "presale:event.order",
                    kwargs={
                        "order": payment.order.code,
                        "secret": payment.order.secret,
                    },
                ),
            },
            request=request,
        )
