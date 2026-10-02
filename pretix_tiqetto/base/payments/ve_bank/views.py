"""Django views."""

from typing import Any, cast

from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _
from django.views import View

from pretix_tiqetto.base.payments.ve_bank.providers import VEBankPaymentProvider
from pretix_tiqetto.pretix import event_view_mixin as EventViewMixin
from pretix_tiqetto.pretix import eventreverse_func as eventreverse
from pretix_tiqetto.pretix import order_detail_mixin as OrderDetailMixin
from pretix_tiqetto.pretix import order_model as Order
from pretix_tiqetto.pretix import order_payment_model as OrderPayment


class UpsertPaymentEvidence(EventViewMixin, OrderDetailMixin, View):
    """Upsert payment evidence for an order."""

    provider = VEBankPaymentProvider

    def get_order_url(self) -> str:
        """Construct the URL for the order detail page."""
        return eventreverse(
            cast(Any, self.request).event,
            "presale:event.order",
            kwargs={
                "order": self.order.code,
                "secret": self.order.secret,
            },
        )

    def can_pay_order(self, order: Any) -> bool:
        """Check if the order is still eligible for payment."""
        return (
            # The order must be pending.
            order.status == Order.STATUS_PENDING
            # The order must be eligible for payment according to its internal logic.
            and order._can_be_paid() is True
            # The order must not be past its payment term deadline.
            and (not order.payment_term_last or now() <= order.payment_term_last)
        )

    def get_form_errors(self, form: Any) -> str:
        """Extract and format form errors as a single string."""
        return "; ".join(
            str(error)
            for field_errors in form.errors.values()
            for error in field_errors
        )

    @transaction.atomic
    def post(self, request: Any, *args: Any, **kwargs: Any) -> HttpResponse:
        """Handle POST request."""

        # Verify that the user has access to the order.
        if response := self.verify_order_access():
            return response

        # Construct the order URL for redirection.
        order_url = self.get_order_url()

        # Lock the order row for update to prevent race conditions.
        order = Order.objects.select_for_update().get(pk=self.order.pk)

        # Retrieve the specific payment object for this order that is pending.
        payment = get_object_or_404(
            order.payments.select_for_update(),
            pk=kwargs["payment"],
            provider=self.provider.identifier,
            state=OrderPayment.PAYMENT_STATE_PENDING,
        )

        # Check if the order is still eligible for payment.
        if not self.can_pay_order(order):
            messages.error(
                request,
                _("This order can no longer accept payment details."),
            )
            return redirect(order_url)

        # Initialize the payment provider.
        provider = self.provider(request.event)

        # Bind the submitted fields to this pending payment and validate them.
        form = provider.payment_form(request, payment=payment)

        if not form.is_valid():
            errors = self.get_form_errors(form)
            messages.error(
                request,
                errors or _("Enter all required payment details."),
            )
            return redirect(order_url)

        # Save the validated form values to the evidence model and order metadata.
        provider.save_payment_evidence(order, payment, form.cleaned_data)

        # Inform the user that their payment details have been successfully submitted.
        messages.success(
            request,
            _("Your payment details were submitted for organizer review."),
        )

        # Redirect the user back to the order page after submission.
        return redirect(order_url)
