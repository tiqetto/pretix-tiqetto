"""Django signals."""

from typing import Any

from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.base.payments.ve_bank.providers import (
    EVIDENCE_SUBMITTED_ACTION,
    VEBankPaymentProvider,
)
from pretix_tiqetto.pretix import (
    parametrized_order_notification_type as ParametrizedOrderNotificationType,
)
from pretix_tiqetto.pretix import (
    register_notification_types,
    register_payment_providers,
)


@receiver(
    register_notification_types,
    dispatch_uid=PluginApp.dispatch_uid("ve_bank_payment_evidence_notification"),
)
def register_ve_bank_notification_types(sender: Any, **kwargs: Any) -> Any:
    """Register staff notifications for submitted bank payment evidence."""
    return ParametrizedOrderNotificationType(
        sender,
        EVIDENCE_SUBMITTED_ACTION,
        _("Bank payment evidence submitted"),
        _("Payment evidence submitted for order {order.code}. Review the payment."),
    )


@receiver(
    register_payment_providers,
    dispatch_uid=PluginApp.dispatch_uid("ve_bank_payment_provider"),
)
def register_ve_bank_payment_provider(
    sender: Any, **kwargs: Any
) -> type[VEBankPaymentProvider]:
    """Register the Venezuelan bank payment provider."""
    return VEBankPaymentProvider
