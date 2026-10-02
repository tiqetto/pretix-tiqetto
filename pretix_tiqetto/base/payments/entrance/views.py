"""Django views."""

from typing import Any

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils.decorators import method_decorator
from django.utils.timezone import override
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.decorators.csrf import csrf_protect

from pretix_tiqetto.base.payments.entrance.auth import (
    get_entrance_operator,
)
from pretix_tiqetto.base.payments.entrance.forms import EntranceEvidenceForm
from pretix_tiqetto.base.payments.entrance.providers import EntrancePaymentProvider
from pretix_tiqetto.pretix import event_view_mixin as EventViewMixin
from pretix_tiqetto.pretix import eventreverse_func as eventreverse
from pretix_tiqetto.pretix import order_detail_mixin as OrderDetailMixin
from pretix_tiqetto.pretix import order_error as OrderError
from pretix_tiqetto.pretix import order_model as Order
from pretix_tiqetto.pretix import order_payment_model as OrderPayment
from pretix_tiqetto.pretix import payment_exception as PaymentException
from pretix_tiqetto.pretix import quota_model as Quota


@method_decorator(csrf_protect, name="dispatch")
class EntrancePaymentEvidence(EventViewMixin, OrderDetailMixin, View):
    """View to handle entrance payment evidence submission."""

    provider = EntrancePaymentProvider

    def can_confirm_receipt(self, order: Any, payment: Any, provider: Any) -> bool:
        """Check provider, approval, order status and native late-payment rules."""
        return (
            provider.can_accept_receipt(payment)
            and order.status in (Order.STATUS_PENDING, Order.STATUS_EXPIRED)
            and order._can_be_paid() is True
        )

    def has_remaining_balance(self, order: Any, remaining: Any) -> bool:
        """Check whether the confirmed receipt leaves an unpaid balance."""
        return (
            order.status in (Order.STATUS_PENDING, Order.STATUS_EXPIRED)
            and remaining > 0
        )

    def save_receipt_evidence(
        self, order: Any, payment: Any, form: Any, operator: Any
    ) -> None:
        """Store the evidence and amount, and audit which staff member entered it."""
        evidence = form.evidence(operator)
        info = payment.info_data
        info["entrance"] = evidence
        payment.info_data = info
        payment.amount = form.cleaned_data["amount"]
        payment.save(update_fields=["info", "amount"])
        order.log_action(
            "pretix_tiqetto.payment.evidence.saved",
            user=operator,
            data={
                "local_id": payment.local_id,
                "method": evidence["method"],
                "amount": evidence["amount"],
            },
        )

    def record_payment_result(self, request: Any, order: Any, remaining: Any) -> None:
        """Record the remaining attempt or report that the order is paid."""
        if self.has_remaining_balance(order, remaining):
            order.payments.create(
                provider=self.provider.identifier,
                amount=remaining,
                state=OrderPayment.PAYMENT_STATE_PENDING,
                info="{}",
                process_initiated=True,
            )
            messages.success(
                request,
                _("Partial payment confirmed. The remaining balance is still unpaid."),
            )
        else:
            messages.success(request, _("Payment confirmed."))

    @transaction.atomic
    def post(self, request: Any, *args: Any, **kwargs: Any) -> HttpResponse:
        """Save evidence and confirm one actual receipt on the existing order."""
        # Dispatch checks native order-secret/account access and CSRF.
        # Independently resolve staff from the authenticated customer, not POST data.
        operator = get_entrance_operator(request, request.event)

        if operator is None:
            raise PermissionDenied

        # Lock the event order before resolving and locking its payment attempt.
        order = get_object_or_404(
            Order.objects.select_for_update(),
            event=request.event,
            code=kwargs["order"],
        )
        payment = get_object_or_404(
            order.payments.select_for_update(),
            pk=kwargs["payment"],
            provider=self.provider.identifier,
        )
        order_url = eventreverse(
            order.event,
            "presale:event.order",
            kwargs={"order": order.code, "secret": order.secret},
        )
        provider = self.provider(request.event)

        # Share the same attempt-eligibility rule used when rendering the form.
        if not self.can_confirm_receipt(order, payment, provider):
            messages.error(
                request,
                _(
                    "Approve the order if needed and check its payment eligibility before recording a receipt."
                ),
            )
            return redirect(order_url)

        # Parse submitted evidence using the event timezone and currency.
        with override(request.event.timezone):
            form = EntranceEvidenceForm(request.POST, payment=payment)

            if not form.is_valid():
                request.session[f"tiqetto_entrance_form_{payment.pk}"] = {
                    name: request.POST.get(name, "") for name in form.fields
                }
                return redirect(order_url)

        # Clear any previously stored form data from the session.
        request.session.pop(f"tiqetto_entrance_form_{payment.pk}", None)

        # Persist the submitted evidence and audit the staff member.
        self.save_receipt_evidence(order, payment, form, operator)

        # Confirm receipt only after staff explicitly submit the form.
        try:
            payment.confirm(
                user=operator,
                payment_date=form.cleaned_data["received_at"],
                count_waitinglist=False,
            )
        except (
            Quota.QuotaExceededException,
            PaymentException,
            OrderError,
        ) as exception:
            messages.error(
                request,
                _("Receipt confirmation needs review. Do not charge again: %(error)s")
                % {"error": str(exception)},
            )
            return redirect(order_url)

        # Reload core state; a partial receipt leaves a separate unpaid remainder.
        order.refresh_from_db()
        remaining = order.pending_sum
        self.record_payment_result(request, order, remaining)

        # Redirect to the order page after processing the payment evidence.
        return redirect(order_url)
