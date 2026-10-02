"""Django signals."""

from typing import Any

from django.dispatch import receiver

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.base.payments.entrance.providers import EntrancePaymentProvider
from pretix_tiqetto.pretix import register_payment_providers


@receiver(
    register_payment_providers,
    dispatch_uid=PluginApp.dispatch_uid("entrance_payment_provider"),
)
def register_entrance_payment_provider(
    sender: Any, **kwargs: Any
) -> type[EntrancePaymentProvider]:
    """Register the entrance payment provider."""
    return EntrancePaymentProvider
