"""Django signals."""

from typing import Any

from django.dispatch import receiver

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.base.payments.ve_bank.providers import VEBankPaymentProvider
from pretix_tiqetto.pretix import (
    register_payment_providers,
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
